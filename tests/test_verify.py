"""Integration with independently built programs and the M2 generator."""
import subprocess
from test_jobs import Job, ROOT


def main(job):
    invoke = job.invoke
    src = ROOT / "examples/problem.al"
    cpp = job.file("sum checker.cpp", """
#include <cstdio>
int main() {
    int n, a, s=0;
    if (scanf("%d",&n)!=1) return 2;
    while(n--) { if(scanf("%d",&a)!=1) return 2; s+=a; }
    printf("%d ",s);
}
""")
    for profile in ("--release", "--debug"):
        r=invoke("AC", "stress", src, "--against", cpp, "--trials", "12", "--seed", "32", profile)
        assert r["cases"] == 12 and r["builds"] == 2
    r=invoke("AC","stress",src,"--against",src,"--boundary","--trials","5")
    assert r["cases"] == 5 and r["builds"] == 1
    bad=job.file("incorrect.al","print 123\n")
    for edge in ([],["--boundary"]):
        cmd = [job.alc, "generate", src, "--count", "2", "--seed", "32", *edge]
        first = subprocess.check_output(cmd).decode().splitlines(keepends=True)[0]
        r=invoke("WA","stress",bad,"--schema",src,"--against",src,"--seed","32",*edge)
        assert r["cases"]==1 and r["input"]==first and r["expected"].strip()!="123"
    ref = job.file("out", "1")
    invoke("AC","verify",src,"--expected",ref,data=b"1 1")
    r=invoke("TOOL_ERROR","verify",src,"--expected",ref,data=b"1 3")
    assert r["role"]=="schema" and r["cases"]==0
    err=job.file("error.cpp","int main(){return 37;}")
    r=invoke("TOOL_ERROR","verify",src,"--against",err,data=b"1 0")
    assert r["role"]=="oracle" and "RE" in r["stderr"] and r["cases"]==0
    r=invoke("TOOL_ERROR","verify",src,"--against",job.file("bad.al","print ???"))
    assert r["role"]=="oracle"
    invoke("TOOL_ERROR","verify",src)
    invoke("TOOL_ERROR","stress",bad,"--against",cpp)
    invoke("TOOL_ERROR","stress",src,"--against",cpp,"--trials","0")
    constrained=job.file("small.al","problem:\n    n: int in 2..=2\n    a: int[n]\n    each(a) in 1..=2\nprint sum(a)\n")
    r=invoke("AC","stress",src,"--against",cpp,"--schema",constrained,"--trials","3")
    assert r["cases"]==3
    wrong=job.file("outside.al",constrained.read_text().replace("1..=2","4..=4"))
    r=invoke("TOOL_ERROR","stress",src,"--against",cpp,"--schema",wrong)
    assert r["role"]=="candidate schema" and r["cases"]==0
    print("PASS: oracle attribution, profile pairs, build cache, M2 generation and schema intersection")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
