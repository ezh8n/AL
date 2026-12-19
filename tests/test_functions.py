"""M1 scalar function calls, diagnostics and both native profiles."""
import argparse
import math
import os
from pathlib import Path
import subprocess
import tempfile


ERRORS = [
    ("return 7", 1, 1, "return outside"),
    ("fn f(x: int) -> int:\n    if x > 0:\n        return 1", 1, 4, "not all paths"),
    ("fn f() -> bool:\n    return 1", 2, 12, "expected bool"),
    ("fn f(n: int) -> int:\n    n = 1\n    return n", 2, 5, "mutable"),
    ("fn f(n: int, n: int) -> int:\n    return n", 1, 14, "duplicate"),
    ("fn f() -> int:\n    return 0\nfn f() -> int:\n    return 1", 3, 4, "duplicate function"),
    ("x = 1\nfn f() -> int:\n    return x", 3, 12, "unknown variable"),
    ("fn f() -> int:\n    read x: int\n    return x", 2, 5, "I/O"),
    ("fn f() -> int:\n    print 1\n    return 0", 2, 5, "I/O"),
    ("print f(0)\nfn f(x: bool) -> bool:\n    return x", 1, 9, "expected bool"),
    ("print f(0)\nfn f() -> int:\n    return 0", 1, 7, "expects 0"),
    ("if true:\n    fn g() -> int:\n        return 0", 2, 5, "top-level"),
    ("fn g() -> int:\n    repeat 5:\n        return 2", 1, 4, "not all paths"),
    ("fn g() -> int:\n    return missing()", 2, 12, "unknown function"),
    ("fn g() -> int:\n    return 1 + false", 2, 16, "expected int"),
    ("fn g() -> int:\n    return", 2, 11, "end of line"),
    ("fn g(x: int[2]) -> int:\n    return 1", 1, 12, "expected ')'"),
    ("fn g() -> int:\n    return 1\nprint g() + true", 3, 13, "expected int"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    ezc = args.ezc.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root / "main.ez"
        for case, line, column, msg in ERRORS:
            src.write_text(case, encoding="ascii")
            r = subprocess.run([ezc, "check", src], capture_output=True, timeout=20)
            err = r.stderr.decode()
            if r.returncode != 1 or not err.startswith(f"ez:{line}:{column}: ") or msg not in err:
                raise AssertionError((case, line, column, msg, err))
        demo = Path(__file__).resolve().parents[1] / "examples/recursion.ez"
        src.write_text(demo.read_text(encoding="ascii") + """
fn base() -> int:
    return 7
fn pick(ok: bool, yes: int, no: int) -> int:
    if ok:
        return yes
    else:
        return no
fn local(x: int) -> int:
    a: int[-2..=0] = x
    a[-1] += 1
    return sum(a)
fn = 1
return = 2
print base(), pick(odd(n), n, -1), local(n), fn + return
""", encoding="ascii")
        for profile in ("--debug", "--release"):
            cpp = root / "main.cpp"
            exe = root / ("main.exe" if os.name == "nt" else "main")
            subprocess.run([ezc, "emit", src, profile, "-o", cpp], check=True, timeout=20)
            subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], check=True, timeout=90)
            for n in (0, 1, 2, 5, 10, 19, 20):
                output = subprocess.check_output([exe], input=f"{n}\n".encode(), timeout=10)
                expected = [math.factorial(n), int(n % 2 == 0), 7, n if n % 2 else -1, 3*n+1, 3]
                if list(map(int, output.split())) != expected:
                    raise AssertionError((profile, n, output, expected))
    print(f"PASS: {len(ERRORS)} exact function diagnostics and 14 recursive executions")


if __name__ == "__main__":
    main()
