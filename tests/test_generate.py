"""Validate two 10,000-case batches independently and replay their seeds."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


COUNT = 10_000
LOW, HIGH = -(2**63), 2**63 - 1
PROBLEM = """problem:
    n: int in 0..=4
    a: int[1..=n]
    each(a) in -2..=2
    time = 2s
    memory = 512MiB
print sum(a)
"""


def run(cmd, data=b"", *, fail=False):
    result = subprocess.run(cmd, input=data, capture_output=True, timeout=60)
    if fail:
        if result.returncode <= 0 or not result.stderr:
            raise AssertionError((cmd, result.returncode, result.stderr[:500]))
    elif result.returncode != 0:
        raise AssertionError((cmd, result.returncode, result.stderr[:500]))
    return result.stdout


def rows_of(batch, count):
    rows = batch.splitlines()
    if len(rows) != count:
        raise AssertionError(("wrong case count", count, len(rows)))
    return [list(map(int, row.split())) for row in rows]


def check_batch(batch, report, boundary):
    rows = rows_of(batch, COUNT)
    stats = report.splitlines()
    if len(stats) != COUNT:
        raise AssertionError(("wrong stats count", len(stats)))
    if boundary:
        initial = [[0], [4, 2, 2, 2, 2], [0], [1, -1], [3, 1, 1, 1]]
        if rows[:5] != initial:
            raise AssertionError(("boundary schedule", rows[:5], initial))
    lengths, elements = set(), set()
    for case, (row, line) in enumerate(zip(rows, stats), 1):
        n, *a = row
        if not (0 <= n <= 4 and len(a) == n and all(-2 <= x <= 2 for x in a)):
            raise AssertionError(("invalid generated input", boundary, case, row))
        lengths.add(n)
        elements.update(a)
        actual = json.loads(line)
        expected = {
            "case": case, "tokens": n + 1, "array_elements": n,
            "array_bytes": n * 8, "time_ns": 2_000_000_000,
            "memory_bytes": 512 * 1024**2,
        }
        for key, value in expected.items():
            if type(actual.get(key)) is not int or actual[key] != value:
                raise AssertionError(("incorrect stats", case, key, actual, expected))
    # For 0..=4 the boundary schedule chooses 0, 4, 0, 1 or 3, never 2.
    expected_lengths = {0, 1, 3, 4} if boundary else set(range(5))
    if lengths != expected_lengths or elements != set(range(-2, 3)):
        raise AssertionError(("coverage", boundary, lengths, elements))


def dynamic_ranges(ezc, src):
    # A large partial product with a later empty axis is a valid empty grid.
    large = 2**40
    cases = [
        ("n: int in 0..=3\n    m: int in n+1..=n+3\n    a: int[n,m]\n    each(a) in n..=m", True),
        ("n: int in -4..=2\n    a: int[n]", True),
        (f"n: int in {large}..={large}\n    a: int[n,n,0]", True),
        ("n: int in 0..=2\n    a: int[0]\n    each(a) in n+1..=n", False),
        (f"n: int in {HIGH}..={HIGH}\n    a: int[n+1]", False),
        (f"n: int in {large}..={large}\n    a: int[n,n]", False),
    ]
    for index, (fields, valid) in enumerate(cases):
        src.write_text("problem:\n    " + fields + "\n", encoding="ascii")
        for mode in ([], ["--boundary"]):
            cmd = [ezc, "generate", src, "--count", "512", "--seed", str(2**64-1), *mode]
            if not valid:
                failed = subprocess.run(cmd, capture_output=True, timeout=60)
                assert failed.returncode == 1 and not failed.stdout
                assert b"64 attempts" in failed.stderr and b"case 1" in failed.stderr
                continue
            batch = run(cmd)
            run([ezc, "validate", src, "--count", "512"], batch)
            for row in rows_of(batch, 512):
                if index == 0:
                    n, m, *a = row
                    assert 0 <= n <= 3 and n < m <= n+3 and len(a) == n*m
                    assert all(n <= x <= m for x in a)
                elif index == 1:
                    assert 0 <= row[0] <= 2 and len(row) == row[0]+1
                else:
                    assert row == [large]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"),
                        help="accepted for the common test CLI; no native build required")
    ezc = parser.parse_args().ezc.resolve()
    with tempfile.TemporaryDirectory(prefix="ez-generate-") as tmp:
        src = Path(tmp) / "generator.ez"
        src.write_text(PROBLEM, encoding="ascii")
        generate = [ezc, "generate", src]
        validate = [ezc, "validate", src]
        for boundary in (False, True):
            args = ["--count", str(COUNT)] + (["--boundary"] if boundary else [])
            batch = run([*generate, "--seed", "42", *args])
            if batch != run([*generate, "--seed", "42", *args]):
                raise AssertionError(("seed replay changed bytes", boundary))
            if not boundary and batch == run([*generate, "--seed", "43", *args]):
                raise AssertionError("random generation ignored seed")
            # Consume the entire batch as one token stream, without line markers.
            flat = b" ".join(batch.split())
            command = [*validate, "--count", str(COUNT)]
            check_batch(batch, run([*command, "--stats"], flat), boundary)
            run(command, flat + b" 7", fail=True)
            run(command, flat.rsplit(b" ", 1)[0], fail=True)

        src.write_text(f"problem:\n    x: int in {LOW}..={HIGH}\nprint x\n", encoding="ascii")
        for flags in ([], ["--boundary"]):
            batch = run([*generate, "--seed", "42", "--count", "64", *flags])
            values = rows_of(batch, 64)
            if any(len(row) != 1 or not LOW <= row[0] <= HIGH for row in values):
                raise AssertionError(("out of int64", values))
            if flags and values[:5] != [[LOW], [HIGH], [0], [LOW+1], [HIGH-1]]:
                raise AssertionError(("extreme boundaries", values[:5]))
            if run([*validate, "--count", "64"], batch):
                raise AssertionError("validation without --stats should be silent")

        # These fields are valid, but their combined token count exceeds the
        # generation budget. A truncated or empty successful case is invalid.
        huge = PROBLEM.replace("0..=4", "1000000..=1000000")
        src.write_text(huge, encoding="ascii")
        run([ezc, "check", src])
        partial = run([*generate, "--seed", "42", "--count", "1"], fail=True)
        if partial:
            raise AssertionError("over-budget generation emitted a partial case")
        dynamic_ranges(ezc, src)
    print("PASS: 10,000 random + 10,000 boundary cases, replay, stats, int64, budget, 3,072 dynamic cases and 6 expected failures")


if __name__ == "__main__":
    main()
