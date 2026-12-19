"""BOJ 10999 offline paired Release/Debug measurement (Linux, no judge submission)."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "tests"))
from test_intervals import BOJ, SEED, digest, limit_case

ROOT = BOJ / "10999"
VARIANTS = ("manual", "library", "fenwick", "reference")
PROFILES = {"release": "-O2", "debug": "-O0"}
WARMUPS = 2


def summary(values):
    center = median(values)
    return {"median": center, "mad": median(abs(x-center) for x in values)}


def sizes(raw, cpp=False):
    text = raw.decode()
    # Reproducible lexical proxy. No preprocessor expansion or module text in user tokens.
    clean = re.sub(r"//[^\n]*|/\*.*?\*/" if cpp else r"#[^\n]*", "", text, flags=re.S)
    tokens = re.findall(r"\w+|\.\.[<=]|->|::|<<|>>|&&|\|\||[+*/%=!<>-]=|[^\s]", clean)
    return dict(bytes=len(raw), lines=len(text.splitlines()), tokens=len(tokens), sha256=digest(raw))


def build(args, wd, mode):
    name, profile = mode.split("-")
    native = name == "reference"
    src = ROOT / (name + (".cpp" if native else ".ez"))
    binary = wd / mode
    cpp = src if native else wd / (mode+".cpp")
    start = perf_counter_ns()
    if not native:
        subprocess.run([args.ezc, "export", src, "--target", "cpp", "--"+profile, "-o", cpp],
                       cwd=wd, check=True)
    generated = perf_counter_ns() if not native else start
    subprocess.run([args.cxx, "-std=c++20", PROFILES[profile], cpp, "-o", binary],
                   cwd=wd, check=True, timeout=160)
    end = perf_counter_ns()
    data = dict(source=sizes(src.read_bytes(), native), generated=None,
                binary_bytes=binary.stat().st_size, binary_sha256=digest(binary.read_bytes()))
    if not native:
        code = cpp.read_bytes()
        data["generated"] = sizes(code, True)
        functions = set(re.findall(rb"\bez_fn\d+\w*\(", code))
        owners = len(re.findall(rb"(?m)^\s*ez::Arr\s+v\d+\{", code))
        trees = len(re.findall(rb"(?m)^\s*ez::Fenwick\s+v\d+\{", code))
        # Detect array arguments passed by value and extra helper functions.
        assert not re.search(rb"[(,]\s*(?:const\s+)?ez::Arr\s+\w+", code)
        assert (owners, trees) == ((1, 2) if name == "fenwick" else (3, 0)), (name, owners, trees)
        assert len(functions) == (1 if name == "fenwick" else 3), functions
        data.update(array_owners=owners, fenwick_owners=trees, emitted_functions=len(functions))
    return data, [generated-start, end-generated, end-start]


def run(wd, mode, expected):
    with (wd / "stdin").open("rb") as f:
        child = subprocess.run(["./measure", "./"+mode], cwd=wd, stdin=f,
                               capture_output=True, timeout=30, check=True)
    assert child.stdout == expected, (mode, child.stdout[:200], expected[:200])
    row = list(map(int, child.stderr.split()))
    assert len(row) == 4 and row[0] > 0 and row[3] > 0
    return row


def compare(wd, modes, rng, size, seed, trials):
    case = limit_case(10999, seed, size)
    raw, expected = case.raw(), case.answer()
    (wd / "stdin").write_bytes(raw)
    samples = {mode: [] for mode in modes}
    order = modes.copy()
    schedule = []
    for trial in range(-WARMUPS, trials):
        if trial % 2 == 0:
            rng.shuffle(order)
        else:
            order.reverse()
        schedule.append(order.copy())
        for mode in order:
            samples[mode].append(run(wd, mode, expected))
    results = {}
    for mode, rows in samples.items():
        measured = rows[WARMUPS:]
        results[mode] = dict(samples=rows, wall_ns=summary([s[0] for s in measured]),
                             peak_bytes=summary([s[3] for s in measured]),
                             max_peak_bytes=max(s[3] for s in measured))
    for mode, result in results.items():
        name, profile = mode.split("-")
        ref = results["reference-"+profile]
        time = result["wall_ns"]["median"] / ref["wall_ns"]["median"]
        memory = result["peak_bytes"]["median"] / ref["peak_bytes"]["median"]
        result.update(time_ratio=time, memory_ratio=memory,
                      debug_over_release=results[name+"-debug"]["wall_ns"]["median"] /
                                         results[name+"-release"]["wall_ns"]["median"])
        if name in ("manual", "library") and profile == "release":
            result["time_goal_1_2"] = time <= 1.2
            result["memory_goal_1_2"] = memory <= 1.2
    print("PASS", size, {k: (round(v["time_ratio"], 3), round(v["memory_ratio"], 3))
                         for k, v in results.items() if k.endswith("release")}, flush=True)
    return dict(n=size, changes=10000, queries=10000, correct=True, stdin_bytes=len(raw),
                stdin_sha256=digest(raw), stdout_sha256=digest(expected), schedule=schedule, results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--seed", default=SEED, type=int)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--quick", action="store_true", help="smoke test only")
    args = parser.parse_args()
    if not __debug__ or platform.system() != "Linux" or args.out.exists():
        parser.error("requires Linux, Python assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    args.cxx = Path(shutil.which(args.cxx)).absolute()
    repeats, trials = (1, 2) if args.quick else (3, 10)
    rng = random.Random(args.seed)
    modes = [name+"-"+profile for name in VARIANTS for profile in PROFILES]
    builds, build_order = {}, []
    with tempfile.TemporaryDirectory(prefix="ez-boj-interval-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, "-std=c++20", "-O2", HERE / "measure.cpp", "-o", wd / "measure"],
                       check=True)
        for _ in range(repeats):
            order = modes.copy()
            rng.shuffle(order)
            build_order.append(order)
            for mode in order:
                meta, row = build(args, wd, mode)
                record = builds.setdefault(mode, dict(meta, samples=[]))
                assert record["generated"] == meta["generated"]
                record["samples"].append(row)
                record.update(binary_sha256=meta["binary_sha256"], binary_bytes=meta["binary_bytes"])
        for record in builds.values():
            for i, key in enumerate(("emit_ns", "cxx_ns", "build_ns")):
                record[key] = summary([sample[i] for sample in record["samples"]])
        cases = [compare(wd, modes, rng, n, args.seed, trials)
                 for n in ([32768] if args.quick else [32768, 10**6])]
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    data = dict(version=1, id=10999, seed=args.seed, quick=args.quick, correct=True, accepted_boj=False,
                cpu=cpu, cores=os.cpu_count(), platform=platform.platform(), python=platform.python_version(),
                compiler=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                ezc_sha256=digest(args.ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                generator_sha256=digest((HERE.parent / "tests/test_intervals.py").read_bytes()),
                launcher_sha256=digest((HERE / "measure.cpp").read_bytes()), variants=VARIANTS,
                flags={k: ["-std=c++20", v] for k, v in PROFILES.items()},
                build_repetitions=repeats, build_order=build_order,
                build_columns=["ezc_export_ns", "native_compile_ns", "total_ns"],
                warmups=WARMUPS, trials=trials, run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                note="First two execution samples excluded; ratios use medians vs same-profile C++20. "
                     "Fenwick is an algorithm alternative; goals apply only to Release lazy trees.",
                builds=builds, cases=cases)
    with args.out.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
