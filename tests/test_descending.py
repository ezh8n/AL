"""Guard selection, instrumented counts and semantics of descending array loops."""
from itertools import product
import os
import subprocess

from test_jobs import Job, ROOT


LOOP = """read i, w, x: int
a: int[4] = 1
while i >= w:
    a[i] = a[i-w] + x
    i -= 1
print i, a[2]
"""

# The first store reads b[i] and the second updates a future source b[i-w].
# For w=0 the second store must see the first write in the same iteration.
PROGRAM = """read count: int
repeat count:
    read i, w, k, l, r, p, q: int
    read a: int[l..<r]
    read b: int[p..<q]
    while i >= w:
        a[i] = b[i] + a[i-w]*k
        b[i-w] += a[i]-1
        i -= 1
    print i
    for j in indices(a):
        print a[j]
    for j in indices(b):
        print b[j]
"""


def selection(job):
    def emit(source, *flags):
        path = job.file("loop.ez", source)
        return subprocess.check_output([job.ezc, "emit", path, *flags], text=True, timeout=20)

    guard = ".lo == 0 && "
    for opts in ((), ("--opt",)):
        body = emit(PROGRAM, "--release", *opts)
        assert body.count(guard) == 2 and body.count(".hi") >= 2
        assert ".at(" in body and ".v[" in body  # fallback and direct accesses
        assert guard not in emit(PROGRAM, "--debug", *opts)
        assert guard not in emit(PROGRAM, "--trace", *opts)
    assert guard in emit(LOOP, "--release")
    assert guard in emit(LOOP.replace("a[i] =", "maximize a[i],"), "--release")

    for old, new in (
        ("i >= w", "i > w"), ("i >= w", "i >= i"), ("i >= w", "i >= 0"),
        ("i -= 1", "i -= 2"), ("i -= 1", "i -= x"), ("i -= 1", "w -= 1"),
        ("i -= 1", "i -= 1\n    x += 1"), ("i -= 1", "w += 1\n    i -= 1"),
        ("i -= 1", "i += x\n    i -= 1"), ("i -= 1", "break\n    i -= 1"),
        ("a[i] =", "a[i+1] ="), ("a[i-w]", "a[i-x]"), ("a[i-w]", "a[w-i]"),
        ("a[i-w]", "a[i-w+1]"), ("a[i-w]", "a[a[i]]"), ("a[i-w]", "abs(a[i-w])"),
    ):
        assert guard not in emit(LOOP.replace(old, new), "--release"), (old, new)
    called = "fn identity(x: int) -> int:\n    return x\n" + LOOP.replace("+ x", "+ identity(x)")
    assert guard not in emit(called, "--release")
    vector = LOOP.replace("a: int[4] = 1", "a = vector()\nrepeat 4:\n    push_back(a, 1)")
    assert guard not in emit(vector, "--release")
    matrix = LOOP.replace("int[4]", "int[4,1]")
    for idx in ("i", "i-w", "2"):
        matrix = matrix.replace(f"a[{idx}]", f"a[{idx},0]")
    assert guard not in emit(matrix, "--release")

    # Three iterations, two accesses each, one final observation and four tests.
    profile = job.invoke("OK", "profile", job.file("profile.ez", LOOP), data=b"2 0 3\n")
    actual = {m["name"]: m["actual"] for m in profile["profile"]["metrics"]}
    assert profile["stdout"].split() == ["-1", "4"]
    assert (actual["iterations"], actual["array_accesses"], actual["comparisons"]) == (3, 7, 4), actual


def fixture(i, w, k, a, b, l=0, p=0):
    return " ".join(map(str, (i, w, k, l, l+len(a), p, p+len(b), *a, *b))) + "\n"


def successful():
    # Every pair of arrays over {-1,0,1} up to length three, including skipped
    # loops, zero offset, overlapping writes and distinct source/destination data.
    for n in range(4):
        for values in product((-1, 0, 1), repeat=2*n):
            for weight in range(n+2):
                yield n-1, weight, -2, values[:n], values[n:], 0, 0
    # Valid fallback executions with a negative weight or nonzero array origins.
    yield 1, -1, 3, (2, 4, 3, -1), (2, 1, 5, 7), -1, -1
    yield 2, 1, 1, (1, 2, 3, 4), (5, 6, 7, 8, 9), -1, -2
    yield 1, 0, -1, (8, 2, 3), (5, 9, 4), -1, 0
    yield 0, 1, 0, (), (), 1, 2
    yield -2, -1, 0, (), (), -3, -1


def compare(job):
    src = job.file("input.ez", PROGRAM)
    cpp = job.file("native.cpp", subprocess.check_output(
        [job.ezc, "emit", src, "--release", "--opt"], timeout=20))
    suffix = ".exe" if os.name == "nt" else ""
    native = job.path / ("native" + suffix)
    ref = job.path / ("reference" + suffix)
    for source, exe, opt in ((ROOT / "tests/reference.cpp", ref, "-O0"), (cpp, native, "-O2")):
        subprocess.run([job.cxx, "-std=c++20", opt, source, "-o", exe], check=True, timeout=180)

    commands = ([ref, src, "--release"], [native])
    batch, expected = [], []
    for i, w, k, a, b, l, p in successful():
        batch.append(fixture(i, w, k, a, b, l, p))
        x, y = list(a), list(b)
        for j in range(i, w-1, -1):
            x[j-l] = y[j-p] + x[j-w-l]*k
            y[j-w-p] += x[j-l]-1
        expected.extend((min(i, w-1), *x, *y))
    data = str(len(batch)) + "\n" + "".join(batch)
    want = "".join(f"{x}\n" for x in expected)
    for cmd in commands:
        result = subprocess.run(cmd, input=data, text=True, capture_output=True, timeout=45)
        assert result.returncode == 0 and result.stdout == want, (cmd, result.stderr)

    # Release uses a common arithmetic diagnostic. Keep index failures distinct
    # and check the original source line, including a later store overflowing.
    high = 2**63-1
    low = -2**63
    errors = (
        (fixture(0, 0, 1, (), (0,)), 7, "index"),
        (fixture(1, 1, 1, (0, 1), (0,)), 7, "index"),
        (fixture(0, -1, 1, (1,), (0,)), 7, "index"),
        (fixture(1, 1, 1, (7,), (0, 1), 1), 7, "index"),
        (fixture(1, 1, 1, (0, 1), (1,), 0, 1), 8, "index"),
        (fixture(0, low, 1, (1,), (0,)), 7, "overflow"),
        (fixture(0, 0, 2, (high,), (0,)), 7, "overflow"),
        (fixture(0, 0, 1, (high,), (1,)), 7, "overflow"),
        (fixture(0, 0, 1, (low,), (0,)), 8, "overflow"),
        (fixture(0, 0, 1, (0,), (high,)), 8, "overflow"),
        (fixture(0, 0, 2, (high,), (0, 0), 0, -1), 7, "overflow"),
    )
    for raw, line, kind in errors:
        for cmd in commands:
            r = subprocess.run(cmd, input="1\n"+raw, text=True, capture_output=True, timeout=10)
            reason = "arithmetic" if kind == "overflow" and cmd[0] == native else kind
            assert r.returncode == 2 and r.stdout == "", (cmd, raw, r)
            assert f"line {line}:" in r.stderr and reason in r.stderr, (cmd, raw, r.stderr)
    print(f"PASS: descending guards, profile, {len(batch)} IR/native/Python cases and {len(errors)} faults")


if __name__ == "__main__":
    job = Job()
    try:
        selection(job)
        compare(job)
    finally:
        job.temp.cleanup()
