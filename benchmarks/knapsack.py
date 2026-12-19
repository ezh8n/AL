"""Paired BOJ 12865 native timings on Linux. All three programs use a descending capacity DP."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
import subprocess
import tempfile
from time import perf_counter_ns

from intervals import BOJ, HERE, PROFILES, WARMUPS, digest, run, sizes, summary

SRC = BOJ / "12865"
VARIANTS = ("manual", "library", "reference")


def workload(seed, capacity):
    # N and capacity match problem bounds. Small positive weights keep the inner loop busy.
    rng = random.Random(seed)
    items = [(rng.randint(1, 3000), rng.randint(1, 1000)) for _ in range(100)]
    raw = f"{len(items)} {capacity}\n"+"".join(f"{w} {v}\n" for w,v in items)
    # Independent oracle: minimum weight at each exact value, using separate old/new rows.
    old = [0]
    for w,v in items:
        nxt = old+[capacity+1]*v
        for amount, used in enumerate(old):
            if used+w < nxt[amount+v]:
                nxt[amount+v] = used+w
        old = nxt
    answer = max(i for i,x in enumerate(old) if x <= capacity)
    steps = sum(max(0, capacity+1-w) for w,_ in items)
    return raw.encode(), f"{answer}\n".encode(), steps


def build(args, wd, mode):
    variant, profile = mode.split("-")
    native = variant == "reference"
    src = SRC/(variant+(".cpp" if native else ".ez"))
    exe = wd/mode
    cpp = src if native else wd/(mode+".cpp")
    t0 = perf_counter_ns()
    if not native:
        subprocess.run([args.ezc, "export", src, "--target", "cpp", "--"+profile, "-o", cpp],
                       cwd=wd, check=True, timeout=60)
    t1 = t0 if native else perf_counter_ns()
    subprocess.run([args.cxx, "-std=c++20", PROFILES[profile], cpp, "-o", exe],
                   cwd=wd, check=True, timeout=160)
    t2 = perf_counter_ns()
    meta = dict(source=sizes(src.read_bytes(), native), generated=None,
                binary_bytes=exe.stat().st_size, binary_sha256=digest(exe.read_bytes()))
    if not native:
        code = cpp.read_bytes()
        owners = len(re.findall(rb"(?m)^\s*ez::Arr\s+v\d+\{", code))
        functions = len(set(re.findall(rb"\bez_fn\d+\w*\(", code)))
        assert not re.search(rb"[(,]\s*(?:const\s+)?ez::Arr\s+\w+", code)
        assert (owners, functions) == ((3, 1) if variant == "library" else (1, 0))
        if variant == "library":
            assert re.search(rb"ez_fn\d+\(const ez::Arr& \w+, const ez::Arr& \w+,", code)
        meta.update(generated=sizes(code, True), array_owners=owners, emitted_functions=functions)
    return meta, [t1-t0, t2-t1, t2-t0]


def compare(wd, modes, rng, capacity, seed, trials):
    raw, answer, steps = workload(seed, capacity)
    (wd/"stdin").write_bytes(raw)
    samples = {mode: [] for mode in modes}
    order = modes.copy()
    schedule = []
    for trial in range(-WARMUPS, trials):
        if trial%2 == 0:
            rng.shuffle(order)
        else:
            order.reverse()
        schedule.append(order.copy())
        for mode in order:
            samples[mode].append(run(wd, mode, answer))
    results = {}
    for mode, rows in samples.items():
        data = rows[WARMUPS:]
        results[mode] = dict(samples=rows, wall_ns=summary([s[0] for s in data]),
                             peak_bytes=summary([s[3] for s in data]),
                             max_peak_bytes=max(s[3] for s in data))
    for mode, result in results.items():
        variant, profile = mode.split("-")
        ref = results["reference-"+profile]
        time = result["wall_ns"]["median"]/ref["wall_ns"]["median"]
        memory = result["peak_bytes"]["median"]/ref["peak_bytes"]["median"]
        result.update(time_ratio=time, memory_ratio=memory,
                      debug_over_release=results[variant+"-debug"]["wall_ns"]["median"]/
                                         results[variant+"-release"]["wall_ns"]["median"])
        if variant != "reference" and profile == "release":
            result.update(time_goal_1_2=time<=1.2, memory_goal_1_2=memory<=1.2)
    print("PASS", capacity, {k: (round(v["time_ratio"], 3), round(v["memory_ratio"], 3))
                             for k,v in results.items() if k.endswith("release")}, flush=True)
    return dict(n=100, capacity=capacity, transitions=steps, correct=True, stdin_bytes=len(raw),
                stdin_sha256=digest(raw), stdout_sha256=digest(answer), answer=int(answer),
                schedule=schedule, results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--seed", default=1286501, type=int)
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
    with tempfile.TemporaryDirectory(prefix="ez-boj-dp-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, "-std=c++20", "-O2", HERE/"measure.cpp", "-o", wd/"measure"],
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
        cases = [compare(wd, modes, rng, c, args.seed, trials)
                 for c in ([10000] if args.quick else [10000, 100000])]
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    data = dict(version=1, id=12865, seed=args.seed, quick=args.quick, correct=True, accepted_boj=False,
                cpu=cpu, cores=os.cpu_count(), platform=platform.platform(), python=platform.python_version(),
                compiler=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                ezc_sha256=digest(args.ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                helpers_sha256=digest((HERE/"intervals.py").read_bytes()),
                launcher_sha256=digest((HERE/"measure.cpp").read_bytes()), variants=VARIANTS,
                flags={k: ["-std=c++20", v] for k,v in PROFILES.items()},
                build_repetitions=repeats, build_order=build_order,
                build_columns=["ezc_export_ns", "native_compile_ns", "total_ns"],
                warmups=WARMUPS, trials=trials, run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                note="First two runs excluded; medians against same-profile C++20. "
                     "All variants use a single DP row. Library stores two additional input arrays of 100 elements.",
                builds=builds, cases=cases)
    with args.out.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
