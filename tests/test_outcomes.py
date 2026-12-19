"""Nested Optional/Result payloads, ownership, constructor tags and checked access."""
import random
import subprocess
from test_jobs import Job, ROOT

OPS = """struct Entry<T>:
    next: Optional<T>
    data: Result<T,int>

fn flag(ok: bool, x: int) -> Result<int,int>:
    if ok:
        return Ok[int,int](x)
    return Err[int,int](-x)

fn probe(counter: mut int[], v: int) -> int:
    counter[0] += 1
    return v

fn extract<T>(v: Optional<T>, fallback: T) -> T:
    return unwrap_or(v,fallback)

fn transform<T,U>(v: Optional<T>, f: fn(T) -> U) -> Optional<U>:
    if is_none(v):
        return None[U]()
    return Some(f(unwrap(v)))

absent: Optional<int>
yes = Some(9)
print is_some(yes), is_none(absent), is_some(absent), is_none(yes)
print extract(yes,0),extract(absent,-4),unwrap(Optional[int](17)),is_none(Optional[int]())
print unwrap(transform(yes,lambda(x: int) -> bool: x > 5))
print is_none(transform(absent,lambda(x: int) -> bool: false))
nested = Some(None[bool]())
print is_some(nested),is_none(unwrap(nested))
entry = Entry(Some(7),Err[int,int](41))
print unwrap(entry.next),unwrap_err(entry.data)
r: Result<int,int> = Ok[int,int](88)
print is_ok(r),is_err(r),unwrap(r)
r = Err[int,int](88)
print is_ok(r),is_err(r),unwrap_err(r)
v2: Vector<Optional<int>>
push_back(v2,Some(7))
push_back(v2,None[int]())
v2[0] = None[int]()
print is_none(v2[0]), unwrap_or(v2[1],11)
cell = Some(Vector[int](2,7))
other = clone(unwrap(cell))
other[0] = 10
print unwrap(cell)[0],other[0]
print len(unwrap(Some(Vector[int](3,1))))
boxes: Map<int,Result<Optional<int>,int>>
put(boxes,4,Ok[Optional[int],int](Some(73)))
put(boxes,5,Err[Optional[int],int](81))
print unwrap(unwrap(boxes[4])),unwrap_err(boxes[5])
print is_none(unwrap(Ok[Optional[string],string](None[string]())))
print unwrap_or(Err[int,string]("bad"),54),unwrap_or(Ok[int,string](16),99)
counter: int[1] = 0
print unwrap_or(Some(probe(counter,2)),probe(counter,7)), counter[0]
print unwrap(Some[i32](i32(17)))
read cases: int
repeat cases:
    read x, y: int
    state = flag(y >= 0,x)
    item: Optional<int>
    if is_ok(state):
        item = Some(unwrap(state))
    else:
        write unwrap_err(state)," "
    print is_some(item),unwrap_or(item,y),unwrap_or(state,y)
read code: int
if code == 1:
    print unwrap(absent)
if code == 2:
    print unwrap(Err[int,int](1))
if code == 3:
    print unwrap_err(Ok[int,int](1))
if code == 4:
    print unwrap(unwrap(Some(None[string]())))
if code == 5:
    print unwrap_or(Some(3),9/(code-5))
"""

EXPECTED = """21 -1
zero divisor
42
21
1 1 0 0
9 -4 17 1
1
1
1 1
7 41
1 0 88
0 1 88
1 11
7 10
3
73 81
1
54 16
2 2
17
"""


def main(job):
    for source, reason in (
        ("print Some()", "constructor"),
        ("print None()", "explicit element"),
        ("print None[int](3)", "constructor"),
        ("print Some[bool](9)", "expected bool"),
        ("x: Optional<int> = Some(true)", "expected Optional<int>"),
        ("print is_ok(Some(1))", "unsupported operation"),
        ("print is_some(Err[int,string](\"e\"))", "unsupported operation"),
        ("print unwrap_err(Some(4))", "unsupported operation"),
        ("print unwrap_or(Some(3),false)", "expected int"),
        ("print len(None[int]())", "unsupported operation"),
        ("x: Result<int,int>", "construct a Result"),
        ("print Ok[int](1)", "success and error"),
        ("print Err[bool,int](false)", "expected int"),
        ("print None[Slice[int]]()", "borrowed slice"),
        ("v: Vector<int>\nx = Some(v)", "clone"),
        ("x = Some(Vector[int]())\ny = unwrap(x)", "clone"),
        ("x = Some(Vector[int]())\ny = unwrap_or(x,Vector[int]())", "owned payload"),
        ("x = Some(Vector[int]())\npush_back(unwrap(x),1)", "writable"),
        ("x = Some(3)\nprint x[0]", "indexing"),
        ("x = Some(3)\nprint x.value", "unknown struct field"),
        ("x = Ok[int,int](4)\nprint unwrap(x,3)", "expects 1"),
    ):
        p = subprocess.run([job.ezc, "check", job.file("bad.ez", source)],
                           capture_output=True, text=True, timeout=12)
        assert p.returncode == 1 and "ez:" in p.stderr and reason in p.stderr, (source, p)
    rng = random.Random(31573)
    values = [(rng.randint(-2048, 2048), rng.randint(-8, 8)) for _ in range(256)]
    data = str(len(values))+"\n"+"".join(f"{x} {y}\n" for x, y in values)
    want = EXPECTED+"".join(f"1 {x} {x}\n" if y >= 0 else f"{-x} 0 {y} {y}\n" for x, y in values)
    example = (ROOT/"examples/functions/outcomes.ez").read_text(encoding="utf8")
    path = job.file("outcomes.ez", example+"\n"+OPS)
    for mode in ("--debug", "--release"):
        raw = subprocess.check_output([job.ezc, "emit", path, mode, "--opt"], timeout=20)
        assert b"#include <optional>" in raw and b"#include <variant>" in raw
        exe = job.path/"outcomes.exe"
        subprocess.run([job.cxx, "-std=c++20", "-O2", job.file("export.cpp", raw),
                        "-o", exe], check=True, timeout=140)
        arithmetic = "division" if mode == "--debug" else "invalid arithmetic"
        for code, reason in enumerate(("", "unwrap of None", "unwrap of Err", "unwrap_err of Ok",
                                        "unwrap of None", arithmetic)):
            p = subprocess.run([exe], input=data+str(code)+"\n", capture_output=True,
                               text=True, timeout=10)
            assert p.returncode == (2 if code else 0) and reason in p.stderr, (code, p.stderr)
            assert p.stdout == want, (mode, code, p.stdout[:220], want[:220])
    print("PASS Optional and Result, 21 negatives, 256 generated cases, 5 faults per profile")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
