"""Static callbacks, monomorphization, literal const arguments and no captures."""
import random
import re
import subprocess
from test_jobs import Job, ROOT

EX = ROOT / "examples/functions"

MODULE = """fn _square(x: int) -> int:
    return x*x

fn inc(x: int) -> int:
    return x+1

fn invoke(f: fn(int) -> int, value: int) -> int:
    return f(value)

fn from_module(x: int) -> int:
    return invoke(_square,x)
"""

POSITIVE = """fn same<U>(x: U) -> U:
    return x

fn apply_pair<A,B>(f: fn(A) -> B, x: A) -> B:
    return f(x)

fn zero<T>(f: fn() -> T) -> T:
    return f()

fn forward<const N: int>(n: int) -> int:
    return twice(shift[N],n)

fn lift<const N: int>(x: int) -> int:
    return twice(lambda(y: int) -> int: y+N,x)

fn make<const N: int>(x: int) -> int:
    a: int[N] = x
    return sum(a)

fn bound<const K: int>() -> int:
    return K

fn changed(a: mut int[]) -> void:
    a[0] += 1

fn visit(f: fn(mut int[]) -> void, a: mut int[]) -> void:
    f(a)

fn inspect(f: fn(int[]) -> int, a: int[]) -> int:
    return f(a)

fn first<T>(p: Pair<T,int>) -> T:
    return p.first

func: fn(int) -> int = same
print twice(same,43), twice[int](same[int],9), func(8)
print zero(lambda() -> bool: true)
print apply_pair(lambda(z: int) -> bool: z>3,4)
print apply_pair(first[bool],Pair(true,9))
print from_module(5), invoke(plus_one,2), twice(plus_one,1)
print forward[-2](9), lift[5](2), make[0](88), make[3](4)
print bound[-9223372036854775808](), bound[9223372036854775807]()
v: int[2] = 8
visit(changed,v)
visit(lambda(a: mut int[]) -> void: changed(a),v)
print inspect(lambda(a: int[]) -> int: sum(a),v)
if true:
    add: fn(int,int) -> int = lambda(a: int,b: int) -> int: a+b
    print reduce(v,0,add)
read cases: int
repeat cases:
    read u, w: int
    print repeat_step(shift[-3],u,w), repeat_step(shift[04],u,w), twice[int](same,u)
"""

EXPECTED = """15
120
1
10
4
81
43 9 8
1
1
1
25 3 3
5 12 0 12
-9223372036854775808 9223372036854775807
18
18
"""

BASE = """fn accepts(f: fn(int) -> int) -> int:
    return 42

fn id(x: int) -> int:
    return x

fn scale<const N: int>(x: int) -> int:
    return N*x
"""


def reject(job):
    invalid = [
        ("fn wrong(x: bool) -> int:\n    return 2\nprint accepts(wrong)", "expects"),
        ("fn wrong(x: int) -> bool:\n    return true\nprint accepts(wrong)", "expects"),
        ("fn wrong(x: int,y: int) -> int:\n    return x\nprint accepts(wrong)", "expects"),
        ("print accepts(3)", "static function"),
        ("print accepts(id(3))", "static function"),
        ("x = 3\nprint accepts(x)", "named ez function"),
        ("print accepts(unknown)", "named ez function"),
        ("k = 3\nprint accepts(lambda(x: int) -> int: x+k)", "unknown variable"),
        ("print accepts(lambda(x: int) -> int: true)", "expected int"),
        ("print accepts(lambda(x: bool) -> int: 4)", "expects"),
        ("print lambda(x: int) -> int: x", "static function type"),
        ("f: fn(bool) -> int = id", "expects"),
        ("f: fn(int) -> int = id\nf = 0", "cannot shadow"),
        ("f = 0\nf: fn(int) -> int = id", "duplicate static"),
        ("f: fn(int) -> void = lambda(x: int) -> void: x", "effect call"),
        ("f: fn(int) -> int = id\nprint f", "runtime value"),
        ("f: fn(int) -> int = id\nprint f(true)", "expected"),
        ("if true:\n    f: fn(int) -> int = id\nprint f(0)", "unknown function"),
        ("fn bad(f: fn(int) -> int, f: int) -> int:\n    return f", "duplicate"),
        ("fn bad(x: int) -> int:\n    return accepts(lambda(y: int) -> int: x+y)", "unknown variable"),
        ("fn refs(f: fn(mut int[]) -> void) -> int:\n    return 7\nfn nop(a: int[]) -> void:\n    assert true\nprint refs(nop)", "expects"),
        ("print scale(3)", "cannot infer"),
        ("print scale[int](3)", "integer literal"),
        ("k = 4\nprint scale[k](3)", "integer literal"),
        ("print scale[9223372036854775808](1)", "outside int64"),
        ("print scale[-9223372036854775809](1)", "outside int64"),
        ("fn g<T>(x: int) -> int:\n    return x\nprint g[2](3)", "const int"),
        ("fn g<const K: int>() -> int:\n    K = 1\n    return K\nprint g[2]()", "cannot shadow"),
        ("fn g<const K: int>() -> int:\n    return sum(K for K in 1..=2)\nprint g[2]()", "cannot shadow"),
    ]
    for text, message in invalid:
        path = job.file("invalid.ez", BASE+"\n"+text+"\n")
        p = subprocess.run([job.ezc, "check", path], capture_output=True, text=True, timeout=12)
        assert p.returncode == 1 and re.search(r"ez:\d+:\d+:", p.stderr) and message in p.stderr, (text, p)
    return len(invalid)


def main(job):
    nbad = reject(job)
    job.file("callbacks.ez", MODULE)
    body = "from callbacks import inc as plus_one, invoke, from_module\n"
    for file in ("fold.ez", "compose.ez"):
        body += (EX/file).read_text(encoding="utf8")+"\n"
    source = job.file("program.ez", body+POSITIVE)
    # The scalar IR interpreter has no container representation. Keep the
    # generic Pair projection in both native targets, and exercise its scalar
    # counterpart in the interpreter with the same result and callback shape.
    scalar = job.file("scalar.ez", body+POSITIVE.replace(
        "apply_pair(first[bool],Pair(true,9))", "apply_pair(same[bool],true)"))
    rng = random.Random(18234)
    values = [(rng.randint(-10000, 10000), rng.randrange(11)) for _ in range(256)]
    data = str(len(values))+"\n"+"".join(f"{u} {w}\n" for u, w in values)
    want = EXPECTED+"".join(f"{u-6*w} {u+8*w} {u}\n" for u, w in values)
    ref = job.path/"reference.exe"
    subprocess.run([job.cxx, "-std=c++20", "-O0", ROOT/"tests/reference.cpp", "-o", ref],
                   check=True, timeout=180)
    for profile in ("--debug", "--release"):
        cpp = subprocess.check_output([job.ezc, "emit", source, profile, "--opt"], timeout=20)
        assert not any(s in cpp for s in [b"std::function", b"std::bind", b"$fn", b"$lambda"])
        exe = job.path/"example.exe"
        subprocess.run([job.cxx, "-std=c++20", "-O2", job.file("submission.cpp", cpp),
                        "-o", exe], check=True, timeout=120)
        for cmd in ([exe], [ref, scalar, profile]):
            out = subprocess.check_output(cmd, input=data, text=True, timeout=20)
            assert out == want, (cmd, out[:220], want[:220])

    # Equal literal values share a static target, including a zero-padded spelling.
    cache = job.file("cache.ez", BASE+"print scale[002](3),scale[2](4),scale[3](1)\n")
    text = subprocess.check_output([job.ezc, "emit", cache, "--release"], text=True)
    assert len(set(re.findall(r"ez_fn\d+", text))) == 2, text
    print(f"PASS static functions, {nbad} negatives, 256 generated calls, both profiles and IR")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
