"""Nominal coordinate identity, frozen runtime bounds and explicit conversions."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile


PREFIX = """domain row = 1..=3
domain col = 1..=3
a: int[row] = 0
b: int[col] = 0
"""

# The ranges deliberately agree. Shape equality must not erase role identity.
REJECT = [
    "raw = 2\nprint a[raw]",
    "for r in row:\n    print a[r+1]",
    "for c in col:\n    print a[c]",
    "for c in indices(b):\n    a[c] = 1",
    "for r in indices(a):\n    b[r] += 1",
    "print a[index(col, 2)]",
    "print min(index(row,1), index(col,2))",
    "print index(row, index(col,1))",
    "i = index(row, 1)\ni = index(col, 1)",
    "i = index(row, 1)\ni += 1",
    "i = index(row, 1)\nprint i == index(col, 1)",
    "for r in row:\n    domain row = 1..=3\n    b: int[row] = 1\n    print b[r]",
    "for r in row:\n    r += 1",
    "for r in row:\n    for r in col:\n        print a[r]",
    "for r in row:\n    print a[r]\nprint a[r]",
    "print a[index(row, true)]",
]

PROGRAM = """read n, raw, key: int
domain row = 1..=n
domain weight = -2..<1
n = 99
a: int[row] = 0
other: int[row] = 0
dp: int[weight] = 0
step = 0
for r in row:
    step += 1
    a[r] = step * step
for r in indices(a):
    other[r] = a[r] + 1
step = 0
for w in weight:
    step += 1
    dp[w] = 10 * step
value = dp[index(weight, key)]
if len(a) > 0:
    value += other[index(row, raw)]
print lo(a), end(a), len(a), sum(other), value, n
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    ezc = args.ezc.resolve()
    checks = 0
    with tempfile.TemporaryDirectory(prefix="ez-domain-") as tmp:
        src = Path(tmp) / "domain.ez"
        cpp = Path(tmp) / "domain.cpp"
        exe = Path(tmp) / ("domain.exe" if os.name == "nt" else "domain")
        for tail in REJECT:
            src.write_text(PREFIX + tail + "\n", encoding="ascii")
            r = subprocess.run([ezc, "check", src], capture_output=True, timeout=20)
            line = len((PREFIX + tail).splitlines())
            if r.returncode != 1 or not re.match(fr"ez:{line}:[1-9][0-9]*: ".encode(), r.stderr):
                raise AssertionError((tail, r.returncode, r.stderr))
        src.write_text(PROGRAM, encoding="ascii")
        for profile in ("--debug", "--release"):
            subprocess.run([ezc, "emit", src, profile, "--opt", "-o", cpp], check=True, timeout=20)
            subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], check=True, timeout=90)
            for n, raw, key in [(0, 1, -2), (1, 1, 0), (4, 1, -1), (4, 4, -2),
                                (3, 0, 0), (3, 4, 0), (3, 2, -3), (3, 2, 1)]:
                data = f"{n} {raw} {key}\n"
                r = subprocess.run([exe], input=data, text=True, capture_output=True, timeout=10)
                if -2 <= key < 1 and (n == 0 or 1 <= raw <= n):
                    total = sum(i*i + 1 for i in range(1, n+1))
                    value = (key+3)*10 + (raw*raw + 1 if n else 0)
                    expected = (0, f"1 {n+1} {n} {total} {value} 99\n")
                else:
                    expected = (2, "")
                if (r.returncode, r.stdout) != expected:
                    raise AssertionError((profile, data, expected, r.returncode, r.stdout, r.stderr))
                checks += 1
    print(f"PASS: {len(REJECT)} nominal domain rejections and {checks} native coordinate checks")


if __name__ == "__main__":
    main()
