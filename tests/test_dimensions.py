"""Check row-major arrays, axis identity, shape limits and schema agreement."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


PREFIX = """domain row = 1..=2
domain col = 1..=2
g: int[row, col] = 0
a: int[2, 3] = 0
"""
REJECT = [
    "print a[0]",
    "print a[0,1,2]",
    "print a[false,0]",
    "print lo(a)",
    "print end(a)",
    "for i in indices(a):\n    print i",
    "for r in row:\n    for c in col:\n        print g[c,r]",
    "for r in row:\n    g[r,r] = 1",
    "for c in col:\n    g[1,c] += 2",
]

PROGRAM = """fn nested(n: int) -> int:
    cube: int[2, -1..=0, 3] = 0
    cube[0,-1,0] = n
    if n > 0:
        cube[1,0,2] = nested(n-1)
    return sum(cube)

fn first(x: int) -> int:
    return 1 / x
fn second(x: int) -> int:
    return 2 / x

read mode: int
domain row = 1..=2
domain col = -1..=1
if mode == 0:
    read a: int[2, -2..<1]
    g: int[row,col] = 0
    for r in row:
        for c in col:
            g[r,c] = a[r-1,c-1]
    a[1,-2] += a[0,0]
    print len(a), sum(a), min(a), max(a)
    print a[0,-2], a[0,-1], a[0,0], a[1,-2], a[1,-1], a[1,0]
    print sum(g), g[index(row,2),index(col,-1)], nested(4)
if mode == 1:
    read i, j: int
    a: int[2, -2..<1] = 7
    print a[i,j]
if mode == 2:
    read n, m, k: int
    a: int[n,m,k] = 3
    print len(a), sum(a)
if mode == 3:
    read hi: int
    a: int[2, 0..=hi] = 4
    print len(a)
if mode == 4:
    read x, y: int
    a: int[2, 3] = 1
    print a[first(x),second(y)]
if mode == 5:
    read a: int[2, -1..=0, 3]
    print a[0,-1,2], a[0,0,0], a[1,-1,1], a[1,0,2]
"""

SCHEMA = """problem:
    n: int in 0..=3
    m: int in 0..=4
    a: int[n,m]
    each(a) in -4..=4
print len(a), sum(a)
"""


def check_schema(ezc, src):
    # Generate and reparse a batch including empty axes and a non-square grid.
    src.write_text(SCHEMA, encoding="ascii")
    data = subprocess.check_output([ezc, "generate", src, "--count", "64",
                                    "--boundary", "--seed", "31"], timeout=20)
    stats = subprocess.check_output([ezc, "validate", src, "--count", "64", "--stats"],
                                    input=data, timeout=20)
    rows, report = data.splitlines(), stats.splitlines()
    if len(rows) != 64 or len(report) != 64:
        raise AssertionError((len(rows), len(report)))
    shapes = set()
    for row, line in zip(rows, report):
        n, m, *cells = map(int, row.split())
        shapes.add((n, m))
        if not (0 <= n <= 3 and 0 <= m <= 4 and len(cells) == n*m and
                all(-4 <= x <= 4 for x in cells)):
            raise AssertionError(row)
        s = json.loads(line)
        if (s["tokens"], s["array_elements"], s["array_bytes"]) != (2+n*m, n*m, 8*n*m):
            raise AssertionError((row, s))
    if not {(0, 0), (3, 4)} <= shapes:
        raise AssertionError(shapes)


def cases():
    for values in ([3, 8, -2, 5, 9, -10], [-2, -5, -3, -4, -6, -1]):
        a = list(values)
        a[3] += a[2]
        expected = (f"6 {sum(a)} {min(a)} {max(a)}\n" + " ".join(map(str, a)) +
                    f"\n{sum(values)} {values[3]} 10\n")
        yield "0 " + " ".join(map(str, values)), expected
    yield "1 0 -2", "7\n"
    yield "1 1 0", "7\n"
    # These two illegal columns flatten to valid offsets in a neighboring
    # row. A check of the final offset alone would accept both accesses.
    yield "1 0 1", None
    yield "1 1 -3", None
    yield "1 -1 -2", None
    yield "1 2 0", None
    yield "2 2 3 4", "24 72\n"
    yield "2 0 2 3", "0 0\n"
    yield "2 2 0 3", "0 0\n"
    yield "2 2 3 0", "0 0\n"
    yield f"2 {2**40} {2**40} 0", "0 0\n"
    yield "2 2 -1 0", None
    yield f"2 {2**32} {2**32} 1", None  # product 2**64
    yield f"2 {2**31} {2**30} 1", None  # byte count 2**64
    yield f"2 {2**44} {2**44} {2**44}", None
    yield "3 -1", "0\n"
    yield "3 -2", None
    yield f"3 {2**63-1}", None
    yield "4 0 0", None
    yield "4 1 0", None
    yield "5 " + " ".join(map(str, range(12))), "2 3 7 11\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    ezc = args.ezc.resolve()
    checks = 0
    with tempfile.TemporaryDirectory(prefix="ez-dimensions-") as tmp:
        src = Path(tmp) / "matrix.ez"
        cpp = Path(tmp) / "matrix.cpp"
        exe = Path(tmp) / ("matrix.exe" if os.name == "nt" else "matrix")
        check_schema(ezc, src)
        for tail in REJECT:
            src.write_text(PREFIX + tail + "\n", encoding="ascii")
            r = subprocess.run([ezc, "check", src], capture_output=True, timeout=20)
            if r.returncode != 1 or not re.match(rb"ez:[1-9][0-9]*:[1-9][0-9]*: ", r.stderr):
                raise AssertionError((tail, r.returncode, r.stderr))
        src.write_text(PROGRAM, encoding="ascii")
        for profile in ("--debug", "--release"):
            subprocess.run([ezc, "emit", src, profile, "--opt", "-o", cpp], check=True, timeout=20)
            subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], check=True, timeout=90)
            for data, output in cases():
                r = subprocess.run([exe], input=data, capture_output=True, text=True, timeout=10)
                expected = (2, "") if output is None else (0, output)
                if (r.returncode, r.stdout) != expected:
                    raise AssertionError((profile, data, expected, r.returncode, r.stdout, r.stderr))
                if profile == "--debug" and data.startswith("4 "):
                    number = 1 if data == "4 0 0" else 2
                    line = PROGRAM.splitlines().index(f"    return {number} / x") + 1
                    if f"line {line}:" not in r.stderr:
                        raise AssertionError(("axis evaluation order", data, line, r.stderr))
                checks += 1
    print(f"PASS: {len(REJECT)} axis rejections, {checks} native checks and 64 schema cases")


if __name__ == "__main__":
    main()
