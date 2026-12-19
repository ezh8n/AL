"""Non-unique witnesses, malformed output and failures of the checker itself."""
from test_jobs import Job, ROOT


def main(job):
    invoke = job.invoke
    demo = ROOT / "examples/stress_demo"
    checker = job.path / "interval judge.exe"
    invoke("OK", "build", demo / "checker.cpp", "-o", checker)
    oracle = job.path / "oracle.exe"
    invoke("OK", "build", demo / "oracle.cpp", "-o", oracle)
    args = ["--against", oracle, "--checker", checker]
    for interval, prop in [("1,1", ""), ("3,3", ""), ("2,2","suboptimal"),
                           ("0,1","invalid-interval"), ("1,1,7","invalid-interval")]:
        src = job.file("solution.ez", "print " + interval)
        r = invoke("WA" if prop else "AC", "verify", src, *args, data=b"3 2 -10 2")
        if prop:
            assert r["property"] == prop and prop in r["reason"]
    r=invoke("TOOL_ERROR","verify",oracle,"--checker",checker,data=b"1 3")
    assert r["role"]=="checker" and r["cases"]==0
    invoke("TOOL_ERROR","verify",oracle,*args,"--exact")
    src = ROOT / "examples/problem.ez"
    prop = job.file("property.cpp", """
#include <fstream>
int main(int argc,char**argv) {
    int x;
    if (argc!=3 || !(std::ifstream(argv[2])>>x)) return 2;
    return x<-6 || x>6;
}
""")
    r=invoke("AC","stress",src,"--checker",prop,"--trials","8")
    assert r["builds"]==2 and r["cases"]==8
    noisy=job.file("noisy.cpp",'#include <cstdio>\nint main(){puts("too long!");return 1;}')
    r=invoke("TOOL_ERROR","verify",oracle,"--checker",noisy,"--output-bytes","6",data=b"1 3")
    assert r["role"]=="checker" and "OLE" in r["stderr"]
    print("PASS: nonunique solutions, invalid witnesses, wrong objective, checker-only and checker errors")


if __name__ == "__main__":
    job=Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
