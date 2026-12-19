"""Schoolbook and sieve oracles. Large inputs have direct counts or a closed form."""
from math import isqrt
import operator
from functools import reduce

IDS = (1067,10531,17104,11385)


def row(a):
    return " ".join(map(str,a))+"\n"


def cases(pid,rng):
    for trial in range(9):
        k = "random" if trial else "boundary"
        n = rng.randint(2,70) if trial else 1
        if pid == 1067:
            x,y = ([rng.randint(0,100) for _ in range(n)] for _ in (0,1))
            yield k,row([n])+row(x)+row(y),max(sum(x[(i+j)%n]*y[j] for j in range(n)) for i in range(n))
        elif pid == 10531:
            a = rng.sample(range(1,301),n)
            b = rng.sample(range(1,701),n+12)
            good = {i+j for i in a for j in a+[0]}
            yield k,row([n,*a,len(b),*b]).replace(" ","\n"),sum(j in good for j in b)
        elif pid == 11385:
            m = rng.randint(1,80)
            x,y = [[rng.randint(1,1000000) for _ in range(z+1)] for z in (n,m)]
            sums = [0]*(m+n+1)
            for i,a in enumerate(x):
                for j,b in enumerate(y):
                    sums[i+j] += a*b
            yield k,row([n,m])+row(x)+row(y),reduce(operator.xor,sums)
        else:
            qs = [rng.randrange(4,302,2) for _ in range(n)] if trial else [4,6,8,10,12]
            primes = {p for p in range(2,302) if all(p%d for d in range(2,isqrt(p)+1))}
            yield k,row([len(qs),*qs]).replace(" ","\n"),row(sum(i<=v//2 and v-i in primes for i in primes) for v in qs)
    if pid == 1067:
        yield "limit","60000\n"+("100 "*59999+"100\n")*2,600000000
    elif pid == 10531:
        one = "200000\n" + "".join(f"{i}\n" for i in range(1,200001))
        yield "limit",one*2,200000
    elif pid == 11385:
        yield "limit","1000000 1000000\n"+("1000000 "*1000000+"1000000\n")*2,1000001*10**12
    elif pid == 17104:
        mark = bytearray([1])*1000001
        mark[:2] = bytes(2)
        for i in range(2,1001):
            if mark[i]:
                mark[i*i::i] = bytes(len(mark[i*i::i]))
        pairs = sum(mark[i]*mark[1000000-i] for i in range(500001))
        yield "limit","100000\n"+"1000000\n"*100000,f"{pairs}\n"*100000
