from functools import lru_cache
from itertools import combinations, product


def case(rng,kind,l,r,x,w,k,d,e,m):
    n = len(w)
    slopes = sorted(rng.choices(range(-6,7),k=n),reverse=True)
    intercepts = rng.choices(range(-20,21),k=n)
    matrix = rng.choices(range(-20,21),k=d*d)
    if matrix:
        matrix[0] = -2**63
    body = [l,r,x,n,k,*w,*slopes,*intercepts,d,e,m,*matrix]

    @lru_cache(None)
    def merge(a,b):
        if b-a<2:
            return 0
        return sum(w[a:b])+min(merge(a,i)+merge(i,b) for i in range(a+1,b))
    def cost(splits):
        return sum(sum(w[a:b])**2 for a,b in zip((0,)+splits,splits+(n,)))
    expected = [min(max(l,x),r),merge(0,n),min(map(cost,combinations(range(1,n),k-1)))]
    for i in range(n):
        for pos in range(2*n):
            expected.append(min(slopes[j]*(pos-n)+intercepts[j] for j in range(i+1)))
            expected.append(min(slopes[j]*pos+intercepts[j] for j in range(n-1-i,n)))
    expected.extend(sum(matrix[i*d+k]*matrix[k*d+j] for k in range(d))%m
                    for i in range(d) for j in range(d))
    mat = [int(i==j)%m for i in range(d) for j in range(d)]
    for _ in range(e):
        mat = [sum(mat[i*d+k]*matrix[k*d+j] for k in range(d))%m for i in range(d) for j in range(d)]
    return kind," ".join(map(str,body)),expected+mat


def cases(rng):
    for x in (-2**63,-1,0,2**63-1):
        yield case(rng,"boundary",-2**63,2**63-1,x,[1],1,2,4,2_000_000_000)
    yield case(rng,"boundary",0,0,1,[0]*7,1,0,0,1)
    for a in product(range(3),repeat=4):
        for k in range(1,5):
            yield case(rng,"exhaustive",-3,1,k-4,a,k,2,k,1000)
    for _ in range(160):
        n = rng.randint(1,10)
        l,r = sorted(rng.choices(range(-200,201),k=2))
        yield case(rng,"random",l,r,rng.randint(-250,250),rng.choices(range(32),k=n),rng.randint(1,n),
                   rng.randint(1,5),rng.randint(0,9),rng.randint(1,2_000_000_000))
