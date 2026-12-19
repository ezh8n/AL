"""Collected/deduplicated sequences, paired binders and streaming scalar folds."""
import itertools
import json
import os
import random
import subprocess

from test_jobs import Job, ROOT


SCALAR = """read cases: int
repeat cases:
    read n: int
    read a: int[-2..<n-2]
    i = 17
    x = 23
    print sum(i*x for (i,x) in a where x > 0)
    print count((i,x) in a where i == x)
    print any((i,x) in a where x < i), all((i,x) in a where x >= i)
    print sum(sum(i+y for (j,y) in a where j < i) for (i,x) in a)
    print i,x
"""

COLLECTIONS = """read cases: int
repeat cases:
    read n: int
    read a: int[-2..<n-2]
    v = collect(x*x for x in a where x != 0)
    u = distinct(x*x for x in a where x != 0)
    ordered = keys(u)
    print len(v),len(u)
    for k in indices(v):
        print v[k]
    for k in indices(ordered):
        print ordered[k]
    print sum(i*x for (i,x) in v)
    print sum(x for x in ordered)
    positions = collect(i for (i,x) in slice(a,-2,n-2) where x == 0)
    print len(positions)
    for k in indices(positions):
        print positions[k]
"""

FIXED = """fn squares(a: Slice<int>) -> Vector<int>:
    return collect(x*x for x in a)
fn count(x: int) -> int:
    return x + 1
fn collect(x: int) -> int:
    return x + 2

domain Row = 1..=3
a: int[Row] = 5
print sum(a[i]+x for (i,x) in a)
print count(2), collect(2)
x = collect(i for i in -3..=3 where i != 0)
y = squares(slice(x,2,5))
print len(y),y[0],y[1],y[2]
print sum(i*v for (i,v) in slice(x,2,5))
s = distinct(12/v for v in -2..=2 where v != 0)
print len(s),contains(s,6),contains(s,0)
insert(s,0)
print len(s)
z = collect(i for i in indices(x))
x[0] = 37
push_back(z,100)
print z[0],z[6]
d: Deque<int>
push_back(d,-2)
push_front(d,7)
print sum(v for v in d)
b = Array[int](3,9)
print sum(v for v in b)
read t: string
print sum(i*c for (i,c) in t)
print count((i,c) in t where c == 65)
print len(collect(v for v in 4..<4)),len(distinct(1/0 for v in 4..<5 where false))
"""

FIXED_EXPECTED = b"30 3 4 3 1 1 4 9 4 1 0 5 0 100 5 27 196 2 0 0"


def cases():
    inputs = [a for n in range(5) for a in itertools.product((-2, 0, 1, 2), repeat=n)]
    rng = random.Random(10273)
    for _ in range(80):
        inputs.append(tuple(rng.randint(-40, 40) for _ in range(rng.randrange(1, 65))))
    raw, scalar, owned = [str(len(inputs))], [], []
    for a in inputs:
        pairs = list(enumerate(a, -2))
        raw.append(" ".join(map(str, (len(a), *a))))
        scalar += [
            sum(i*x for i, x in pairs if x > 0),
            sum(i == x for i, x in pairs),
            int(any(x < i for i, x in pairs)),
            int(all(x >= i for i, x in pairs)),
            sum(i+y for i, _ in pairs for j, y in pairs if j < i), 17, 23,
        ]
        v = [x*x for x in a if x]
        keys = sorted(set(v))
        positions = [i for i, x in pairs if x == 0]
        owned += [len(v), len(keys), *v, *keys, sum(i*x for i, x in enumerate(v)),
                  sum(keys), len(positions), *positions]
    return len(inputs), ("\n".join(raw)+"\n").encode(), scalar, owned


def main(job):
    exe = job.path / ("case.exe" if os.name == "nt" else "case")
    ref = job.path / ("reference.exe" if os.name == "nt" else "reference")

    def build(src, mode):
        path = job.file("fixture.ez", src)
        code = subprocess.check_output([job.ezc, "export", path, "--target", "cpp", "--"+mode, "--opt"])
        cpp = job.file("output.cpp", code)
        flag = "-O2" if mode == "release" else "-O0"
        subprocess.run([job.cxx, "-std=c++20", flag, cpp, "-o", exe], check=True, timeout=180)
        return path, code

    def output(cmd, raw):
        return subprocess.check_output(cmd, input=raw, timeout=30).split()

    subprocess.run([job.cxx, "-std=c++20", "-O0", ROOT/"tests/reference.cpp", "-o", ref],
                   check=True, timeout=180)
    total, data, scalar, owned = cases()
    for mode in ("debug", "release"):
        source, code = build(SCALAR, mode)
        assert b"push_back(" not in code and b".insert(" not in code
        for command in ([exe], [ref, source, "--"+mode]):
            assert list(map(int, output(command, data))) == scalar
        source, code = build(COLLECTIONS, mode)
        assert b"std::vector<" in code and b"std::set<" in code
        assert list(map(int, output([exe], data))) == owned
        cost = json.loads(subprocess.check_output([job.ezc, "analyze", source, "--json"]))
        assert (cost["time"], cost["extra_space"]) == ("UNKNOWN", "UNKNOWN")
        build(FIXED, mode)
        assert output([exe], b"ABA\n") == FIXED_EXPECTED.split()

    for i, text in enumerate((
        "print len(collect(false for i in 1..=2))",
        "print len(distinct(i for i in 1..=3 where i))",
        "v = collect(i for (i,x) in 0..<5)",
        "a: int[2] = 0\nv = collect(i for (i,x) in indices(a))",
        "a: int[2] = 0\nv = collect(x for (x,x) in a)",
        "a: int[2] = 0\nv = collect(x for (i,x) in a)\nprint i",
        "a: int[2] = 0\nv = collect(x for (i,x) in a)\nprint x",
        "a = Vector[bool]()\nv = collect(x for x in a)",
        "v = collect(x for x in collect(i for i in 0..<5))",
        "v = distinct(x for x in 0..<5)\nprint v[0]",
        "a: int[1,2] = 0\nv = collect(x for x in a)",
        "struct Vector<T>:\n    x: T\n\nv = collect(i for i in 1..=3)",
        "struct Set<T>:\n    x: T\n\nv = distinct(i for i in 1..=3)",
        "domain A = 0..<3\ndomain B = 0..<3\na: int[A] = 1\nb: int[B] = 2\nv = collect(b[i] for (i,x) in a)",
    )):
        r = subprocess.run([job.ezc, "check", job.file("reject.ez", text+"\n")], capture_output=True)
        assert r.returncode == 1 and b"ez:" in r.stderr, (i, r.stderr)
    for src in (
        "v = collect(1/i for i in 0..<2)",
        "v = distinct(i+9223372036854775807 for i in 1..=1)",
        "a = Vector[int](2,1)\nv = collect(x for x in slice(a,0,3))",
    ):
        job.invoke("RE", "run", job.file("runtime.ez", src+"\n"))
    example = ROOT/"examples/m10/sequences.ez"
    r = job.invoke("OK", "run", example, data=b"6 3 -1 3 0 4 3\n")
    assert r["stdout"].split() == ["4", "2", "50", "3", "4"]
    prof = job.invoke("OK", "profile", job.file("cost.ez", """a: int[4] = 1
v = collect(i+x for (i,x) in a where i < 2)
print len(v)
"""))
    metrics = {m["name"]: m["actual"] for m in prof["profile"]["metrics"]}
    assert (metrics["iterations"], metrics["array_accesses"], metrics["integer_ops"]) == (4, 4, 2)
    print("PASS", total, "sequences per profile, native materialization, IR scalars, domains, costs and faults")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
