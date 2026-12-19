"""Platinum graph and tree checks. Each maximum construction has a known answer."""
from functools import lru_cache
from itertools import combinations, product

IDS = (1396, 1761, 2150, 2188, 11266, 11281, 11375, 11400, 11408,
       11438, 13306, 13510, 13511, 17412, 2162)


def row(seq):
    return " ".join(map(str, seq)) + "\n"


def rows(seq):
    return "".join(map(row, seq))


def lines(seq):
    return "".join(f"{x}\n" for x in seq)


def judge(pid, raw, want, got):
    if pid != 11281:
        return NotImplemented
    # Accept any assignment satisfying the clauses. The independent oracle decides SAT.
    it = iter(map(int, raw.split()))
    n, m = next(it), next(it)
    parts = got.split()
    if want.split()[0] == "0":
        return parts == ["0"]
    if len(parts) != n+1 or parts[0] != "1" or set(parts[1:]) - {"0", "1"}:
        return False
    def truth(x):
        return (parts[abs(x)] == "1") == (x > 0)
    for _ in range(m):
        a, b = next(it), next(it)
        if not (truth(a) or truth(b)):
            return False
    return True


def reach(edges, start, directed=False):
    seen = {start}
    changed = True
    while changed:
        changed = False
        for x, y in edges:
            if x in seen and y not in seen:
                changed = True
                seen.add(y)
            if not directed and y in seen and x not in seen:
                seen.add(x)
                changed = True
    return seen


def chain_plus(n, m):
    """Chain, then chords in span order. In the graph used below all edges lie on cycles."""
    for delta in range(1, n):
        for i in range(1, n-delta+1):
            if not m:
                return
            yield i, i+delta
            m -= 1


def static_tree(pid, rng):
    if pid == 1761:
        yield "boundary", "2\n1 2 7\n1\n2 1\n", "7\n"
    elif pid == 11438:
        yield "boundary", "2\n1 2\n1\n2 2\n", "2\n"
    elif pid == 13510:
        yield "boundary", "2\n2 1 10\n2\n1 1 1\n2 2 1\n", "1\n"
    else:
        yield "boundary", "2\n2 1 10\n2\n2 2 1 2\n2 2 1 1\n", "1\n2\n"
    n = 32
    parent = [0, 0] + [rng.randrange(1, i) for i in range(2, n+1)]
    cost = [0, 0] + [rng.randint(1, 10000) for _ in range(2, n+1)]
    data = [f"{n}\n"]
    for i in range(2, n+1):
        edge = rng.sample([i, parent[i]], 2)
        data.append(row(edge if pid == 11438 else edge+[cost[i]]))

    def lineage(x):
        path = []
        while x:
            path.append(x)
            x = parent[x]
        return path

    q = 100
    data.append(f"{q}\n")
    answers = []
    for t in range(q):
        u, v = rng.sample(range(1, n+1), 2)
        a, b = lineage(u), lineage(v)
        while a and b and a[-1] == b[-1]:
            ancestor = a.pop()
            b.pop()
        weights = [cost[x] for x in a+b]
        if pid in (1761, 11438):
            data.append(row((u, v)))
            answers.append(ancestor if pid == 11438 else sum(weights))
        elif pid == 13510:
            if t % 3 == 0:
                child = rng.randint(2, n)
                cost[child] = rng.randint(1, 10**6)
                data.append(row((1, child-1, cost[child])))
            else:
                data.append(row((2, u, v)))
                answers.append(max(weights))
        elif t % 2:
            route = a + [ancestor] + b[::-1]
            k = rng.randrange(1, len(route)+1)
            data.append(row((2, u, v, k)))
            answers.append(route[k-1])
        else:
            data.append(row((1, u, v)))
            answers.append(sum(weights))
    yield "random", "".join(data), lines(answers)

    n, q, w = (40000, 10000, 10000) if pid == 1761 else (100000, 100000, 10**6)
    edges = rows((i, i+1) if pid == 11438 else (i, i+1, w) for i in range(1, n))
    head = f"{n}\n" + edges + f"{q}\n"
    if pid == 1761:
        yield "limit", head+f"1 {n}\n"*q, f"{(n-1)*w}\n"*q
    elif pid == 11438:
        yield "limit", head+f"{n} 2\n"*q, "2\n"*q
    elif pid == 13510:
        yield "limit", head+"1 1 1\n2 1 100000\n"*(q//2), "1000000\n"*(q//2)
    else:
        data = head+"1 1 100000\n2 100000 1 90000\n"*(q//2)
        yield "limit", data, f"{(n-1)*w}\n10001\n"*(q//2)


def matching(pid, rng):
    weighted = pid == 11408
    if weighted:
        yield "boundary", "2 2\n2 1 0 2 9\n1 1 2\n", "2\n11\n"
    else:
        yield "boundary", "1 2\n0\n", "0\n"
    n, m = 8, 6
    choices = [[(j, rng.randint(0, 30)) for j in range(1, m+1) if rng.randrange(2)] for _ in range(n)]
    data = [f"{n} {m}\n"]
    for options in choices:
        fields = [len(options)]
        for j, w in options:
            fields.extend([j, w] if weighted else [j])
        data.append(row(fields))

    @lru_cache(None)
    def solve(i, taken):
        if i == n:
            return 0, 0
        best = solve(i+1, taken)
        for j, w in choices[i]:
            if j not in taken:
                count, neg_cost = solve(i+1, taken | {j})
                best = max(best, (count+1, neg_cost-w))
        return best
    count, neg_cost = solve(0, frozenset())
    yield "random", "".join(data), f"{count}\n" + (f"{-neg_cost}\n" if weighted else "")
    n = {2188: 200, 11375: 1000, 11408: 400}[pid]
    options = [f"{i} 10000" if weighted else str(i) for i in range(1, n+1)]
    yield "limit", f"{n} {n}\n"+row([n]+options)*n, f"{n}\n"+("4000000\n" if weighted else "")


def low_links(pid, rng):
    if pid == 11266:
        yield "boundary", "5 3\n1 2\n3 4\n4 5\n", "1\n4\n"
    else:
        yield "boundary", "2 1\n2 1\n", "1\n1 2\n"
    n = 14
    edges = [(rng.randint(1, i-1), i) for i in range(2, n+1)]
    pool = sorted(set(combinations(range(1, n+1), 2))-set(edges))
    edges.extend(rng.sample(pool, 4))
    rng.shuffle(edges)
    head = f"{n} {len(edges)}\n" + rows(edges)
    if pid == 11266:
        cuts = [i for i in range(1, n+1)
                if len(reach([e for e in edges if i not in e], 1 if i != 1 else 2)) < n-1]
        yield "random", head, f"{len(cuts)}\n"+row(cuts)
    else:
        bridges = [e for e in edges if len(reach([f for f in edges if f != e], 1)) < n]
        yield "random", head, f"{len(bridges)}\n"+rows(sorted(bridges))
    n = 10000 if pid == 11266 else 100000
    yield "limit", f"{n} {10*n}\n" + rows(chain_plus(n, 10*n)), "0\n"


def cases(pid, rng):
    r = rng.randint
    if pid in (1761, 11438, 13510, 13511):
        yield from static_tree(pid, rng)
    elif pid in (2188, 11375, 11408):
        yield from matching(pid, rng)
    elif pid in (11266, 11400):
        yield from low_links(pid, rng)
    elif pid == 1396:
        yield "boundary", "3 1\n1 2 1\n2\n1 3\n1 2\n", "-1\n1 2\n"
        n, m = 10, 13
        edges = [(u, v, w) for (u, v), w in zip(rng.sample(list(combinations(range(1, n+1), 2)), m),
                                               rng.sample(range(1, 150), m))]
        queries = list(combinations(range(1, n+1), 2))
        answers = []
        for a, b in queries:
            for w in sorted(w for _, _, w in edges):
                comp = reach([(u, v) for u, v, c in edges if c <= w], a)
                if b in comp:
                    answers.append(f"{w} {len(comp)}")
                    break
            else:
                answers.append("-1")
        data = f"{n} {m}\n"+rows(edges)+f"{len(queries)}\n"+rows(queries)
        yield "random", data, lines(answers)
        data = "100000 100000\n"+rows((i, i+1, i) for i in range(1, 100000))
        yield "limit", data+"1 100000 1000000\n100000\n"+"1 100000\n"*100000, "99999 100000\n"*100000
    elif pid == 2150:
        yield "boundary", "2 1\n1 2\n", "2\n1 -1\n2 -1\n"
        n = 16
        edges = rng.sample([(i, j) for i in range(1, n+1) for j in range(1, n+1) if i != j], 25)
        accessible = {i: reach(edges, i, True) for i in range(1, n+1)}
        groups = []
        for i in range(1, n+1):
            group = sorted(j for j in accessible[i] if i in accessible[j])
            if i == group[0]:
                groups.append(group+[-1])
        yield "random", "16 25\n"+rows(edges), f"{len(groups)}\n"+rows(groups)
        data = rows(chain_plus(10000, 99999))+"10000 1\n"
        yield "limit", "10000 100000\n"+data, "1\n"+row([*range(1, 10001), -1])
    elif pid == 11281:
        yield "boundary", "1 2\n1 1\n-1 -1\n", "0\n"
        for _ in range(3):
            def lit():
                return rng.choice([-1, 1])*r(1, 8)
            clauses = [(lit(), lit()) for _ in range(22)]
            def valid(bits):
                def truth(x):
                    return bits[abs(x)-1] == int(x > 0)
                return all(truth(a) or truth(b) for a, b in clauses)
            assignment = next((bits for bits in product((0, 1), repeat=8) if valid(bits)), None)
            want = "0\n" if assignment is None else "1\n"+row(assignment)
            yield "random", "8 22\n"+rows(clauses), want
        data = "10000 100000\n"+rows((-a, b) for a, b in chain_plus(10000, 100000))
        yield "limit", data, "1\n"+row([1]*10000)
    elif pid == 13306:
        yield "boundary", "2 2\n1\n1 1 2\n0 2\n1 1 2\n", "YES\nNO\n"
        parent = [0, 0] + [r(1, i-1) for i in range(2, 21)]
        ops = [(0, i) for i in range(2, 21)] + [(1, *rng.sample(range(1, 21), 2)) for _ in range(35)]
        rng.shuffle(ops)
        edges = [(parent[i], i) for i in range(2, 21)]
        answers = []
        for command, u, *v in ops:
            if command == 0:
                edges.remove((parent[u], u))
            else:
                answers.append("YES" if v[0] in reach(edges, u) else "NO")
        yield "random", "20 35\n"+lines(parent[2:])+rows(ops), lines(answers)
        data = "200000 200000\n"+lines(range(1, 200000))+"1 1 200000\n"
        data += "".join(f"0 {i}\n1 1 {i}\n" for i in range(200000, 1, -1))
        yield "limit", data, "YES\n"+"NO\n"*199999
    elif pid == 17412:
        # Enumerate every source-side cut in a small directed network.
        yield "boundary", "4 2\n1 3\n4 2\n", "0\n"
        n = 9
        pool = [(u, v) for u in range(1, n+1) for v in range(1, n+1) if u != v and max(u, v) > 2]
        edges = rng.sample(pool, 28)
        cost = n*n
        for bits in product((False, True), repeat=n-2):
            side = (False, True, False)+bits
            cost = min(cost, sum(side[u] and not side[v] for u, v in edges))
        yield "random", f"{n} 28\n"+rows(edges), f"{cost}\n"
        # The first BFS can commit 3 -> 5, so a later phase must use 5 -> 3.
        yield "boundary", "6 7\n1 3\n1 4\n3 5\n3 6\n4 5\n5 2\n6 2\n", "2\n"
        paths = "".join(f"1 {i}\n{i} 2\n" for i in range(3, 401))
        extra = rows((a+2, b+2) for a, b in chain_plus(398, 10000-2*398))
        yield "limit", "400 10000\n"+paths+extra, "398\n"
    elif pid == 2162:
        yield "boundary", "4\n0 0 2 2\n2 2 3 3\n4 4 5 5\n1 1 0 0\n", "2\n3\n"
        segments, cells = [], []
        for _ in range(40):
            a, b = sorted(rng.sample(range(-15, 16), 2))
            c = r(-15, 15)
            horizontal = r(0, 1)
            segments.append((a, c, b, c) if horizontal else (c, a, c, b))
            cells.append({(i, c) if horizontal else (c, i) for i in range(a, b+1)})
        edges = [(i, j) for i, j in combinations(range(40), 2) if cells[i] & cells[j]]
        groups = {frozenset(reach(edges, i)) for i in range(40)}
        yield "random", "40\n"+rows(segments), lines((len(groups), max(map(len, groups))))
        # All intersect the same point. Both endpoint orders occur.
        data = rows((-5000, i, 5000, -i) if i % 2 else (5000, -i, -5000, i) for i in range(3000))
        yield "limit", "3000\n"+data, "1\n3000\n"
    else:
        raise ValueError(pid)
