"""Check all six Release submissions against a manually audited dependency list."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile


# All six read integers and can fail. Arrays additionally need a constructor,
# vector, a size limit and allocation failure handling. Each list gives the
# rest of the actual transitive closure, including checks within reductions.
ROOTS = {
    "gcd": (False, "limits numeric", "gcd"),
    "kadane": (True, "algorithm", "at add"),
    "multi_case": (True, "algorithm", "amin amax"),
    "negative_domain": (True, "", "fit closed_end at sub neg mul sum add"),
    "prefix": (True, "", "fit closed_end at add sub"),
    "sum": (True, "", "fit closed_end sum add"),
}

EXTREMES = """read l, r: int
a: int[l..<r] = 0
for i in lo(a)..<end(a):
    a[i] = i - lo(a)
    for j in indices(a):
        if i == j:
            a[i] += 1
print len(a), sum(a)
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--alc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    alc = args.alc.resolve()
    examples = Path(__file__).resolve().parents[1] / "examples"
    for name, (array, includes, helpers) in ROOTS.items():
        source = examples / (name + ".al")
        code = subprocess.check_output([alc, "emit", source, "--release"], timeout=20)
        assert code == subprocess.check_output([alc, "export", source, "--target", "cpp"], timeout=20)
        text = code.decode("ascii")
        assert "assertion failed" not in text and "debug" not in text and "trace" not in text, name
        headers = {"cstdint", "cstdlib", "iostream", *includes.split()}
        if array:
            headers.update(["vector", "limits", "exception"])
        assert set(re.findall(r"#include <(\w+)>", text)) == headers, name
        assert ("struct Arr {" in text) == array, name
        actual = re.findall(r"(?:inline (?:void|I)|I&) (\w+)\(", text)
        assert sorted(actual) == sorted(["read", "die", *helpers.split()]), (name, actual)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "limits.al"
        src.write_text(EXTREMES, encoding="ascii")
        cpp = src.with_suffix(".cpp")
        exe = src.with_suffix(".exe" if os.name == "nt" else "")
        lo, hi = -(2**63), 2**63-1
        for profile in ("--release", "--debug"):
            subprocess.run([alc, "emit", src, profile, "-o", cpp], timeout=20, check=True)
            code = cpp.read_bytes()
            assert (b"I& at(" in code) == (profile == "--debug")
            assert b"if ((" not in code
            subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], timeout=90, check=True)
            for a, b in ((lo, lo+3), (hi-3, hi), (-2, 1), (lo, lo), (hi, hi)):
                output = subprocess.check_output([exe], input=f"{a} {b}", text=True, timeout=10)
                assert output == ("0 0\n" if a == b else "3 6\n"), (profile, a, b, output)
    print("PASS: 6 exact Release dependency sets and 10 nested extreme-domain executions")


if __name__ == "__main__":
    main()
