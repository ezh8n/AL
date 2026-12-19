"""Exercise the packaged compiler without an installed compiler on PATH."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def verify(cli):
    if os.name!="nt" or not __debug__:
        raise RuntimeError("requires Windows with Python assertions enabled")
    cli=cli.resolve(strict=True)
    assert (cli.parent/"toolchain.version").is_file()
    env=dict(os.environ)
    root=env["SYSTEMROOT"]
    env["PATH"]=root+"\\System32;"+root
    env.pop("CXX",None)
    cases = [
        ("functions/compose", "", "10 4 81"),
        ("functions/outcomes", "", "21 -1 zero divisor 42 21"),
        ("algorithm/history", "", "6 9 12"),
        ("algorithm/search", "3 -9 1 8 3 1 2 8", "1 0 1"),
        ("algorithm/range", "3 1 1 1 2 3 1 1 2 7 2 1 3", "20"),
        ("aop/backpack", (ROOT/"examples/aop/backpack.in").read_text(), "11"),
    ]
    rows=[]
    compiler=None
    with tempfile.TemporaryDirectory(prefix="ez 계획 ") as work:
        for name,data,answer in cases:
            source="examples/"+name+".ez"
            mode="compare" if name in {"algorithm/history","algorithm/range","aop/backpack"} else "run"
            p=subprocess.run([cli,mode,ROOT/source,"--release","--time-ms","10000","--json"],
                             input=data.encode(),cwd=work,env=env,creationflags=subprocess.CREATE_NO_WINDOW,
                             capture_output=True,timeout=280)
            assert p.returncode==0, (source,p.stdout[:800],p.stderr[:300])
            r=json.loads(p.stdout)
            assert r["verdict"] == ("AC" if mode=="compare" else "OK")
            assert r["stdout"].split()==answer.split(),(name,r)
            if mode=="run":
                compiler=r["compiler"]
            row={"source":source,"mode":mode,"output":answer,"compiler_from_run":compiler,
                 "peak_bytes":r["peak_bytes"],"wall_us":r["wall_us"]}
            if mode=="compare":
                assert r["builds"]==2 and r["reference"]["stdout"]==r["selected"]["stdout"]
                row.update(reference=r["reference"]["strategy"], selected=r["selected"]["strategy"])
                assert row["reference"]!=row["selected"]
            rows.append(row)
            print("PASS",source,flush=True)
    return dict(ezc_sha256=sha256(cli.read_bytes()).hexdigest(), path_restricted=True,
                clean_vm=False,network_blocked=False,native=rows)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--ezc",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args()
    report=verify(args.ezc)
    with args.out.open("x",encoding="utf8",newline="\n") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
