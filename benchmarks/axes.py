"""Measure plan overhead separately from generated program execution on Linux."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/cost/axes.ez"
FLAGS = ["-std=c++20", "-O2"]
EZ = ["--release","--opt"]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ezc", required=True,type=Path)
    ap.add_argument("--before", required=True,type=Path)
    ap.add_argument("--cxx",default="g++")
    ap.add_argument("--cpu",type=int)
    ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args()
    if args.cpu is not None:
        os.sched_setaffinity(0,{args.cpu})

    def digest(data):
        return sha256(data).hexdigest()

    compilers={"before":args.before, "after":args.ezc}
    code={name:subprocess.check_output([cli,"emit",SOURCE,*EZ]) for name,cli in compilers.items()}
    assert code["before"]==code["after"]
    result=dict(cpu=args.cpu,compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
                source_sha256=digest(SOURCE.read_bytes()),cpp_sha256=digest(code["after"]),
                flags=FLAGS,ez_flags=EZ,warmups=2,plan={},shapes=[])
    for name,cli in compilers.items():
        result["plan"][name]=dict(ezc_sha256=digest(cli.read_bytes()),ns=[])
    for turn in range(20):
        for name in (list(compilers) if turn%2==0 else reversed(compilers)):
            start=time.perf_counter_ns()
            output=subprocess.check_output([compilers[name],"plan",SOURCE,"--json"])
            plan=result["plan"][name]
            plan["ns"].append(time.perf_counter_ns()-start)
            parsed=json.loads(output)
            plan.update(time=parsed["time"],space=parsed["extra_space"])
    for item in result["plan"].values():
        item["median_ns"]=median(item["ns"][2:])
    assert result["plan"]["after"]["time"]=="O(N*M)"
    assert result["plan"]["before"]["time"]=="UNKNOWN"
    with tempfile.TemporaryDirectory() as wd:
        tmp=Path(wd)
        (tmp/"main.cpp").write_bytes(code["after"])
        for name,path in (("main",tmp/"main.cpp"),("measure",ROOT/"benchmarks/measure.cpp")):
            subprocess.run([args.cxx,*FLAGS,path,"-o",tmp/name],check=True)
        for n,m in ((512,4096),(4096,512),(2048,2048),(4096,4096)):
            samples=[]
            expected=n*(n+1)//2*m
            for _ in range(10):
                proc=subprocess.run([tmp/"measure",tmp/"main"],input=f"{n} {m}\n".encode(),
                                    check=True,capture_output=True,timeout=20)
                assert int(proc.stdout)==expected
                samples.append(list(map(int,proc.stderr.split())))
            result["shapes"].append(dict(n=n,m=m,answer=expected,ns_user_us_system_us_rss_bytes=samples,
                                         median=[median(v) for v in zip(*samples[2:])]))
    with args.out.open("x",encoding="utf8") as fp:
        json.dump(result,fp,indent=2)
        fp.write("\n")
    print({name:item["median_ns"] for name,item in result["plan"].items()})
    print([r["median"] for r in result["shapes"]])


if __name__=="__main__":
    main()
