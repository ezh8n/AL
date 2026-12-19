"""Native vs IR scope exits, trace state, rollback and contract effects."""
from test_jobs import Job, ROOT
import json
import os
import subprocess

WANT = "5 0\n8 5\n11\n10\n8\n2\n3\n0 4\n5\n3 0\n2 0\n"


def main(j):
    src=ROOT/"examples/m11/search.ez"
    ref=j.path/("reference.exe" if os.name=="nt" else "reference")
    subprocess.run([j.cxx,"-std=c++20",ROOT/"tests/reference.cpp","-o",ref],check=True)
    for mode in ("--debug","--release"):
        result=j.invoke("OK","run",src,mode)
        assert result["stdout"].split()==WANT.split(),result
        assert subprocess.check_output([ref,src,mode],text=True)==WANT
    tr=j.invoke("OK","trace",src)["trace"]
    events=tr["events"]
    assert tr["complete"] and len(events)==26,events
    assert [v["after"] for v in events[-4:]]==[1,2,1,0],events
    assert [v["after"] for v in events[:10]]==[1]*5+[0]*5
    code=subprocess.check_output([j.ezc,"emit",src,"--release"],text=True)
    assert "ez_trace" not in code and "changes.push_back" in code and "restore_" not in code
    simple=j.file("simple.ez","d: dsu[3]\nunite(d,0,1)\nprint size(d,1)\n")
    assert "checkpoint" not in subprocess.check_output([j.ezc,"emit",simple],text=True)
    contracts=j.file("contracts.ez","""fn safe(v: int[]) -> bool:
    return all(x in v where x>=0)

read a: int[2]
assume guessed, a[0]==100
contract valid, safe(a)
print sum(a)
""")
    facts=json.loads(subprocess.check_output([j.ezc,"check",contracts,"--contracts"]))["contracts"]
    assert {r["id"]:r["static_status"] for r in facts}=={"guessed":"assumed","valid":"unknown"}
    assert j.invoke("OK","run",contracts,"--debug",data=b"1 2")["stdout"].strip()=="3"
    j.invoke("RE","run",contracts,"--debug",data=b"-1 2")
    assert j.invoke("OK","run",contracts,"--release",data=b"-1 2")["stdout"].strip()=="1"
    for bad in ("x = 2\nwith x = true:\n    print x",
                "v = vector()\nwith v[0] = 3:\n    clear(v)",
                "x = 2\nwith rollback(x):\n    print x",
                "x = 2\nx,x = 3,4", "x = 2\nx,x = 3",
                "fn f(a: mut int[]) -> bool:\n    a[0] = 0\n    return true\na: int[3] = 0\ncontract q, f(a)",
                "fn f() -> bool:\n    return eof()\ncontract q, f()"):
        x=j.file("bad.ez",bad+"\n")
        proc=subprocess.run([j.ezc,"check",x],capture_output=True)
        assert proc.returncode==1 and b"ez:" in proc.stderr,(bad,proc)
    print("PASS: nested restoration, recursion, loop exits, rollback, trace, assumptions, effect checks")


if __name__=="__main__":
    job=Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
