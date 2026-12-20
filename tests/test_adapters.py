"""Bound a composed result, then compare checked execution before/after inlining."""
import json
import subprocess
from test_jobs import Job,ROOT

def test(job):
    path=ROOT/"examples/functions/adapters.ez"
    def plan(p,*options):
        return json.loads(subprocess.check_output([job.ezc,"plan",p,"--json",*options]))
    def emit(p,*options):
        return subprocess.check_output([job.ezc,"emit",p,*options])
    base=plan(path)
    opt=plan(path,"--opt")
    assert base["time"]==opt["time"]=="O(N log N)"
    assert base["composition"]["inlined"]==[]
    assert {e["callee"] for e in opt["composition"]["inlined"]}=={"double","successor"}
    assert not plan(path,"--debug","--opt")["composition"]["inlined"]
    for report in [base,opt]:
        calls=report["composition"]["calls"]
        steps=next(c for c in calls if c["callee"]=="steps")
        assert steps["per_invocation"]["worst"]=="O(log N)"
        assert steps["caller"]=="<main>" and not report["composition"]["truncated"]
    assert len(emit(path,"--release","--opt"))<len(emit(path,"--release"))
    assert emit(path,"--release")==emit(path,"--release","--opt","--strategy","reference")
    for opts in [[],["--opt"]]:
        cpp=job.file("test.cpp",emit(path,"--release",*opts))
        exe=job.path/"test"
        subprocess.run([job.cxx,"-std=c++20","-O2",cpp,"-o",exe],check=True)
        for n in [*range(100),997,4096,80000]:
            expected=sum((2*i+1).bit_length() for i in range(n))
            assert int(subprocess.check_output([exe],input=str(n).encode()))==expected
        failure=job.file("trap.ez","fn inc(x: int) -> int:\n    return x+1\nread n: int\nprint inc(n)\n")
        r=job.invoke("RE","run",failure,"--release",*opts,data=b"9223372036854775807\n")
        assert "line 2" in r["stderr"],r
    for expr in ["x+x","x/0","1/x","x*x","x+abs(x)"]:
        p=job.file("retain.ez","fn f(x: int) -> int:\n    return "+expr+"\nread n: int\nprint f(n)\n")
        assert not plan(p,"--opt")["composition"]["inlined"]
    q=plan(ROOT/"examples/cost/recursive.ez")
    assert any(e["recursive_edge"] and e["per_invocation"] is None for e in q["composition"]["calls"])
    print("PASS call-site cost, strict adapter lowering, 206 independent results, overflow span, 5 exclusions")

if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
