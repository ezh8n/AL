"""Compare cyclic convolution and transform round trips with schoolbook counts."""
from itertools import product
import random
from test_jobs import Job


def main(job):
    src = job.file("poly.ez","""import ez.poly
read count: int
repeat count:
    read p,n: int
    read a: int[n]
    read b: int[n]
    c: int[n] = 0
    for i in 0..<n:
        c[i] = a[i]
    ntt(a,p,false)
    ntt(a,p,true)
    square_mod(c,p)
    for i in 0..<n:
        print a[i],c[i]
    convolve_mod(a,b,p)
    for i in 0..<n:
        print a[i]
""")
    rng = random.Random(1710411385)
    raw,expect = [],[]
    for p in [998244353,1004535809]:
        for n in [1,2,4,8,16,32,64,128]:
            rows = list(product((0,1,p-1),repeat=n)) if n<=4 else []
            rows.extend([rng.randrange(p) for _ in range(n)] for _ in range(7))
            for x in rows:
                y = [rng.randrange(p) for _ in range(n)]
                raw.append(" ".join(map(str,[p,n,*x,*y])))
                def coefficient(b,k):
                    return sum(v*b[(k-i)%n] for i,v in enumerate(x))%p
                for i,v in enumerate(x):
                    expect.extend([v,coefficient(x,i)])
                expect.extend(coefficient(y,i) for i in range(n))
    data = (str(len(raw))+"\n"+"\n".join(raw)+"\n").encode()
    for mode in ("--debug","--release"):
        got = job.invoke("OK","run",src,mode,data=data)["stdout"]
        assert list(map(int,got.split()))==expect
    print(f"PASS {len(raw)} cyclic products, squares and round trips in both profiles")


if __name__=="__main__":
    j=Job()
    try:
        main(j)
    finally:
        j.temp.cleanup()
