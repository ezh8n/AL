"""Run input-dependent row schedules, including ties, changing oldest rows and error paths."""
import itertools
import json
import subprocess
from test_jobs import Job, ROOT


TABLES = """problem:
    h: int in 0..=12
    w: int in 0..=6
    k: int in 1..=8
    p: int in 1..<9
dp a[i: h, j: w] = j then max(max(a[i-1,j]+1,when(i>=k and j+1<w,a[i-k,j+1]+k+1,0)),when(i>=p and j>0,a[i-p,j-1]+p+2,0)) using MODE
dp b[i: h, j: w] = j then when(i<k,j+i,b[i-k,j]+b[i-k,(j+w-1)%w]+1) using MODE
dp c[i: h, j: w] = j then when(i<k or i<p,j+i,c[i-p,(j+c[i-k,j])%w]+i) using MODE
dp d[i: h, j: w] = j then when(i<k or i<4,j+i,d[i-k,j]+d[i-4,(j+w-1)%w]) using MODE
dp e[i: h, j: w] = j then when(i<k,j+i,e[i-k,j]+1) using MODE
if h>0:
    for col in 0..<w:
        print a[h-1,col], b[h-1,col], c[h-1,col], d[h-1,col], e[h-1,col]
"""

ERRORS = """problem:
    h: int in 1..=7
    k: int in 1..=9223372036854775807
    kind: int in 0..=3
dp t[i: h, j: 2] = 9223372036854775807 then when(kind==0,t[i-k,j],when(i<k,1,when(kind==1,t[i-k,j+1],t[i-k,j]+1))) using MODE
print t[h-1,0]
"""


def oracle(h, w, k, p):
    a, b, c, d, e = [], [], [], [], []
    for i in range(h):
        a.append([max(a[i-1][j]+1 if i else j,
                      a[i-k][j+1]+k+1 if i >= k and j+1 < w else 0,
                      a[i-p][j-1]+p+2 if i >= p and j else 0) for j in range(w)])
        b.append([j+i if i < k else b[i-k][j] + b[i-k][j-1] + 1 for j in range(w)])
        c.append([j+i if i < max(p,k) else c[i-p][(j+c[i-k][j]) % w]+i for j in range(w)])
        d.append([j+i if i < max(4,k) else d[i-k][j]+d[i-4][j-1] for j in range(w)])
        e.append([j+i if i < k else e[i-k][j]+1 for j in range(w)])
    return [s[-1][j] for j in range(w) if h for s in (a,b,c,d,e)]


def test(job):
    def plans(text, *flags):
        cmd = [job.ezc, "check", job.file("shape.ez", text), "--explain", *flags]
        return json.loads(subprocess.check_output(cmd, timeout=30))["dp"]

    def selected(text, *flags):
        plan, = plans(text, *flags)
        assert plan["reason"], plan
        return plan["selected"]

    source = (ROOT/"examples/functions/dynamic_dp.ez").read_text(encoding="utf8")
    def resources(path, *flags):
        cmd = [job.ezc, "plan", path, "--json", *flags]
        return json.loads(subprocess.check_output(cmd, timeout=30))["resources"]

    example = ROOT/"examples/functions/dynamic_dp.ez"
    auto, full = resources(example), resources(example, "--strategy", "reference")
    for result in (auto, full):
        assert result["worst"] == "O(N*M)" and result["iterations"]["upper"] == 10001000
        assert result["array_cells"]["upper"] == 10000000
    assert auto["extra_space"] == "O(M*K + M*Q)"
    assert full["extra_space"] == "O(N*M)"
    assert resources(ROOT/"examples/functions/window_dp.ez")["array_cells"] == {
        "growth": "O(M)", "upper": 30000}
    assert resources(ROOT/"examples/m8/lis.ez")["worst"] == "UNKNOWN"
    assert selected(source) == "ring"
    assert selected(source, "--strategy", "reference") == "reference"
    assert selected(source.replace("i-k", "i-w")) == "ring"
    for mode in ("in_place", "descending", "reference"):
        assert selected(source.replace("using auto", "using "+mode)) == "reference"
    for suffix in ("print best[0,0]", "print best[h,0]", "print len(best)",
                   "if false:\n    observe earlier, 0, best[h-2,0]",
                   "print best[h-1,best[0,0]]", "contract older, best[0,0] == 0"):
        assert selected(source+suffix+"\n") == "reference"
    for change in (source.replace("10000", "9223372036854775807"),
                   source.replace("dp best", "h += 0\ndp best"),
                   source.replace("p: int in 1..=h", "p: int in 1..=9223372036854775807")):
        assert selected(change) == "reference"
    for change in (source.replace("k: int in 1..=h", "k: int in 0..=h"),
                   source.replace("i-k", "i-j"),
                   source.replace("dp best", "k += 0\ndp best"),
                   source+"if false:\n    p += 1\n", source+"k, p = p, k\n",
                   source.replace("dp best", "for k in 1..<4:\n    dp best").replace("\nprint", "\n    print"),
                   "read h,w,k,p: int\n"+source[source.index("dp best"):]):
        path = job.file("unproved.ez", change)
        for flags in ([], ["--strategy", "reference"]):
            run = subprocess.run([job.ezc, "check", path, *flags], capture_output=True, timeout=30)
            assert run.returncode == 1 and b"cyclic or unproven DP dependency" in run.stderr, (run, change)

    # All pairs of lag values, including equality. Also probe zero axes,
    # periods larger than h, wraps, and two opposite access directions.
    shapes = [(12, 6, k, p) for k, p in itertools.product(range(1,9), repeat=2)]
    shapes += [(h,w,k,p) for h in (0,1,2,5,9) for w in (0,1,4) for k,p in ((1,1),(7,3),(2,6))]
    cases = [(f"{h} {w} {k} {p}\n".encode(), oracle(h,w,k,p)) for h,w,k,p in shapes]
    ref = job.path / "ir.exe"
    subprocess.run([job.cxx, "-std=c++20", "-O0", ROOT/"tests/reference.cpp", "-o", ref],
                   check=True, timeout=300)
    # For h=12,w=6,k=7,p=3 the backward lag p and the constant lag 4
    # are both younger than k. A period of k suffices in a, c and d.
    cells = {"auto": (6*(7+8+7+7+7), 6*(9+9+9+8+8)),
             "rolling": (6*5*8, 6*5*9), "reference": (6*5*12, 6*5*12)}
    for mode, counts in cells.items():
        program = TABLES.replace("MODE", mode)
        decisions = plans(program)
        assert len(decisions) == 5
        for plan in decisions:
            assert plan["selected"] == ("reference" if mode == "reference" else "ring"), plan
        if mode == "auto":
            for plan, formula in zip(decisions, ("max(1,k,p+1)","k+1","max(k,p+1)","max(4+1,k)","k")):
                assert "ring_rows="+formula+"," in plan["reason"], plan
        path = job.file(mode+".ez", program)
        for profile in ("--debug", "--release"):
            exe = job.path / (mode+profile+".exe")
            job.invoke("OK", "build", path, profile, "--opt", "-o", exe)
            for data, expected in cases:
                raw = subprocess.check_output([exe], input=data, timeout=20)
                assert list(map(int,raw.split())) == expected, (mode,profile,data,raw,expected)
            for data, expected in cases[::9]:
                raw = subprocess.check_output([ref, path, profile], input=data, timeout=30)
                assert list(map(int,raw.split())) == expected, (mode,profile,data,raw,expected)
        report = job.invoke("OK", "profile", path, data=b"12 6 7 3\n")["profile"]
        metric = next(m for m in report["metrics"] if m["name"] == "array_cells")
        assert (metric["actual"], metric["upper"]) == counts, (mode, metric, counts)
        assert resources(path)["array_cells"]["upper"] == metric["upper"]

    for mode in ("auto", "reference"):
        text = source.replace("using auto", "using "+mode)+"observe score, 0, best[h-1,0]\n"
        path = job.file("observe.ez", text)
        events = job.invoke("OK", "trace", path, data=b"12 6 7 3\n")["trace"]["events"]
        assert [e["after"] for e in events if e["kind"] == "observe"] == [oracle(12,6,7,3)[0]]

    for profile in ("--debug", "--release"):
        logs = []
        for mode in ("reference", "auto"):
            code = ERRORS.replace("MODE", mode)
            assert selected(code) == ("reference" if mode == "reference" else "ring")
            exe = job.path / (mode+profile+".exe")
            job.invoke("OK", "build", job.file("errors.ez", code), profile, "--opt", "-o", exe)
            # The enormous distance must not cause an allocation or a speculative read.
            assert subprocess.check_output([exe], input=b"2 9223372036854775807 3\n") == b"1\n"
            errors = []
            for data in (b"2 3 0\n", b"7 2 1\n", b"7 2 2\n", b"2 0 3\n"):
                run = subprocess.run([exe], input=data, capture_output=True, timeout=20)
                line = b"line 3" if data == b"2 0 3\n" else b"line 5"
                assert run.returncode == 2 and line in run.stderr, (run, data)
                errors.append(run.stderr)
            logs.append(errors)
        assert logs[0] == logs[1], logs
    print(f"PASS dynamic rows, {len(cases)} shapes x 5 recurrences x 3 plans x 2 profiles, IR, storage and errors")


if __name__ == "__main__":
    j = Job()
    try:
        test(j)
    finally:
        j.temp.cleanup()
