"""Explicit numeric widths, checked conversion, immutable storage and overflow."""
from test_jobs import Job, ROOT
import json
import os
import subprocess
import sys


def verify(job):
    src=ROOT/"examples/m9/numbers.ez"
    args=b"-128 340282366920938463463374607431768211455 0.5 X"
    want=b"-128 340282366920938463463374607431768211455 0.5 X -170141183460469231731687303715884105728 -32768 127 254 42 64 9 1"
    for mode in ("--debug","--release"):
        r=job.invoke("OK","run",src,mode,data=args)
        assert r["stdout"].encode().split()==want.split(),r
    fields=job.file("proof.ez","""problem:
    a: int in 0..=255
    b: int in 1..=2
    c: int in 0..<65536
b += 1
print a, a+a, b, c
""")
    assert job.invoke("OK","run",fields,"--release","--opt",data=b"255 2 65535")["stdout"].split()==["255","510","3","65535"]
    job.invoke("RE","run",fields,"--release","--opt",data=b"256 1 0")
    info=json.loads(subprocess.check_output([job.ezc,"explain",fields,"--json","--release","--opt"]))
    assert [r["storage"] for r in info["input_widths"]]==["u8","i64","u16"],info
    bad=["i8(1)+u8(1)","char(1)+char(2)","f64(1)%f64(1)","shl(i8(0),u8(1))","u32(true)"]
    for expr in bad:
        proc=subprocess.run([job.ezc,"check",job.file("invalid.ez","print "+expr+"\n")],capture_output=True)
        assert proc.returncode==1 and b"ez:" in proc.stderr,(expr,proc)
    # Compile one executable per backend. Independent Python integers supply all boundaries.
    src="read k: int\n"
    trials=[]
    def trial(expr,expect=None):
        nonlocal src
        src+=f"if k=={len(trials)}:\n    print {expr}\n"
        trials.append(None if expect is None else str(expect))
    for bit in (8,16,32,64,128):
        for sign in (True,False):
            tp=("i" if sign else "u")+str(bit)
            lo=-(1<<(bit-1)) if sign else 0
            hi=(1<<(bit-int(sign)))-1
            def cast(n):
                return f'{tp}("{n}")'
            for n in (lo,hi,1):
                trial(cast(n),n)
            for n in (lo-1,hi+1):
                trial(cast(n))
            trial(f"{cast(hi)}+{cast(1)}")
            trial(f"{cast(lo)}-{cast(1)}")
            trial(f"{cast(hi)}*{cast(2)}")
            trial(f"{cast(hi)}/{cast(0)}")
            trial(f"shl({cast(1)},{bit})")
            trial(f"shr({cast(1)},-1)")
            trial(f"shr({cast(hi)},2)",hi>>2)
            if sign:
                trial(f"{cast(lo)}/{cast(-1)}")
                trial(f"{cast(lo)}%{cast(-1)}")
                trial(f"-{cast(lo)}")
                trial(f"{cast(-7)}%{cast(3)}",-1)
                trial(f"{cast(-7)}/{cast(3)}",-2)
    for expr in ('f64("nan")','f32(1)/f32(0)','u8(-1)','i8(128)','int(u64("9223372036854775808"))',
                 'u128(f64("3.5e38"))','i64(f64("9223372036854775808"))','char("ab")','f32(f64("1e100"))'):
        trial(expr)
    trial('i8(f64("-128.9"))',-128)
    trial('shr(i128(-1),1)',(1<<127)-1)
    code=subprocess.check_output([job.ezc,"emit",job.file("trials.ez",src),"--release"])
    exe=job.path/("trials.exe" if os.name=="nt" else "trials")
    extra=["-fsanitize=undefined","-fno-sanitize-recover=all"] if sys.platform.startswith("linux") and os.getenv("EZ_UBSAN") else []
    subprocess.run([job.cxx,"-std=c++20","-O2",*extra,job.file("trials.cpp",code),"-o",exe],check=True)
    for i,expected in enumerate(trials):
        run=subprocess.run([exe],input=str(i),capture_output=True,text=True)
        if expected is None:
            assert run.returncode==2 and "ez runtime error" in run.stderr,(i,run)
        else:
            assert run.returncode==0 and run.stdout.strip()==expected,(i,expected,run)
    print("PASS",len(trials),"numeric boundary cases, conversions, generics and checked input storage")


if __name__=="__main__":
    job=Job()
    try:
        verify(job)
    finally:
        job.temp.cleanup()
