"""Structural constraints and exhaustive, single-evaluation pattern dispatch."""
from test_jobs import Job, ROOT
import subprocess

def test(job):
    def example(name):
        return (ROOT / "examples/functions" / (name+".ez")).read_text("utf8")
    a,b = example("traits"), example("commands")
    c="""enum Outcome:
    Value(int)
    Empty
fn advance(n: int) -> Outcome:
    return Value(n+1)
match advance(0):
    Empty:
        print 0
    Value(x):
        print x
print 1
"""
    for profile in ("--debug","--release"):
        for src,expected in [(a,["13"]), (b,["10","13","0"]), (c,["1","1"]),
                             (b.replace("key, x","_, x").replace("key+x","x"),["8","11","0"])]:
            path=job.file("demo.ez",src)
            cpp=subprocess.check_output([job.ezc,"emit",path,profile])
            assert b"std::function" not in cpp
            assert (b"std::variant" in cpp)==(src!=a)
            assert job.invoke("OK","run",path,profile)["stdout"].split()==expected
    bad=[
        (a.replace("    identity = zero\n",""),"missing trait method"),
        (a.replace("identity = zero","identity = plus"),"expects"),
        (a.replace("combine = plus","combine = plus\n    other = plus"),"extra trait method"),
        (a.replace("T: Combine","T: Missing"),"unknown generic constraint"),
        (a[:a.index("impl ")] + a[a.index("fn reduce"):],"no implementation"),
        (a+"\nimpl Combine<int>:\n    identity = zero\n    combine = plus\n","duplicate trait implementation"),
        (b.replace("        Reset:\n            return 0\n",""),"non-exhaustive"),
        (b.replace("        Reset:", "        Add(q):"),"duplicate match arm"),
        (b.replace("key, x","x, x"),"duplicate pattern"),
        (b.replace("key, x","x"),"number of pattern"),
        (b.replace("match c:","match state:"),"match subject"),
        (b.replace("Add(3)","Add[int](3,5)"),"constructor arity"),
        (b.replace("Add(3)","Add[int](true)"),"expected"),
        (b.replace("Reset[int]()","Reset()"),"infer enum"),
        (c+"\nprint x\n","x"),
        (c.replace("print x\n","x = 3\n"),""),
        (c.replace("Empty:\n","Other:\n"),"unknown enum"),
        (c.replace("Value(int)","Value(Vector<int>)"),"copyable"),
    ]
    for src,msg in bad:
        p=subprocess.run([job.ezc,"check",job.file("bad.ez",src)],capture_output=True,text=True)
        assert p.returncode==1 and msg in p.stderr,(src,p)
    print("PASS static traits, generic enum, exhaustive dispatch, one subject evaluation, 18 diagnostics")

if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
