"""Compare unoptimized AL IR and native AL2CPP against independent expectations."""
import argparse
import math
import os
from pathlib import Path
import random
import subprocess
import tempfile


# One fixture keeps native compilation to one invocation per profile. The
# interpreter and native path share the frontend, so Python supplies a third
# result computed directly from the inputs, including exact output layout.
SOURCE = """fn even(n: int) -> bool:
    if n == 0:
        return true
    return odd(n-1)

fn odd(n: int) -> bool:
    if n == 0:
        return false
    return even(n-1)

fn fib(n: int) -> int:
    if n <= 1:
        return n
    return fib(n-1) + fib(n-2)

fn triangular(n: int) -> int:
    p: int[0..=n] = 0
    for i in 1..=n:
        p[i] = p[i-1] + i
        if i == n:
            return p[i]
    return 0

fn choose(flag: bool, x: int, y: int) -> int:
    if flag:
        return x
    else:
        return y

fn quotient(x: int) -> int:
    return 5 / x

fn magnitude(x: int) -> int:
    return abs(x)

read mode: int
if mode == 0:
    read n, a, b: int
    read t: int[-2..<n-2]
    assert len(t) == n
    print n, even(n), fib(n), triangular(n), choose(odd(n), a, b)
    print lo(t), end(t), sum(t), gcd(a, b), abs(a), a/3, a%3
    if n > 0:
        print min(t), max(t)
        for j in indices(t):
            t[j] += j
        t[-2] *= -2
        t[-2] /= 3
        t[-2] %= 7
        maximize t[-2], -3
        minimize t[-2], 4
        print t[-2], sum(t)
    else:
        print len(t)
    k = 0
    total = 0
    while k < n:
        k += 1
        if k == 2:
            continue
        if k == 5:
            break
        total += k
    z = n
    repeat z:
        z -= 1
    if true:
        total: int = total + 1
        print total
    print total, z, not false, false and quotient(0) == 0, true or t[end(t)] == 0
if mode == 1:
    read x, y: int
    print x + y
if mode == 2:
    read x: int
    print quotient(x)
if mode == 3:
    read x: int
    v: int[-1..=1] = 9
    print v[x]
if mode == 4:
    assert false
    print 4
if mode == 5:
    read x: int
    print choose(true, quotient(x), magnitude(-9223372036854775808))
if mode == 6:
    read x: int
    q: int[0..=x] = 1
    print len(q)
if mode == 7:
    read x, y: int
    print x % y
if mode == 8:
    read x: int
    print x * x
"""


def trunc(x, divisor):
    return abs(x) // divisor * (-1 if x < 0 else 1)


def expected(a, b, values):
    n = len(values)
    fib, nxt = 0, 1
    for _ in range(n):
        fib, nxt = nxt, fib + nxt
    lines = [
        [n, int(n % 2 == 0), fib, n*(n+1)//2, a if n % 2 else b],
        [-2, n-2, sum(values), math.gcd(a, b), abs(a), trunc(a, 3), a-trunc(a, 3)*3],
    ]
    if n:
        lines.append([min(values), max(values)])
        x = trunc(-2*(values[0]-2), 3)
        first = min(4, max(-3, x-trunc(x, 7)*7))
        rest = sum(i+v for i, v in enumerate(values[1:], -1))
        lines.append([first, first+rest])
    else:
        lines.append([0])
    total = sum(i for i in (1, 3, 4) if i <= n)
    lines.extend([[total+1], [total, 0, 1, 0, 1]])
    return "".join(" ".join(map(str, row)) + "\n" for row in lines)


def fixtures(debug):
    rng = random.Random(20261219)
    for n in range(13):
        a, b = (rng.randint(-300, 300) for _ in range(2))
        values = [rng.randint(-1000, 1000) for _ in range(n)]
        data = " ".join(map(str, [0, n, a, b, *values])) + "\n"
        yield data, 0, expected(a, b, values)
    low, high = -(2**63), 2**63-1
    yield f"1 {low} +0007", 0, f"{low+7}\n"
    yield "2 -2", 0, "-2\n"
    yield "3 -1", 0, "9\n"
    yield "4", 2 if debug else 0, "" if debug else "4\n"
    yield "6 -1", 0, "0\n"
    for data in ("1 12z 3", f"1 {high} 1", "2 0", "3 -2", "3 2", "5 0", "5 1",
                 f"6 {high}", "6 -2", f"7 {low} -1", "7 9 0", f"8 {high}"):
        yield data, 2, ""


def check(cmd, profile, data, code, text):
    proc = subprocess.run(cmd, input=data, text=True, capture_output=True, timeout=10)
    if (proc.returncode, proc.stdout) != (code, text):
        raise AssertionError((cmd, profile, data, code, text, proc.returncode, proc.stdout, proc.stderr))
    # Both argument expressions can fail. Establish which was evaluated
    # first with the source location, independent of the diagnostic wording.
    if profile == "--debug" and data in ("5 0", "5 1"):
        statement = "    return 5 / x" if data == "5 0" else "    return abs(x)"
        line = SOURCE.splitlines().index(statement) + 1
        if f"line {line}:" not in proc.stderr:
            raise AssertionError((cmd, data, line, proc.stderr))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    suffix = ".exe" if os.name == "nt" else ""
    cxx = [args.cxx, "-std=c++20", "-O2", "-Wall", "-Wextra"]
    cases = 0
    with tempfile.TemporaryDirectory(prefix="al-differential-") as tmp:
        root = Path(tmp)
        ref = root / ("reference" + suffix)
        driver = Path(__file__).resolve().with_name("reference.cpp")
        subprocess.run([*cxx, driver, "-o", ref], check=True, timeout=120)
        src = root / "input.al"
        src.write_text(SOURCE, encoding="ascii")
        for profile in ("--debug", "--release"):
            cpp = root / "generated.cpp"
            exe = root / (profile[2:] + suffix)
            subprocess.run([args.alc.resolve(), "emit", src, profile, "--opt", "-o", cpp],
                           check=True, timeout=20)
            subprocess.run([*cxx, cpp, "-o", exe], check=True, timeout=120)
            for data, code, text in fixtures(profile == "--debug"):
                check([ref, src, profile], profile, data, code, text)
                check([exe], profile, data, code, text)
                cases += 1
    print(f"PASS: {cases} IR / AL2CPP / Python comparisons (Debug and Release)")


if __name__ == "__main__":
    main()
