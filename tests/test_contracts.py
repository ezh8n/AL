"""Exercise compiled loop edges and finite algebra laws, not a model of the emitter."""
import json
import subprocess
from test_jobs import Job, ROOT

SUITE = """fn early(x: int) -> int:
    while true:
        ensures outer, x == 1, x
        repeat 2:
            ensures inner, x >= 0, x
            return x
    return -1
fn unused(x: int) -> int:
    contract never, false
    return x
fn right(a: int, b: int) -> int:
    return a
fn left(a: int, b: int) -> int:
    return b
fn plus(a: int, b: int) -> int:
    return a + b
fn merge(a: int, b: int) -> int:
    if a == 0:
        return b
    if b == 0:
        return a
    return 0
fn maximum(a: int, b: int) -> int:
    return max(a, b)
read mode: int
contract known, 2 * 3 == 6
contract positive, mode >= 0, mode
i = 0
while i < 3:
    invariant range_ok, i <= 3 and i >= 0, i
    decreases progress, 3 - i
    ensures exit_ok, i == 3 or mode == 3, i
    if mode == 1:
        i = -1
        continue
    if mode == 2:
        continue
    if mode == 3 or mode == 4:
        break
    i += 1
while false:
    invariant entry, mode != 5
    ensures empty, true
    print 123
if mode == 6:
    print early(0)
if mode == 7:
    print early(-1)
print early(1)
read a: int[1..=3]
if mode == 8:
    sorted order, a
if mode == 9:
    nonnegative edges, a
if mode == 10:
    monotone predicate, a
if mode == 11:
    read src: int[2]
    read dst: int[2]
    topological dag, src, dst, a
if mode == 12:
    monoid no_left, right, 0, a
if mode == 13:
    monoid no_right, left, 0, a
if mode == 14:
    monoid not_closed, plus, 0, a
if mode == 15:
    monoid assoc, merge, 0, a
if mode == 16:
    monoid largest, maximum, 0, a
if mode == 17:
    for j in 0..<3:
        invariant for_start, j <= 3
        decreases for_progress, 3 - j
        ensures for_stop, j == 3
        continue
if mode == 18:
    repeat 1:
        decreases negative, -1
        print 0
if mode == 19:
    contract lazy, true, 1 / 0
"""


def main(j):
    src = j.file("contracts.ez", SUITE)

    def inspect(path):
        data = subprocess.check_output([j.ezc, "check", path, "--contracts"], timeout=20)
        return {c["id"]: c for c in json.loads(data)["contracts"]}

    static = inspect(src)
    assert static["known"]["static_status"] == "proven"
    assert static["positive"]["static_status"] == "unknown"
    assert all(c["status"] == "not_run" and c["checks"] == 0 for c in static.values())
    spec = "problem:\n    n: int in 1..<9\n"
    for store, proof in (("", "proven"), ("if n == 2:\n    n = 10\n", "unknown")):
        st = inspect(j.file("input.ez", spec + store + "contract size_ok, 1 <= n and n <= 8\n"))
        assert st["size_ok"]["static_status"] == proof, st
    invalid = [
        ("contract flag, 2", "expected bool"),
        ("contract a, true\ncontract a, true", "duplicate contract"),
        ("while true:\n    break\n    invariant p, true", "beginning of a loop"),
        ("if true:\n    ensures p, true", "beginning of a loop"),
        ("decreases p, 1", "beginning of a loop"),
        ("repeat 1:\n    decreases p, true", "expected int"),
        ("a: int[2,3] = 0\nsorted s, a", "one-dimensional"),
        ("nonnegative e, true", "int array"),
        ("topological edges, 1", "3 expressions"),
        ("monoid laws, unknown, 0, 1", "merge function"),
        ("contract bad, true, 1,2,3,4,5,6,7,8,9", "eight witness"),
        ("extern cpp fn f() -> bool\ncontract p, f()", "local variable"),
        ("extern cpp fn f() -> int\nfn op(a: int, b: int) -> int:\n    return f()\n"
         "read a: int[1]\nmonoid m, op, 0, a", "external code"),
    ]
    for text, cause in invalid:
        p = subprocess.run([j.ezc, "check", j.file("bad.ez", text)], capture_output=True, timeout=15)
        assert p.returncode == 1 and cause.encode() in p.stderr, (text, p.stderr)
    for args in (["emit", src, "--release", "--trace"], ["export", src, "--trace"],
                 ["check", src, "--contracts", "--release"]):
        assert subprocess.run([j.ezc, *args], capture_output=True, timeout=15).returncode == 1

    # Compile once, run each branch, then independently cross-check the CLI's
    # decoding of both a successful and a failed diagnostic.
    cpp = j.path / "test.cpp"
    exe = j.path / "test.exe"
    subprocess.run([j.ezc, "emit", src, "--trace", "--opt", "-o", cpp], check=True, timeout=15)
    subprocess.run([j.cxx, "-std=c++20", "-O2", cpp, "-o", exe], check=True, timeout=150)
    log = j.path / "record.txt"
    attempts = 0

    def run(data, failure=None, cause=None):
        nonlocal attempts
        attempts += 1
        p = subprocess.run([exe, log.name, "0"], cwd=j.path, input=(data + "\n").encode(),
                           capture_output=True, timeout=5)
        lines = log.read_text().splitlines()
        assert lines[-1] == ("X" if failure else "F"), (data, lines[-1], p.stderr)
        evidence = {r[1]: r for r in map(str.split, lines) if r[0] == "C"}
        assert set(static) == set(evidence)
        assert evidence["never"][7:9] == ["not_run", "0"]
        if failure:
            assert p.returncode == 2 and evidence[failure][7] == "failed", (data, evidence)
            c = static[failure]
            loc = f"ez:{c['line']}:{c['column']}: contract {failure} "
            assert loc.encode() in p.stderr and (not cause or cause.encode() in p.stderr), p.stderr
        else:
            assert p.returncode == 0 and p.stdout.split() == [b"1"], p.stderr
        return evidence

    ok = run("0 0 1 2")
    assert [ok[n][8] for n in ("range_ok", "progress", "exit_ok", "entry", "empty", "inner", "outer")] == [
        "4", "4", "1", "1", "1", "1", "1"]
    assert run("3 0 1 2")["exit_ok"][8] == "1"
    counts = run("17 0 1 2")
    assert [counts[n][8] for n in ("for_start", "for_progress", "for_stop")] == ["4", "4", "1"]
    run("19 0 1 2")
    for data in ("8 -3 -3 1", "9 0 1 2", "10 0 1 1", "11 0 1 2 1 2 2 3"):
        run(data)
    assert run("16 0 1 2")["largest"][6:9] == ["finite", "passed", "44"]
    for data, failed, cause in (
        ("-1", "positive", None), ("1", "range_ok", None), ("2", "progress", "decreasing"),
        ("4", "exit_ok", None), ("5", "entry", None), ("6", "outer", None), ("7", "inner", None),
        ("8 0 2 1", "order", "descending"), ("9 0 -1 1", "edges", "negative"),
        ("10 0 1 0", "predicate", "descending"), ("10 0 2 2", "predicate", "binary"),
        ("11 0 1 2 1 2 2 1", "dag", "topological"), ("11 0 1 2 1 2 2 4", "dag", "outside"),
        ("12 0 1 2", "no_left", "left identity"), ("13 0 1 2", "no_right", "right identity"),
        ("14 0 1 2", "not_closed", "closure"), ("15 0 1 2", "assoc", "associativity"),
        ("16 1 2 3", "largest", "identity outside"), ("18 0 1 2", "negative", "nonnegative"),
    ):
        run(data, failed, cause)
    j.invoke("RE", "run", src, "--debug", data=b"-1")
    result = j.invoke("OK", "run", src, "--release", data=b"-1 0 1 2")
    assert result["stdout"].split() == ["1"]
    traces = j.invoke("RE", "trace", src, data=b"2")["trace"]
    check = next(c for c in traces["contracts"] if c["id"] == "progress")
    assert check["values"] == [3, 3] and check["checks"] == 2
    for sample, data, expected in (
        ("binary_search", b"5 0 0 1 1 1", "2"),
        ("monoid", b"3 0 1 2", "2"),
    ):
        r = j.invoke("OK", "trace", ROOT / f"examples/m6/{sample}.ez", data=data)
        assert r["stdout"].strip() == expected
    print(f"PASS: {attempts} native contract paths, {len(invalid)} diagnostics, static bounds and evidence")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
