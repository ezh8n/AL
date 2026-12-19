from itertools import combinations, product


def walks(n, edges, start):
    # The t-th row contains the minimum cost among all walks with at most
    # t edges. Improvement on step n certifies a reachable negative cycle.
    cost = {start: 0}
    for _ in range(n):
        previous = cost.copy()
        for a,b,w in edges:
            if a in previous:
                via = previous[a]+w
                cost[b] = min(cost.get(b,via),via)
    return cost, previous == cost


def partition(vertices, edges):
    color = {v:v for v in vertices}
    for a,b,_ in edges:
        if a in color and b in color:
            left, right = color[a],color[b]
            color = {v:(left if c == right else c) for v,c in color.items()}
    return color


def component_count(color):
    return len(set(color.values()))


def verify(n, edges, actual):
    values = iter(actual)
    vertices = set(range(1,n+1))
    m = len(edges)
    counts = partition(vertices,edges)
    size = n-component_count(counts)
    dist = {u:walks(n,edges,u) for u in vertices}
    reach = {u:set(dist[u][0]) for u in vertices}
    dag = all(u not in reach[v] for u,v,_ in edges)
    paired = {(u,v) for u,v,_ in edges}
    tree = len(paired) == m == 2*(n-1) and size == n-1 and all((v,u) in paired for u,v in paired)
    assert [next(values) for _ in range(4)] == [dag, m == size == n-1, tree, all(w >= 0 for a,b,w in edges)]
    for u in sorted(vertices):
        assert [next(values) for _ in range(next(values))] == [i+1 for i,e in enumerate(edges) if e[0] == u]
    order = [next(values) for _ in range(next(values))]
    assert len(order) == len(set(order)) and set(order) <= vertices and (len(order) == n) == dag
    # The residual graph has no zero-indegree vertex. Every emitted vertex
    # appears strictly after its predecessors.
    for v in vertices:
        preds = [u for u,b,_ in edges if b == v]
        if v in order:
            assert all(u in order and order.index(u)<order.index(v) for u in preds)
        else:
            assert any(u not in order for u in preds)
    unit, ok = walks(n, [(u,v,1) for u,v,w in edges], 1)
    assert ok and [next(values) for _ in vertices] == [unit.get(v,-1) for v in sorted(vertices)]
    binary, ok = walks(n, [(u,v,abs(w)%2) for u,v,w in edges], 1)
    assert ok and [next(values) for _ in vertices] == [binary.get(v,-1) for v in sorted(vertices)]
    assert ok and [next(values) for _ in vertices] == [binary.get(v,-1) for v in sorted(vertices)]
    for starts in ([1],sorted(vertices)):
        good = all(dist[v][1] for v in starts)
        assert next(values) == good
        if good:
            for u in starts:
                d = dist[u][0]
                for v in sorted(vertices):
                    assert (next(values),next(values)) == (v in d,d.get(v,0))
    cost = min(sum(w for _,_,w in sub) for sub in combinations(edges,size)
               if component_count(partition(vertices,sub)) == n-size)
    for _ in range(2):
        assert next(values) == cost and next(values) == size
        ids = [next(values) for _ in range(size)]
        assert all(1 <= i <= 2*m for i in ids)
        chosen = [edges[(i-1)//2] for i in ids]
        assert sum(w for _,_,w in chosen) == cost and component_count(partition(vertices,chosen)) == n-size
    k = next(values)
    labels = [0]+[next(values) for _ in vertices]
    assert set(labels[1:]) == set(range(1,k+1))
    for u,v in product(vertices,repeat=2):
        assert (labels[u] == labels[v]) == (v in reach[u] and u in reach[v])
        if v in reach[u]:
            assert labels[u] >= labels[v]
    def satisfies(bits):
        return all((bits[u-1] != (w<0)) or (bits[v-1] != abs(w)%2) for u,v,w in edges)
    sat = any(map(satisfies, product([0,1],repeat=n)))
    assert next(values) == sat
    if sat:
        assignment = [next(values) for _ in vertices]
        assert set(assignment) <= {0,1} and satisfies(assignment)
    k = next(values)
    removed = {v:partition(vertices-{v},edges) for v in vertices}
    for v in sorted(vertices):
        assert next(values) == (component_count(removed[v]) > n-size)
    blocks = []
    for i in range(m):
        assert next(values) == (component_count(partition(vertices,edges[:i]+edges[i+1:])) > n-size)
        blocks.append(next(values))
    assert set(blocks) == set(range(1,k+1))
    for i,j in combinations(range(m),2):
        endpoints = set(edges[i][:2]+edges[j][:2])
        # Two non-loop edges share a block iff their remaining endpoints
        # stay connected after deleting any single vertex.
        same = all(a != b for a,b,_ in (edges[i],edges[j])) and all(
            len({color[x] for x in endpoints if x in color}) <= 1 for color in [counts,*removed.values()])
        assert (blocks[i] == blocks[j]) == same
    assert next(values,None) is None


def case(kind,n,edges):
    body = [n,len(edges)]+[v for e in edges for v in e]
    return kind," ".join(map(str,body)),lambda actual:verify(n,edges,actual)


def cases(rng):
    yield case("boundary",1,[])
    yield case("boundary",1,[(1,1,-1),(1,1,2)])
    yield case("boundary",4,[(1,2,0),(2,1,1),(3,4,-2),(4,3,-1)])
    yield case("boundary",3,[(1,2,0),(2,3,0),(3,2,1),(2,1,1)])
    yield case("boundary",4,[(1,2,0),(1,2,0),(2,3,-1),(3,4,1)])
    pairs = [(u,v,(u+v)%2) for u,v in product(range(1,4),repeat=2)]
    for mask in range(1<<len(pairs)):
        yield case("exhaustive",3,[e for i,e in enumerate(pairs) if mask>>i&1])
    for _ in range(350):
        n = rng.randint(1,7)
        edges = [(rng.randint(1,n),rng.randint(1,n),rng.randint(-3,6)) for _ in range(rng.randrange(11))]
        yield case("random",n,edges)
