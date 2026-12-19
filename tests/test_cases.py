"""End-to-end shrinking with real solvers, replays and budget accounting."""
import json
from pathlib import Path
import subprocess
from test_jobs import Job, ROOT


def main(job):
    run = job.invoke
    demo = ROOT / "examples/stress_demo"
    wrong, right, judge = (job.path / f"{name}.exe" for name in ("wrong", "right", "check"))
    run("OK", "build", job.file("wrong.ez", "print 9"), "-o", wrong)
    run("OK", "build", job.file("right.ez", "print 7"), "-o", right)
    rows = {
        "array": ("int[n]", "4 1 2 -3 4"),
        "graph": ("int[m,2]", "3 3 1 2 2 3 1 3"),
        "tree": ("int[n-1,2]", "4 1 2 2 3 2 4"),
        "permutation": ("int[n]", "3 3 1 2"),
        "string": ("int[n]", "3 65 128512 66"),
        "grid": ("int[n,m]", "2 2 3 4 5 6"),
        "queries": ("int[n,2]", "3 1 8 3 8 2 8"),
    }
    for kind,(typ,raw) in rows.items():
        schema = "problem:\n    n: int in 1..=10\n"
        if kind in ("grid","graph"):
            schema += "    m: int in 1..=10\n"
        spec=job.file("fields.ez",schema + "    a: "+typ+"\nprint n\n")
        folder=job.path/kind
        args=["--against",right]
        data=(raw+" \t\r\n").encode()
        r=run("WA","verify",wrong,*args,"--schema",spec,"--shrink",kind,
              "--budget","17","--out",folder,data=data)
        assert 1 <= r["shrink_calls"] <= 17 and r["builds"]==0
        reduced=(folder/"reduced.in").read_bytes()
        assert (folder/"original.in").read_bytes()==data and len(reduced.split())<len(data.split())
        meta=json.loads((folder/"meta.json").read_bytes())
        assert meta["history"] and meta["final"]["verdict"]=="WA" and meta["checks"]
        subprocess.run([job.ezc,"validate",spec],input=reduced,check=True)
        for candidate,verdict in [(wrong,"WA"),(right,"AC")]:
            r=run(verdict,"replay",candidate,*args,"--case",folder)
            assert r["cases"]==2 and r["original"]["verdict"]==r["reduced_result"]["verdict"]==verdict
    spec=demo/"arrays.ez"
    original=b"3\n-7 -11 -1\n"
    args=["--schema",spec,"--against",demo/"oracle.cpp","--shrink","array"]
    r=run("WA","verify",demo/"buggy.ez",*args,data=original)
    root=job.path/r["directory"]
    assert r["builds"]==2 and list(map(int,r["reduced"].split()))==[1,-1]
    assert (root/"expected.txt").read_bytes().strip()==b"-1"
    assert (root/"actual.txt").read_bytes().strip()==b"0"
    assert (root/"original.in").read_bytes()==original
    meta=json.loads((root/"meta.json").read_bytes())
    assert len(meta["programs"])==2 and meta["builds"]==2
    for p in meta["programs"]:
        assert (root/p["source"]).read_bytes()==Path(p["path"]).read_bytes()
    run("TOOL_ERROR","verify",wrong,"--against",right,"--out",root,data=original)
    run("TOOL_ERROR","replay",wrong,"--against",right,"--case",job.path)
    run("TOOL_ERROR","verify",wrong,"--schema",spec,"--against",right,
        "--shrink","permutation",data=b"3 2 2 2")
    for n in (0,1,2,3):
        r=run("WA","verify",wrong,"--schema",spec,"--against",right,
              "--shrink","array","--budget",str(n),data=original)
        assert r["shrink_calls"]<=n
        if n<3:
            assert r["reduced"].encode()==original
    # WA -> WA with a different property must be rejected.
    prop=job.file("property.cpp", """
#include <fstream>
#include <cstdio>
int main(int,char **v) {
    int n; std::ifstream(v[1])>>n;
    puts(n>1?"pair":"singleton"); return 1;
}
""")
    run("OK","build",prop,"-o",judge)
    r=run("WA","verify",wrong,"--schema",spec,"--checker",judge,
          "--shrink","array","--budget","17",data=b"3 0 0 0")
    assert r["property"]=="pair" and r["reduced"].split()==["2","0","0"]
    r=run("WA","stress",wrong,"--schema",spec,"--against",right,"--seed","32",
          "--shrink","array","--budget","3")
    root=job.path/r["directory"]
    assert (root/"original.in").read_bytes()==subprocess.check_output(
        [job.ezc,"generate",spec,"--seed","32"])
    run("AC","replay",right,"--against",right,"--case",root)
    # A smaller input which crashes is not a counterexample to this property.
    changing=job.file("change.cpp", """
#include <cstdio>
int main() {
    int n; if (scanf("%d",&n)!=1) return 4;
    if (n<2) return 9;
    puts("9");
}
""")
    variant=job.path/"change.exe"
    run("OK","build",changing,"-o",variant)
    args=["--against",right,"--schema",spec,"--shrink","array","--budget","11"]
    r=run("WA","verify",variant,*args,data=b"3 0 0 0")
    assert r["reduced"].split()==["2","0","0"] and r["shrink_calls"]<=11
    checks=json.loads((job.path/r["directory"]/"meta.json").read_bytes())["checks"]
    assert any(c.startswith("RE") for c in checks)
    r=run("RE","verify",variant,*args,data=b"1 0")
    assert r["shrink_calls"]==0 and r["reduced"]=="1 0"
    fixed=job.file("fixed answer",b"7\n")
    r=run("WA","verify",wrong,"--expected",fixed)
    run("AC","replay",right,"--expected",fixed,"--case",r["directory"])
    run("TOOL_ERROR","replay",right,"--against",right,"--case",r["directory"])
    run("TOOL_ERROR","verify",wrong,"--expected",fixed,"--shrink","array")
    print("PASS: seven validated WA reductions, saved bytes, both replays, budgets 0..3, property and seed")


if __name__ == "__main__":
    job=Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
