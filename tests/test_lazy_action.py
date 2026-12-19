"""Check static action specialization, including composition order and identity."""
import random
from test_jobs import Job

SRC = """import ez.ds
import ez.core
import ez.testing
import ez.io
fn join(x: int,y: int) -> int:
    return MERGE
fn transform(x: int,d: int,n: int) -> int:
    return ACTION
fn then_tag(x: int,y: int) -> int:
    return COMPOSE
fn before(x: int,y: int) -> bool:
    return x < y

read a: int[-3..<6]
t: int[40] = 0
z: int[40] = 0
active: int[40] = 0
print choose[int,before](1,2), digit(65), next_seed(1), is_space(10), equal_elements(a,a)
print lazy_init[join](a,t,1,-3,6)
read m: int
repeat m:
    read l,r,tag: int
    lazy_update[join,transform,then_tag](t,z,active,1,-3,6,l,r,tag)
    read x,y: int
    print lazy_query[join,transform,then_tag](t,z,active,1,-3,6,x,y,IDENTITY)
"""


def main(job):
    for i,(merge,action,compose,identity,reduce,apply) in enumerate((
        ("x+y","n*d","y",0,sum,lambda x,d:d),
        ("min(x,y)","x+d","x+y",10**9,min,lambda x,d:x+d),
        ("max(x,y)","x+d","x+y",-10**9,max,lambda x,d:x+d),
        ("(x+y)%97","(x*(d/97)+n*(d%97))%97",
         "(x/97*(y/97))%97*97 + (x%97*(y/97)+y%97)%97",
         0,lambda a:sum(a)%97,lambda x,d:(x*(d//97)+d%97)%97),
    )):
        source = SRC.replace("MERGE",merge).replace("ACTION",action).replace("COMPOSE",compose)
        src = job.file("action.ez",source.replace("IDENTITY",str(identity)))
        rng = random.Random(10999+i)
        a = list(range(9))
        raw = [" ".join(map(str,a)),"300"]
        expected = ["1 10 48271 1 1",str(reduce(a))]
        for trial in range(300):
            l,r = (0,9) if trial%6 in (0,1) else sorted(rng.choices(range(10),k=2))
            tag = rng.randrange(97*97) if i==3 else rng.randrange(-4,5)
            a[l:r] = [apply(v,tag) for v in a[l:r]]
            x,y = (0,9) if trial%6==0 else sorted(rng.choices(range(10),k=2))
            raw.append(f"{l-3} {r-3} {tag} {x-3} {y-3}")
            expected.append(str(reduce(a[x:y]) if x<y else identity))
        for mode in ("--debug","--release"):
            result = job.invoke("OK","run",src,mode,data=("\n".join(raw)+"\n").encode())
            assert result["stdout"].splitlines()==expected,(i,mode)
    print("PASS 4 lazy actions x 300 updates and queries, debug and release")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
