"""Cross-check stream lowering, the ez IR interpreter and standalone C++20.

Use --bench on Linux for an optional paired measurement against a handwritten
pull-free loop. The default test only needs the compiler, Python and a C++20 tool.
"""
import argparse
import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/functions/multi_yield.ez"
SOURCE = """fn steps(n: int, bias: int) -> Generator<int>:
    yield bias
    for i in -2..<n:
        if i < 0:
            continue
        yield i
        for j in 0..=i:
            if j == 2:
                continue
            if j == 5:
                break
            if (i+j)%3 == 0:
                yield bias+i*10+j
                yield -bias-j
            else:
                if i != j:
                    yield i-j
        if i == 8:
            break
        yield i+bias
    if n == 0:
        yield 0
    else:
        yield -n
    yield bias+100

fn twins(n: int) -> Generator<int>:
    yield n
    yield -n

fn flags(n: int) -> Generator<bool>:
    if n < 0:
        yield false
    for i in 0..<n:
        yield i%2 == 0
        yield true

fn pick(n: int, bias: int, k: int) -> int:
    seen = 0
    for x in steps(n,bias):
        if seen == k:
            return x
        seen += 1
    return -99999

fn arg(t: mut int[], digit: int) -> int:
    t[0] = 10*t[0]+digit
    return t[0]

fn snapshot(left: int, right: int) -> Generator<int>:
    yield left
    yield right
    yield left+right

fn lazy(n: int) -> Generator<int>:
    yield 7
    if n == 0:
        yield 42/n
    else:
        for i in n..=n:
            yield i

read mode: int
if mode == 0:
    read cases: int
    repeat cases:
        read n, bias, k: int
        i = 101
        j = 102
        seen = 0
        h = 0
        print pick(n,bias,k)
        for x in steps(n,bias):
            if seen == k:
                break
            seen += 1
            bias += 1
            if x < 0:
                continue
            for y in twins(x):
                if y < 0:
                    break
                h = (h*37+y)%1000003
            repeat 2:
                if x == 0:
                    continue
                h += 1
        truth = 0
        for flag in flags(n):
            if flag:
                truth += 1
        print seen, h, i, j, bias, truth
    t: int[1] = 0
    for v in snapshot(arg(t,3),arg(t,4)):
        print v
        t[0] += 1
    print t[0]
else:
    read n: int
    for z in lazy(n):
        if mode == 1:
            break
        if z == 7:
            continue
        print z
    print 77
"""


def steps(n, bias):
    yield bias
    for i in range(-2, n):
        if i < 0:
            continue
        yield i
        for j in range(i+1):
            if j == 2:
                continue
            if j == 5:
                break
            if (i+j) % 3 == 0:
                yield bias+i*10+j
                yield -bias-j
            elif i != j:
                yield i-j
        if i == 8:
            break
        yield i+bias
    yield -n
    yield bias+100


def normal():
    rng = random.Random(5823)
    cases = [(n, b, k) for n in range(-1, 11) for b in (-2, 2)
             for k in (0, 1, 3, 6, len(list(steps(n, b)))-1, 1000)]
    cases += [(rng.randint(-4, 20), rng.randint(-100, 100), rng.randrange(100))
              for _ in range(112)]
    raw = f"0 {len(cases)}\n" + "".join(f"{n} {b} {k}\n" for n, b, k in cases)
    expected = []
    for n, bias, k in cases:
        seq = list(steps(n, bias))
        expected.append(str(seq[k] if k < len(seq) else -99999))
        h = 0
        for x in seq[:k]:
            if x >= 0:
                for y in (x, -x):
                    if y < 0:
                        break
                    h = (h*37+y) % 1000003
                if x:
                    h += 2
        seen = min(len(seq), k)
        truth = max(0, n) + max(0, (n+1)//2)
        expected.append(f"{seen} {h} 101 102 {bias+seen} {truth}")
    expected += ["3", "34", "37", "37"]
    return raw.encode(), ("\n".join(expected) + "\n").encode()


def write(path, text):
    path.write_bytes(text.encode("utf8"))
    return path


def native(cxx, cpp, exe, optimize=True):
    cmd = [cxx, "-std=c++20", "-O2" if optimize else "-O0", cpp, "-o", exe]
    subprocess.run(cmd, check=True, timeout=300)
    return exe


def emit(args, wd, src, profile, name):
    cmd = [args.ezc, "emit", src, profile]
    if profile == "--release":
        cmd.append("--opt")
    text = subprocess.check_output(cmd, timeout=60)
    if name.startswith("native"):
        # The mutable argument ordering probe owns one int[1] cell.
        assert text.count(b"ez::Arr ") == 1
    else:
        assert b"std::vector" not in text
    for word in (b"std::function", b"std::generator", b"co_yield", b"coroutine"):
        assert word not in text, (src, word)
    if profile == "--release":
        assert b"trace_event" not in text
    cpp = wd / f"{name}.cpp"
    cpp.write_bytes(text)
    return native(args.cxx, cpp, wd / f"{name}.exe", profile == "--release")


def check(cmd, data, expected, error_line=None):
    res = subprocess.run(cmd, input=data, capture_output=True, timeout=40)
    code = 2 if error_line else 0
    assert res.returncode == code, (cmd, res.returncode, res.stderr[:240])
    assert res.stdout.replace(b"\r\n", b"\n") == expected, (
        cmd, data[:100], res.stdout[:240], expected[:240])
    if error_line:
        assert f"line {error_line}".encode() in res.stderr, (cmd, res.stderr)


def check_errors(args, wd):
    for body, message in [
        ("    yield 1\n    yield unknown", "free variable"),
        ("    yield 1\n    break", "outside"),
        ("    if n > 1:\n        continue\n    yield 1", "outside"),
        ("    for i in 0..<n:\n        continue", "one yield"),
        ("    yield 1\n    print n", "yield"),
        ("    yield n\n    yield true", "expected"),
        ("    if n:\n        yield n\n    yield 0", "expected"),
        ("    for i in 0..<n:\n        yield i\n    yield i", "free variable"),
    ]:
        code = "fn multiple(n: int) -> Generator<int>:\n" + body
        code += "\nfor v in multiple(3):\n    print v\n"
        src = write(wd / "bad.ez", code)
        p = subprocess.run([args.ezc, "check", src], capture_output=True, timeout=20)
        assert p.returncode == 1 and message.encode() in p.stderr, (body, p)
    code = DEMO.read_text(encoding="utf8").replace("    print x", "    x += 1")
    bad = write(wd / "bad.ez", code)
    p = subprocess.run([args.ezc, "check", bad], capture_output=True, timeout=20)
    assert p.returncode == 1 and b"mutable" in p.stderr, p


# Producer expressions and consumer updates have distinct failure sites.
# Both integer extrema can be legal even if the conservative guard fails.
FUSED = """fn blocks(n: int, b: int) -> Generator<int>:
    for i in 0..<n:
        yield i%41+b
        if i%5 != 0:
            yield (i%2+1)*(i%3+1)
        else:
            if i%7 > 4:
                yield b-i%7

fn crossed(n: int) -> Generator<int>:
    yield 3
    for i in 0..<n:
        for j in 0..=i:
            if j == 1:
                continue
            yield i+j
            if j == 4:
                break
        yield i
    yield -1

fn fault(n: int) -> Generator<int>:
    yield 1
    yield 10/n

fn alias(n: int) -> Generator<int>:
    yield n
    yield n+1

read mode: int
if mode == 0:
    read rows: int
    repeat rows:
        read n, b, total: int
        for it in blocks(n,b):
            total += it
        i = 17
        for j in crossed(n):
            i -= j
        live = 4
        for k in alias(live):
            live *= k
        print total, i, live
else:
    read n, initial: int
    for v in fault(n):
        initial += v
    print initial
"""


def fused_cases():
    hi, lo = (1 << 63)-1, -(1 << 63)
    rng = random.Random(793)
    rows = [(1, hi, 0), (1, lo, 0), (0, lo, hi), (-1, hi, lo), (2, lo, hi)]
    rows += [(rng.randint(-5, 90), rng.randint(-10**9, 10**9), rng.randint(-500, 500))
             for _ in range(155)]
    output = []
    for n, b, total in rows:
        value = 17 - 3 + 1
        for i in range(n):
            total += i % 41 + b
            if i % 5:
                total += (i % 2 + 1) * (i % 3 + 1)
            elif i % 7 > 4:
                total += b - i % 7
            value -= i + sum(i + j for j in range(min(5, i+1)) if j != 1)
        output.append(f"{total} {value} 80\n")
    data = f"0 {len(rows)}\n" + "".join(f"{n} {b} {total}\n" for n, b, total in rows)
    return data.encode(), "".join(output).encode()


def check_fused(args, wd, ref):
    src = write(wd / "fused.ez", FUSED)
    data, want = fused_cases()
    hi = (1 << 63)-1
    traps = [(f"0 1 2 {hi} {-hi}", "yield i%41+b"),
             (f"0 1 2 {hi-1} 0", "total += it"),
             (f"0 1 1 1 {hi}", "total += it"),
             (f"0 1 1 -1 {-hi-1}", "total += it"),
             (f"1 0 {hi}", "initial += v"),
             ("1 0 0", "yield 10/n")]
    for profile in ("--debug", "--release"):
        name = "fused" + profile
        exe = emit(args, wd, src, profile, name)
        cpp = (wd / f"{name}.cpp").read_bytes().split(b"int main()")[1]
        assert b"while (" not in cpp
        assert cpp.count(b"// stream sum bound") == int(profile == "--release")
        for cmd in ([ref, src, profile], [exe]):
            check(cmd, data, want)
            for raw, token in traps:
                line = next(i for i, row in enumerate(FUSED.splitlines(), 1) if token in row)
                check(cmd, (raw + "\n").encode(), b"", line)
    for code in (BENCH.replace("i%3", "i%0"), BENCH.replace("i%97", "i/bias"),
                 BENCH.replace("total += v", "total -= v"),
                 BENCH.replace("total += v", "if v == 0:\n        break\n    total += v")):
        bad = write(wd / "fallback.ez", code)
        text = subprocess.check_output([args.ezc, "emit", bad, "--release", "--opt"], timeout=30)
        assert b"// stream sum bound" not in text
    for code, message in [(BENCH.replace("i%97", "true"), b"expected"),
                          (BENCH.replace("total += v", "v += v"), b"mutable")]:
        bad = write(wd / "invalid.ez", code)
        res = subprocess.run([args.ezc, "check", bad], capture_output=True, timeout=30)
        assert res.returncode == 1 and message in res.stderr
    print("PASS: 160 fused inputs, 6 ordered failures, 4 fallback forms, 2 invalid bindings")


def test(args, wd):
    src = write(wd / "test.ez", SOURCE)
    data, want = normal()
    ref = args.reference or native(args.cxx, ROOT / "tests/reference.cpp", wd / "ir.exe", False)
    check_errors(args, wd)
    check_fused(args, wd, ref)
    high = b"9223372036854775807\n"
    for profile in ("--debug", "--release"):
        demo = emit(args, wd, DEMO, profile, f"demo{profile}")
        check([demo], b"", b"0\n1\n10\n1\n")
        exe = emit(args, wd, src, profile, f"native{profile}")
        for cmd in ([ref, src, profile], [exe]):
            check(cmd, data, want)
            check(cmd, b"1 0\n", b"77\n")
            check(cmd, b"1 " + high, b"77\n")
            check(cmd, b"2 8\n", b"8\n77\n")
            for raw, token in [(b"2 0\n", "42/n"), (b"2 " + high, "n..=n")]:
                line = next(i for i, row in enumerate(SOURCE.splitlines(), 1) if token in row)
                check(cmd, raw, b"", line)
    print("PASS: 256 nested inputs, early exit and trap locations, 9 diagnostics, IR + native debug/release")


BENCH = """fn frequencies(n: int, bias: int) -> Generator<int>:
    for i in 0..<n:
        yield i%4093+bias
        if i%3 != 0:
            yield i%97

read n, bias: int
total = 0
for v in frequencies(n,bias):
    total += v
print total
"""
MANUAL = r"""#include <iostream>
int main() {
    long long n,bias;
    if (!(std::cin >> n >> bias)) return 1;
    long long total=0;
    for (long long i=0; i<n; ++i) {
        total += i%4093+bias;
        if (i%3) total += i%97;
    }
    std::cout << total << '\n';
}
"""


EZ_FLAGS = ["--release", "--opt"]
CXX_FLAGS = ["-std=c++20", "-O2"]
TRIALS, WARMUPS = 12, 2


def digest(data):
    return hashlib.sha256(data).hexdigest()


def export(ezc, src, flags):
    cpp = subprocess.check_output([ezc, "emit", src, *flags], timeout=60)
    return cpp.replace(b"\r\n", b"\n")


def workload(args, wd):
    size, bias = 2000000, 27
    data = f"{size} {bias}\n".encode()
    expected = size*bias + sum(i % 4093 + (i % 97 if i % 3 else 0) for i in range(size))
    assert expected == 4208067278
    src = write(wd / "pipeline.ez", BENCH)
    current = export(args.ezc, src, EZ_FLAGS)
    # Diagnostic build only: force exactly the emitted checked arm. No
    # changes to the benchmark source, the production compiler or MANUAL.
    marker = b" > 0 && [&]() { // stream sum bound"
    assert current.count(marker) == 1 and b"while (" not in current.split(b"int main()")[1]
    checked = current.replace(marker, b" > 0 && false && [&]() { // stream sum bound")
    sources = {"manual": MANUAL.encode(), "stream": current, "checked": checked}
    if args.baseline_ezc:
        sources["baseline"] = export(args.baseline_ezc, src, EZ_FLAGS)
        assert b"while (" in sources["baseline"].split(b"int main()")[1]
    single = {}
    for name in ("streams", "iterator_compat"):
        demo = ROOT / f"examples/functions/{name}.ez"
        for profile in (["--debug"], ["--release"], EZ_FLAGS):
            cpp = export(args.ezc, demo, profile)
            if args.baseline_ezc:
                assert export(args.baseline_ezc, demo, profile) == cpp, (name, profile)
            single[name + " " + " ".join(profile)] = digest(cpp)
    identity = {"ez_sha256": digest(src.read_bytes()), "stdin_sha256": digest(data),
                "stdin": data.decode(), "stdout": f"{expected}\n",
                "measure_sha256": digest((ROOT / "benchmarks/measure.cpp").read_bytes().replace(b"\r\n", b"\n")),
                "compatibility_cpp_sha256": single, "ez_flags": EZ_FLAGS, "flags": CXX_FLAGS}
    return identity, data, sources


def order(names, trial):
    # As before, manual precedes stream on even trials, then they reverse.
    return list(reversed(names)) if trial % 2 else list(names)


def summarize(trials, names, expected):
    assert len(trials) == TRIALS
    for i, runs in enumerate(trials):
        assert [r["mode"] for r in runs] == order(names, i)
        for r in runs:
            assert r["stdout_sha256"] == digest(expected)
            for field in ("wall_ns", "user_us", "system_us", "rss_bytes"):
                assert type(r[field]) is int and r[field] >= 0
            assert r["wall_ns"] and r["rss_bytes"]
    result = {}
    for mode in names:
        rows = [r for trial in trials[WARMUPS:] for r in trial if r["mode"] == mode]
        mid = statistics.median(r["wall_ns"] for r in rows)
        mad = statistics.median(abs(r["wall_ns"] - mid) for r in rows)
        peak = max(r["rss_bytes"] for r in rows)
        result[mode] = {"median_ns": mid, "mad_ns": mad, "peak_bytes": peak}
        wall = mid / result["manual"]["median_ns"]
        rss = peak / result["manual"]["peak_bytes"]
        result[mode].update(time_ratio=wall, rss_ratio=rss, meets_1_2=wall <= 1.2 and rss <= 1.2)
    return result


def benchmark(args, wd):
    if not sys.platform.startswith("linux"):
        raise RuntimeError("Linux wait4 is required for --bench")
    identity, data, sources = workload(args, wd)
    expected = identity["stdout"].encode()
    measure = native(args.cxx, ROOT / "benchmarks/measure.cpp", wd / "measure")
    builds = {}
    for name, cpp in sources.items():
        path = wd / f"{name}.cpp"
        path.write_bytes(cpp)
        binary = native(args.cxx, path, wd / name)
        builds[name] = {"cpp_sha256": digest(cpp), "binary_bytes": binary.stat().st_size}
    trials = []
    for trial in range(TRIALS):
        rows = []
        for mode in order(sources, trial):
            res = subprocess.run([measure, wd / mode], input=data, capture_output=True,
                                 check=True, timeout=30)
            assert res.stdout == expected, (mode, res.stdout)
            ns, user, kernel, rss = map(int, res.stderr.split())
            rows.append({"mode": mode, "wall_ns": ns, "user_us": user, "system_us": kernel,
                         "rss_bytes": rss, "stdout_sha256": digest(res.stdout)})
        trials.append(rows)
    summary = summarize(trials, sources, expected)
    cpu = next((x.partition(":")[2].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                if x.startswith("model name")), "unknown")
    report = {"version": 1, "correct": True, "workload": identity, "warmup": WARMUPS,
              "compiler": subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
              "platform": platform.platform(), "cpu": cpu, "affinity": sorted(os.sched_getaffinity(0)),
              "ezc_sha256": digest(args.ezc.read_bytes()),
              "baseline_ezc_sha256": digest(args.baseline_ezc.read_bytes()) if args.baseline_ezc else None,
              "builds": builds, "trials": trials, "summary": summary}
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


def verify(args, wd):
    identity, _, sources = workload(args, wd)
    report = json.loads(args.verify.read_bytes())
    assert report["version"] == 1 and report["correct"] is True
    assert report["workload"] == identity and report["warmup"] == WARMUPS
    names = ["manual", "stream", "checked", "baseline"]
    assert set(report["builds"]) == set(names) and report["baseline_ezc_sha256"]
    for mode, code in sources.items():
        assert report["builds"][mode]["cpp_sha256"] == digest(code), mode
    assert report["summary"] == summarize(report["trials"], names, identity["stdout"].encode())
    print("PASS: workload, generated C++ and all trial summaries:", ", ".join(sources))
    if not args.baseline_ezc:
        print("Historical C++ not re-emitted. Supply --baseline-ezc to verify it too.")


def main():
    if not __debug__:
        raise RuntimeError("Run without python -O")
    p = argparse.ArgumentParser()
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--reference", type=Path)
    p.add_argument("--baseline-ezc", type=Path, help="pre-change compiler for comparison")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--bench", action="store_true")
    mode.add_argument("--verify", type=Path, help="check a saved report without timing")
    p.add_argument("--out", type=Path, help="save all four modes, including warmups")
    args = p.parse_args()
    if args.out and not (args.bench and args.baseline_ezc):
        p.error("--out requires --bench and --baseline-ezc")
    args.ezc = args.ezc.resolve(strict=True)
    if args.baseline_ezc:
        args.baseline_ezc = args.baseline_ezc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ez streams ") as folder:
        wd = Path(folder)
        if args.verify:
            verify(args, wd)
            return
        test(args, wd)
        if args.bench:
            benchmark(args, wd)


if __name__ == "__main__":
    main()
