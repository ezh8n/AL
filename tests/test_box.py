"""Recursive owners have finite layouts and never lose their only owner."""
import random
import re
import subprocess
from test_jobs import Job, ROOT

RECORD = """struct Link<T>:
    data: T
    tail: Box<Link<T>>
"""
PROGRAM = """struct Left<T>:
    x: T
    other: Box<Right<T>>
struct Right<T>:
    y: T
    other: Box<Left<T>>

struct Branch:
    children: Vector<Box<Branch>>
    value: int

fn tree(t: Branch) -> int:
    result = t.value
    for i in 0..<len(t.children):
        result += tree(unbox(t.children[i]))
    return result

fn singleton<T>(item: T) -> Box<Link<T>>:
    return Box(Link(item,Box[Link[T]]()))

fn sum_link(p: Box<Link<int>>) -> int:
    if empty(p):
        return 0
    return unbox(p).data + sum_link(unbox(p).tail)

a = Left(4,Box(Right(5,Box[Left[int]]())))
s = singleton("two")
print a.x, unbox(a.other).y, empty(unbox(a.other).other), unbox(s).data
p = Box(24)
unbox(p) += 3
print unbox(p), unbox(Box(35))
boxes = Vector[Box[int]]()
push_back(boxes,Box(7))
push_back(boxes,Box(8))
stack = Stack[Box[int]]()
push(stack,Box(9))
first = clone(front(boxes))
last = clone(back(boxes))
head = clone(top(stack))
unbox(first) += 10
unbox(last) += 20
unbox(head) += 30
print unbox(boxes[0]), unbox(boxes[1]), unbox(top(stack)), unbox(first), unbox(last), unbox(head)
t = Branch(Vector[Box[Branch]](),7)
push_back(t.children, Box(Branch(Vector[Box[Branch]](),3)))
push_back(t.children, Box(clone(t)))
print tree(t)
read rounds: int
repeat rounds:
    chain = Box[Link[int]]()
    read n: int
    repeat n:
        read value: int
        node = singleton(value)
        swap_boxes(unbox(node).tail, chain)
        swap_boxes(chain, node)
    twin = clone(chain)
    if not empty(twin):
        unbox(twin).data += 5
    print sum_link(chain), sum_link(twin)
read depth: int
large = Box[Link[int]]()
repeat depth:
    node = singleton(1)
    swap_boxes(unbox(node).tail, large)
    swap_boxes(large, node)
print empty(large)
read crash: int
if crash == 1:
    print unbox(Box[int]())
"""


def check(job):
    bad = [
        ("struct Cycle:\n    v: Cycle", "recursive"),
        ("struct A:\n    b: B\nstruct B:\n    a: A", "recursive"),
        ("struct A:\n    safe: Box<A>\n    bad: Optional<A>", "recursive"),
        ("p = Box[NoSuch]()", "unknown type"),
        ("p = Box[Slice[int]]()", "borrowed"),
        ("p = Box[int](true)", "expected int"),
        ("p = Box[int]()\nq = p", "clone"),
        ("v = Vector[Box[int]]()\npush_back(v,Box(7))\nb = v[0]", "clone"),
        ("v = Vector[Box[int]]()\npush_back(v,Box(7))\nb = front(v)", "clone"),
        ("v = Vector[Box[int]]()\npush_back(v,Box(7))\nb = back(v)", "clone"),
        ("s = Stack[Box[int]]()\npush(s,Box(7))\nb = top(s)", "clone"),
        ("p = Box(Link(2,Box[Link[int]]()))\nq = unbox(p).tail", "clone"),
        ("p = Box(Link(2,Box[Link[int]]()))\nswap_boxes(p,unbox(p).tail)", "distinct writable"),
        ("p = Box(1)\nswap_boxes(p,Box(7))", "distinct writable"),
        ("fn f(p: Box<int>) -> void:\n    unbox(p) = 1", "mutable"),
        ("fn f(p: Box<Link<int>>) -> Box<Link<int>>:\n    return unbox(p).tail", "clone"),
        ("struct Grow<T>:\n    x: Box<Grow<Vector<T>>>\nx = Box[Grow[int]]()", "limit"),
        ("p = Box[Box[int]]()\nprint len(p)", "unsupported operation"),
        ("fn f(p: mut Box<int>,q: Box<int>) -> void:\n    unbox(p) = 2\np = Box(1)\nf(p,p)", "overlapping"),
    ]
    for text, why in bad:
        path = job.file("reject.ez", RECORD+text+"\n")
        p = subprocess.run([job.ezc, "check", path], capture_output=True, text=True, timeout=12)
        assert p.returncode == 1 and why in p.stderr and re.search(r"ez:\d+:\d+:", p.stderr), (text,p)
    source = job.file("box.ez", RECORD+PROGRAM)
    rng = random.Random(904)
    rows = [[rng.randint(-500,500) for _ in range(rng.randrange(90))] for _ in range(256)]
    data = str(len(rows))+"\n"+"".join(f"{len(row)} "+" ".join(map(str,row))+"\n" for row in rows)
    expected = "4 5 1 two\n27 35\n7 8 9 17 28 39\n20\n"+"".join(f"{sum(row)} {sum(row)+(5 if row else 0)}\n" for row in rows)
    for profile in ("--debug","--release"):
        cpp = subprocess.check_output([job.ezc,"emit",source,profile],timeout=20)
        assert b"unique_ptr" in cpp and b"shared_ptr" not in cpp
        exe = job.path/"nodes.exe"
        subprocess.run([job.cxx,"-std=c++20","-O2",job.file("nodes.cpp",cpp),"-o",exe],check=True,timeout=120)
        p = subprocess.run([exe],input=data+"250000 0\n",capture_output=True,text=True,timeout=20)
        assert p.returncode == 0 and p.stdout == expected+"0\n", (p.returncode,p.stdout[:80],p.stderr)
        p = subprocess.run([exe],input="0 0 1\n",capture_output=True,text=True,timeout=10)
        assert p.returncode == 2 and "unbox of empty Box" in p.stderr, p
    old = job.file("shadow.ez","struct Box<T>:\n    v: T\nprint Box(3).v\n")
    assert b"unique_ptr" not in subprocess.check_output([job.ezc,"emit",old,"--release"])
    print(f"PASS {len(bad)} diagnostics, recursive ownership, 256 lists and 250000-node teardown")


if __name__ == "__main__":
    job = Job()
    try:
        check(job)
    finally:
        job.temp.cleanup()
