"""Cross-check stream lowering, the ez IR interpreter and standalone C++20.

Use --bench on Linux for an optional paired measurement against a handwritten
pull-free loop. The default test only needs the compiler, Python and a C++20 tool.
"""
import argparse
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


def test(args, wd):
    src = write(wd / "test.ez", SOURCE)
    data, want = normal()
    ref = args.reference or native(args.cxx, ROOT / "tests/reference.cpp", wd / "ir.exe", False)
    check_errors(args, wd)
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


def benchmark(args, wd):
    if not sys.platform.startswith("linux"):
        raise RuntimeError("Linux wait4 is required for --bench")
    size, bias = 2000000, 27
    data = f"{size} {bias}\n".encode()
    expected = size*bias + sum(i % 4093 + (i % 97 if i % 3 else 0) for i in range(size))
    measure = native(args.cxx, ROOT / "benchmarks/measure.cpp", wd / "measure")
    hand = native(args.cxx, write(wd / "direct.cpp", MANUAL), wd / "direct")
    source = write(wd / "pipeline.ez", BENCH)
    streamed = emit(args, wd, source, "--release", "pipeline")
    rows = {hand: [], streamed: []}
    for trial in range(12):
        order = (streamed, hand) if trial % 2 else (hand, streamed)
        for exe in order:
            res = subprocess.run([measure, exe], input=data, capture_output=True,
                                 check=True, timeout=30)
            assert res.stdout == f"{expected}\n".encode(), (exe, res.stdout)
            ns, user, kernel, rss = map(int, res.stderr.split())
            if trial >= 2:
                rows[exe].append((ns / 1e6, rss // 1024))
    for exe, runs in rows.items():
        mid = statistics.median(t for t, _ in runs)
        mad = statistics.median(abs(t-mid) for t, _ in runs)
        print(exe.name, f"wall_ms={mid:.3f} mad_ms={mad:.3f}",
              f"peak_KiB={max(m for _, m in runs)} bytes={exe.stat().st_size}",
              f"expected={expected}", runs)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--reference", type=Path)
    p.add_argument("--bench", action="store_true")
    args = p.parse_args()
    args.ezc = args.ezc.resolve()
    with tempfile.TemporaryDirectory(prefix="ez streams ") as folder:
        wd = Path(folder)
        test(args, wd)
        if args.bench:
            benchmark(args, wd)


if __name__ == "__main__":
    main()
