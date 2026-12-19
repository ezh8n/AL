"""Exhaustive small lazy trees with two successive updates and every possible query."""
from functools import reduce
from itertools import product
from operator import add, mul, xor
import os
import subprocess

from test_jobs import Job


def compose(old, new):
    # Encode the map x -> ax+b over Z/5 as 5a+b. Apply the older tag first.
    return (old//5*(new//5) % 5)*5 + (old%5*(new//5) + new%5) % 5


def affine(x, tag):
    return (x*(tag//5) + tag%5) % 5


# Name, three ez expressions, identity, three independent pointwise oracles, and tags.
OPS = [
    ("sum_add", "x+y", "x+n*d", "x+y", 0, add, add, add, [-2, 1]),
    ("max_add", "max(x,y)", "x+d", "x+y", -10**6, max, add, add, [-1, 2]),
    ("min_add", "min(x,y)", "x+d", "x+y", 10**6, min, add, add, [-1, 2]),
    ("assign", "x+y", "n*d", "y", 0, add, lambda x,d: d, lambda x,y: y, [0, -1]),
    ("multiply", "x+y", "x*d", "x*y", 0, add, mul, mul, [-2, 0]),
    ("xor", "bit_xor(x,y)", "bit_xor(x,d*(n%2))", "bit_xor(x,y)", 0, xor, xor, xor, [1, 2]),
    ("affine", "(x+y)%5", "(x*(d/5)+n*(d%5))%5", "(x/5*(y/5))%5*5 + (x%5*(y/5)+y%5)%5",
     0, lambda x,y: (x+y)%5, affine, compose, [7, 11]),
]
RANGES = [(l,r) for l in range(4) for r in range(l,4)]


def source(n, merge, action, composition, zero):
    head = f"""fn join{n}(x: int,y: int) -> int:
    return {merge}
fn transform{n}(x: int,d: int,n: int) -> int:
    return {action}
fn compose{n}(x: int,y: int) -> int:
    return {composition}
"""
    args = f"join{n},transform{n},compose{n}"
    body = f"""read cases{n}: int
repeat cases{n}:
    read lo0: int
    hi0 = lo0+3
    read a: int[lo0..<hi0]
    t: int[16] = 0
    z: int[16] = 0
    active: int[16] = 0
    total = lazy_init[join{n}](a,t,1,lo0,hi0)
    repeat 2:
        read l,r,d: int
        lazy_update[{args}](t,z,active,1,lo0,hi0,l,r,d)
    for p in lo0..=hi0:
        for q in p..=hi0:
            print lazy_query[{args}](t,z,active,1,lo0,hi0,p,q,{zero})
"""
    return head, body


def fixtures():
    for name, _, _, _, zero, join, apply, then, tags in OPS:
        values = [0,1,2] if name in ("xor", "affine") else [-1,0,2]
        # Check the finite witnesses separately from the implementation under test.
        for u in values:
            assert join(zero,u) == join(u,zero) == u
            for f,g in product(tags, repeat=2):
                assert apply(apply(u,f),g) == apply(u,then(f,g))
        for u,v,w in product(values, repeat=3):
            assert join(join(u,v),w) == join(u,join(v,w))
        for u,v,w in product(tags, repeat=3):
            assert then(then(u,v),w) == then(u,then(v,w))

        updates = [(l,r,x) for l,r in RANGES for x in tags]
        yield None, str(2*len(values)**3*len(updates)**2), ()
        for base,start,first,second in product([0,1], product(values,repeat=3), updates, updates):
            a = list(start)
            row = [base,*a]
            for l,r,x in (first,second):
                row.extend((base+l,base+r,x))
                a[l:r] = [apply(b,x) for b in a[l:r]]
            yield name, " ".join(map(str,row)), [reduce(join,a[i:j],zero) for i,j in RANGES]


def main(job):
    parts = [source(n,*op[1:5]) for n,op in enumerate(OPS)]
    src = job.file("actions.ez", "import ez.ds\n"+"".join(x for x,_ in parts)+"".join(y for _,y in parts))
    payload, expected = bytearray(), bytearray()
    cases = 0
    for name, row, answers in fixtures():
        payload.extend((row+"\n").encode())
        if name:
            cases += 1
            expected.extend(("".join(f"{v}\n" for v in answers)).encode())
    assert cases == 151200
    for mode, flag in (("debug", "-O0"), ("release", "-O2")):
        cpp = job.path/(mode+".cpp")
        exe = job.path/(mode+(".exe" if os.name == "nt" else ""))
        subprocess.run([job.ezc,"export",src,"--target","cpp","--"+mode,"-o",cpp],check=True,timeout=30)
        # Match the packaged Windows toolchain even without its DLL directory on PATH.
        link = ["-static"] if os.name == "nt" else []
        subprocess.run([job.cxx,"-std=c++20",flag,*link,cpp,"-o",exe],check=True,timeout=120)
        actual = subprocess.check_output([exe],input=bytes(payload),timeout=90).replace(b"\r\n",b"\n")
        if actual != expected:
            output = iter(actual.splitlines())
            for name, row, answers in fixtures():
                for query, want in zip(RANGES, answers):
                    got = next(output, None)
                    assert got == str(want).encode(), (mode, name, row, query, want, got)
            raise AssertionError((mode, "extra bytes or missing final newline"))
    print(f"PASS 7 lazy actions, {cases} cases, {cases*len(RANGES)} queries in each profile")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
