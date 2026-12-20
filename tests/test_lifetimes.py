"""Mutable owner lifetimes never depend on a C++ lambda capture list."""
import re
import subprocess
import random
from test_jobs import Job, ROOT

V = "v = Vector[int](2,3)\n"
MOVE = "take: fn() -> int = lambda[move v: Vector<int>]() -> int: len(v)\n"
REF = "size: fn() -> int = lambda[ref v: Vector<int>]() -> int: len(v)\n"


def check(job):
    example = ROOT/"examples/functions/lifetimes.ez"
    data = example.read_text(encoding="utf8")
    for profile in ["--debug","--release"]:
        code=subprocess.check_output([job.ezc,"emit",example,profile,"--opt"])
        assert all(x not in code for x in [b"std::function",b"std::shared_ptr",b"std::bind",b"clone("])
        assert job.invoke("OK","run",example,profile)["stdout"].split()=="3 7 13 3 3 8".split()
    pre = data.split("amount =")[0]
    scalar=pre+"""read n: int
repeat n:
    read x, y: int
    old: fn(int) -> int = lambda[x:int](v:int) -> int: x+v
    now: fn(int) -> int = lambda[ref x:int](v:int) -> int: x+v
    both: fn(int) -> int = old >> now
    x = y
    if true:
        x: int = 44
        print both(0), twice(now,1), twice(lambda[ref q:int = y](v:int) -> int: q+v,2)
"""
    rng=random.Random(265)
    cases=[(rng.randint(-500,500),rng.randint(-500,500)) for _ in range(128)]
    raw="128\n"+"".join(f"{x} {y}\n" for x,y in cases)
    expected="".join(f"{x+y} {1+y*2} {2+y*2}\n" for x,y in cases)
    path=job.file("scalar.ez",scalar)
    ref=job.path/"ir"
    subprocess.run([job.cxx,"-std=c++20","-O0",ROOT/"tests/reference.cpp","-o",ref],check=True)
    for profile in ["--debug","--release"]:
        assert subprocess.check_output([ref,path,profile],input=raw,text=True)==expected
        assert job.invoke("OK","run",path,profile,data=raw.encode())["stdout"]==expected
    extra=V+MOVE+"""alias: fn() -> int = take
print alias()
"""
    assert job.invoke("OK","run",job.file("alias.ez",extra),"--release")["stdout"].strip()=="2"
    bad=[
        (V+MOVE+"print len(v)","moved"),
        (V+MOVE+"v.push_back(6)","moved"),
        (V+MOVE+"v = Vector[int]()","moved"),
        (V+MOVE+REF,"moved"),
        (V+REF+MOVE,"live ref"),
        (V+"if true:\n    "+MOVE,"owned local"),
        ("fn f(v: mut Vector<int>) -> void:\n    "+MOVE,"owned local"),
        ("x = 3\nf: fn() -> int = lambda[move x:int]() -> int: x","owned local"),
        (V+"f: fn() -> int = lambda[ref x:int = v[0]]() -> int: x","named variable"),
        (V+"f: fn() -> int = lambda[ref x:int = v]() -> int: x","expected int"),
        (V+"f: fn() -> void = lambda[ref v:Vector<int>]() -> void: v.push_back(3)","writable"),
        ("fn make(x:int) -> fn() -> int:\n    return lambda[ref x:int]() -> int: x","factory"),
        ("fn consume(v: mut Vector<int>, f: fn() -> int) -> void:\n    v.push_back(f())\n"+V+REF+"consume(v,size)","overlapping"),
        ("fn apply(f: fn() -> int) -> int:\n    return f()\n"+V+"print apply(lambda[move v:Vector<int>]() -> int: len(v))","function binding"),
        ("if true:\n    x = 2\n    f: fn() -> int = lambda[ref x:int]() -> int: x\nprint f()","unknown"),
    ]
    for text,why in bad:
        p=subprocess.run([job.ezc,"check",job.file("bad.ez",text+"\n")],capture_output=True,text=True)
        assert p.returncode==1 and why in p.stderr and re.search(r"ez:\d+:\d+:",p.stderr),(text,p)
    print("PASS ref and move captures, 128 rows in both profiles and IR,",len(bad),"diagnostics")


if __name__=="__main__":
    j=Job()
    try:
        check(j)
    finally:
        j.temp.cleanup()
