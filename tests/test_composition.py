"""Static compositions, partial application and factory closures."""
from test_jobs import Job, ROOT
import subprocess, random, re

def test(job):
    src = (ROOT/"examples/functions/composition.ez").read_text(encoding="utf8")
    header = src.split("bias = 3")[0]
    rounds = """
fn combine(f: fn(int) -> int, g: fn(int) -> int, x: int) -> int:
    return f(x)+g(x)

read n: int
repeat n:
    read k, x, z: int
    add: fn(int) -> int = offset(k)
    mul: fn(int) -> int = partial(multiply,z)
    f: fn(int) -> int = add >> mul
    alias: fn(int) -> int = f
    g: fn(int) -> int = f >> add
    k += 1
    z += 1
    print g(x), combine(alias,add,x), x |> f |> f, pass_twice(add >> mul,x)
"""
    rng=random.Random(1413)
    data=[(rng.randint(-200,200),rng.randint(-2500,2500),rng.randint(-10,10)) for i in range(300)]
    stdin=str(len(data))+"\n"+"".join(f"{k} {x} {z}\n" for k,x,z in data)
    expected=""
    for k,x,z in data:
        v=(x+k)*z
        expected+=f"{v+k} {v+x+k} {(v+k)*z} {(v+k)*z}\n"
    for x,err in [
        ("f: fn(bool) -> int = a => a","expected"),
        ("f: fn(int) -> int = partial(multiply,true)","expected"),
        ("f: fn(int) -> int = partial(multiply,2,3,4)","too many"),
        ("f: fn(int) -> int = multiply >> multiply","incompatible composition"),
        ("f: fn(bool) -> bool = offset(true)","does not satisfy"),
        ("fn wrong(x:int) -> fn(int) -> int:\n    return lambda() -> int: 1","factory"),
        ("fn wrong(x:int) -> fn(int) -> int:\n    return lambda[y:int = 0](v:int) -> int: y+v","factory"),
        ("print 3 |> 5","pipeline stage"),
        ("print multiply >> multiply","static callback")
    ]:
        r=subprocess.run([job.ezc,"check",job.file("bad.ez",header+x+"\n")],capture_output=True,text=True)
        assert r.returncode==1 and err in r.stderr and re.search(r"ez:\d+:\d+:",r.stderr), (x,r)
    file=job.file("calls.ez",header+rounds)
    ref=job.path/"reference"
    subprocess.run([job.cxx,"-std=c++20","-O0",ROOT/"tests/reference.cpp","-o",ref],check=True)
    for profile in ("--debug","--release"):
        code=subprocess.check_output([job.ezc,"emit",file,profile])
        assert all(b not in code for b in (b"std::function",b"std::bind",b"make_shared",b"new ",b"$env"))
        native=job.path/"calls"
        subprocess.run([job.cxx,"-O2","-std=c++20",job.file("calls.cpp",code),"-o",native],check=True)
        for cmd in [[native],[ref,file,profile]]:
            actual=subprocess.check_output(cmd,input=stdin,text=True)
            assert actual==expected,actual[:100]
        for rhs in ["partial(multiply,1/0)","offset(1/0)"]:
            bad=job.file("eager.ez",header+"unused: fn(int) -> int = "+rhs+"\n")
            job.invoke("RE","run",bad,profile)
    assert job.invoke("OK","run",job.file("demo.ez",src),"--release")["stdout"].split()==["100","100","22"]
    print("PASS composition, aliases and 300 cases, both profiles, IR, eager errors and 9 negatives")

if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
