from itertools import product


def case(kind,n,root,edges):
    vertices = set(range(1,n+1))
    adj = {u:set() for u in vertices}
    for a,b in edges:
        adj[a].add(b)
        adj[b].add(a)
    def distances(start):
        dist = {start:0}
        for step in range(1,n):
            frontier = {v for x in dist for v in adj[x] if v not in dist}
            for v in frontier:
                dist[v] = step
        return dist
    d = {u:distances(u) for u in vertices}
    dep = d[root]
    subtree = {u:{v for v in vertices if dep[v] == dep[u]+d[u][v]} for u in vertices}
    parent = {u:next((v for v in adj[u] if dep[v]<dep[u]),0) for u in vertices}

    def verify(actual):
        stream = iter(actual)
        order = []
        for _ in vertices:
            u = next(stream)
            order.append(u)
            assert (next(stream),next(stream),next(stream)) == (parent[u],dep[u],len(subtree[u]))
        assert set(order)==vertices and list(map(dep.get,order))==sorted(dep.values())
        visits = [(next(stream),next(stream),next(stream)) for _ in vertices]
        order = [u for u,_,_ in visits]
        for i,(u,start,stop) in enumerate(visits):
            assert start == i and stop == i+len(subtree[u]) and set(order[i:stop]) == subtree[u]
        pos,heads = {},{}
        for u in sorted(vertices):
            heads[u],pos[u] = next(stream),next(stream)
            for v in sorted(vertices):
                ancestors = [k for k in vertices if {u,v} <= subtree[k]]
                assert next(stream)==next(stream)==max(ancestors,key=dep.get)
        assert set(pos.values())==set(range(n)) and heads[root]==root
        for u in vertices:
            assert sorted(pos[v] for v in subtree[u])==list(range(pos[u],pos[u]+len(subtree[u])))
            children = adj[u]-{parent[u]}
            if children:
                heavy = [v for v in children if heads[v]==heads[u]]
                assert len(heavy)==1 and pos[heavy[0]]==pos[u]+1
                assert len(subtree[heavy[0]])==max(len(subtree[v]) for v in children)
                assert all(heads[v]==v for v in children-set(heavy))
        ecc = {u:max(d[u].values()) for u in vertices}
        assert {next(stream) for _ in range(next(stream))}=={u for u in vertices if ecc[u]==min(ecc.values())}
        assert [next(stream) for _ in vertices]==[sum(d[u].values()) for u in sorted(vertices)]
        clone = {u:set(s) for u,s in adj.items()}
        for _ in range(n-2):
            leaf = min(u for u in vertices if len(clone[u])==1)
            u = clone[leaf].pop()
            assert next(stream)==u
            clone[u].remove(leaf)
        assert {(next(stream),next(stream)) for _ in edges}=={tuple(sorted(edge)) for edge in edges}
        assert next(stream,None) is None

    return kind," ".join(map(str,[n,root]+[v for pair in edges for v in pair])),verify


def cases(rng):
    for n in (1,2,12):
        yield case("boundary",n,1,[(u,u+1) for u in range(1,n)])
        yield case("boundary",n,n,[(1,u+1) for u in range(1,n)])
    for n in range(2,7):
        for parents in product(*(range(1,u) for u in range(2,n+1))):
            yield case("exhaustive",n,n,list(zip(parents,range(2,n+1))))
    for _ in range(125):
        n = rng.randint(2,20)
        labels = rng.sample(range(1,n+1),n)
        edges = [(labels[rng.randrange(i)],labels[i]) for i in range(1,n)]
        yield case("random",n,rng.choice(labels),edges)
