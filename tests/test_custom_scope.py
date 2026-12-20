"""Custom restoration, trace and lexical exits."""
from test_jobs import Job,ROOT
import subprocess

def test(job):
    src=ROOT/"examples/functions/rollback.ez"
    text=src.read_text("utf8")
    expected="2 1 2 2 1 11".split()
    for mode in ("--debug","--release"):
        assert job.invoke("OK","run",src,mode)["stdout"].split()==expected
        # A value-returning function can create and unwind local state.
        early=job.file("early.ez",text[:text.index("fn search")]+"""fn local(n: int) -> int:
    v: Vector<int>
    with rollback(v,checkpoint,restore):
        v.push_back(n)
        return v.back()

print local(16)
""")
        assert job.invoke("OK","run",early,mode)["stdout"].strip()=="16"
        cpp=subprocess.check_output([job.ezc,"emit",src,mode])
        assert b"ez_trace" not in cpp and b"cell, old" in cpp
    events=job.invoke("OK","trace",src)["trace"]["events"]
    tokens=[e["after"] for e in events]
    assert tokens==list(range(1,14))+list(range(13,0,-1))+[1,1,1,2,2,1,1,2,2,1,1,1],tokens
    # Only the explicit restore function is allowed to implement the inverse.
    broken=text.replace("while len(v) > mark:","while len(v) > mark+1:")
    job.invoke("RE","run",job.file("bad_law.ez",broken),"--debug")
    for src,why in [
        (text.replace("checkpoint,restore","checkpoint,checkpoint"),"restore must"),
        (text.replace("checkpoint,restore","checkpoint,missing"),"restore must"),
        (text.replace("fn restore(v: mut Vector<int>, mark: int)","fn restore(v: mut Vector<int>, mark: bool)").replace("while len(v) > mark:","while mark:"),"restore must"),
        (text.replace("rollback(path,","rollback(clone(path),"),"named state"),
        (text.replace("return len(v)","return true").replace("-> int:","-> bool:"),"checkpoint must"),
    ]:
        p=subprocess.run([job.ezc,"check",job.file("error.ez",src)],capture_output=True,text=True)
        assert p.returncode==1 and why in p.stderr,(src,p)
    print("PASS custom checkpoint, nested aliases, exit paths and 38 trace events")

if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
