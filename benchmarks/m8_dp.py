"""Linux M8 Release DP comparisons. Profile runs never enter the native timing sample."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import shutil
from statistics import median
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent / "examples/m8"
SEED = 803
FLAGS = ["-std=c++20", "-O2"]
WARMUPS = 2
FULL = {"lis": [1, 8, 32, 128, 256, 512, 1024, 2048, 4096],
        "rows": [1, 8, 32, 128, 512, 1024, 2048]}
QUICK = {"lis": [8, 512], "rows": [8, 128]}
THEORY = {
    "lis": {"reference": ["O(n^2)", "O(n)", "2*n"],
            "tails": ["O(n log(n+1))", "O(n)", "3*n"]},
    "rows": {"reference": ["O(rows*cols)", "O(rows*cols)", "rows*cols"],
             "rolling": ["O(rows*cols)", "O(cols)", "min(2,rows)*cols"]},
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def lis_length(xs):
    # Independent prefix maxima over compressed ranks. Equal keys cannot extend each other.
    rank = {v: i for i, v in enumerate(sorted(set(xs)), 1)}
    tree = [0] * (len(rank) + 1)
    best = 0
    for value in xs:
        i, length = rank[value] - 1, 1
        while i:
            length = max(length, tree[i] + 1)
            i -= i & -i
        best = max(best, length)
        i = rank[value]
        while i < len(tree):
            tree[i] = max(tree[i], length)
            i += i & -i
    return best


def instance(kind, n, xs):
    if kind == "lis":
        seq = xs[:n]
        return (str(n) + "\n" + " ".join(map(str, seq)) + "\n").encode(), lis_length(seq)
    # After r-1 steps column 0 can reach every start in [0, min(c-1,r-1)].
    rows = cols = n
    return f"{rows} {cols}\n".encode(), rows - 1 + min(cols - 1, rows - 1)


def invoke(*cmd, data=b""):
    result = subprocess.run(cmd, input=data, capture_output=True, timeout=160)
    if result.returncode:
        raise RuntimeError((cmd, result.returncode, result.stdout[:1000], result.stderr[:1000]))
    return json.loads(result.stdout)


def prepare(ezc, cxx, wd, source, strategy):
    src, cpp, exe = (wd / (strategy + ext) for ext in (".ez", ".cpp", ".exe"))
    src.write_bytes(source)
    explanation = invoke(ezc, "check", src, "--explain")
    decision, = explanation["dp"]
    assert explanation["version"] == 1 and decision["reason"]
    assert decision["requested"] == decision["selected"] == strategy, decision
    info = invoke(ezc, "build", src, "--release", "--json", "--export-cpp", cpp, "-o", exe, "--cxx", cxx)
    assert info["builds"] == 1 and info["verdict"] == "OK", info
    assert info["command"][1:3] == FLAGS, info["command"]
    static = invoke(ezc, "profile", src, "--static")
    assert static["verdict"] == "OK" and static["builds"] == 0, static
    profile = static["profile"]
    assert profile["version"] == 1 and profile["dp"] == [decision], profile
    assert all(m["actual"] is None for m in profile["metrics"])
    return dict(decision=decision, compiler=info["compiler"], assumptions=profile["assumptions"],
                upper={m["name"]: m["upper"] for m in profile["metrics"]},
                ez_bytes=len(source), ez_sha256=digest(source), cpp_bytes=cpp.stat().st_size,
                cpp_sha256=digest(cpp.read_bytes()), binary_bytes=exe.stat().st_size,
                binary_sha256=digest(exe.read_bytes()))


def counters(ezc, cxx, wd, kind, strategy, build, n, raw, answer):
    src = wd / (strategy + ".ez")
    data = invoke(ezc, "profile", src, "--time-ms", "30000", "--cxx", cxx, data=raw)
    assert data["builds"] == 1 and data["verdict"] == "OK" and data["stdout"] == answer, data
    profile = data["profile"]
    assert profile["dp"] == [build["decision"]] and data["compiler"] == build["compiler"]
    assert {m["name"]: m["upper"] for m in profile["metrics"]} == build["upper"]
    actual = {m["name"]: m["actual"] for m in profile["metrics"]}
    for metric, upper in build["upper"].items():
        assert actual[metric] >= 0 and (upper is None or actual[metric] <= upper), (metric, upper, actual)
    if kind == "rows":
        cells = n * (min(n, 2) if strategy == "rolling" else n)
        assert actual["iterations"] == n * (n + 1)
    else:
        cells = n * (3 if strategy == "tails" else 2)
        if strategy == "reference":
            assert actual["iterations"] == 2 * n + n * (n - 1) // 2
        else:
            assert 2 * n <= actual["iterations"] <= n * (2 + n.bit_length())
    assert actual["array_cells"] == cells, (kind, strategy, n, actual)
    return actual


def measure(wd, variants, rounds, raw, answer):
    path = wd / "stdin"
    path.write_bytes(raw)
    samples = {name: [] for name in variants}
    for trial in range(-WARMUPS, rounds):
        order = variants if trial % 2 == 0 else variants[::-1]
        for name in order:
            with path.open("rb") as stdin:
                p = subprocess.run(["./measure", "./" + name + ".exe"], cwd=wd, stdin=stdin,
                                   capture_output=True, check=True, timeout=30)
            assert p.stdout == answer.encode(), (name, trial, p.stdout, answer)
            wall, user, system, peak = map(int, p.stderr.split())
            assert wall > 0 and peak > 0
            samples[name].append([wall, user, system, peak])
    result = {}
    for name, runs in samples.items():
        measured = runs[WARMUPS:]
        result[name] = dict(samples=runs, median_wall_ns=median(x[0] for x in measured),
                            median_peak_bytes=median(x[3] for x in measured),
                            max_peak_bytes=max(x[3] for x in measured))
    return result


def crossover(cases, metric):
    # Descriptive observations on this grid. Startup noise can reverse a small win.
    wins = [case[metric] > 1 for case in cases]
    first = next((case["n"] for case, win in zip(cases, wins) if win), None)
    sustained = next((cases[i]["n"] for i in range(len(cases) - 1) if all(wins[i:])), None)
    return dict(first_observed_n=first, faster_through_end_at_least_two_n=sustained)


def compare(ezc, cxx, wd, kind, sizes, rounds, xs):
    variants = list(THEORY[kind])
    ref, opt = variants
    source = (EXAMPLES / (kind + ".ez")).read_bytes()
    pattern = b"using " + opt.encode()
    assert source.count(pattern) == 1
    builds = {name: prepare(ezc, cxx, wd, source.replace(pattern, b"using " + name.encode()), name)
              for name in variants}
    assert builds[ref]["compiler"] == builds[opt]["compiler"]
    cases = []
    for n in sizes:
        raw, value = instance(kind, n, xs)
        answer = f"{value}\n"
        stats = measure(wd, variants, rounds, raw, answer)
        case = dict(n=n, input_bytes=len(raw), input_sha256=digest(raw), answer=value, native=stats)
        case["speedup"] = stats[ref]["median_wall_ns"] / stats[opt]["median_wall_ns"]
        case["rss_ratio"] = stats[ref]["median_peak_bytes"] / stats[opt]["median_peak_bytes"]
        cases.append(case)
    # Keep instrumented compilations and execution outside the native loop.
    for case in cases:
        n = case["n"]
        raw, value = instance(kind, n, xs)
        case["actual"] = {name: counters(ezc, cxx, wd, kind, name, builds[name], n, raw, f"{value}\n")
                          for name in variants}
    return dict(variants=variants, theory=THEORY[kind], builds=builds, cases=cases,
                time_crossover=crossover(cases, "speedup"), rss_crossover=crossover(cases, "rss_ratio"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    if platform.system() != "Linux" or not __debug__:
        parser.error("requires Linux and Python with assertions enabled")
    if args.out.exists():
        parser.error("--out must name a new file")
    ezc = args.ezc.resolve(strict=True)
    cxx = shutil.which(args.cxx)
    if not cxx:
        parser.error("compiler not found")
    cxx = Path(cxx).absolute()
    sizes = QUICK if args.quick else FULL
    rounds = 6 if args.quick else 8
    rng = random.Random(SEED)
    xs = [rng.randint(-512, 512) for _ in range(max(sizes["lis"]))]
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    out = dict(version=1, quick=args.quick, platform=platform.platform(), cpu=cpu, cores=os.cpu_count(),
               python=platform.python_version(), ezc=subprocess.check_output([ezc, "--version"], text=True).strip(),
               ezc_sha256=digest(ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
               measure_sha256=digest((HERE / "measure.cpp").read_bytes()), flags=FLAGS,
               seed=SEED, lis="prefix of Random(seed).randint(-512,512), Fenwick max over smaller ranks",
               rows="rows=cols=n, answer=(rows-1)+min(rows-1,cols-1)",
               theory_columns=["time", "space", "logical_i64_array_cells_including_input"],
               ratios="reference / optimized median", warmups=WARMUPS, trials=rounds,
               order="pairs, alternating variants forward/reverse, warmups first, excluded from summaries",
               sample_columns=["fork_to_wait_ns", "user_us", "system_us", "wait4_peak_bytes"])
    with tempfile.TemporaryDirectory(prefix="ez-m8-") as tmp:
        wd = Path(tmp)
        subprocess.run([cxx, *FLAGS, HERE / "measure.cpp", "-o", wd / "measure"], check=True)
        for kind, series in sizes.items():
            out[kind] = compare(ezc, cxx, wd, kind, series, rounds, xs)
            print("PASS", kind, [(c["n"], round(c["speedup"], 3), round(c["rss_ratio"], 3))
                                for c in out[kind]["cases"]], flush=True)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
