from functools import lru_cache
from math import comb, factorial


@lru_cache(maxsize=None)
def cycles(n,k):
    # Choose the cycle containing 0 and arrange its other members.
    if not k:
        return int(not n)
    return sum(comb(n-1,j-1)*factorial(j-1)*cycles(n-j,k-1) for j in range(1,n-k+2))


def fib(n, m):
    def multiply(a,b):
        return [[sum(a[i][k]*b[k][j] for k in range(2))%m for j in range(2)] for i in range(2)]
    a, b = [[1,0],[0,1]], [[1,1],[1,0]]
    while n:
        if n%2:
            a = multiply(a,b)
        b = multiply(b,b)
        n //= 2
    return a[0][1]


def case(kind,n,k,m,p,t):
    c = lambda x,y: comb(x,y) if y>=0 else 0
    b = n//2
    sets = [sum((-1)**(j-i)*comb(j,i)*i**n for i in range(j+1))//factorial(j) for j in range(n+1)]
    expected = [c(n,k)%103, c(n,k)%p, k%m, pow(k,t,m), c(n+b,b)*(n-b+1)//(n+1)%103,
                c(2*n,n)//(n+1)%103, sum(c(n,i)*c(b,k-i) for i in range(n+1))%103,
                sum(c(i,max(k,0)) for i in range(n+1))%103,
                sum(c(n,i)**2 for i in range(n+1))%103,
                sum((-1)**j*c(n,j)*factorial(n-j) for j in range(n+1))%m,
                sum(factorial(n)//(2**j*factorial(j)*factorial(n-2*j)) for j in range(b+1))%m]
    expected.extend(cycles(n,i)%m for i in range(n+1))
    expected.extend(v%m for v in sets)
    expected.extend((sum(sets)%m, fib(t,m)))
    return kind,f"{n} {k} {m} {p} {t}",expected


def cases(rng):
    for n,m,t in ((0,1,0),(1,2,1),(50,2_000_000_000,2**63-1)):
        yield case("boundary",n,n,m,2,t)
    for n in range(12):
        for k in range(-1,n+2):
            yield case("exhaustive",n,k,1000,3,n)
    for _ in range(220):
        yield case("random",rng.randrange(51),rng.randint(-1,55),rng.randint(1,2_000_000_000),
                   rng.choice([2,3,5,7,11,13,17]),rng.randrange(2**63))
