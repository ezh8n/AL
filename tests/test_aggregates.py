"""Comprehensions, lazy conditions, symbol-safe prefix strategies and static explanations."""
import json
from itertools import product
from math import prod
from pathlib import Path
import subprocess
import os

from test_jobs import Job, ROOT

SOURCE = """read n: int
read a: int[-2..<n-2]
print sum(x*x for x in a where x>0), product(x for x in a)
print sum(a[i] for i in indices(a) where -2 <= i < n-2)
print count(x in a where x<0), any(x in a where x<0), all(x in a where x>0)
print sum(y for y in slice(a,-2,n-2)), sum(i for i in 2..=4)
print sum(sum(j for j in 0..=i) for i in 0..<n)
print when(n==0,0,min(x for x in a)), when(n==0,0,max(x for x in a))
print 1 < 0 < 1/0, any(i in 0..<2 where i==0 or 1/0==0)
for i in indices(a) strategy prefix:
    v = sum(a[j] for j in lo(a)..<i)
    print v
"""

TEXT = """read s: string
for i in 0..<len(s) strategy MODE:
    n = count(k in 0..<i where byte(s,k)==80)
    m = count(j in 0..<i where byte(s,j)==80)
    print n, m
"""


def main(job):
    def build(source, tag, mode="release"):
        path = job.file(tag+".ez",source)
        cpp = job.path/(tag+".cpp")
        exe = job.path/(tag+(".exe" if os.name=="nt" else ""))
        subprocess.run([job.ezc,"export",path,"--target","cpp","--"+mode,"-o",cpp],check=True)
        subprocess.run([job.cxx,"-O2","-std=c++20",cpp,"-o",exe],check=True)
        return path, cpp.read_text(), exe

    def info(source):
        path = job.file("explain.ez",source)
        result = json.loads(subprocess.check_output([job.ezc,"analyze",path,"--json"]))
        assert result == json.loads(subprocess.check_output([job.ezc,"check",path,"--explain"]))
        return result

    ref = job.path/("ref.exe" if os.name=="nt" else "ref")
    subprocess.run([job.cxx,"-std=c++20",ROOT/"tests/reference.cpp","-o",ref],check=True)
    # Keep the small exhaustive corpus in one process per engine.
    nested = "read cases: int\nrepeat cases:\n"+"".join("    "+s+"\n" for s in SOURCE.splitlines())
    raw, expected = [], []
    for n in range(5):
        for a in product((-2,0,1,3),repeat=n):
            raw.append(" ".join(map(str,[n,*a])))
            expected.extend([sum(x*x for x in a if x>0),prod(a),sum(a),sum(x<0 for x in a),
                             int(any(x<0 for x in a)),int(all(x>0 for x in a)),sum(a),9,
                             sum(sum(range(i+1)) for i in range(n)),min(a,default=0),max(a,default=0),0,1])
            expected.extend(sum(a[:i]) for i in range(n))
    data = (str(len(raw))+"\n"+"\n".join(raw)+"\n").encode()
    for mode in ("debug","release"):
        path,code,exe = build(nested,"numbers",mode)
        for cmd in ([ref,path,"--"+mode],[exe]):
            out = subprocess.check_output(cmd,input=data,timeout=30)
            assert list(map(int,out.split()))==expected
    for mode in ("reference","prefix","auto"):
        text = TEXT.replace("MODE",mode)
        row = info(text)
        assert row["time"] == ("O(N^2)" if mode=="reference" else "O(N)") and row["extra_space"]=="O(1)"
        assert len(row["aggregates"])==2
        assert all(x["selected"]==("reference" if mode=="reference" else "prefix") for x in row["aggregates"])
        path,cpp,exe = build(text,"text")
        assert cpp.count("for (") == (3 if mode=="reference" else 1)
        sample = b"PPKaPPP\n"
        assert list(map(int,subprocess.check_output([exe],input=sample).split())) == [
            sample[:i].count(b"P") for i in range(len(sample)-1) for _ in range(2)]
    for statement in ('s = "PX"', "continue","break"):
        source = TEXT.replace("MODE","prefix").replace("    print n, m","    "+statement)
        assert all(x["selected"]=="reference" for x in info(source)["aggregates"])
    assert info("while false:\n    print 0\n")["time"]=="UNKNOWN"
    for expr in ["min(i for i in 0..<0)", "max(i for i in 0..<1 where false)",
                 "sum(x for x in slice(a,-1,2))", "product(9223372036854775807 for i in 0..<2)"]:
        job.invoke("RE","run",job.file("fault.ez","a: int[3] = 0\nprint "+expr+"\n"))
    for i,expr in enumerate(("sum(i for i in 0..<3 where i)", "count(i in 1..=4 where true)\nprint i",
                             "sum(true for i in 0..=3)", "1 < 2 < true")):
        path=job.file("reject.ez","print "+expr+"\n")
        assert subprocess.run([job.ezc,"check",path],capture_output=True).returncode==1,i
    print("PASS",len(raw),"arrays, IR and native, scope, empty cases, errors and prefix fallbacks")


if __name__=="__main__":
    job=Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
