"""Exhaustive tiny domain, strict schema consumption and IR/native agreement."""
import argparse
import itertools
import json
import os
from pathlib import Path
import subprocess
import tempfile
import test_dimensions as dimensions

ROOT = Path(__file__).resolve().parents[1]
INVALID = [
    ("n: int in 3..<3", "empty value"),
    ("n: int in 0..=-1", "empty value"),
    ("n: int in 0..=n", "cyclic"),
    ("n: int in 1..=m\n    m: int in 1..=n", "cyclic"),
    ("n: int in 0..=9\n    n: int in 1..=2", "duplicate"),
    ("a: int[-3]", "reversed"),
    ("a: int[0..=9223372036854775807]", "overflow"),
    ("a: int[3]\n    y: int in 0..=a", "scalar"),
    ("n: int in 1..=2\n    each(n) in 1..=2", "preceding array"),
    ("a: int[1]\n    each(a) in 0..=1\n    each(a) in 1..=2", "duplicate"),
    ("a: int[3]\n    each(a) in 0..=m\n    m: int in 0..=1", "forward"),
    ("n: int in 1..=1\n    memory = 0MiB", "positive"),
    ("a: int[1]\n    time = 2MiB", "unit"),
    ("a: int[1]\n    memory = 9223372036854775807GiB", "overflow"),
    ("n: int in 0..=3\n    time = 1ms\n    time = 2s", "duplicate"),
    ("n: int in 0..=3\nif true:\n    read x: int", "mix"),
    ("n: int in 0..=3\nproblem:\n    z: int in 1..=1", "once"),
    ("a: int[1]\n    each(a) in 1..=1/2", "unsupported"),
]


def run(cmd, raw="", code=0):
    r = subprocess.run(cmd, input=raw, capture_output=True, text=True, timeout=40)
    assert r.returncode == code, (cmd, raw[:100], r.returncode, r.stdout[:100], r.stderr)
    return r


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--alc", type=Path, required=True)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    alc = args.alc.resolve()
    src = ROOT / "examples/problem.al"
    valid = [(n, *a) for n in range(4) for a in itertools.product(range(-2, 3), repeat=n)]
    batch = "\n".join(" ".join(map(str, case)) for case in valid)
    stats = run([alc, "validate", src, "--count", str(len(valid)), "--stats"], batch).stdout.splitlines()
    assert len(valid) == len(stats) == 156
    for i, (case, row) in enumerate(zip(valid, stats), 1):
        n = case[0]
        assert json.loads(row) == dict(case=i, tokens=n+1, array_elements=n, array_bytes=8*n,
                                      time_ns=2000000000, memory_bytes=536870912)
    bad = ("", "-1", "4", "0 2", "1", "2 1 -3", "1 +", "1 1x", "1 9223372036854775808")
    for raw in bad:
        assert "case 1" in run([alc, "validate", src], raw, 1).stderr
    for flags in (["--count", "0"], ["--count", "-1"], ["--count", "2x"], ["-o", "ignored"]):
        run([alc, "validate", src, *flags], "0", 1)
    run([alc, "validate", ROOT/"examples/sum.al"], "0", 1)

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.al"
        for body, message in INVALID:
            path.write_text("problem:\n    " + body + "\n", encoding="ascii")
            err = run([alc, "check", path], code=1).stderr
            assert err.startswith("AL:") and message in err, (body, err)
        # A second rule depends on a scalar preceding the current field.
        path.write_text("""problem:
    n: int in -1..=3
    m: int in n..<n+2
    a: int[1..=n]
    each(a) in -m..=m
    b: int[2*(n+1)]
print sum(a), len(b), m
""", encoding="ascii")
        fixtures = [("0 0 8 7", "0 2 0\n"), ("+1 02 -2 7 8 9 1", "-2 4 2\n"),
                    ("1 1 2 1 2 3 4", ""), ("0 2 0 0", ""), ("-1 0", ""), ("0 0 0 0 1", ""),
                    ("1 1 0 7 8 9", ""), ("1 1 0 4 3 + 1", "")]
        for raw, want in fixtures:
            run([alc, "validate", path], raw, 0 if want else 1)
        suffix = ".exe" if os.name == "nt" else ""
        ref = Path(tmp) / ("ref" + suffix)
        native = Path(tmp) / ("native" + suffix)
        cpp = path.with_suffix(".cpp")
        cxx = [args.cxx, "-O2", "-std=c++20"]
        subprocess.run([*cxx, ROOT/"tests/reference.cpp", "-o", ref], check=True, timeout=180)
        for profile in ("--debug", "--release"):
            run([alc, "export", path, profile, "--opt", "-o", cpp])
            subprocess.run([*cxx, cpp, "-o", native], check=True, timeout=120)
            for raw, want in fixtures:
                for cmd in ([ref, path, profile], [native]):
                    assert run(cmd, raw, 0 if want else 2).stdout == want
        # Compare the logical-coordinate interpreter with the exact same
        # native/Python fixtures exercised by test_dimensions.py.
        path.write_text(dimensions.PROGRAM, encoding="ascii")
        grid = ROOT / "examples/grid.al"
        layouts = [("2 3 1 2 3 -1 -2 4", "6\n1\n7\n"), ("0 3", "0\n"),
                   ("3 0", "0\n0\n0\n0\n"), ("1 1 11", ""), ("1 1", "")]
        for profile in ("--debug", "--release"):
            for raw, answer in dimensions.cases():
                got = run([ref, path, profile], raw, 2 if answer is None else 0)
                assert got.stdout == (answer or ""), (raw, got.stdout, answer)
            run([alc, "export", grid, profile, "-o", cpp])
            subprocess.run([*cxx, cpp, "-o", native], check=True, timeout=120)
            for raw, answer in layouts:
                for cmd in ([ref, grid, profile], [native]):
                    assert run(cmd, raw, 0 if answer else 2).stdout == answer

        # A dynamically empty each-range must be checked before allocation.
        path.write_text("problem:\n    n: int in 0..=5\n    a: int[n]\n    each(a) in n..=0\n", encoding="ascii")
        code = run([alc, "emit", path]).stdout.split("int main(){")[1]
        assert code.rindex("al::Interval") < code.index("al::Arr")
        assert "empty value range" in run([alc, "validate", path], "5", 1).stderr
    print(f"PASS: 156 exhaustive cases, {len(INVALID)} schema rejections, 26 schema and 46 grid comparisons")


if __name__ == "__main__":
    main()
