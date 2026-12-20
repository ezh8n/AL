"""Check row-window proofs, layout, full-table semantics and checked failures."""
import json
import subprocess
from test_jobs import Job, ROOT


GRID = """problem:
    h: int in 0..=16
    w: int in 0..=8
dp a[i: h, j: w] = j then when(i>=3 and j+1<w,max(a[i-1,j]+1,a[i-3,j+1]+4),a[i-1,j]+1) using MODE
dp b[i: h, j: w] = 2*j+1 then when(i<3,b[i-1,j]+i,b[i-3,j]+b[i-3,(j+w-1)%w]+1) using MODE
dp c[i: h, j: w] = j then when(i<4,c[i-1,j]+1,c[i-1,(j+c[i-4,j])%w]+i) using MODE
dp d[i: h, j: w] = j then when(i<5,j+i,d[i-2,(j+w-1)%w]+d[i-5,j]) using MODE
dp e[i: h, j: w] = j then when(i<2,j+i,e[i-2,0]+1) using MODE
if h>0:
    for k in 0..<w:
        print a[h-1,k], b[h-1,k], c[h-1,k], d[h-1,k], e[h-1,k]
"""


def oracle(h, w):
    # Store every logical row, including those a cyclic layout would evict.
    a, b, c, d, e = [], [], [], [], []
    for i in range(h):
        a.append([max(a[i-1][j]+1, a[i-3][j+1]+4) if i >= 3 and j+1 < w else
                  (a[i-1][j]+1 if i else j) for j in range(w)])
        b.append([b[i-3][j] + b[i-3][j-1] + 1 if i >= 3 else
                  (b[i-1][j]+i if i else 2*j+1) for j in range(w)])
        c.append([c[i-1][(j+c[i-4][j]) % w] + i if i >= 4 else j+i for j in range(w)])
        d.append([d[i-2][j-1] + d[i-5][j] if i >= 5 else j+i for j in range(w)])
        e.append([e[i-2][0]+1 if i >= 2 else j+i for j in range(w)])
    return [table[-1][j] for j in range(w) if h for table in (a, b, c, d, e)]


def test(job):
    def decisions(text, *flags):
        path = job.file("case.ez", text)
        raw = subprocess.check_output([job.ezc, "check", path, "--explain", *flags], timeout=30)
        return json.loads(raw)["dp"]

    example = (ROOT/"examples/functions/window_dp.ez").read_text(encoding="utf8")

    def selected(text, *flags):
        plan, = decisions(text, *flags)
        assert plan["reason"]
        return plan["selected"]

    assert selected(example) == "ring"
    assert selected(example, "--strategy", "reference") == "reference"
    for mode in ("in_place", "descending", "reference"):
        assert selected(example.replace("using auto", "using "+mode)) == "reference"
    for suffix in ("print best[h-2,0]", "print len(best)", "print best[h,0]",
                   "if false:\n    observe unseen, 0, best[0,0]",
                   "contract first, best[0,0] == 0", "print best[h-1,best[0,0]]"):
        assert selected(example+suffix+"\n") == "reference"
    for variant in (example.replace("dp best", "h += 0\ndp best"),
                    example.replace("10000", "9223372036854775807"),
                    example.replace("i-3", "i-9223372036854775807"),
                    "read h,w: int\n"+example[example.index("dp best"):]):
        assert selected(variant) == "reference"
    for bad in ("i", "i+1", "i-0", "i-(-1)", "i-(w+1)", "j-3", "i-1-1"):
        result = subprocess.run([job.ezc, "check", job.file("bad.ez", example.replace("i-3", bad))],
                                capture_output=True, timeout=30)
        assert result.returncode == 1 and b"cyclic or unproven DP dependency" in result.stderr, (bad, result)

    interpreter = job.path / "ir.exe"
    subprocess.run([job.cxx, "-std=c++20", "-O0", ROOT/"tests/reference.cpp", "-o", interpreter],
                   timeout=300, check=True)
    # All ordered pairs in the declared rectangle, including h smaller than the period.
    probes = [(f"{h} {w}\n".encode(), oracle(h, w)) for h in range(17) for w in range(9)]
    periods = {"auto": [3, 4, 4, 5, 3], "rolling": [4, 4, 5, 6, 3], "reference": [16]*5}
    for mode, rows in periods.items():
        code = GRID.replace("MODE", mode)
        plans = decisions(code)
        assert [d["name"] for d in plans] == list("abcde"), plans
        for plan, period, lag in zip(plans, rows, (3, 3, 4, 5, 2)):
            assert plan["selected"] == ("reference" if mode == "reference" else "ring"), plan
            if mode != "reference":
                assert f"max_lag={lag}, ring_rows={period}," in plan["reason"], plan
        path = job.file(mode+".ez", code)
        for profile in ("--debug", "--release"):
            exe = job.path / (mode+profile+".exe")
            job.invoke("OK", "build", path, profile, "--opt", "-o", exe)
            for data, expected in probes:
                raw = subprocess.check_output([exe], input=data, timeout=20)
                assert list(map(int, raw.split())) == expected, (mode, profile, data, raw, expected)
            for h, w in ((0,3), (1,0), (2,7), (4,1), (7,5), (16,8)):
                raw = subprocess.check_output([interpreter, path, profile],
                                              input=f"{h} {w}\n".encode(), timeout=30)
                assert list(map(int, raw.split())) == oracle(h,w), (mode,profile,h,w,raw)
        report = job.invoke("OK", "profile", path, data=b"13 6\n")["profile"]
        cells = next(m for m in report["metrics"] if m["name"] == "array_cells")
        assert cells["actual"] == 6*sum(min(13, n) for n in rows), (mode, cells)
        assert cells["upper"] == 8*sum(rows), (mode, cells)

    for mode in ("auto", "reference"):
        code = example.replace("using auto", "using "+mode) + "observe answer, 0, best[h-1,0]\n"
        path = job.file("observed.ez", code)
        trace = job.invoke("OK", "trace", path, data=b"13 6\n")["trace"]
        assert [e["after"] for e in trace["events"] if e["kind"] == "observe"] == [20]

    # i-3 is -2 at i=1, including the h=2 case. Taking % min(h,R)
    # instead of % R would silently turn the bad row into a valid one.
    errors = """problem:
    h: int in 1..=8
    k: int in 0..=2
dp t[i: h, j: 2] = 9223372036854775807 then when(k==0,t[i-3,j],when(i<3,t[i-1,j],when(k==1,t[i-3,j+1],t[i-3,j]+1))) using MODE
print t[h-1,0]
"""
    for profile in ("--debug", "--release"):
        logs = []
        for mode in ("reference", "auto"):
            code = errors.replace("MODE", mode)
            assert selected(code) == ("reference" if mode == "reference" else "ring")
            path = job.file("errors.ez", code)
            exe = job.path / (mode+profile+".exe")
            job.invoke("OK", "build", path, profile, "--opt", "-o", exe)
            row = []
            for data in (b"2 0\n", b"8 1\n", b"8 2\n"):
                result = subprocess.run([exe], input=data, capture_output=True, timeout=20)
                assert result.returncode == 2 and b"line 4" in result.stderr, (profile, mode, result)
                row.append(result.stderr)
            logs.append(row)
        assert logs[0] == logs[1], logs
    print(f"PASS row windows, {len(probes)} shapes x 5 recurrences x 3 plans x 2 profiles, storage and failures")


if __name__ == "__main__":
    j = Job()
    try:
        test(j)
    finally:
        j.temp.cleanup()
