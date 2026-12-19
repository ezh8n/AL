"""Offline acceptance checks for a staged Windows Full or Portable ez package."""
import argparse
import hashlib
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
    rows=[]
    with tempfile.TemporaryDirectory(prefix="ez 공백 M17 ") as work:
        env=dict(os.environ)
        sysroot=os.environ["SYSTEMROOT"]
        env["PATH"]=sysroot+"\\System32;"+sysroot
        env.pop("CXX",None)
        def call(*args,data=b""):
            p=subprocess.run([cli,*args,"--json"],cwd=work,input=data,env=env,
                             creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=240)
            assert p.returncode==0,(args,p.returncode,p.stdout[:960],p.stderr[:500])
            return json.loads(p.stdout)
        cli_info=call("test")
        assert cli_info["verdict"]=="AC" and cli_info["test"]["passed"]==3,cli_info
        for source,data,expected in (
            ("examples/m9/generics.ez","","answer 43 1 9"),
            ("examples/m9/numbers.ez","-128 340282366920938463463374607431768211455 0.5 X",
             "-128 340282366920938463463374607431768211455 0.5 X -170141183460469231731687303715884105728 -32768 127 254 42 64 9 1"),
            ("examples/m11/search.ez","","5 0 8 5 11 10 8 2 3 0 4 5 3 0 2 0"),
            ("solutions/extra/35159/auto.ez","KCPC","0"),
            ("solutions/extra/13547/library.ez","4 1 2 2 1 2 1 4 2 3","2 1"),
        ):
            file=ROOT/source
            r=call("run",file,"--release","--time-ms","10000",data=data.encode())
            assert r["verdict"]=="OK" and r["stdout"].split()==expected.split(),(file,r)
            rows.append(dict(source=source,stdout=r["stdout"].split(),compiler=r["compiler"],
                             peak_bytes=r["peak_bytes"],wall_us=r["wall_us"]))
            print("PASS",source,flush=True)
        auto=ROOT/"solutions/extra/35159/auto.ez"
        result=call("analyze",auto)
        reference=call("explain",auto,"--strategy","reference")
        assert result["time"]=="O(N)" and reference["time"]=="O(N^2)",(result,reference)
        return dict(ezc_sha256=hashlib.sha256(cli.read_bytes()).hexdigest(),
                    path_restricted=True,clean_vm=False,native=rows,reference=reference["time"],optimized=result["time"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--ezc",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    report=verify(args.ezc)
    args.out.write_bytes((json.dumps(report,indent=2)+"\n").encode())
