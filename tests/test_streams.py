"""Streaming loops preserve order, freshness and early exits."""
from test_jobs import Job,ROOT
import subprocess, random

def test(job):
    text=(ROOT/"examples/functions/streams.ez").read_text("utf8")
    header=text.split("n = 10")[0]
    program=header+"""read count: int
repeat count:
    read n, bias, limit: int
    i = 42
    total = 0
    for x in filtered(n,bias):
        if x > limit:
            break
        if x%2 == 0:
            continue
        total += x
        bias += 1
    print i, total
"""
    rng=random.Random(16400)
    rows=[(rng.randrange(0,8000),rng.randrange(1,20),rng.randrange(1,6000)) for _ in range(180)]
    data=str(len(rows))+"\n"+"".join("%d %d %d\n"%r for r in rows)
    expect=[]
    for n,bias,limit in rows:
        total=0
        for j in range(n):
            if j%3:
                x=j%4093+bias
                if x>limit: break
                if x%2: total+=x
        expect.extend(["42",str(total)])
    for profile in ("--debug","--release"):
        f=job.file("test.ez",program)
        cpp=subprocess.check_output([job.ezc,"emit",f,profile])
        for banned in (b"std::function",b"std::vector",b"std::generator",b"coroutine"):
            assert banned not in cpp
        assert job.invoke("OK","run",f,profile,data=data.encode())["stdout"].split()==expect
        assert job.invoke("OK","run",job.file("demo.ez",text),profile)["stdout"].split()==["39","3","5"]
        compat=ROOT/"examples/functions/iterator_compat.ez"
        result=job.invoke("OK","run",compat,profile)
        assert result["stdout"].split()=="1 3 7 4 7 7 7 7 9 9 9".split()
        parens=job.file("parens.ez",text.replace("yield (i%4093)+bias","yield ((i%4093)+bias)"))
        assert job.invoke("OK","run",parens,profile)["stdout"].split()==["39","3","5"]
    for src,reason in [
        ("yield 1\n","outside"),
        (header.replace("yield (i%4093)+bias","print i"),"one yield"),
        (header.replace("yield (i%4093)+bias","yield unknown"),"free variable"),
        (text.replace("yield (i%4093)+bias","yield true"),"expected"),
        (text.replace("filtered(n,bias)","filtered(n)"),"arity"),
        (text.replace("each(xs)","each(xs,xs)"),"one named"),
        (text.replace("filtered(n,bias)","missing(n,bias)"),"unknown generator"),
        (text.replace("total += x","x += 1"),"mutable"),
    ]:
        p=subprocess.run([job.ezc,"check",job.file("bad.ez",src)],capture_output=True,text=True)
        assert p.returncode==1 and reason in p.stderr,(src,p)
    print("PASS generator single-pass filters, 180 inputs, both profiles, 8 diagnostics")

if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
