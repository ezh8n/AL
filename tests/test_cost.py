"""Compare logical IR counts with independent, hand-counted successful runs."""
import subprocess
from test_jobs import Job, ROOT

EX = ROOT / "examples/m7"


def main(j):
    def profile(code, data=b"", *opts):
        src = j.file("case.ez", code) if isinstance(code, str) else code
        r = j.invoke("OK", "profile", src, *opts, data=data)
        p = r["profile"]
        assert p["version"] == 1 and p["assumptions"]
        assert r["builds"] == int("--static" not in opts)
        metrics = {m["name"]: (m["upper"], m["actual"]) for m in p["metrics"]}
        for upper, actual in metrics.values():
            assert actual is None or upper is None or actual <= upper, (code, metrics)
        return r["stdout"].splitlines(), metrics

    def exact(code, data, lines, expected, *opts):
        got, metrics = profile(code, data, *opts)
        assert got == lines, got
        assert expected.keys() <= metrics.keys()
        for k, v in metrics.items():
            assert v == expected.get(k, (0, 0)), (k, v, expected, metrics)

    exact(EX / "cost.ez", (EX / "cost.in").read_bytes(), ["10"], {
        "array_cells": (8, 6), "array_allocations": (1, 1), "iterations": (4, 2),
        "comparisons": (4, 2), "integer_ops": (8, 2), "array_accesses": (12, 4)})
    exact("""domain D = 1..=3
a: int[D, 2] = 0
for i in D:
    for j in 0..<2:
        a[i,j] += i * j
print sum(a)
""", b"", ["6"], {"array_cells": (6, 6), "array_allocations": (1, 1),
                  "iterations": (9, 9), "integer_ops": (12, 12), "array_accesses": (12, 12)})
    exact("""d: dsu[4]
f: fenwick[3]
s: segtree[2]
unite(d, 1, 2)
add(f, 0, 4)
set(s, 1, 5)
print size(d,2), same(d,1,2), find(d,0), query(s,0,2), query(f,0,2), prefix(f,1)
""", b"", ["2 1 0 5 4 4"], {"structure_allocations": (3, 3), "structure_points": (9, 9),
        **{k: (1, 1) for k in ("dsu_find", "dsu_size", "dsu_same", "dsu_unite", "fenwick_add",
                                 "fenwick_query", "fenwick_prefix", "segtree_set", "segtree_query")}})
    exact("""fn step(x: int) -> int:
    if x == 0:
        return 1
    return x + 1
read x: int
if x == 0 or step(x) < 0:
    print step(x)
else:
    print x * x * x
""", b"0", ["1"], {"integer_ops": (3, 0), "comparisons": (4, 2)})
    exact("print +1", b"", ["1"], {"integer_ops": (1, 1)})
    exact("print 2 + 3", b"", ["5"], {}, "--opt")
    exact("""x = 0
while x < 2:
    x += 1
print x
""", b"", ["2"], {"iterations": (None, 2), "integer_ops": (None, 2), "comparisons": (None, 3)})
    _, m = profile("""fn rec(n: int) -> int:
    if n == 0:
        return 1
    return rec(n-1) * n
print rec(3)""")
    assert m["integer_ops"] == (None, 6) and m["comparisons"] == (None, 4)
    _, m = profile("""problem:
    n: int in 1..=2
n += 10
repeat n:
    print n
""", b"", "--static", "--cxx", "missing-no-native-compiler")
    assert m["iterations"] == (None, None) and all(v[1] is None for v in m.values())
    _, m = profile("""repeat 5000000000:
    repeat 5000000000:
        print 1""", b"", "--static")
    assert m["iterations"][0] is None and m["integer_ops"][0] == 0
    _, m = profile("""repeat 0:
    while true:
        print 1""", b"", "--static")
    assert m["iterations"][0] == 0
    # Failed runs cannot leave partial evidence for a later process.
    r = j.invoke("RE", "profile", EX / "cost.ez", data=b"5")
    assert all(v["actual"] is None for v in r["profile"]["metrics"])
    j.invoke("TOOL_ERROR", "profile", j.file("raw.cpp", "int main(){}"))
    j.invoke("TOOL_ERROR", "profile", EX / "cost.ez", "--static", "--input", EX / "cost.in")

    code = """query = 9
answer = 4
query cf1167b 1, 1
query sphinx 0, 10, 2
answer sphinx query, answer, 5
answer cf1167b 4, 8, 15, 16, 23, 42
"""
    expected = ["? 1 1", "0 10 2", "9 4 5", "! 4 8 15 16 23 42"]
    exact(code, b"", expected, {"queries": (2, 2)})
    src = j.file("wire.ez", code)
    ref = j.path / "reference.exe"
    subprocess.run([j.cxx, "-std=c++20", ROOT / "tests/reference.cpp", "-o", ref], check=True)
    for mode in ("--debug", "--release"):
        assert subprocess.check_output([ref, src, mode]).decode().splitlines() == expected
        assert j.invoke("OK", "run", src, mode)["stdout"].splitlines() == expected
    for code in ("query cf1167b 1", "answer sphinx true, 2, 3", "query sphinx 0, 1, 2, 3",
                 "fn f(x: int) -> int:\n    query cf1167b 1, 1\n    return x"):
        j.invoke("CE", "profile", j.file("bad.ez", code), "--static")
    print("PASS: cost v1, independent counts, unknowns, profile erasure and IR wire syntax")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
