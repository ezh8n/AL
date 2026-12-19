from itertools import combinations,product


def case(kind,left,right,edges):
    n = left+right
    vertices = set(range(1,n+1))
    def covered(chosen):
        return all(a in chosen or b in chosen for a,b in edges)
    minimum = next(k for k in range(n+1) if any(map(covered,combinations(vertices,k))))
    def verify(actual):
        stream = iter(actual)
        assert next(stream) == minimum
        mate = {}
        cover = set()
        for u in sorted(vertices):
            mate[u] = next(stream)
            flag = next(stream)
            assert flag in (0,1)
            if flag:
                cover.add(u)
        pairs = [(u,v) for u,v in mate.items() if v>0]
        assert len(pairs)==2*minimum and all(v>=0 for v in mate.values())
        assert all(mate[v]==u and tuple(sorted((u,v))) in edges for u,v in pairs)
        assert covered(cover) and len(cover)==minimum
        assert next(stream)==(minimum==left)
        witness = {i for i in range(1,left+1) if next(stream)}
        if minimum < left:
            assert len({b for a,b in edges if a in witness}) < len(witness)
        else:
            assert not witness
        count = next(stream)
        if set(v for e in edges for v in e)==vertices:
            assert count==n-minimum
            idx = [next(stream) for _ in range(count)]
            assert all(1<=i<=len(edges) for i in idx)
            assert {v for i in idx for v in edges[i-1]}==vertices
        else:
            assert count==-1
        assert next(stream)==n-minimum
        succ = [(u,next(stream)) for u in sorted(vertices)]
        arcs = [(u,v) for u,v in succ if v]
        assert len(arcs)==len({v for u,v in arcs})==minimum and set(arcs)<=set(edges)
        assert next(stream,None) is None
    return kind, " ".join(map(str,[left,right,len(edges)]+[v for e in edges for v in e])),verify


def cases(rng):
    yield case("boundary",0,2,[])
    yield case("boundary",3,0,[])
    yield case("boundary",2,2,[(1,3),(1,3),(1,4),(2,3)])
    edges = list(product(range(1,4),range(4,7)))
    for mask in range(512):
        yield case("exhaustive",3,3,[e for i,e in enumerate(edges) if mask>>i&1])
    for _ in range(160):
        l,r = rng.randint(1,5),rng.randint(1,5)
        yield case("random",l,r,[(rng.randint(1,l),l+rng.randint(1,r)) for i in range(rng.randrange(21))])
