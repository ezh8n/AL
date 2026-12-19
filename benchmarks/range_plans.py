"""BOJ 10999. Matched C++20 baselines for online range add and sum on Linux."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
from time import perf_counter_ns

sys.dont_write_bytecode = True
from intervals import HERE, WARMUPS, BOJ, digest, run, sizes, summary
from test_intervals import limit_case, small_cases

SEED = 1099907
FLAGS = ["-std=c++20", "-O2"]
TRIALS = 10
BASE = {"lazy": "cpp_lazy", "auto": "cpp_two", "two": "cpp_two",
        "manual": "cpp_lazy", "library": "cpp_lazy", "fenwick": "cpp_two"}
OLD, NEW = BOJ/"10999", BOJ.parent/"extra/10999"


def build(args, wd, name):
    native = name.startswith("cpp_")
    if native:
        src = OLD/"reference.cpp" if name == "cpp_lazy" else NEW/"two.cpp"
    else:
        src = (NEW if name in ("auto", "two", "lazy") else OLD)/(name+".ez")
    cpp = wd/(name+".cpp")
    out = wd/name
    if native:
        cpp.write_bytes(src.read_bytes())
    start = perf_counter_ns()
    if not native:
        subprocess.run([args.ezc, "export", src, "--target", "cpp", "--release", "-o", cpp],
                       check=True, timeout=45)
    emitted = start if native else perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", out], check=True, timeout=180)
    end = perf_counter_ns()
    result = dict(path=src.relative_to(HERE.parent).as_posix(), source=sizes(src.read_bytes(), native),
                  binary_bytes=out.stat().st_size, binary_sha256=digest(out.read_bytes()),
                  build_ns=end-start, native_compile_ns=end-emitted, export_ns=emitted-start)
    code = cpp.read_bytes()
    if not native:
        assert b"ez_trace" not in code and b"ez_contract" not in code
        result["generated"] = sizes(code, True)
    if src.parent == NEW and not native:
        info = json.loads(subprocess.check_output([args.ezc, "check", src, "--explain"], timeout=30))
        plan = "LazySegmentTree" if name == "lazy" else "TwoFenwick"
        assert info["algorithms"][0]["selected"] == plan
        assert len(info["costs"]) == 3
        assert all(x["status"] == "PROVEN_WITHIN_BOUND" for x in info["costs"])
        result.update(plan=info["algorithms"][0], costs=info["costs"])
        assert code.count(b"struct Collection") == 1 and b"// "+plan.encode() in code
        assert b"(const Arr &src)" in code and b"virtual " not in code
        assert b"std::function<" not in code and b"invalid collection range" in code
    return result


def measure(wd, names, n):
    case = limit_case(10999, SEED, n)
    raw, answer = case.raw(), case.answer()
    assert raw.startswith(f"{n} 10000 10000\n".encode()) and answer.count(b"\n") == 10000
    (wd/"stdin").write_bytes(raw)
    samples = {k: [] for k in names}
    schedule, order = [], names.copy()
    rng = random.Random(SEED+n)
    before = os.getloadavg()
    for trial in range(-WARMUPS, TRIALS):
        if trial % 2 == 0:
            rng.shuffle(order)
        else:
            order.reverse()
        schedule.append(order.copy())
        for name in order:
            samples[name].append(run(wd, name, answer))
    after = os.getloadavg()
    results = {}
    for name, rows in samples.items():
        valid = rows[WARMUPS:]
        results[name] = dict(samples=rows, wall_ns=summary([r[0] for r in valid]),
                             cpu_us=summary([r[1]+r[2] for r in valid]),
                             peak_bytes=summary([r[3] for r in valid]), max_peak_bytes=max(r[3] for r in valid))
    for name, base in BASE.items():
        row, ref = results[name], results[base]
        time = row["wall_ns"]["median"]/ref["wall_ns"]["median"]
        rss = row["peak_bytes"]["median"]/ref["peak_bytes"]["median"]
        peak = row["max_peak_bytes"]/ref["max_peak_bytes"]
        row.update(baseline=base, time_ratio=time, memory_ratio=rss, max_memory_ratio=peak,
                   time_goal_1_2=time<=1.2, memory_goal_1_2=rss<=1.2, max_memory_goal_1_2=peak<=1.2)
    print("PASS", n, {k: round(results[k]["time_ratio"], 3) for k in BASE}, flush=True)
    return dict(n=n, updates=10000, queries=10000, input_sha256=digest(raw), output_sha256=digest(answer),
                input_bytes=len(raw), correct=True, loadavg_before=before, loadavg_after=after,
                schedule=schedule, results=results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if not __debug__ or sys.platform != "linux" or args.out.exists():
        p.error("requires Linux, assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    names = list(dict.fromkeys([*BASE.values(), *BASE]))
    random.Random(SEED).shuffle(names)
    with tempfile.TemporaryDirectory(prefix="ez-range-plans-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
        builds = {name: build(args, wd, name) for name in names}
        assert builds["auto"]["generated"] == builds["two"]["generated"]
        counts = Counter()
        for case in small_cases(10999, SEED, 64):
            raw, expected = case.raw(), case.answer()
            for name in names:
                assert subprocess.check_output([wd/name], input=raw, timeout=8) == expected, (case.kind, name)
            counts[case.kind] += 1
        cases = [measure(wd, names, n) for n in (32768, 1000000)]
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    files = [Path(__file__), HERE/"measure.cpp", HERE/"intervals.py", HERE.parent/"tests/test_intervals.py",
             OLD/"problem.json"]
    report = dict(version=1, id=10999, seed=SEED, correct=True, accepted_boj=False, flags=FLAGS, cpu=cpu,
                  platform=platform.platform(), cores=os.cpu_count(), python=platform.python_version(),
                  compiler=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                  ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                  ezc_sha256=digest(args.ezc.read_bytes()), files_sha256={x.name:digest(x.read_bytes()) for x in files},
                  builds=builds, build_order=names, warmups=WARMUPS, trials=TRIALS,
                  sample_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                  small_cases=counts, cases=cases)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
