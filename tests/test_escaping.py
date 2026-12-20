"""Dynamic callback storage is opt-in. Test lifetime, ownership and signatures."""
from pathlib import Path
import random
import re
import subprocess
from test_jobs import Job, ROOT

DEMO=ROOT/"examples/functions/escaping.ez"
DYNAMIC="""fn add_two(x: int) -> int:
    return x+2

fn wrap(f: Closure<int,int>, n: int) -> Closure<int,int>:
    return closure(lambda[g: Closure<int,int> = clone(f), n: int](x: int) -> int: g(x)+n)

fn build(n: int) -> Closure<int,int>:
    v = Vector[int](4,n)
    v[0] = n+1
    return closure(lambda[move v: Vector<int>](x: int) -> int: v[x%4])

struct Holder:
    call: Closure<int,int>
    offset: int

fn choose(base: int, kind: int) -> Closure<int,int>:
    if kind == 0:
        return closure(add_two)
    if kind == 1:
        return build(base)
    if kind == 2:
        t = base*2
        return closure(lambda[t: int](x: int) -> int: t+x)
    return wrap(build(base),base)

read n: int
repeat n:
    read base, kind, x: int
    f = choose(base,kind)
    saved = Holder(clone(f),3)
    fs: Vector<Closure<int,int>>
    fs.push_back(clone(f))
    for i in 0..<9:
        fs.push_back(choose(i,i%4))
    f = closure(add_two)
    print f(x), invoke(saved.call,x), invoke(fs[0],x), invoke(wrap(fs[0],3),x)
"""
EXTRA="""struct Boxed:
    f: Closure<int,int>
    n: int

fn make_box(k:int) -> Boxed:
    return Boxed(closure(lambda[k:int](i:int) -> int: k+i),k)

fn change(v: mut int[]) -> int:
    v[0] = 7
    return 1

fn is_positive(n: int) -> void:
    assert n > 0

fn maker(n: int) -> Closure<int,Closure<int,int>>:
    return closure(lambda[n: int](x: int) -> Closure<int,int>: closure(lambda[b: int = x+n](y: int) -> int: b+y))

fn first(f: Closure<int,int>, n: int) -> int:
    return f(n)

fn echo(v: Vector<int>) -> Vector<int>:
    return clone(v)

arr: int[1] = 3
take_first = closure(lambda(a: int,b: int) -> int: a)
print take_first(arr[0],change(arr)), arr[0], invoke(make_box(3).f,0)
x = 7
f = closure(lambda[x: int]() -> int: x)
x = 8
g = closure(lambda[b: int = x](a: int,z: int) -> int: b+a-z)
h = maker(3)
v = Vector[int](3,5)
echoer = closure(echo)
a = echoer(v)
a[0] = 9
check_value: Closure<int,void> = closure(is_positive)
check_value(2)
flag = true
choose_sign = closure(lambda[flag: bool](n: int) -> int: when(flag,n,0-n))
print f(), g(1,2), first(h(4),6), a[0], v[0], choose_sign(4)
"""

def check(j):
    rng=random.Random(9173)
    data=[(rng.randrange(-500,501),rng.randrange(4),rng.randrange(500)) for _ in range(384)]
    raw=str(len(data))+"\n"+"".join(f"{b} {k} {x}\n" for b,k,x in data)
    expected=[]
    for b,k,x in data:
        val=[x+2,b+(x%4==0),b*2+x,2*b+(x%4==0)][k]
        expected.extend([x+2,val,val,val+3])
    for profile in ["--debug","--release"]:
        for name,src,stdin,want in [
            ("dynamic",DYNAMIC,raw,expected),
            ("record","struct closure:\n    x: int\np = closure(42)\nprint p.x\n","",[42]),
            ("choice","enum Choice:\n    closure(int)\n    Empty\np = closure(42)\nmatch p:\n    closure(x):\n        print x\n    Empty:\n        print 0\n","",[42]),
            ("other",EXTRA,"",[3,7,3,7,7,13,9,5,4]),
            ("demo",DEMO.read_text(encoding="utf8"),"3\n",[4,5,5,17,11]),
        ]:
            path=j.file(name+".ez",src)
            result=j.invoke("OK","run",path,profile,"--opt",data=stdin.encode())
            assert list(map(int,result["stdout"].split()))==want, name
    small=subprocess.check_output([j.ezc,"emit",ROOT/"benchmarks/escaping.ez","--release","--opt"])
    assert b"ez_inline_callback" in small and b"std::function" not in small
    mixed=subprocess.check_output([j.ezc,"emit",DEMO,"--release","--opt"])
    assert b"std::function" in mixed and b"std::move(" in mixed
    plan=j.invoke("OK","profile",DEMO,"--static")["profile"]
    assert plan["metrics"][0]["upper"] is None
    simple="f = closure(lambda(x: int) -> int: x+1)\n"
    vec="v = Vector[int](3,7)\n"
    move="f = closure(lambda[move v: Vector<int>](i: int) -> int: v[i])\n"
    bad=[
        ("n=1\nf=closure(lambda[ref n:int]() -> int: n)","reference"),
        (vec+"f=closure(lambda[v:Vector<int>]() -> int: len(v))","clone"),
        (vec+move+"print len(v)","moved"),
        (vec+"s: fn() -> int = lambda[ref v:Vector<int>]() -> int: len(v)\n"+move,"live ref"),
        (vec+"if true:\n    "+move,"owned local"),
        ("fn steal(v: Vector<int>) -> Closure<int,int>:\n    return "+move[4:],"owned local"),
        (vec+"print invoke("+move[4:].strip()+",0)","direct return"),
        (simple+"h = f","clone"),
        (simple+"print f(true)","expected int"),
        (simple+"print invoke(f,1,2)","argument count"),
        ("f: Closure<bool,int> = closure(lambda(x: int) -> int: x)","expected"),
        ("fn wrong() -> Closure<int,int>:\n    return closure(lambda(x: int) -> int: missing+x)","unknown variable"),
        ("f = closure(lambda(s: Slice<int>) -> int: len(s))","value types"),
        ("f = closure(lambda(s: mut Vector<int>) -> void: pop_back(s))","value types"),
        ("n = 1\nf = closure(lambda[n:bool]() -> int: 0)","expected bool"),
        (simple+"g = closure(lambda[move f:Closure<int,int>]() -> int: f(1))\nprint f(5)","moved"),
    ]
    for text,why in bad:
        r=subprocess.run([j.ezc,"check",j.file("bad.ez",text+"\n")],text=True,capture_output=True)
        assert r.returncode==1 and why in r.stderr and re.search(r"ez:\d+:\d+:",r.stderr),(text,why,r)
    for src,line in [
        ("f=Closure[int,int]()\nprint f(3)",2),
        ("f=closure(lambda[x:int=1/0,y:int=2/0]() -> int: x)",1),
        ("fn make() -> Closure<int,int>:\n    return closure(lambda(x: int) -> int: 1/x)\nf = make()\nprint f(0)",2)
    ]:
        r=j.invoke("RE","run",j.file("trap.ez",src+"\n"),"--release")
        assert f"line {line}:" in r["stderr"],r
    print("PASS escaping callbacks, 384 inputs x 2 profiles, nested factories, storage, 3 traps,",len(bad),"diagnostics")

if __name__=="__main__":
    job=Job()
    try:
        check(job)
    finally:
        job.temp.cleanup()
