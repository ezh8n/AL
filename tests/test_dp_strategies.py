"""Check DP decisions, observable values and proof failures on the native backend."""
import json
import subprocess
from test_dp_reference import LIS, inputs, source
from test_jobs import Job, ROOT


def main(j):
    def selected(code, expected, flags=()):
        path = j.file("case.ez", code)
        output = subprocess.check_output([j.ezc, "check", path, "--explain", *flags])
        d, = json.loads(output)["dp"]
        assert d["selected"] == expected and d["reason"], (d, code)
        return path

    data, answers, n = inputs()
    # Both fallback and actual tails process signed, nonzero origins.
    for strategy in ("reference", "auto", "tails"):
        witness = strategy == "reference"
        text = source("tails" if witness else strategy)
        if not witness:
            text = text.replace(" choice pred", "").replace(", pred[i]", "")
        src = selected(text, "reference" if witness else "tails")
        got = j.invoke("OK", "run", src, "--opt", "--time-ms", "20000", data=data)
        expected = answers if witness else [v.split()[0] for v in answers]
        assert got["stdout"].splitlines() == expected
    for other in (LIS.replace("< a[i]", "<= a[i]"), LIS.replace("+ 1", "+ 2"),
                  LIS.replace("default 1", "default 0"), LIS.replace("max(", "min("),
                  LIS.replace("a[i]", "a[0]"), LIS.replace("d[j]", "a[j]")):
        selected("read a: int[3]\n" + other + " using tails", "reference")
    prefix = """problem:
    r: int in 0..=20
    c: int in 0..=20
"""
    body = "dp g[i: r, j: c] = j then max(g[i-1,j],g[i-1,(j+1)%c])+1 using rolling\n"
    ending = """if r > 0:
    for k in 0..<c:
        print g[r-1,k]
"""
    for suffix in ("print g[0,0]", "track old, 0, g[0,0]", "print sum(g)",
                   "if false:\n    print g[0,1]", "r += 1\nprint g[r-1,0]",
                   "contract test, g[0,0] == 0", "repeat 1:\n    x = len(g)"):
        selected(prefix + body + suffix, "reference")
    selected("read r,c: int\n" + body + ending, "reference")
    selected(prefix.replace("20", "9223372036854775807") + body + ending, "reference")
    for method in ("rolling", "reference", "auto"):
        code = prefix + body.replace("rolling", method) + ending
        pick = "reference" if method == "reference" else "rolling"
        src = selected(code, pick)
        binary = j.path / (method + ".exe")
        j.invoke("OK", "build", src, "-o", binary)
        for r in range(9):
            for c in range(9):
                # At most r-1 right moves around a ring from k.
                expected = [str(r-1 + min(c-1, k+r-1)) for k in range(c) if r]
                got = subprocess.check_output([binary], input=f"{r} {c}".encode(), timeout=10)
                assert got.decode().splitlines() == expected
        report = j.invoke("OK", "profile", src, data=b"12 7")["profile"]
        assert report["dp"][0]["selected"] == pick
        cells = next(m for m in report["metrics"] if m["name"] == "array_cells")
        assert cells["actual"] == (84 if pick == "reference" else 14)
        assert cells["upper"] == (400 if pick == "reference" else 40)

    # Observe reconstructed values and contracts with the same source positions.
    lis = (ROOT / "examples/m8/lis.ez").read_text(encoding="utf8")
    seen = []
    for method in ("tails", "reference"):
        src = j.file("trace.ez", lis.replace("using tails", "using " + method) +
                     "\ncontract answer, best == 4\n")
        r = j.invoke("OK", "trace", src, data=b"7 3 1 2 2 5 4 6")
        assert r["stdout"].strip() == "4"
        seen.append([e["after"] for e in r["trace"]["events"] if e["kind"] == "observe"])
    assert seen[0] == seen[1] == [1, 1, 2, 2, 3, 3, 4]
    for step in ("g[i-1,j]+1", "g[i-1,j+1]"):
        errors = []
        for method in ("rolling", "reference"):
            src = selected("dp g[i: 3, j: 1] = 9223372036854775807 then " + step + " using " + method +
                           "\nprint g[2,0]", method)
            errors.append(j.invoke("RE", "run", src, "--debug")["stderr"])
        assert errors[0] == errors[1] and "line 1" in errors[0], errors
    print(f"PASS: {n} arrays x 3 decisions, 81 table sizes x 3 strategies, failures, evidence and liveness")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
