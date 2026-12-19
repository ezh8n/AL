"""Gold A. Small exhaustive references and separate full-size structured cases."""
from functools import lru_cache
from itertools import combinations, permutations, product
from math import isqrt, inf


IDS = (
    1005, 1068, 1167, 1197, 1202, 1208, 1238, 1253, 1275, 1300, 1311, 1504,
    1520, 1644, 1647, 1655, 1700, 1707, 1715, 1717, 1744, 1753, 1766, 1806,
    1865, 1916, 1931, 1937, 1949, 1967, 1976, 2098, 2110, 2143,
)


def row(seq):
    return " ".join(map(str, seq)) + "\n"


def rows(seq):
    return "".join(map(row, seq))


def lines(seq):
    return "".join(f"{v}\n" for v in seq)


def pairs(n, count):
    """Forward edges ordered by increasing span, starting with a Hamiltonian chain."""
    gap = 1
    while count:
        for i in range(1, n-gap+1):
            yield i, i+gap
            count -= 1
            if not count:
                return
        gap += 1
        if gap == n:
            raise ValueError("too many edges")


def floyd(n, edges, undirected=False):
    d = [[inf]*(n+1) for _ in range(n+1)]
    for i in range(1, n+1):
        d[i][i] = 0
    for a, b, w in edges:
        d[a][b] = min(d[a][b], w)
        if undirected:
            d[b][a] = d[a][b]
    for k in range(1, n+1):
        for i in range(1, n+1):
            for j in range(1, n+1):
                d[i][j] = min(d[i][j], d[i][k]+d[k][j])
    return d


def diameter_case(pid, n, edges):
    if pid == 1967:
        return f"{n}\n" + rows(sorted(edges))
    adj = [[i] for i in range(n+1)]
    for u, v, w in edges:
        adj[u].extend((v, w))
        adj[v].extend((u, w))
    return f"{n}\n" + rows(a+[-1] for a in adj[1:])


def shortest_cases(pid, rng):
    boundary = {
        1238: ("2 2 1\n1 2 100\n2 1 1\n", "101\n"),
        1504: ("3 0\n1 3\n", "-1\n"),
        1753: ("3 2\n2\n2 1 10\n2 1 2\n", "2\n0\nINF\n"),
        1916: ("2\n2\n1 2 0\n1 2 7\n1 2\n", "0\n"),
    }
    yield "boundary", *boundary[pid]
    n = 10
    edges = [(u, u % n+1, rng.randint(1, 10)) for u in range(1, n+1)]
    for u, v in permutations(range(1, n+1), 2):
        if v != u % n+1 and rng.random() < .2 and (pid != 1504 or (u < v and (u, v) != (1, n))):
            edges.append((u, v, rng.randint(1, 10)))
    d = floyd(n, edges, pid == 1504)
    m = len(edges)
    body = rows(edges)
    if pid == 1238:
        longest = max(d[4][i]+d[i][4] for i in range(1, n+1))
        yield "random", f"{n} {m} 4\n" + body, f"{longest}\n"
        # Uniform costs on a bidirectional star, extra edges too costly to help.
        star = [(a, b, 1) for i in range(2, 1001) for a, b in ((1, i), (i, 1))]
        extra = ((i+1, j+1, 100) for i, j in pairs(999, 10000-len(star)))
        yield "limit", "1000 10000 1\n" + rows(star) + rows(extra), "2\n"
    elif pid == 1504:
        ans = min(d[1][u]+d[u][v]+d[v][n] for u, v in ((2, 7), (7, 2)))
        yield "random", f"{n} {m}\n" + body + "2 7\n", f"{ans}\n"
        data = rows((i, j, 1 if j == i+1 else 1000) for i, j in pairs(800, 200000))
        yield "limit", "800 200000\n" + data + "798 2\n", "799\n"
    elif pid == 1753:
        yield "random", f"{n} {m}\n4\n" + body, lines(d[4][1:])
        # Star costs beat every path composed of extra arcs.
        star = "".join(f"1 {i} 1\n" for i in range(2, 20001))
        extra = rows((i+1, j+1, 10) for i, j in pairs(19999, 280001))
        yield "limit", "20000 300000\n1\n" + star + extra, "0\n" + "1\n"*19999
    else:
        yield "random", f"{n}\n{m}\n" + body + "1 10\n", f"{d[1][10]}\n"
        data = rows((i, j, 1 if j == i+1 else 99999) for i, j in pairs(1000, 100000))
        yield "limit", "1000\n100000\n" + data + "1 1000\n", "999\n"


def mst_cases(pid, rng):
    parts = 1 if pid == 1197 else 2
    if parts == 1:
        yield "boundary", "2 1\n1 2 -1000000\n", "-1000000\n"
    else:
        yield "boundary", "2 1\n1 2 1\n", "0\n"
    n = 6
    edges = [(a, b, rng.randint(-5 if parts == 1 else 1, 13)) for a, b in pairs(n, 10)]
    # Exhaust all forests of the target size. A forest with e edges has n-e components.
    def forest(choice):
        labels = list(range(n+1))
        for u, v, _ in choice:
            left, right = labels[u], labels[v]
            if left == right:
                return False
            labels = [left if x == right else x for x in labels]
        return True
    best = min(sum(w for _, _, w in c) for c in combinations(edges, n-parts) if forest(c))
    yield "random", f"{n} {len(edges)}\n" + rows(edges), f"{best}\n"
    n = 10000 if parts == 1 else 100000
    cheap = -1 if parts == 1 else 1
    data = rows((u, v, cheap if v == u+1 else 1000) for u, v in pairs(n, 10*n))
    yield "limit", f"{n} {10*n}\n" + data, f"{cheap*(n-parts)}\n"


def grid_cases(pid, rng):
    grid = [[rng.randint(1, 30) for _ in range(7)] for _ in range(6 if pid == 1520 else 7)]
    h, w = len(grid), len(grid[0])

    @lru_cache(None)
    def solve(i, j):
        if pid == 1520 and (i, j) == (h-1, w-1):
            return 1
        options = []
        for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
            if 0 <= a < h and 0 <= b < w:
                diff = grid[a][b]-grid[i][j]
                if (diff < 0 if pid == 1520 else diff > 0):
                    options.append(solve(a, b))
        return sum(options) if pid == 1520 else 1+max(options, default=0)

    if pid == 1520:
        yield "boundary", "1 1\n9\n", "1\n"
        grid[0][0] = 40
        grid[-1][-1] = 1
        yield "random", f"{h} {w}\n" + rows(grid), f"{solve(0,0)}\n"
        # A descending rim along the top and right is the only path.
        rim = row(range(2000, 1500, -1)) + rows([10000]*499+[1500-i] for i in range(499))
        yield "limit", "500 500\n" + rim, "1\n"
        yield "boundary", "3 4\n7 6 5 4\n6 5 4 3\n5 4 3 2\n", "10\n"
    else:
        yield "boundary", "1\n1000000\n", "1\n"
        best = max(solve(i, j) for i in range(h) for j in range(w))
        yield "random", f"{h}\n" + rows(grid), f"{best}\n"
        snake = (list(range(i*500+1, i*500+501))[::(-1)**i] for i in range(500))
        yield "limit", "500\n" + rows(snake), "250000\n"


def cases(pid, rng):
    r = rng.randint
    if pid in (1238, 1504, 1753, 1916):
        yield from shortest_cases(pid, rng)
    elif pid in (1197, 1647):
        yield from mst_cases(pid, rng)
    elif pid in (1520, 1937):
        yield from grid_cases(pid, rng)
    elif pid == 1005:
        yield "boundary", "1\n2 1\n0 0\n2 1\n1\n", "0\n"
        times = [r(0, 100) for _ in range(12)]
        edges = rng.sample(list(combinations(range(1, 13), 2)), 24)
        def finish(i):
            return times[i-1]+max((finish(u) for u, v in edges if v == i), default=0)
        yield "random", "1\n12 24\n" + row(times) + rows(edges) + "12\n", f"{finish(12)}\n"
        data = "1\n1000 100000\n" + row([100000]*1000) + rows(pairs(1000, 100000)) + "1000\n"
        yield "limit", data, "100000000\n"
    elif pid == 1068:
        yield "boundary", "1\n-1\n0\n", "0\n"
        parent, cut = [-1] + [r(0, i-1) for i in range(1, 20)], r(1, 19)
        def leaves(u):
            children = [i for i, p in enumerate(parent) if p == u and i != cut]
            return sum(map(leaves, children)) if children else 1
        yield "random", "20\n" + row(parent) + f"{cut}\n", f"{leaves(0)}\n"
        yield "limit", "50\n" + row([49]*49+[-1]) + "0\n", "48\n"
    elif pid in (1167, 1967):
        n = 2 if pid == 1167 else 1
        yield "boundary", diameter_case(pid, n, [(1, 2, 1)] if n == 2 else []), f"{n-1}\n"
        edges = [(r(1, i-1), i, r(1, 100)) for i in range(2, 16)]
        d = floyd(15, edges, True)
        yield "random", diameter_case(pid, 15, edges), f"{max(max(a[1:]) for a in d[1:])}\n"
        n, w = (100000, 10000) if pid == 1167 else (10000, 100)
        chain = ((i, i+1, w) for i in range(1, n))
        yield "limit", diameter_case(pid, n, chain), f"{w*(n-1)}\n"
    elif pid == 1202:
        yield "boundary", "1 1\n2 10\n1\n", "0\n"
        jewels = [(r(0, 10), r(0, 20)) for _ in range(7)]
        bags = [r(1, 10) for _ in range(4)]
        def best(i, left):
            if i == len(bags):
                return 0
            choices = [best(i+1, left)]
            for j in left:
                if jewels[j][0] <= bags[i]:
                    choices.append(jewels[j][1]+best(i+1, left-{j}))
            return max(choices)
        yield "random", "7 4\n" + rows(jewels) + lines(bags), f"{best(0,set(range(7)))}\n"
        yield "limit", "300000 300000\n" + "1000000 1000000\n"*300000 + "100000000\n"*300000, "300000000000\n"
    elif pid == 1208:
        yield "boundary", "1 0\n0\n", "1\n"
        a, target = [r(-9, 9) for _ in range(15)], r(-9, 9)
        count = sum(sum(c) == target for k in range(1, 16) for c in combinations(a, k))
        yield "random", f"15 {target}\n" + row(a), f"{count}\n"
        yield "limit", "40 0\n" + row([0]*40), f"{2**40-1}\n"
    elif pid == 1253:
        yield "boundary", "2\n0 0\n", "0\n"
        a = [r(-10, 10) for _ in range(25)]
        good = sum(any(u+v == x for u, v in combinations(a[:i]+a[i+1:], 2)) for i, x in enumerate(a))
        yield "random", "25\n" + row(a), f"{good}\n"
        yield "limit", "2000\n" + row([10**9]*2000), "0\n"
    elif pid == 1275:
        yield "boundary", "1 1\n-2147483648\n1 1 1 2147483647\n", "-2147483648\n"
        a = [r(-10, 10) for _ in range(13)]
        data, answers = ["13 50\n", row(a)], []
        for _ in range(50):
            x, y, p, value = r(1, 13), r(1, 13), r(1, 13), r(-100, 100)
            data.append(row((x, y, p, value)))
            answers.append(sum(a[min(x, y)-1:max(x, y)]))
            a[p-1] = value
        yield "random", "".join(data), lines(answers)
        data = "100000 100000\n" + row([1]*100000) + "".join(f"100000 1 {i} 0\n" for i in range(1, 100001))
        yield "limit", data, lines(range(100000, 0, -1))
    elif pid == 1300:
        yield "boundary", "1\n1\n", "1\n"
        k = r(1, 23*23)
        products = sorted(i*j for i in range(1, 24) for j in range(1, 24))
        yield "random", lines((23, k)), f"{products[k-1]}\n"
        # Count under the hyperbola via symmetry about its diagonal.
        n, k = 100000, 10**9
        lo, hi = 1, k
        while lo < hi:
            mid = (lo+hi)//2
            root = isqrt(mid)
            total = 2*sum(min(n, mid//i) for i in range(1, root+1))-root*root
            if total < k:
                lo = mid+1
            else:
                hi = mid
        yield "limit", lines((n, k)), f"{lo}\n"
    elif pid == 1311:
        yield "boundary", "1\n10000\n", "10000\n"
        a = [[r(1, 10000) for _ in range(7)] for _ in range(7)]
        best = min(sum(a[i][j] for i, j in enumerate(p)) for p in permutations(range(7)))
        yield "random", "7\n" + rows(a), f"{best}\n"
        yield "limit", "20\n" + row([10000]*20)*20, "200000\n"
    elif pid == 1644:
        yield "boundary", "1\n", "0\n"
        n = r(100, 500)
        primes = [x for x in range(2, n+1) if all(x % i for i in range(2, isqrt(x)+1))]
        count = sum(sum(primes[i:j]) == n for i, j in combinations(range(len(primes)+1), 2))
        yield "random", f"{n}\n", f"{count}\n"
        n = 4000000
        prime = bytearray([1])*(n+1)
        for p in range(2, isqrt(n)+1):
            if prime[p]:
                prime[p*p::p] = bytes((n-p*p)//p+1)
        prefix = {0}
        total = count = 0
        for p in range(2, n+1):
            if prime[p]:
                total += p
                count += total-n in prefix
                prefix.add(total)
        yield "limit", f"{n}\n", f"{count}\n"
    elif pid == 1655:
        yield "boundary", "2\n10000\n-10000\n", "10000\n-10000\n"
        a = [r(-10000, 10000) for _ in range(101)]
        yield "random", "101\n" + lines(a), lines(sorted(a[:i+1])[i//2] for i in range(101))
        yield "limit", "100000\n" + "-10000\n10000\n"*50000, "-10000\n"*100000
    elif pid == 1700:
        yield "boundary", "1 3\n1 2 1\n", "2\n"
        seq = [r(1, 5) for _ in range(15)]

        @lru_cache(None)
        def unplug(i, sockets):
            if i == len(seq):
                return 0
            if seq[i] in sockets or len(sockets) < 3:
                return unplug(i+1, sockets | {seq[i]})
            return 1+min(unplug(i+1, (sockets-{s}) | {seq[i]}) for s in sockets)

        yield "random", "3 15\n" + row(seq), f"{unplug(0, frozenset())}\n"
        yield "limit", "100 100\n" + row(range(1, 101)), "0\n"
    elif pid == 1707:
        yield "boundary", "2\n2 1\n1 2\n5 3\n3 4\n4 5\n5 3\n", "YES\nNO\n"
        data, answers = ["5\n"], []
        for _ in range(5):
            edges = rng.sample(list(combinations(range(1, 9), 2)), r(4, 11))
            data.extend((f"8 {len(edges)}\n", rows(edges)))
            ok = any(all(c[u-1] != c[v-1] for u, v in edges) for c in product((0, 1), repeat=8))
            answers.append("YES" if ok else "NO")
        yield "random", "".join(data), lines(answers)
        bipartite = rows((i+1, 10001+(i+j) % 10000) for i in range(10000) for j in range(20))
        yield "limit", "5\n" + ("20000 200000\n"+bipartite)*5, "YES\n"*5
    elif pid == 1715:
        yield "boundary", "1\n1\n", "0\n"
        a = [r(1, 100) for _ in range(7)]

        @lru_cache(None)
        def combine(s):
            if len(s) == 1:
                return 0
            return min(s[i]+s[j]+combine(tuple(sorted(s[:i]+s[i+1:j]+s[j+1:]+(s[i]+s[j],))))
                       for i, j in combinations(range(len(s)), 2))

        yield "random", "7\n" + lines(a), f"{combine(tuple(a))}\n"
        n = 100000
        height = (n-1).bit_length()
        cost = 1000*(n*(height+1)-2**height)
        yield "limit", f"{n}\n" + "1000\n"*n, f"{cost}\n"
    elif pid == 1717:
        yield "boundary", "1 2\n1 0 0\n1 1 0\n", "YES\nNO\n"
        group = list(range(21))
        data, answers = ["20 100\n"], []
        for i in range(100):
            x, y = r(0, 20), r(0, 20)
            data.append(row((i % 2, x, y)))
            if i % 2:
                answers.append("YES" if group[x] == group[y] else "NO")
            else:
                group = [group[x] if z == group[y] else z for z in group]
        yield "random", "".join(data), lines(answers)
        data = rows((0, i, i+1) for i in range(99998))
        yield "limit", "1000000 100000\n" + data + "1 0 99998\n1 0 1000000\n", "YES\nNO\n"
    elif pid == 1744:
        yield "boundary", "1\n-1000\n", "-1000\n"
        a = tuple(r(-5, 5) for _ in range(10))

        @lru_cache(None)
        def score(xs):
            if not xs:
                return 0
            choices = [xs[0]+score(xs[1:])]
            choices.extend(xs[0]*xs[i]+score(xs[1:i]+xs[i+1:]) for i in range(1, len(xs)))
            return max(choices)

        yield "random", "10\n" + lines(a), f"{score(a)}\n"
        yield "limit", "50\n" + "-1000\n"*25 + "1000\n"*25, "24000000\n"
    elif pid == 1766:
        yield "boundary", "3 1\n3 1\n", "2 3 1\n"
        order = rng.sample(range(1, 8), 7)
        edges = rng.sample(list(combinations(order, 2)), 9)
        first = next(p for p in permutations(range(1, 8)) if all(p.index(u) < p.index(v) for u, v in edges))
        yield "random", "7 9\n" + rows(edges), row(first)
        data = rows((b, a) for a, b in pairs(32000, 100000))
        yield "limit", "32000 100000\n" + data, row(range(32000, 0, -1))
    elif pid == 1806:
        yield "boundary", "10 11\n" + row([1]*10), "0\n"
        a, target = [r(1, 60) for _ in range(38)], r(100, 500)
        best = min((j-i for i, j in combinations(range(39), 2) if sum(a[i:j]) >= target), default=0)
        yield "random", f"38 {target}\n" + row(a), f"{best}\n"
        yield "limit", "99999 100000000\n" + row([10000]*99999), "10000\n"
    elif pid == 1865:
        yield "boundary", "1\n4 2 1\n1 2 3\n3 4 1\n4 3 2\n", "YES\n"
        data, answers = ["4\n"], []
        for _ in range(4):
            roads = [(a, b, r(1, 30)) for a, b in rng.sample(list(combinations(range(1, 8), 2)), 9)]
            holes = [(u, v, r(1, 10)) for u, v in rng.sample(list(permutations(range(1, 8), 2)), 3)]
            d = floyd(7, roads+[(b, a, c) for a, b, c in roads]+[(a, b, -c) for a, b, c in holes])
            answers.append("YES" if any(d[i][i] < 0 for i in range(1, 8)) else "NO")
            data.extend(("7 9 3\n", rows(roads), rows(holes)))
        yield "random", "".join(data), lines(answers)
        roads = rows((a, b, 1) for a, b in pairs(500, 2500))
        holes = rows((i+1, i, 10000) for i in range(1, 201))
        yield "limit", "5\n" + ("500 2500 200\n"+roads+holes)*5, "YES\n"*5
    elif pid == 1931:
        yield "boundary", "3\n0 1\n1 1\n1 1\n", "3\n"
        ranges = [sorted((r(0, 20), r(0, 20))) for _ in range(11)]
        best = 0
        for k in range(1, len(ranges)+1):
            for chosen in combinations(sorted(ranges), k):
                if all(a[1] <= b[0] for a, b in zip(chosen, chosen[1:])):
                    best = k
                    break
        yield "random", "11\n" + rows(ranges), f"{best}\n"
        yield "limit", "100000\n" + "2147483647 2147483647\n"*100000, "100000\n"
    elif pid == 1949:
        yield "boundary", "1\n1\n", "1\n"
        pop = [r(1, 10000) for _ in range(12)]
        edges = [(r(1, i-1), i) for i in range(2, 13)]
        score = max(sum(x*y for x, y in zip(c, pop)) for c in product((0, 1), repeat=12)
                    if all(not (c[u-1] and c[v-1]) for u, v in edges))
        yield "random", "12\n" + row(pop) + rows(edges), f"{score}\n"
        data = row([10000]*10000) + rows((i, i+1) for i in range(1, 10000))
        yield "limit", "10000\n" + data, "50000000\n"
    elif pid == 1976:
        yield "boundary", "2\n2\n0 0\n0 0\n1 2\n", "NO\n"
        colors = [r(0, 2) for _ in range(16)]
        matrix = [[int(i != j and x == y) for j, y in enumerate(colors)] for i, x in enumerate(colors)]
        route = [r(1, 16) for _ in range(4)]
        valid = len({colors[i-1] for i in route}) == 1
        yield "random", "16\n4\n" + rows(matrix) + row(route), "YES\n" if valid else "NO\n"
        chain = rows(
            [int(abs(i-j) == 1) for j in range(200)] for i in range(200))
        yield "limit", "200\n1000\n" + chain + row([1, 200]*500), "YES\n"
    elif pid == 2098:
        yield "boundary", "2\n0 1\n1000000 0\n", "1000001\n"
        cost = [[0 if i == j else r(1, 200) for j in range(8)] for i in range(8)]
        best = min(sum(cost[i][j] for i, j in zip((0,)+p, p+(0,))) for p in permutations(range(1, 8)))
        yield "random", "8\n" + rows(cost), f"{best}\n"
        dense = rows([0 if i == j else 1000000 for j in range(16)] for i in range(16))
        yield "limit", "16\n" + dense, "16000000\n"
        yield "boundary", "3\n0 0 2\n4 0 0\n0 3 0\n", "9\n"
    elif pid == 2110:
        yield "boundary", "2 2\n0\n1000000000\n", "1000000000\n"
        houses = rng.sample(range(100), 12)
        gap = max(min(b-a for a, b in zip(c, c[1:])) for c in combinations(sorted(houses), 5))
        yield "random", "12 5\n" + lines(houses), f"{gap}\n"
        yield "limit", "200000 200000\n" + lines(range(200000, 0, -1)), "1\n"
    elif pid == 2143:
        yield "boundary", "0\n1\n-4\n1\n4\n", "1\n"
        a, b = [[r(-10, 10) for _ in range(15)] for _ in range(2)]
        target = r(-15, 15)
        def sums(xs):
            return [sum(xs[i:j]) for i, j in combinations(range(len(xs)+1), 2)]
        count = sum(x+y == target for x, y in product(sums(a), sums(b)))
        yield "random", f"{target}\n15\n" + row(a) + "15\n" + row(b), f"{count}\n"
        yield "limit", "0\n" + ("1000\n" + row([0]*1000))*2, f"{500500**2}\n"
    else:
        raise ValueError(pid)
