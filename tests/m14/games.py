from functools import lru_cache
from itertools import permutations,product


@lru_cache(maxsize=None)
def wins(piles,kind,k):
    if not any(piles):
        return kind=="misere"
    if kind=="moore":
        for reduced in product(*(range(x+1) for x in piles)):
            if 1<=sum(a!=b for a,b in zip(piles,reduced))<=k and not wins(reduced,kind,k):
                return True
        return False
    for i,x in enumerate(piles):
        for take in range(1,min(x,k if kind=="bounded" else x)+1):
            reduced = list(piles)
            reduced[i]-=take
            if kind=="stair" and i>0:
                reduced[i-1]+=take
            if not wins(tuple(reduced),kind,k):
                return True
    return False


def case(rng,kind,piles,k):
    n = len(piles)
    cost = [rng.randrange(9) for _ in range(n*n)]
    a = [rng.randint(-15,15) for _ in range(1<<n)]
    expected = [wins(piles,rule,k if rule in ("bounded","moore") else 1)
                for rule in ("normal","misere","bounded","moore","stair")]
    expected.extend(sum(x for s,x in enumerate(a) if s&mask==s) for mask in range(len(a)))
    expected.extend(a)
    expected.append(0 if n==1 else min(sum(cost[u*n+v] for u,v in zip((0,)+tour,tour+(0,)))
                                        for tour in permutations(range(1,n))))
    def grundy(u):
        following = {grundy(v) for v in range(u+1,n) if cost[u*n+v]%2}
        return min(set(range(n+1))-following)
    expected.extend([1,*map(grundy,range(n)),0])
    return kind," ".join(map(str,[n,k,*piles,*a,*cost])),expected


def cases(rng):
    yield case(rng,"boundary",(0,),1)
    yield case(rng,"boundary",(3,0),2**63-1)
    for piles in product(range(4),repeat=3):
        for k in range(1,4):
            yield case(rng,"exhaustive",piles,k)
    for _ in range(120):
        n = rng.randint(1,6)
        yield case(rng,"random",tuple(rng.choices(range(3),k=n)),rng.randint(1,n+1))
