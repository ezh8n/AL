"""Release body and signature comparison. Linux only, no online submissions."""
import argparse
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
from range_plans import FLAGS, HERE, SEED, TRIALS, WARMUPS, build, digest, limit_case, run, sizes, summary

SOURCE = HERE.parent / "examples/bodies/range.ez"


def compile_body(args, wd, name):
    cpp, exe = wd/(name+".cpp"), wd/name
    flags = ["--strategy", "reference"] if name == "reference" else []
    start = perf_counter_ns()
    subprocess.run([args.ezc, "export", SOURCE, "--target", "cpp", "--release", *flags, "-o", cpp],
                   check=True, timeout=60)
    mid = perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", exe], check=True, timeout=180)
    end = perf_counter_ns()
    plan = json.loads(subprocess.check_output([args.ezc, "plan", SOURCE, *flags, "--json"]))
    op = plan["algorithms"][0]
    assert op["selected"] == ("Direct" if name=="reference" else "TwoFenwick")
    assert op["body"]["update_shape"] == "add" and op["body"]["query_shape"] == "sum"
    return dict(path=SOURCE.relative_to(HERE.parent).as_posix(), source=sizes(SOURCE.read_bytes()),
                generated=sizes(cpp.read_bytes(), True), plan=op, binary_sha256=digest(exe.read_bytes()),
                binary_bytes=exe.stat().st_size, export_ns=mid-start, native_compile_ns=end-mid, build_ns=end-start)


def compare(wd, n, names):
    case = limit_case(10999, SEED, n)
    raw, answer = case.raw(), case.answer()
    assert raw.startswith(f"{n} 10000 10000\n".encode()) and answer.count(b"\n")==10000
    (wd/"stdin").write_bytes(raw)
    samples = {name: [] for name in names}
    rng = random.Random(SEED+n)
    schedule = []
    before = os.getloadavg()
    for trial in range(WARMUPS+TRIALS):
        if trial % 2:
            names.reverse()
        else:
            rng.shuffle(names)
        schedule.append(names.copy())
        for name in names:
            samples[name].append(run(wd, name, answer))
    after = os.getloadavg()
    results = {}
    for name, rows in samples.items():
        values = rows[WARMUPS:]
        results[name] = dict(samples=rows, wall_ns=summary([r[0] for r in values]),
                             cpu_us=summary([r[1]+r[2] for r in values]),
                             peak_bytes=summary([r[3] for r in values]), max_peak_bytes=max(r[3] for r in values))
    for key in ("body", "auto"):
        row, base = results[key], results["cpp_two"]
        time = row["wall_ns"]["median"]/base["wall_ns"]["median"]
        peak = row["max_peak_bytes"]/base["max_peak_bytes"]
        rss = row["peak_bytes"]["median"]/base["peak_bytes"]["median"]
        row.update(baseline="cpp_two", time_ratio=time, memory_ratio=rss, max_memory_ratio=peak,
                   time_goal_1_2=time<=1.2, memory_goal_1_2=rss<=1.2, max_memory_goal_1_2=peak<=1.2)
    print("PASS", n, {k: round(r["wall_ns"]["median"]/1e6,3) for k,r in results.items()}, flush=True)
    return dict(n=n, changes=10000, queries=10000, input_bytes=len(raw), input_sha256=digest(raw),
                output_sha256=digest(answer), schedule=schedule, correct=True,
                loadavg_before=before, loadavg_after=after, results=results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if not __debug__ or sys.platform!="linux" or args.out.exists():
        p.error("requires Linux, assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ez-operation-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx,*FLAGS,HERE/"measure.cpp","-o",wd/"measure"], check=True, timeout=120)
        builds = {k:build(args, wd, k) for k in ("cpp_two","auto")}
        for name in ("body","reference"):
            builds[name] = compile_body(args, wd, name)
        assert (wd/"auto.cpp").read_bytes() == (wd/"body.cpp").read_bytes()
        cases = [compare(wd,4096,list(builds)), compare(wd,10**6,["cpp_two","auto","body"])]
    cpu = next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    files = [Path(__file__),HERE/"measure.cpp",HERE/"range_plans.py",HERE/"intervals.py",
             HERE.parent/"tests/test_intervals.py", HERE.parent/"solutions/boj/10999/problem.json"]
    report = dict(version=1, id=10999, seed=SEED, flags=FLAGS, correct=True, accepted_boj=False,
                  cpu=cpu, platform=platform.platform(), cores=os.cpu_count(), python=platform.python_version(),
                  compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
                  ezc=subprocess.check_output([args.ezc,"--version"],text=True).strip(),
                  ezc_sha256=digest(args.ezc.read_bytes()), files_sha256={f.name:digest(f.read_bytes()) for f in files},
                  identical_cpp=True, builds=builds, warmups=WARMUPS, trials=TRIALS,
                  sample_columns=["wall_ns","user_us","system_us","peak_bytes"], cases=cases)
    with args.out.open("x",encoding="utf8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
