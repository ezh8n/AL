"""AL DS fixtures compared to small independent models and the AL IR interpreter."""
import argparse
from collections import deque
from itertools import product
from pathlib import Path
import random
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
STAGES=["dsu"]


def execute(cmd, data="", status=0):
    r=subprocess.run(cmd,input=data.encode(),capture_output=True,timeout=180)
    assert r.returncode==status,(cmd,r.returncode,r.stdout[:300],r.stderr[:900])
    return r


def fixture(name):
    return (ROOT/"examples"/"m4"/(name+".al")).read_text()


class Checks:
    def __init__(self,p,dir):
        self.alc,self.cxx=p.alc.resolve(),p.cxx
        self.dir=dir
        self.ref=dir/"reference.exe"
        execute([self.cxx,"-std=c++20","-O0",ROOT/"tests/reference.cpp","-o",self.ref])
        self.rejects=self.runs=self.compiles=self.ops=0

    def bad(self,src,message):
        f=self.dir/"invalid.al"
        f.write_text(src)
        err=execute([self.alc,"check",f],status=1).stderr.decode()
        assert "AL:" in err and message in err,(src,message,err)
        self.rejects+=1

    def compare(self,src,types,cases):
        f=self.dir/"source.al"
        f.write_text(src)
        cpp=self.dir/"out.cpp"
        exe=self.dir/"native.exe"
        for profile in ("--debug","--release"):
            execute([self.alc,"export",f,"--target","cpp",profile,"--opt","-o",cpp])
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
                    assert b"AL runtime error at line" in native.stderr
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


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--cxx",default="g++")
    p.add_argument("--alc",type=Path,required=True)
    p.add_argument("--stage",choices=STAGES)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="al ps ") as temp:
        c=Checks(args,Path(temp))
        for stage in ([args.stage] if args.stage else STAGES):
            globals()[stage](c)
        print(f"PASS: {c.compiles} standalone builds, {c.runs} executions, {c.ops} commands, {c.rejects} rejected programs")
