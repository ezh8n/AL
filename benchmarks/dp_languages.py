"""One-dimensional 0/1 DP. Linux process measurements, not online judge results."""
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
from dp_plans import EXTRA, HERE, SEED, build, digest, knapsack, sizes, summary
from test_dp_plans import knapsack as exhaustive, packed

SRC = EXTRA/"12865"
WARMUPS, TRIALS = 2, 10


def prepare(args, wd):
    meta, commands = {}, {}
    for name in ("cpp_down","auto"):
        meta[name] = build(args,wd,12865,name)
        commands[name] = [wd/name]
    meta["python"] = dict(source=sizes((SRC/"descending.py").read_bytes()), flags=["-I","-B"],
                          binary_bytes=None, build_ns=None)
    commands["python"] = [sys.executable,"-I","-B",SRC/"descending.py"]
    for lang, suffix in (("rust","rs"),("nim","nim")):
        path, exe = SRC/("descending."+suffix), wd/lang
        if lang=="rust":
            flags = ["--edition","2021","-C","opt-level=2"]
            local = ["--sysroot",args.rust_sysroot] if args.rust_sysroot else []
            cmd = ["rustc",*local,*flags,path,"-o",exe]
        else:
            flags = ["--cc:gcc","--parallelBuild:1","--hints:off","-d:release","--opt:speed",
                     "--passC:-O2","--boundChecks:on","--overflowChecks:on"]
            local = []
            if args.nim_lib:
                local = ["--skipCfg","--lib:"+str(args.nim_lib)]
                local.extend("--path:"+str(args.nim_lib/sub) for sub in ("pure","core","pure/collections","posix"))
            cmd = ["nim","c",*local,*flags,"--nimcache:"+str(wd/"nimcache"),"-o:"+str(exe),path]
        begin = perf_counter_ns()
        proc = subprocess.run(cmd,cwd=wd,timeout=180,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        elapsed = perf_counter_ns()-begin
        meta[lang] = dict(source=sizes(path.read_bytes(),lang=="rust"), flags=flags,
                          binary_bytes=exe.stat().st_size, binary_sha256=digest(exe.read_bytes()),
                          build_ns=elapsed, local_toolchain=bool(local),
                          compiler_warning_count=proc.stderr.count(b"warning:"))
        commands[lang] = [exe]
    return meta,commands


def validate(commands):
    rng = random.Random(SEED)
    cases = [("4 7\n6 13\n4 8\n3 6\n5 12\n",14),("1 4\n2 3\n",3),("1 1\n100000 1000\n",0)]
    for _ in range(30):
        items = [(rng.randint(1,30),rng.randint(0,1000)) for i in range(rng.randint(1,12))]
        capacity = rng.randint(1,70)
        cases.append((packed(items,capacity),exhaustive(items,capacity)))
    for name,cmd in commands.items():
        for raw,expected in cases:
            assert subprocess.check_output(cmd,input=raw.encode(),timeout=30)==f"{expected}\n".encode(),name
    return len(cases)


def measure(wd, commands, cap):
    raw, answer, steps = knapsack.workload(SEED,cap)
    (wd/"stdin").write_bytes(raw)
    order, schedule = list(commands), []
    samples = {name:[] for name in order}
    rng = random.Random(SEED+cap)
    before = os.getloadavg()
    for trial in range(-WARMUPS,TRIALS):
        if trial%2==0:
            rng.shuffle(order)
        else:
            order.reverse()
        schedule.append(order.copy())
        for name in order:
            with (wd/"stdin").open("rb") as inp:
                proc = subprocess.run([wd/"measure",*commands[name]],stdin=inp,cwd=wd,
                                      capture_output=True,check=True,timeout=60)
            assert proc.stdout==answer,name
            row = list(map(int,proc.stderr.split()))
            assert len(row)==4 and row[0]>0 and row[3]>0
            samples[name].append(row)
    after = os.getloadavg()
    results = {}
    for name,rows in samples.items():
        runs = rows[WARMUPS:]
        results[name] = dict(samples=rows,wall_ns=summary([r[0] for r in runs]),
                             peak_bytes=summary([r[3] for r in runs]), max_peak_bytes=max(r[3] for r in runs))
    ref = results["cpp_down"]
    for name,d in results.items():
        d.update(time_ratio=d["wall_ns"]["median"]/ref["wall_ns"]["median"],
                 memory_ratio=d["peak_bytes"]["median"]/ref["peak_bytes"]["median"])
    print("PASS",cap,{k:round(v["time_ratio"],3) for k,v in results.items()},flush=True)
    return dict(capacity=cap,n=100,transitions=steps,input_sha256=digest(raw),answer=int(answer),
                output_sha256=digest(answer),schedule=schedule,results=results,
                loadavg_before=before,loadavg_after=after)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc",type=Path,required=True)
    p.add_argument("--cxx",default="g++")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--rust-sysroot",type=Path)
    p.add_argument("--nim-lib",type=Path)
    args = p.parse_args()
    if not __debug__ or sys.platform!="linux" or args.out.exists():
        p.error("requires Linux, assertions and a new JSON path")
    args.ezc = args.ezc.resolve(strict=True)
    if args.rust_sysroot:
        args.rust_sysroot = args.rust_sysroot.resolve(strict=True)
    if args.nim_lib:
        args.nim_lib = args.nim_lib.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ez-langs-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx,"-std=c++20","-O2",HERE/"measure.cpp","-o",wd/"measure"],check=True)
        builds,commands = prepare(args,wd)
        verified = validate(commands)
        records = [measure(wd,commands,c) for c in (1000,100000)]
    tools = {"ezc":args.ezc,"cpp":args.cxx,"gcc":"gcc","nim":"nim","rust":"rustc"}
    versions = {k:subprocess.check_output([tool,"--version"],text=True).splitlines()[0] for k,tool in tools.items()}
    versions["python"] = platform.python_version()
    files = [Path(__file__),HERE/"dp_plans.py",HERE/"knapsack.py",HERE/"measure.cpp",HERE/"intervals.py",
             HERE.parent/"tests/test_dp_plans.py"]
    report = dict(version=1,id=12865,seed=SEED,correct=True,accepted_boj=False,versions=versions,
                  cpu=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name")),platform=platform.platform(),cores=os.cpu_count(),
                  ezc_sha256=digest(args.ezc.read_bytes()),verified_per_language=verified,builds=builds,
                  files_sha256={f.name:digest(f.read_bytes()) for f in files},
                  warmups=WARMUPS,trials=TRIALS,sample_columns=["wall_ns","user_us","system_us","peak_bytes"],
                  cases=records)
    with args.out.open("x",encoding="utf8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()
