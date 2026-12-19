"""Linux native comparisons of matched DP schedules on the same input. No submissions."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import re
import subprocess
import sys
import tempfile
from time import perf_counter_ns

sys.dont_write_bytecode = True
import knapsack
from intervals import BOJ, HERE, WARMUPS, digest, run, sizes, summary
from test_dp_plans import EXTRA, tilings

SEED = 1286501
FLAGS = ["-std=c++20","-O2"]
TRIALS = 10
# Every ez record is compared with hand C++ using the same state layout and schedule.
BASE = {
    12865: dict(reference="cpp_table", rolling="cpp_rolling", descending="cpp_down",
                auto="cpp_down", manual="cpp_down", library="cpp_down"),
    11726: dict(reference="cpp_table", rolling="cpp_rolling", matrix_power="cpp_matrix",
                auto="cpp_matrix", manual="cpp_rolling", library="cpp_doubling"),
}


def source(pid, name):
    here = EXTRA/str(pid)
    if name == "manual" or name == "library" and pid == 12865:
        return BOJ/str(pid)/(name+".ez")
    if not name.startswith("cpp_"):
        return here/(name+".ez")
    if name=="cpp_down":
        return BOJ/str(pid)/"reference.cpp"
    if pid==12865:
        return here/"table.cpp"
    return here/(name[4:]+".cpp")


def build(args, wd, pid, name):
    src = source(pid, name)
    native = name.startswith("cpp_")
    flags = list(FLAGS)
    if pid==12865 and name=="cpp_rolling":
        flags.append("-DTWO_ROWS")
    cpp = wd/(name+".cpp")
    if native:
        cpp.write_bytes(src.read_bytes())
    start = perf_counter_ns()
    if not native:
        subprocess.run([args.ezc,"export",src,"--target","cpp","--release","-o",cpp],
                       check=True, timeout=60)
    emitted = start if native else perf_counter_ns()
    out = wd/name
    subprocess.run([args.cxx,*flags,cpp,"-o",out],check=True,timeout=180)
    end = perf_counter_ns()
    code = cpp.read_bytes()
    result = dict(path=src.relative_to(HERE.parent).as_posix(), flags=flags,
                  source=sizes(src.read_bytes(),native), binary_bytes=out.stat().st_size,
                  binary_sha256=digest(out.read_bytes()), build_ns=end-start,
                  native_compile_ns=end-emitted, export_ns=emitted-start)
    if not native:
        assert b"ez_trace" not in code and b"ez_contract" not in code
        result["generated"] = sizes(code,True)
        info = subprocess.check_output([args.ezc,"check",src,"--explain"], timeout=20)
        result["decisions"] = json.loads(info)["dp"]
        main = code.split(b"int main(",1)[1]
        result["main_array_declarations"] = len(re.findall(rb"\bez::(?:Arr|Grid<\d+>) v\d+\{",main))
        if name not in {"manual","library"}:
            expected = ("descending" if pid==12865 else "matrix_power") if name=="auto" else name
            assert result["decisions"][0]["selected"]==expected
            if expected=="descending":
                assert main.count(b"ez::Arr ")==1 and main.count(b"ez::Grid<2> ")==1
                assert b"ez::wrapping_add(" in main and b".v[" in main
            if pid==11726 and expected!="reference":
                assert not result["main_array_declarations"]
    return result


def run_case(pid, wd, names, size):
    if pid==12865:
        raw, answer, transitions = knapsack.workload(SEED,size)
    else:
        raw, answer, transitions = f"{size}\n".encode(), f"{tilings(size)}\n".encode(), None
    (wd/"stdin").write_bytes(raw)
    samples = {name:[] for name in names}
    order = list(names)
    schedule = []
    rng = random.Random(SEED+pid+size)
    before = os.getloadavg()
    for trial in range(-WARMUPS,TRIALS):
        if trial%2==0:
            rng.shuffle(order)
        else:
            order.reverse()
        schedule.append(order.copy())
        for name in order:
            samples[name].append(run(wd,name,answer))
    after = os.getloadavg()
    result = {}
    for name,rows in samples.items():
        measured = rows[WARMUPS:]
        result[name] = dict(samples=rows, wall_ns=summary([r[0] for r in measured]),
                            cpu_us=summary([r[1]+r[2] for r in measured]),
                            peak_bytes=summary([r[3] for r in measured]), max_peak_bytes=max(r[3] for r in measured))
    for name,baseline in BASE[pid].items():
        row,ref = result[name],result[baseline]
        wall = row["wall_ns"]["median"]/ref["wall_ns"]["median"]
        rss = row["peak_bytes"]["median"]/ref["peak_bytes"]["median"]
        row.update(baseline=baseline,time_ratio=wall,memory_ratio=rss,
                   time_goal_1_2=wall<=1.2,memory_goal_1_2=rss<=1.2)
    print("PASS",pid,size,{n:round(result[n]["time_ratio"],3) for n in BASE[pid]},flush=True)
    return dict(size=size, capacity_descending_transitions=transitions, input_sha256=digest(raw),
                output_sha256=digest(answer), answer=int(answer), correct=True, schedule=schedule,
                loadavg_before=before, loadavg_after=after, results=result)


def measure(args, wd, pid):
    modes = list(dict.fromkeys([*BASE[pid].values(),*BASE[pid]]))
    rng = random.Random(SEED+pid)
    rng.shuffle(modes)
    builds = {name:build(args,wd,pid,name) for name in modes}
    fast = "descending" if pid==12865 else "matrix_power"
    assert builds["auto"]["generated"] == builds[fast]["generated"]
    sizes = (1000,100000) if pid==12865 else (1000,)
    cases = [run_case(pid,wd,modes,size) for size in sizes]
    return dict(id=pid, build_order=modes, builds=builds, cases=cases)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if not __debug__ or sys.platform!="linux" or args.out.exists():
        p.error("requires Linux, assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ez-dp-plans-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx,*FLAGS,HERE/"measure.cpp","-o",wd/"measure"],check=True,timeout=120)
        records = [measure(args,wd,pid) for pid in BASE]
    paths = [Path(__file__), HERE/"knapsack.py", HERE/"intervals.py", HERE/"measure.cpp",
             HERE.parent/"tests/test_dp_plans.py"]
    cpu = next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    d = dict(version=1, seed=SEED, platform=platform.platform(), python=platform.python_version(),
             cpu=cpu, cores=os.cpu_count(), correct=True, accepted_boj=False, trials=TRIALS, warmups=WARMUPS,
             sample_columns=["wall_ns","user_us","system_us","peak_bytes"],
             compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
             ezc_sha256=digest(args.ezc.read_bytes()),
             ezc=subprocess.check_output([args.ezc,"--version"],text=True).strip(),
             files_sha256={f.name:digest(f.read_bytes()) for f in paths}, results=records)
    with args.out.open("x",encoding="utf8") as out:
        json.dump(d,out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
