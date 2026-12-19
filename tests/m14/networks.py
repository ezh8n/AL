from itertools import product


def case(rng,kind,n,edges):
    m = len(edges)
    score = [0]+rng.choices(range(-5,6),k=n)
    # Vertex potentials telescope around cycles, leaving nonnegative cost.
    costs = [rng.randrange(4)+score[a]-score[b] for a,b,l,h in edges]
    pairs = []
    for u,v,l,h in edges:
        a,b,c = rng.choices(range(-6,7),k=3)
        pairs.append((u,v,a,b,c,b+c-a-rng.randrange(6)))
    valid, bounded = [], []
    for flows in product(*(range(h+1) for _,_,_,h in edges)):
        d = [0]*(n+1)
        for (u,v,l,h),f in zip(edges,flows):
            d[u]+=f
            d[v]-=f
        if any(d[2:n]) or d[1]<0:
            continue
        valid.append((d[1],sum(f*w for f,w in zip(flows,costs))))
        if all(f>=l for f,(_,_,l,_) in zip(flows,edges)):
            bounded.append(d[1])
    maximum, cost = min(valid,key=lambda p:(-p[0],p[1]))
    options = [(0,)+bits for bits in product([0,1],repeat=n)]
    def closure(bits):
        if all(bits[a]<=bits[b] for a,b,l,h in edges):
            return sum(x*w for x,w in zip(bits,score))
        return -10**6
    def price(bits):
        return sum((2*x-1)*w for x,w in zip(bits,score))+sum(
            weights[2*bits[a]+bits[b]] for a,b,*weights in pairs)

    def verify(actual):
        stream = iter(actual)
        assert next(stream)==next(stream)==maximum
        def side():
            x = (0,)+tuple(next(stream) for _ in range(n))
            assert set(x)<={0,1}
            return x
        source = side()
        assert source[1] == 1 and source[n] == 0
        ids = sorted(next(stream) for _ in range(next(stream)))
        cross = [i for i,(u,v,l,h) in enumerate(edges) if source[u]>source[v]]
        assert ids == [2*i+1 for i in cross] and sum(edges[i][3] for i in cross)==maximum
        assert (next(stream),next(stream)) == (maximum,cost)
        assert next(stream)==bool(bounded)
        if bounded:
            assert (next(stream),next(stream)) == (min(bounded),max(bounded))
        assert next(stream)==closure(side())==max(map(closure,options))
        assert next(stream)==price(side())==min(map(price,options))
        assert next(stream,None) is None
    data = [n,m,*score[1:]]+[v for column in zip(*edges) for v in column]+costs+[v for row in pairs for v in row]
    return kind," ".join(map(str,data)),verify


def cases(rng):
    yield case(rng,"boundary",2,[])
    yield case(rng,"boundary",3,[(1,2,2,2),(2,3,0,1)])
    yield case(rng,"boundary",2,[(1,1,1,3),(2,1,0,2),(1,2,2,3),(1,2,1,2)])
    arcs = [(u,v,0,1) for u in range(1,4) for v in range(1,4) if u!=v]
    for mask in range(64):
        yield case(rng,"exhaustive",3,[e for i,e in enumerate(arcs) if mask>>i&1])
    for _ in range(210):
        n = rng.randint(2,6)
        edges = []
        for i in range(rng.randrange(7)):
            u,v = rng.choices(range(1,n+1),k=2)
            l,h = sorted(rng.choices(range(4),k=2))
            edges.append((u,v,l,h))
        yield case(rng,"random",n,edges)
