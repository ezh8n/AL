"""Check runtime selection, determinism and native behavior from a clean directory."""
import argparse
import math
from pathlib import Path
import os
import random
import shutil
import subprocess
import tempfile


def run(args, **kwargs):
    result = subprocess.run(args, capture_output=True, timeout=90, **kwargs)
    if result.returncode:
        raise AssertionError((args, result.returncode, result.stderr))
    return result.stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--alc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    alc = args.alc.resolve()
    with tempfile.TemporaryDirectory(prefix="al-export-") as tmp:
        root = Path(tmp)
        src, cpp = root / "task.al", root / "task.cpp"

        def emit(source, profile="--release"):
            src.write_text(source, encoding="ascii")
            run([alc, "emit", src, profile, "-o", cpp])
            return cpp.read_bytes()

        simple = emit("assert gcd(2, 3) == 1\nprint 7\n")
        assert simple == run([alc, "emit", src])
        assert b"#include <iostream>" in simple
        for absent in (b"<numeric>", b"gcd", b"assertion", b"debug", b"<vector>", b"__int128"):
            assert absent not in simple, absent
        src.write_text("assert 2\n", encoding="ascii")
        bad = subprocess.run([alc, "emit", src, "--release"], capture_output=True, timeout=20)
        assert bad.returncode == 1 and b"expected bool" in bad.stderr

        # Each of these roots needs a different subset of transitive helpers.
        tests = [
            ("print abs(3)\n", b"inline I sub", b"inline I add"),
            ("repeat 1:\n    print 1\n", b"using I", b"<vector>"),
            ("a: int[3] = 0\nprint sum(a)\n", b"inline I add", b"I& at("),
            ("for i in 0..=2:\n    print i\n", b"inline I fit", b"<vector>"),
            ("print max(2, 4)\n", b"<algorithm>", b"<numeric>"),
            ("print gcd(4, 8)\n", b"<numeric>", b"<algorithm>"),
            ("a: int[3] = 0\nassert a[0] == 0\n", b"<vector>", b"I& at("),
            ("print 3*4\n", b"inline I mul", b"integer overflow"),
        ]
        for source, required, absent in tests:
            data = emit(source)
            assert required in data and absent not in data, (source, data)
            # A combined program can mask a transitive dependency that is
            # missing when this is the only operation in the translation unit.
            run([args.cxx, "-std=c++20", "-fsyntax-only", cpp])

        program = """read a: int[-1..=1]
assert a[0] == a[0]
x = a[-1]
maximize x, a[0]
minimize x, a[1]
print lo(a), end(a), len(a), sum(a), min(a), max(a), x
print abs(a[1]), gcd(a[-1],a[0]), a[1]*2-3, a[1]/3, a[1]%3
print false and 1 / 0 == 1, true or 1 % 0 == 1
"""
        rng = random.Random(20261219)
        cases = []
        for _ in range(20):
            a, b, c = (rng.randint(-500, 500) for _ in range(3))
            q = abs(c) // 3 * (-1 if c < 0 else 1)
            expected = [-1, 2, 3, a+b+c, min(a,b,c), max(a,b,c), min(max(a,b),c),
                        abs(c), math.gcd(a,b), c*2-3, q, c-3*q, 0, 1]
            cases.append((f"{a} {b} {c}\n".encode(), expected))
        for profile in ("--release", "--debug"):
            data = emit(program, profile)
            assert data == emit(program, profile)
            assert str(root).encode() not in data
            for diagnostic in (b"assertion failed", b"index outside", b"division by zero"):
                assert (diagnostic in data) == (profile == "--debug"), diagnostic
            clean = root / profile
            clean.mkdir()
            shutil.copyfile(cpp, clean / "submission.cpp")
            exe = clean / ("solution.exe" if os.name == "nt" else "solution")
            run([args.cxx, "-std=c++20", "-O2", "submission.cpp", "-o", exe], cwd=clean)
            for raw, expected in cases:
                got = run([exe], cwd=clean, input=raw)
                assert list(map(int, got.split())) == expected, (profile, raw, got, expected)
    print("PASS: runtime selection, deterministic standalone build and 20 paired inputs")


if __name__ == "__main__":
    main()
