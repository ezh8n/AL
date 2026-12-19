"""Reproduce release byte counts and local BOJ-shaped probes, without network access."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("gcd", "kadane", "multi_case", "negative_domain", "prefix", "sum")
PROBES = {
    "prefix": ("11659", [
        ("4 4\n2 7 1 8\n1 1\n4 4\n1 4\n2 3\n", [2, 8, 18, 8]),
        ("1 1\n1000\n1 1\n", [1000]),
    ]),
    "kadane": ("1912", [
        ("3\n-4 -2 -7\n", [-2]),
        ("1\n-1000\n", [-1000]),
        ("5\n-1 3 -2 5 -10\n", [6]),
    ]),
}


def run(*args, data=b""):
    proc = subprocess.run(args, capture_output=True, input=data, timeout=90)
    if proc.returncode != 0:
        raise RuntimeError((args, proc.returncode, proc.stderr))
    return proc.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alc", type=Path, required=True)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    alc = args.alc.resolve()
    print(run(alc, "--version").decode().strip())
    with (ROOT / "benchmarks/corpus.csv").open(encoding="utf-8", newline="") as handle:
        problems = {(r["platform"], r["id"]): r for r in csv.DictReader(handle)}
    total = 0
    with tempfile.TemporaryDirectory(prefix="al-pilot-") as tmp:
        for name in EXAMPLES:
            src = ROOT / "examples" / (name + ".al")
            cpp = Path(tmp) / (name + ".cpp")
            run(alc, "emit", src, "--release", "-o", cpp)
            size = cpp.stat().st_size
            total += size
            print(f"{name}.cpp {size} bytes")
            if name not in PROBES:
                continue
            problem_id, probes = PROBES[name]
            if problems["BOJ", problem_id]["checker"] != "tokens":
                raise ValueError(f"unexpected checker for BOJ {problem_id}")
            exe = cpp.with_suffix(".exe" if os.name == "nt" else "")
            run(args.cxx, "-std=c++20", "-O2", cpp, "-o", exe)
            for raw, expected in probes:
                actual = run(exe, data=raw.encode("ascii")).split()
                if actual != [str(x).encode("ascii") for x in expected]:
                    raise AssertionError((problem_id, raw, actual, expected))
            print(f"BOJ {problem_id}: PASS {len(probes)} local probes")
    print(f"Total {total} bytes (generated source only)")


if __name__ == "__main__":
    main()
