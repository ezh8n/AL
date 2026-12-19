"""ez DS fixtures compared to small independent models and the ez IR interpreter."""
import argparse
from collections import deque
from itertools import product
from pathlib import Path
import random
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
STAGES=["dsu","fenwick","segtree"]


def execute(cmd, data="", status=0):
    r=subprocess.run(cmd,input=data.encode(),capture_output=True,timeout=180)
    assert r.returncode==status,(cmd,r.returncode,r.stdout[:300],r.stderr[:900])
    return r


def fixture(name):
    return (ROOT/"examples"/"m4"/(name+".ez")).read_text()


class Checks:
    def __init__(self,p,dir):
        self.ezc,self.cxx=p.ezc.resolve(),p.cxx
        self.dir=dir
        self.ref=dir/"reference.exe"
        execute([self.cxx,"-std=c++20","-O0",ROOT/"tests/reference.cpp","-o",self.ref])
        self.rejects=self.runs=self.compiles=self.ops=0

    def bad(self,src,message):
        f=self.dir/"invalid.ez"
        f.write_text(src)
        err=execute([self.ezc,"check",f],status=1).stderr.decode()
        assert "ez:" in err and message in err,(src,message,err)
        self.rejects+=1

    def compare(self,src,types,cases):
        f=self.dir/"source.ez"
        f.write_text(src)
        cpp=self.dir/"out.cpp"
        exe=self.dir/"native.exe"
        for profile in ("--debug","--release"):
            execute([self.ezc,"export",f,"--target","cpp",profile,"--opt","-o",cpp])
            code=cpp.read_text()
            for name in ("DSU","Fenwick","SegTree"):
                assert ("struct "+name+" " in code)==(name in types),name
            assert "PSStorage(const PSStorage &)=delete" in code
            execute([self.cxx,"-std=c++20","-O2",cpp,"-o",exe])
            self.compiles+=1
            for data,expected in cases:
                failure=expected is None or expected=="native error"
                native=execute([exe],data,2 if failure else 0)
                if failure:
                    assert b"ez runtime error at line" in native.stderr
                else:
                    assert native.stdout.split()==expected.encode().split(), (src,data[:140],native.stdout[:200],expected[:200])
                if expected!="native error":
                    interp=execute([self.ref,f,profile],data,2 if failure else 0)
                    assert native.stdout.split()==interp.stdout.split(), (src,data[:180],interp.stdout[:200])
                self.runs+=1


def dsu(c):
    rng=random.Random(342)
    cases=[]
    for n in (1,2,3,4,8,19):
        points=list(range(-2,n-2))
        edges={i:set() for i in points}
        representative={i:i for i in points}
        def bfs(x):
            seen={x}
            todo=deque([x])
            while todo:
                for y in edges[todo.popleft()]:
                    if y not in seen:
                        todo.append(y)
                        seen.add(y)
            return seen
        changes=[]
        answers=[]
        def ask(x,y):
            comp=bfs(x)
            changes.append(f"1 {x} {y}")
            answers.append(f"{int(y in comp)} {len(comp)} {representative[x]}")
        def join(x,y):
            left,right=bfs(x),bfs(y)
            root=representative[x if len(left)>=len(right) else y]
            for p in left|right:
                representative[p]=root
            edges[x].add(y)
            edges[y].add(x)
            changes.append(f"0 {x} {y}")
        for p,q in product(points,repeat=2):
            ask(p,q)
        if n<=4:
            for p,q in product(points,repeat=2):
                join(p,q)
                join(q,p)
                for x,y in product(points,repeat=2):
                    ask(x,y)
        for _ in range(320):
            rng.choice((join,ask))(rng.choice(points),rng.choice(points))
        c.ops+=len(changes)
        cases.append((f"{n} {len(changes)}\n"+"\n".join(changes),"\n".join(answers)))
    cases.extend([("0 0",""),("1 1 1 -1 -2",None)])
    c.compare(fixture("dsu"),["DSU"],cases)
    c.compare("read n, x: int\nd: dsu[n]\nprint find(d,x),size(d,x)",["DSU"],
              [("1 0","0 1"),("0 0",None),("1 -1",None),("1 1",None),("-1 0",None)])
    decl="domain U = 1..=2\ndomain V = 1..=2\nd: dsu[U]\n"
    for tail,diagnostic in [
        ("unite(d,1,1)","expected index"), ("print size(d,index(V,1))","expected index"),
        ("print same(d,index(U,1))","expects"), ("b=d","cannot copy"),
        ("print d","cannot print"), ("print d == d","matching scalar"),
        ("d = d","mutable scalar"), ("print unite(d,index(U,1),index(U,2))","void call"),
        ("print prefix(d,1)","unsupported operation")]:
        c.bad(decl+tail,diagnostic)



def sums(c,stage):
    bit=stage=="fenwick"
    cls="Fenwick" if bit else "SegTree"
    update="add" if bit else "set"
    rng=random.Random(533)
    cases=[]
    for n in (0,1,2,3,4,7,16,27):
        initial=[rng.randint(-100,100) for _ in range(n)]
        values=initial.copy()
        changes=[]
        answers=[]
        def ask(i,j):
            changes.append(f"2 {i-2} {j-2}")
            answers.append(str(sum(values[i:j])))
        def change(i,x):
            changes.append(f"0 {i-2} {x}")
            if bit:
                values[i]+=x
            else:
                values[i]=x
        def every():
            for i in range(n+1):
                for j in range(i,n+1):
                    ask(i,j)
                if bit:
                    changes.append(f"1 {i-2} 0")
                    answers.append(str(sum(values[:i])))
        every()
        if 0<n<=4:
            for i,x in product(range(n),range(-2,3)):
                change(i,x)
                every()
        for _ in range(450):
            if n and rng.randrange(2):
                change(rng.randrange(n),rng.randint(-1000,1000))
            else:
                ask(*sorted([rng.randrange(n+1),rng.randrange(n+1)]))
        c.ops+=len(changes)
        cases.append((f"{n} {len(changes)}\n"+" ".join(map(str,initial))+"\n"+"\n".join(changes),"\n".join(answers)))
    cases.extend([("2 1 3 4 2 -1 -2",None),("2 1 3 4 2 -3 -2",None),
                  ("2 1 3 4 2 -2 1",None),("2 1 3 4 0 0 1",None),
                  ("2 0 9223372036854775807 1","native error"),
                  ("2 1 9223372036854775807 0 0 -1 1","native error")])
    if bit:
        cases.append(("2 1 -1 9223372036854775807 0 -1 1",None))
    c.compare(fixture(stage),[cls],cases)
    c.compare(f"read n: int\na: int[2]=5\nf: {stage}[1..=n] = a\n{update}(f,1,3)\nprint query(f,1,3),a[1]",
              [cls],[("2","13 5" if bit else "8 5"),("1",None)])
    decl=f"domain D = 1..=2\ndomain V = 1..=2\nf: {stage}[D]\n"
    for tail,msg in [
        ("query(f,1,3)","expected void"),
        (f"{update}(f,1,3)","expected index"),
        (f"{update}(f,index(V,1),3)","expected index"),
        (f"{update}(f,index(D,1),true)","expected int"),
        ("print query(f,index(V,1),2)","expected index"),
        ("x=f","cannot copy"),
        (f"a: int[V]=0\nb: {stage}[D]=a","mismatched initial"),
        (f"a: int[2,2]=0\nb: {stage}[D]=a","one-dimensional"),
        (f"b: {stage}[D]=5","expected int array")]:
        c.bad(decl+tail,msg)


def fenwick(c):
    sums(c,"fenwick")

def segtree(c):
    sums(c,"segtree")
    # Each ab represents x -> a*x+b mod 10. Apply left before right.
    src="""fn digit(x: int) -> int:
    return x % 10
fn compose(x: int, y: int) -> int:
    return digit(x / 10 * (y / 10)) * 10 + digit(digit(x) * (y / 10) + digit(y))
read n, q: int
read a: int[n]
t: segtree[n] using compose, 10 = a
repeat q:
    read op, x, y: int
    if op == 0:
        set(t,x,y)
    else:
        print query(t,x,y)
"""
    cases=[]
    rng=random.Random(915)
    for n in (0,1,3,8,11):
        values=[rng.randrange(100) for _ in range(n)]
        initial=" ".join(map(str,values))
        changes=[]
        answers=[]
        for step in range(13 if n else 1):
            if step:
                i=rng.randrange(n)
                values[i]=rng.randrange(100)
                changes.append(f"0 {i} {values[i]}")
            for i in range(n+1):
                for j in range(i,n+1):
                    changes.append(f"1 {i} {j}")
                    def apply(x):
                        for v in values[i:j]:
                            x=(x*(v//10)+v%10)%10
                        return x
                    answers.append(str((apply(1)-apply(0))%10*10+apply(0)))
        c.ops+=len(changes)
        cases.append((f"{n} {len(changes)}\n{initial}\n"+"\n".join(changes),"\n".join(answers)))
    c.compare(src,["SegTree"],cases)
    maximum="fn bigger(x: int, y: int) -> int:\n    return max(x,y)\n"
    c.compare(maximum+"t: segtree[3] using bigger, -9223372036854775808\nset(t,0,-3)\n"
              "u: segtree[1] using bigger, -7\nprint query(t,0,3),query(t,2,2),query(u,0,1)",
              ["SegTree"],[("","-3 -9223372036854775808 -7")])
    for fn in ["", "fn bigger(x: int) -> int:\n    return x\n",
               "fn bigger(x: int,y: int) -> bool:\n    return x < y\n",
               "extern cpp fn bigger(x: int,y: int) -> int\n"]:
        c.bad(fn+"t: segtree[1] using bigger, 0","ez merge function")
    for invalid in ("false","x","3 + 2","--1"):
        c.bad(maximum+"x=0\nt: segtree[3] using bigger, "+invalid,"integer literal")
    c.bad("t: segtree[3]\nprint prefix(t,1)","unsupported operation")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--cxx",default="g++")
    p.add_argument("--ezc",type=Path,required=True)
    p.add_argument("--stage",choices=STAGES)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="ez ps ") as temp:
        c=Checks(args,Path(temp))
        for stage in ([args.stage] if args.stage else STAGES):
            globals()[stage](c)
        print(f"PASS: {c.compiles} standalone builds, {c.runs} executions, {c.ops} commands, {c.rejects} rejected programs")
