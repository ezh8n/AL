"""Independent path, reachability, and modular-arithmetic checks for Diamond A."""
from itertools import combinations

IDS = (5820, 13514, 13517, 13518, 16911, 17429)


def row(seq):
    return " ".join(map(str, seq)) + "\n"


def rows(seq):
    return "".join(map(row, seq))


def lines(seq):
    return "".join(f"{x}\n" for x in seq)


def path(adj, start, end):
    queue = [start]
    prev = {start: None}
    for u in queue:
        if u == end:
            route = []
            while u is not None:
                route.append(u)
                u = prev[u]
            return route[::-1]
        for v in adj[u]:
            if v not in prev:
                prev[v] = u
                queue.append(v)
    return []


def random_tree(n, rng):
    labels = rng.sample(range(1, n+1), n)
    edges = [(labels[i], labels[rng.randrange(i)]) for i in range(1, n)]
    rng.shuffle(edges)
    adj = [set() for _ in range(n+1)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return edges, adj


def race(rng):
    yield "boundary", "1 1\n", "-1\n"
    yield "boundary", "5 4\n0 1 0\n1 2 4\n1 3 1\n3 4 3\n", "1\n"
    yield "boundary", "4 5\n0 1 3\n1 2 1\n1 3 1\n", "-1\n"
    n = 32
    vertices = list(range(1, n+1))
    for _ in range(5):
        edges, adj = random_tree(n, rng)
        weight = {frozenset(e): rng.randint(0, 8) for e in edges}
        paths = []
        for a, b in combinations(vertices, 2):
            p = path(adj, a, b)
            length = sum(weight[frozenset((x, y))] for x, y in zip(p, p[1:]))
            paths.append((length, len(p)-1))
        k = rng.choice([d for d, _ in paths if d > 0] or [1])
        best = min((h for d, h in paths if d == k), default=-1)
        data = rows((x-1, y-1, weight[frozenset((x, y))]) for x, y in edges)
        yield "random", f"{n} {k}\n"+data, f"{best}\n"
    chain = rows((i-1, i, 8) for i in range(1, 200000))
    yield "limit", "200000 1000000\n"+chain, "125000\n"


def connectivity(rng):
    yield "boundary", "2 4\n3 1 2\n1 1 2\n2 1 2\n3 1 2\n", "0\n0\n"
    n = 24
    adj = [set() for _ in range(n+1)]
    data, out = ["24 1200\n"], []
    for i in range(1200):
        u, v = rng.sample(range(1, n+1), 2)
        if i % 3 == 0:
            op = 3
            out.append(int(bool(path(adj, u, v))))
        elif u in adj[v]:
            op = 2
            adj[u].remove(v)
            adj[v].remove(u)
        else:
            op = 1
            adj[u].add(v)
            adj[v].add(u)
        data.append(row((op, u, v)))
    yield "random", "".join(data), lines(out)
    # Long-lived chain and many short, overlapping cuts.
    data = "100000 100000\n" + rows((1, i, i+1) for i in range(1, 50001))
    data += "".join(f"2 {i} {i+1}\n3 1 50001\n1 {i} {i+1}\n3 1 50001\n" for i in range(1, 12501))
    yield "limit", data, "0\n1\n"*12500


def affine(rng):
    yield "boundary", "1 5\n5 1\n1 1 7\n4 1 1 0\n2 1 1 9\n6 1 1\n", "0\n9\n"
    n = 39
    edges, adj = random_tree(n, rng)
    descendants = {i: [v for v in range(1, n+1) if i in path(adj, 1, v)] for i in range(1, n+1)}
    data, out = ["39 600\n", rows(edges)], []
    values = [0]*(n+1)
    mod = 2**32
    for i in range(600):
        op = rng.randint(1, 6)
        u, v = rng.randint(1, n), rng.randint(1, n)
        command = [op, u]
        if op % 2:
            affected = descendants[u]
        else:
            command.append(v)
            affected = path(adj, u, v)
        if op >= 5:
            out.append(sum(values[x] for x in affected) % mod)
        else:
            k = rng.choice([0 if op > 2 else 1, 10**9, rng.randint(1, 10**9)])
            command.append(k)
            for x in affected:
                values[x] = (values[x]+k if op <= 2 else values[x]*k) % mod
        data.append(row(command))
    yield "random", "".join(data), lines(out)
    # The two halves of a chain remain uniform through all rounds.
    data = "500000 100000\n" + rows((i, i+1) for i in range(1, 500000))
    data += ("2 1 500000 1000000000\n3 250001 999999937\n4 1 500000 999999929\n"
             "5 250001\n6 500000 1\n")*20000
    a = b = 0
    out = []
    for _ in range(20000):
        a = (a+10**9)*999999929 % mod
        b = (b+10**9)*999999937*999999929 % mod
        out.extend((b*250000 % mod, (a+b)*250000 % mod))
    yield "limit", data, lines(out)


def cases(pid, rng):
    if pid == 5820:
        yield from race(rng)
        return
    if pid == 16911:
        yield from connectivity(rng)
        return
    if pid == 17429:
        yield from affine(rng)
        return
    if pid not in (13514, 13517, 13518):
        raise ValueError(pid)
    n = 48
    edges, adj = random_tree(n, rng)
    value = [rng.randint(1, 9) for _ in range(n+1)]
    white = set()
    data = [f"{n}\n"]
    if pid == 13514:
        yield "boundary", "2\n1 2\n5\n2 1\n1 1\n2 1\n1 1\n2 2\n", "-1\n0\n-1\n"
    else:
        command = "1 2 2" if pid == 13517 else "1 2"
        yield "boundary", "2\n1 1\n2 1\n1\n"+command+"\n", "1\n"
        data.append(row(value[1:]))
    data.extend((rows(edges), "500\n"))
    out = []
    for i in range(500):
        u, v = rng.randint(1, n), rng.randint(1, n)
        if pid == 13514:
            if i % 2:
                data.append(f"1 {u}\n")
                white.symmetric_difference_update([u])
            else:
                data.append(f"2 {u}\n")
                out.append(min((len(path(adj, u, w))-1 for w in white), default=-1))
        else:
            weights = [value[x] for x in path(adj, u, v)]
            if pid == 13517:
                k = rng.randint(1, len(weights))
                data.append(f"{u} {v} {k}\n")
                out.append(sorted(weights)[k-1])
            else:
                data.append(f"{u} {v}\n")
                out.append(len(set(weights)))
    yield "random", "".join(data), lines(out)
    n = 100000
    data = ["100000\n"]
    if pid != 13514:
        data.append(row(range(1, n+1)))
    data.extend((rows((i, i+1) for i in range(1, n)), "100000\n"))
    if pid == 13514:
        data.extend(f"1 {i}\n2 100000\n" for i in range(1, 50001))
        out = range(99999, 49999, -1)
    elif pid == 13517:
        data.extend(f"100000 1 {k}\n" for k in range(1, n+1))
        out = range(1, n+1)
    else:
        out = []
        for i in range(1, n+1):
            v = (7919*i) % n+1
            data.append(f"{i} {v}\n")
            out.append(abs(i-v)+1)
    yield "limit", "".join(data), lines(out)
