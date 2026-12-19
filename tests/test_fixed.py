"""Storage dimensions are type arguments. Method syntax must preserve ordinary call code."""
from test_jobs import Job, ROOT
import subprocess

def test(job):
    src = ROOT / "examples/m9/matrix.ez"
    text = src.read_text(encoding="utf8")
    fn = job.file("free.ez",text.replace("grid.store(","store(grid,").replace("grid.cells()","cells(grid)")
                  .replace("grid.lookup(","lookup(grid,").replace("grid.data[0].len()", "len(grid.data[0])"))
    def emit(path, profile):
        return subprocess.check_output([job.ezc,"emit",path,profile])
    for profile in ("--debug","--release"):
        cpp=emit(src,profile)
        assert b"std::array" in cpp and b"std::vector" not in cpp and b"std::function" not in cpp
        assert cpp==emit(fn,profile)
        assert job.invoke("OK","run",src,profile)["stdout"].split()==["6","41","3","0"]
        wrong=job.file("bounds.ez",text+"print grid.lookup(2,0)\n")
        job.invoke("RE","run",wrong,profile)
    good=job.file("generic.ez",text+"print grid.lookup[i32,2,3](1,2)\n")
    assert job.invoke("OK","run",good,"--release")["stdout"].split()[-1]=="41"
    for source,reason in [
        ("a = Fixed[int,0]()","1..4096"),
        ("a = Fixed[Fixed[int,4096],2]()","1..4096"),
        ("a = Fixed[int,bool]()","nonnegative"),
        ("a = Fixed[Vector[int],3]()","Fixed elements"),
        ("a = Fixed[int,2]()\na.clear()","unsupported"),
        ("a = Fixed[int,3]()\nb: Fixed<int,2> = clone(a)","expected"),
        ("struct D<const K: int>:\n    a: int\np = D[bool](2)","nonnegative"),
        ("struct D<const K: int>:\n    a: int\np = D(2)","cannot infer"),
        ("a = Fixed[int,3]()\na.push_back(3)","unsupported")
    ]:
        p=subprocess.run([job.ezc,"check",job.file("bad.ez",source+"\n")],capture_output=True,text=True)
        assert p.returncode==1 and reason in p.stderr,(source,p)
    print("PASS matrix inference, method equivalence, bounds and 9 errors")

if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
