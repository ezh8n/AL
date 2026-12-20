"""Check structural ownership through both HIR inference and explicit specialization."""
import re
import subprocess
from test_jobs import Job, ROOT


def check(job):
    example = (ROOT/"examples/functions/bounds.ez").read_text(encoding="utf8")
    pre = example.split("cell =")[0]
    body = """
struct Shelf<T: Owned>:
    value: T
fn keep<T: Copy + Storable>(x: T) -> T:
    return x
fn apply<T: Copy + Add>(f: fn(T) -> T, x: T) -> T:
    return f(x)
fn factory<T: Integer + Copy>(z:T) -> fn(T) -> T:
    return lambda[z:T](v:T) -> T: v+z
s = Shelf(Vector[int](1,5))
c = snapshot(s)
s.value[0] = 8
f: fn(int) -> int = factory(4)
print keep(cell).value, c.value[0], apply(f,3), twice[int](5)
"""
    src = job.file("bounds.ez", example+body)
    plain = job.file("plain.ez", (example+body).replace("Copy + Integer + ","")
                     .replace("Copy + Add", "Add").replace(": Owned","")
                     .replace(": Copy + Storable","").replace("Integer + Copy","Integer"))
    for profile in ["--debug", "--release"]:
        def emit(path):
            return subprocess.check_output([job.ezc,"emit",path,profile,"--opt"])
        code=emit(src)
        assert code==emit(plain)
        assert b"virtual " not in code and b"std::function" not in code
        exe=job.path/"native"
        subprocess.run([job.cxx,"-O2","-std=c++20",job.file("proof.cpp",code),"-o",exe],check=True)
        assert subprocess.check_output([exe]).split()==b"42 7 1 21 5 7 10".split()
    bad = [
        ("print twice(true)", "Integer"),
        ("print twice[i32](i32(1))","no implementation of Zero"),
        ("x = Cell(false)", "no implementation of Add"),
        ("x = Cell[Vector[int]](Vector[int]())","Copy"),
        ("x = snapshot(Pair(1,2))","Owned"),
        ("fn f<T: Copy + Copy>(x:T) -> T:\n    return x", "duplicate generic constraint"),
        ("fn f<T: Copy + Missing>(x:T) -> T:\n    return x", "unknown generic constraint"),
        ("trait Another<T>:\n    fn zero() -> T\nfn f<T: Zero + Another>(x:T) -> T:\n    return x","ambiguous trait method"),
        ("fn f<T: Copy>(x:T) -> T:\n    return x\na = f(Pair(1,Vector[int]()))","Copy"),
        ("fn f<T: Copy>(x:T) -> T:\n    return x\na = f(Box(2))","Copy"),
        ("fn f<T: Owned>(x:T) -> T:\n    return x\na = f(Vector[int]())","clone"),
        ("fn f<T: Storable>(x:T) -> int:\n    return 0\nv = Vector[int](3,2)\nprint f(slice(v,0,2))","Storable"),
        ("fn f<T: Copy + Integer>(x:T, y:T) -> T:\n    return x\nprint f(i8(1),u8(2))","conflicting inference"),
        ("fn f<T: Copy>(x:T) -> T:\n    return x\nprint f(Fixed[int,2]())","Copy"),
        ("enum Maybe<T: Integer + Copy>:\n    Just(T)\n    Never\nx = Just(true)","Integer"),
        ("fn f<T: Owned>(x:T) -> int:\n    return 0\nprint f[Cell[bool]](0)","no implementation"),
    ]
    for text, why in bad:
        result=subprocess.run([job.ezc,"check",job.file("bad.ez",pre+text+"\n")],
                              capture_output=True,text=True,timeout=20)
        assert result.returncode==1 and why in result.stderr and re.search(r"ez:\d+:\d+:",result.stderr), (text,result)
    print("PASS structural bounds, 2 identical native exports and",len(bad),"diagnostics")


if __name__ == "__main__":
    job=Job()
    try:
        check(job)
    finally:
        job.temp.cleanup()
