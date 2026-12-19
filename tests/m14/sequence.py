from itertools import combinations, product


def case(kind,a,k):
    n = len(a)
    keys = sorted(set(a))
    lis = 0
    best = 0
    for size in range(n+1):
        for sub in combinations(a,size):
            if sorted(set(sub))==list(sub):
                lis = max(lis,size)
            if sum(map(abs,sub))<=k:
                best = max(best,sum(sub))
    def check(actual):
        stream = iter(actual)
        assert next(stream)==len(keys)
        assert [next(stream) for _ in a]==[keys.index(v) for v in a]
        assert next(stream)==next(stream)==lis
        pos = [next(stream) for _ in range(lis)]
        assert all(0<=i<n for i in pos) and pos==sorted(set(pos))
        values = [a[i] for i in pos]
        assert values==sorted(set(values))
        if n:
            assert next(stream)==max(sum(a[i:j]) for i in range(n) for j in range(i+1,n+1))
        assert next(stream)==best
        assert (next(stream),next(stream))==(sum(x<k for x in a),sum(x<=k for x in a))
        assert list(stream)==sorted(a,reverse=True)
    return kind," ".join(map(str,[n,k,*a])),check


def cases(rng):
    yield case("boundary",[],0)
    yield case("boundary",[-4,-3,-2],2)
    for a in product([-1,0,1],repeat=5):
        yield case("exhaustive",a,1)
    for _ in range(150):
        yield case("random",rng.choices(range(-10,11),k=rng.randrange(12)),rng.randint(0,20))
