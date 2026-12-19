"""Independent graph, flow, and tree checks against the embedded pure ez modules."""
from itertools import product
from random import Random

from test_jobs import Job


SOURCE = """import ez.collections
import ez.graph
import ez.tree
import ez.flow

q: int[queue_size(2)] = 0
queue_push(q,7)
queue_push(q,8)
first = queue_pop(q)
queue_push(q,9)
print first, queue_front(q), queue_count(q)
second = queue_pop(q)
third = queue_pop(q)
print second, third, queue_count(q)

h: int[heap_size(3)] = 0
heap_push(h,9223372036854775807,10)
heap_push(h,0,20)
heap_push(h,-9223372036854775808,30)
print heap_priority(h), heap_top(h)
while heap_count(h) > 0:
    print heap_pop(h)

g: int[graph_size(4,4)] = 0
graph_init(g,4)
add_edge(g,1,2,9223372036854775807)
add_edge(g,2,3,5)
add_edge(g,1,3,7)
add_edge(g,3,4,0)
d: int[1..=4] = 0
dijkstra(g,1,d)
print d[1], d[2], d[3], d[4]
graph_init(g,4)
print edge_count(g), first_edge(g,1)

read cases: int
repeat cases:
    read n, m: int
    graph: int[graph_size(n,m)] = 0
    network: int[flow_size(n,m)] = 0
    graph_init(graph,n)
    flow_init(network,n)
    repeat m:
        read u, v, w: int
        add_edge(graph,u,v,w)
        flow_add(network,u,v,w)
    dist: int[n+1] = 0
    for start in 1..=n:
        bfs(graph,start,dist)
        for v in 1..=n:
            print dist[v]
        dijkstra(graph,start,dist)
        for v in 1..=n:
            print dist[v]
    print maxflow(network,1,n)
    print maxflow(network,1,n)

read trees: int
repeat trees:
    read n, root: int
    tree: int[graph_size(n,2*(n-1))] = 0
    graph_init(tree,n)
    repeat n-1:
        read u, v: int
        add_undirected(tree,u,v,1)
    table: int[lca_size(n)] = 0
    lca_build(tree,root,table)
    for u in 1..=n:
        for v in 1..=n:
            print lca(table,u,v), tree_distance(table,u,v)
        print kth_ancestor(table,u,0), kth_ancestor(table,u,n)
"""


def corpus():
    rng = Random(20261219)
    expected = ["7 8 2", "8 9 0", "-9223372036854775808 30", "30", "20", "10",
                "0 9223372036854775807 7 7", "0 0"]
    graphs = [(2, []), (3, [(1, 2, 2**48), (2, 3, 2**48), (3, 1, 3)])]
    for n in range(2, 9):
        for _ in range(7):
            edges = [(*rng.sample(range(1, n+1), 2), rng.randrange(12)) for _ in range(rng.randrange(n*n+1))]
            graphs.append((n, edges))

    data = [str(len(graphs))]
    for n, edges in graphs:
        data.append(f"{n} {len(edges)}")
        data.extend(f"{u} {v} {w}" for u, v, w in edges)
        # Floyd-Warshall on the same directed multigraph, with and without weights.
        distances = []
        for weighted in (False, True):
            d = [[0 if u == v else float("inf") for v in range(n)] for u in range(n)]
            for u, v, w in edges:
                d[u-1][v-1] = min(d[u-1][v-1], w if weighted else 1)
            for k, i, j in product(range(n), repeat=3):
                d[i][j] = min(d[i][j], d[i][k]+d[k][j])
            distances.append(d)
        for i in range(n):
            for d in distances:
                expected.extend(str(x) if x != float("inf") else "-1" for x in d[i])
        cuts = []
        for bits in product((False, True), repeat=n-2):
            side = (None, True, *bits, False)
            cuts.append(sum(w for u, v, w in edges if side[u] and not side[v]))
        expected.extend((str(min(cuts)), "0"))

    sizes = (1, 2, 3, 4, 7, 8, 9, 16, 17, 31)
    data.append(str(len(sizes)))
    for n in sizes:
        order = rng.sample(range(1, n+1), n)
        data.append(f"{n} {order[0]}")
        paths = {order[0]: [order[0]]}
        for i, u in enumerate(order[1:], 1):
            parent = rng.choice(order[:i])
            paths[u] = paths[parent]+[u]
            data.append(f"{u} {parent}")
        for u in range(1, n+1):
            for v in range(1, n+1):
                both = set(paths[u]) & set(paths[v])
                ancestor = paths[u][len(both)-1]
                dist = len(paths[u])+len(paths[v])-2*len(both)
                expected.append(f"{ancestor} {dist}")
            expected.append(f"{u} 0")
    return ("\n".join(data)+"\n").encode(), expected


def main(job):
    src = job.file("graph.ez", SOURCE)
    data, expected = corpus()
    for profile in ("--debug", "--release"):
        report = job.invoke("OK", "run", src, profile, "--opt", data=data)
        actual = report["stdout"].splitlines()
        assert len(actual) == len(expected), (profile, len(actual), len(expected))
        for line, (want, got) in enumerate(zip(expected, actual), 1):
            assert want == got, (profile, line, want, got)
    invalid = job.file("negative.ez", """import ez.graph
g: int[graph_size(2,1)] = 0
graph_init(g,2)
add_edge(g,1,2,-1)
d: int[3] = 0
dijkstra(g,1,d)
""")
    job.invoke("RE", "run", invalid, "--debug")
    print("PASS graph library, 51 networks and 10 trees in both profiles")


if __name__ == "__main__":
    work = Job()
    try:
        main(work)
    finally:
        work.temp.cleanup()
