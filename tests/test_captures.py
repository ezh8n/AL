"""Capture slots survive lexical scopes, inlining, forwarding and recursive specialization."""
import random
import re
import subprocess
from test_jobs import Job, ROOT

COMMON = """fn twice<T>(f: fn(T) -> T, x: T) -> T:
    return f(f(x))

fn loop<T>(f: fn(T) -> T, x: T, n: int) -> T:
    if n == 0:
        return x
    return loop(f,twice(f,x),n-1)

fn pair(f: fn(int) -> int,g: fn(int) -> int,x: int) -> int:
    return f(g(x))

fn apply_bias<T: Integer>(x: T, bias: T) -> T:
    return twice(lambda[bias: T](v: T) -> T: v+bias,x)

fn ignore(f: fn() -> int) -> int:
    return 7
"""
BODY = """
read rounds: int
repeat rounds:
    read x, bias, n: int
    up: fn(int) -> int = lambda[bias: int](a: int) -> int: a+bias
    also: fn(int) -> int = up
    down: fn(int) -> int = lambda[b: int = bias](a: int) -> int: a-b
    bias += 1
    if true:
        bias: int = 23
        print pair(also,down,x), pair(up,also,x), loop(also,x,n)
    print apply_bias(x,bias), twice(lambda[b: int = bias, h: int = n](v: int) -> int: v+b*h,x)
read fail_now: int
if fail_now == 1:
    print ignore(lambda[error: int = 5/0]() -> int: error)
if fail_now == 2:
    z: fn() -> int = lambda[a: int = 3/0]() -> int: a
"""
SNAPSHOTS = """
boxes = Vector[Box[int]]()
push_back(boxes,Box(7))
saved: fn() -> int = lambda[p: Box<int> = clone(front(boxes))]() -> int: unbox(p)
snapshot: fn() -> int = lambda[x: int = saved()]() -> int: x
unbox(boxes[0]) = 19
print saved(), snapshot(), unbox(boxes[0])
"""
BAD = [
    ("x = 1\nf: fn() -> int = lambda[x: int,x: int]() -> int: x", "duplicate capture"),
    ("x = 1\nf: fn(int) -> int = lambda[x: int](x: int) -> int: x", "duplicate"),
    ("f: fn() -> int = lambda[y: int]() -> int: y", "unknown variable"),
    ("x = 1\nf: fn() -> int = lambda[x: bool]() -> int: 0", "expected bool"),
    ("x = 1\nprint twice(lambda[x: bool](v: int) -> int: v,1)", "expected bool"),
    ("x = 1\nf: fn() -> int = lambda() -> int: x", "unknown variable"),
    ("n = 3\nup: fn(int) -> int = lambda[n: int](x: int) -> int: x+n\n"
     "g: fn() -> int = lambda() -> int: up(5)", "implicit capture of callback"),
    ("a = Vector[Box[int]]()\npush_back(a,Box(7))\n"
     "f: fn() -> int = lambda[p: Box<int> = front(a)]() -> int: unbox(p)", "clone"),
    ("x = 1\nf: fn() -> int = lambda[x: int]() -> int: x\nprint f", "runtime value"),
    ("v = Vector[int]()\nf: fn() -> int = lambda[v: Vector<int>]() -> int: len(v)", "clone"),
    ("v = Vector[int]()\nprint ignore(lambda[v: Vector<int>]() -> int: 4)", "clone"),
    ("v = Vector[int](2,3)\nprint ignore(lambda[w: Slice<int> = slice(v,0,2)]() -> int: 7)", "borrowed"),
    ("v = Vector[int]()\nf: fn() -> void = lambda[c: Vector<int> = clone(v)]() -> void: push_back(c,1)", "writable"),
    ("b = 1\nf: fn(int,int) -> int = lambda[b: int](x: int,y: int) -> int: x+y+b\nt: segtree[3] using f, 0", "capture-free"),
]


def test(job):
    for text, msg in BAD:
        path = job.file("bad.ez", COMMON + text + "\n")
        p = subprocess.run([job.ezc,"check",path],capture_output=True,text=True,timeout=12)
        assert p.returncode == 1 and msg in p.stderr and re.search(r"ez:\d+:\d+:",p.stderr), (text,p)
        if msg == "implicit capture of callback":
            use_line = len((COMMON + text).splitlines())
            assert f"ez:{use_line}:" in p.stderr and "$env" not in p.stderr, p.stderr
    scalar = job.file("scalar.ez", COMMON+BODY)
    example = (ROOT/"examples/functions/captures.ez").read_text().split("\nbias = 3",1)[1]
    program = job.file("program.ez", COMMON+BODY+"\nbias = 3"+example+SNAPSHOTS)
    rng = random.Random(90401)
    rows = [(rng.randint(-10**6,10**6),rng.randint(-4000,4000),rng.randrange(16)) for _ in range(400)]
    src = str(len(rows))+"\n"+"".join(f"{x} {k} {n}\n" for x,k,n in rows)
    out = "".join(f"{x} {x+2*k} {x+2*k*n}\n{x+2*(k+1)} {x+2*(k+1)*n}\n" for x,k,n in rows)
    ref = job.path/"ref.exe"
    subprocess.run([job.cxx,"-std=c++20","-O0",ROOT/"tests/reference.cpp","-o",ref],check=True,timeout=240)
    for profile in ("--debug","--release"):
        cpp = subprocess.check_output([job.ezc,"emit",program,profile,"--opt"])
        assert not any(marker in cpp for marker in (b"std::function",b"std::bind",b"$env",b"std::shared_ptr"))
        exe = job.path/"captured.exe"
        subprocess.run([job.cxx,"-std=c++20","-O2",job.file("captured.cpp",cpp),"-o",exe],check=True,timeout=120)
        for cmd,suffix in (([exe],"7 10 18\n9 8\n7 7 19\n"),([ref,scalar,profile],"")):
            actual = subprocess.check_output(cmd,input=src+"0\n",text=True,timeout=30)
            assert actual == out+suffix, (cmd,actual[:100],out[:100])
        for n in (1,2):
            p = subprocess.run([exe],input=f"0 {n}\n",text=True,capture_output=True,timeout=10)
            assert p.returncode == 2 and "runtime error" in p.stderr, p
    print("PASS captures: forwarding, snapshots, 400 rows, IR, both profiles,",len(BAD),"negatives")


if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
