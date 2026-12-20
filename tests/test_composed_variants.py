"""Build each new variant with the selected ezc in a fresh native run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import test_aggregation as aggregation
import test_schedules as schedules
import test_traversal as traversal


def cases():
    for pid in traversal.IDS:
        raw,want=next(iter(traversal.small(pid)))
        yield pid,"traversal",raw.encode(),str(want).encode()
    for pid in aggregation.IDS:
        _,raw,want=next(iter(aggregation.corpus(pid,True)))
        yield pid,"aggregation",raw,want
    for pid,name in schedules.SOURCES.items():
        if name=="schedule":
            raw,want=next(iter(schedules.generate(pid)))
            yield pid,name,raw.encode(),str(want).encode()
    yield 12865,"composed",b"4 7\n6 13\n4 8\n3 6\n5 12\n",b"14"


def run(args):
    cli=args.ezc.resolve(strict=True)
    env=dict(os.environ)
    if args.bundled:
        if os.name!="nt" or not (cli.parent/"toolchain.version").is_file():
            raise ValueError("--bundled requires a Windows installation containing the toolchain")
        system=Path(env["SYSTEMROOT"])
        env["PATH"]=os.pathsep.join(map(str,[system/"System32",system]))
        env.pop("CXX",None)
    rows=[]
    with tempfile.TemporaryDirectory(prefix="ez smoke ") as wd:
        for pid,name,raw,want in cases():
            source=traversal.ROOT/"solutions"/"extra"/str(pid)/(name+".ez")
            cmd=[cli,"run",source,"--release","--json","--time-ms","15000"]
            if args.cxx:
                cmd.extend(["--cxx",args.cxx])
            proc=subprocess.run(cmd,input=raw,capture_output=True,timeout=270,env=env,cwd=wd,
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if proc.returncode:
                raise RuntimeError((pid,proc.stdout[:500],proc.stderr[:280]))
            r=json.loads(proc.stdout)
            if r["verdict"]!="OK" or r["stdout"].split()!=want.decode().split():
                raise ValueError((pid,r["verdict"],r["stdout"][:240],want[:240]))
            rows.append(dict(problem=pid,variant=name,compiler=r["compiler"],builds=r["builds"],
                             source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                             input_sha256=hashlib.sha256(raw).hexdigest(),wall_us=r["wall_us"],
                             peak_bytes=r["peak_bytes"]))
            print("PASS",pid,name,flush=True)
    return {"bundled":args.bundled,"ezc_sha256":hashlib.sha256(cli.read_bytes()).hexdigest(),"rows":rows}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ezc",type=Path,required=True)
    opt=ap.add_mutually_exclusive_group()
    opt.add_argument("--cxx")
    opt.add_argument("--bundled",action="store_true")
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    report=run(args)
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as fp:
            json.dump(report,fp,indent=2)
            fp.write("\n")
