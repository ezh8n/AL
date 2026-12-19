"""Independent small oracles and constructed maximum cases for the first Silver set."""
from collections import deque
from itertools import combinations, permutations, product
from math import comb, dist, factorial, isqrt

IDS = (
    1002, 1003, 1004, 1010, 1012, 1026, 1065, 1149, 1182, 1260,
    1389, 1436, 1463, 1629, 1654, 1676, 1697, 1699, 1789, 1874,
    1912, 1920, 1926, 1927, 1929, 1932, 1940, 2003, 2156, 2164,
)


def row(values):
    return " ".join(map(str, values)) + "\n"


def lines(values):
    return "".join(f"{v}\n" for v in values)


def components(points):
    left = set(points)
    areas = []
    while left:
        todo = [left.pop()]
        for x, y in todo:
            for v in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if v in left:
                    left.remove(v)
                    todo.append(v)
        areas.append(len(todo))
    return areas


def distance(start, end, neighbors):
    seen = {start}
    queue = deque([(start, 0)])
    while queue:
        u, d = queue.popleft()
        if u == end:
            return d
        for v in neighbors(u):
            if v not in seen:
                seen.add(v)
                queue.append((v, d+1))
    raise ValueError("unreachable")


def traversal(n, edges, start):
    adj = [set() for _ in range(n+1)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    orders = []
    for depth in (True, False):
        visited = set()
        order = []
        queue = deque([start])
        while queue:
            u = queue.pop() if depth else queue.popleft()
            if u not in visited:
                order.append(u)
                visited.add(u)
                queue.extend(sorted(adj[u], reverse=depth))
        orders.append(row(order))
    return row([n, len(edges), start]) + "".join(map(row, edges)), "".join(orders)


def cases(pid, rng):
    r = rng.randint
    if pid == 1002:
        yield "boundary", "3\n0 0 4 0 0 4\n0 0 4 0 0 3\n0 0 4 1 0 3\n", "-1\n0\n1\n"
        pairs = [[r(-100, 100), r(-100, 100), r(1, 120)]
                 + [r(-100, 100), r(-100, 100), r(1, 120)] for _ in range(30)]
        answers = []
        for x, y, a, u, v, b in pairs:
            d = dist((x, y), (u, v))
            answers.append(-1 if d == 0 and a == b else int(abs(a-b) <= d <= a+b) + int(abs(a-b) < d < a+b))
        yield "random", "30\n" + "".join(map(row, pairs)), lines(answers)
        yield "limit", "1\n-10000 10000 10000 10000 10000 10000\n", "1\n"
    elif pid == 1003:
        for kind, ns in (("boundary", [0, 1]), ("random", [r(2, 39) for _ in range(20)]), ("limit", [40])):
            def fib(n):
                return sum(comb(n-1-i, i) for i in range((n+1)//2))
            yield kind, lines([len(ns), *ns]), "".join(row((fib(n-1) if n else 1, fib(n))) for n in ns)
    elif pid == 1004:
        yield "boundary", "1\n-1 0 1 0\n1\n0 0 3\n", "0\n"
        # Concentric or disjoint disks, no endpoint on a boundary.
        a, b, c = [r(1, 10) for _ in range(3)]
        circles = [(x, 0, radius) for x, k in ((-100, a), (100, b), (0, c)) for radius in range(1, k+1)]
        rng.shuffle(circles)
        yield "random", f"1\n-100 0 100 0\n{len(circles)}\n" + "".join(map(row, circles)), f"{a+b}\n"
        yield "limit", "1\n-1000 -1000 1000 1000\n50\n" + "".join(f"-1000 -1000 {x}\n" for x in range(951, 1001)), "50\n"
    elif pid == 1010:
        pairs = [(r(1, m), m) for m in range(1, 30)]
        yield "boundary", "1\n1 1\n", "1\n"
        yield "random", "29\n" + "".join(map(row, pairs)), lines(comb(m, n) for n, m in pairs)
        yield "limit", "2\n29 29\n14 29\n", lines((1, comb(29, 14)))
    elif pid in (1012, 1926):
        cap = 50 if pid == 1012 else 500
        for kind, w, h in (("boundary", 1, 1), ("random", 24, 17), ("limit", cap, cap)):
            if kind == "limit":
                if pid == 1012:
                    yield kind, "1\n50 50 2500\n" + "".join(map(row, product(range(50), repeat=2))), "1\n"
                else:
                    yield kind, "500 500\n" + row([1]*500)*500, "1\n250000\n"
                continue
            points = {(x, y) for x in range(w) for y in range(h) if r(0, 1)}
            if pid == 1012:
                points.add((0, 0))
                yield kind, f"1\n{w} {h} {len(points)}\n" + "".join(map(row, sorted(points))), f"{len(components(points))}\n"
            else:
                if kind == "boundary":
                    points.clear()
                sizes = components(points)
                board = "".join(row(int((x, y) in points) for x in range(w)) for y in range(h))
                yield kind, f"{h} {w}\n" + board, lines((len(sizes), max(sizes, default=0)))
    elif pid == 1026:
        yield "boundary", "1\n0\n99\n", "0\n"
        a, b = [[r(0, 100) for _ in range(7)] for _ in range(2)]
        best = min(sum(x*y for x, y in zip(p, b)) for p in permutations(a))
        yield "random", "7\n" + row(a) + row(b), f"{best}\n"
        yield "limit", "50\n" + row([100]*50)*2, "500000\n"
    elif pid == 1065:
        for kind, n in (("boundary", 1), ("random", r(100, 999)), ("limit", 1000)):
            def valid(x):
                s = str(x)
                return len({int(a)-int(b) for a, b in zip(s, s[1:])}) <= 1
            yield kind, f"{n}\n", f"{sum(map(valid, range(1,n+1)))}\n"
    elif pid == 1149:
        yield "boundary", "2\n1 2 3\n1 3 2\n", "3\n"
        costs = [[r(1, 1000) for _ in range(3)] for _ in range(7)]
        best = min(sum(costs[i][x] for i, x in enumerate(colors)) for colors in product(range(3), repeat=7)
                   if all(a != b for a, b in zip(colors, colors[1:])))
        yield "random", "7\n" + "".join(map(row, costs)), f"{best}\n"
        yield "limit", "1000\n" + "1000 1000 1000\n"*1000, "1000000\n"
    elif pid == 1182:
        yield "boundary", "1 0\n1\n", "0\n"
        a, target = [r(-10, 10) for _ in range(13)], r(-10, 10)
        total = sum(sum(p) == target for k in range(1, 14) for p in combinations(a, k))
        yield "random", f"13 {target}\n" + row(a), f"{total}\n"
        yield "limit", "20 0\n" + row([0]*20), f"{2**20-1}\n"
    elif pid == 1260:
        yield "boundary", *traversal(3, [(1, 2)], 3)
        yield "random", *traversal(30, rng.sample(list(combinations(range(1, 31), 2)), 80), r(1, 30))
        edges = [(i, (i+j-1)%1000+1) for i in range(1, 1001) for j in range(1, 11)]
        yield "limit", *traversal(1000, edges, 1000)
    elif pid == 1389:
        yield "boundary", "2 1\n2 1\n", "1\n"
        edges = [(x, r(1, x-1)) for x in range(2, 16)] + [tuple(rng.sample(range(1, 16), 2)) for _ in range(7)]
        def neighbors(u):
            return [a+b-u for a, b in edges if u in (a, b)]
        best = min(range(1, 16), key=lambda i: sum(distance(i, j, neighbors) for j in range(1, 16)))
        yield "random", f"15 {len(edges)}\n" + "".join(map(row, edges)), f"{best}\n"
        yield "limit", "100 5000\n" + "".join(map(row, combinations(range(1, 101), 2))) + "1 2\n"*50, "1\n"
    elif pid == 1436:
        # Insert the required block into all prefixes/suffixes up to seven digits.
        values = {int(str(i) + "666" + str(j).zfill(w)) for w in range(1, 5)
                  for i in range(10**(4-w)) for j in range(10**w)}
        values.update(i*1000 + 666 for i in range(10000))
        ordered = sorted(values)
        for kind, n in (("boundary", 1), ("random", r(2, 9999)), ("limit", 10000)):
            yield kind, f"{n}\n", f"{ordered[n-1]}\n"
    elif pid == 1463:
        def neighbors(u):
            yield u-1
            for d in (2, 3):
                if u % d == 0:
                    yield u//d
        for kind, n in (("boundary", 1), ("random", r(3, 5000)), ("limit", 10**6)):
            yield kind, f"{n}\n", f"{distance(n,1,neighbors)}\n"
    elif pid == 1629:
        for kind, abc in (("boundary", (1, 1, 1)), ("random", [r(1, 2**31-1) for _ in range(3)]),
                          ("limit", (2**31-1, 2**31-1, 2**31-2))):
            yield kind, row(abc), f"{pow(*abc)}\n"
    elif pid == 1654:
        yield "boundary", "1 1\n1\n", "1\n"
        lengths = [r(5, 100) for _ in range(7)]
        n = r(7, 30)
        best = max(i for i in range(1, 101) if sum(x//i for x in lengths) >= n)
        yield "random", f"7 {n}\n" + lines(lengths), f"{best}\n"
        yield "limit", "10000 1000000\n" + "2147483647\n"*10000, f"{(2**31-1)//100}\n"
    elif pid == 1676:
        for kind, n in (("boundary", 0), ("random", r(1, 499)), ("limit", 500)):
            s = str(factorial(n))
            yield kind, f"{n}\n", f"{len(s)-len(s.rstrip('0'))}\n"
    elif pid == 1697:
        # Reverse edges give an independent check of the directed doubling step.
        def previous(u):
            yield u+1
            if u:
                yield u-1
            if u % 2 == 0:
                yield u//2
        a, b = r(0, 100), r(101, 1000)
        yield "boundary", "0 0\n", "0\n"
        yield "random", row((a, b)), f"{distance(b,a,previous)}\n"
        yield "limit", "100000 0\n", "100000\n"
    elif pid == 1699:
        # Lagrange and Legendre classify the cases left after one or two squares.
        def squares(n):
            square = lambda x: isqrt(x)**2 == x
            if square(n):
                return 1
            if any(square(n-i*i) for i in range(1, isqrt(n)+1)):
                return 2
            while n % 4 == 0:
                n //= 4
            return 4 if n % 8 == 7 else 3
        for kind, n in (("boundary", 1), ("random", r(2, 99999)), ("limit", 100000)):
            yield kind, f"{n}\n", f"{squares(n)}\n"
    elif pid == 1789:
        for kind, s in (("boundary", 1), ("random", r(2, 10**9)), ("limit", 2**32-1)):
            yield kind, f"{s}\n", f"{(isqrt(8*s+1)-1)//2}\n"
    elif pid == 1874:
        yield "boundary", "3\n3\n1\n2\n", "NO\n"
        stack, out, actions = [], [], []
        for i in range(1, 51):
            stack.append(i)
            actions.append("+")
            while stack and (i == 50 or r(0, 1)):
                out.append(stack.pop())
                actions.append("-")
        yield "random", "50\n" + lines(out), lines(actions)
        yield "limit", "100000\n" + lines(range(100000, 0, -1)), "+\n"*100000 + "-\n"*100000
    elif pid == 1912:
        yield "boundary", "3\n-8 -1 -3\n", "-1\n"
        a = [r(-1000, 1000) for _ in range(40)]
        best = max(sum(a[i:j]) for i in range(40) for j in range(i+1, 41))
        yield "random", "40\n" + row(a), f"{best}\n"
        yield "limit", "100000\n" + row([1000]*100000), "100000000\n"
    elif pid == 1920:
        yield "boundary", "1\n-2147483648\n2\n2147483647 -2147483648\n", "0\n1\n"
        a, b = [[r(-20, 20) for _ in range(60)] for _ in range(2)]
        yield "random", "60\n" + row(a) + "60\n" + row(b), lines(int(x in a) for x in b)
        yield "limit", ("100000\n" + row(range(100000)))*2, "1\n"*100000
    elif pid == 1927:
        yield "boundary", "1\n0\n", "0\n"
        operations = [r(1, 50) if r(0, 1) else 0 for _ in range(100)] + [0]
        entries, out = [], []
        for x in operations:
            if x:
                entries.append(x)
            elif entries:
                out.append(min(entries))
                entries.remove(out[-1])
            else:
                out.append(0)
        yield "random", "101\n" + lines(operations), lines(out)
        yield "limit", "100000\n" + lines(range(50000, 0, -1)) + "0\n"*50000, lines(range(1, 50001))
    elif pid == 1929:
        yield "boundary", "1 2\n", "2\n"
        m, n = r(2, 50), r(100, 1000)
        primes = (x for x in range(m, n+1) if all(x % i for i in range(2, isqrt(x)+1)))
        yield "random", row((m, n)), lines(primes)
        # Byte slices keep the full prime list inexpensive to generate.
        ok = bytearray([1])*1000001
        for p in range(2, 1001):
            if ok[p]:
                ok[p*2::p] = bytes(1000000//p-1)
        yield "limit", "1 1000000\n", lines(x for x in range(2, len(ok)) if ok[x])
    elif pid == 1932:
        yield "boundary", "1\n0\n", "0\n"
        triangle = [[r(0, 9999) for _ in range(k)] for k in range(1, 11)]
        data = "".join(map(row, triangle))
        acc = triangle[-1]
        for level in reversed(triangle[:-1]):
            acc = [x + max(acc[i:i+2]) for i, x in enumerate(level)]
        yield "random", "10\n" + data, f"{acc[0]}\n"
        yield "limit", "500\n" + "".join(row([9999]*i) for i in range(1, 501)), f"{9999*500}\n"
    elif pid == 1940:
        yield "boundary", "1\n2\n1\n", "0\n"
        a, m = rng.sample(range(1, 100), 40), r(60, 130)
        yield "random", f"40\n{m}\n" + row(a), f"{sum(x+y==m for x,y in combinations(a,2))}\n"
        yield "limit", "15000\n15001\n" + row(range(1, 15001)), "7500\n"
    elif pid == 2003:
        yield "boundary", "1 1\n2\n", "0\n"
        a, target = [r(1, 12) for _ in range(70)], r(1, 100)
        count = sum(sum(a[i:j]) == target for i in range(70) for j in range(i+1, 71))
        yield "random", f"70 {target}\n" + row(a), f"{count}\n"
        yield "limit", "10000 300000000\n" + row([30000]*10000), "1\n"
    elif pid == 2156:
        yield "boundary", "1\n0\n", "0\n"
        a = [r(0, 1000) for _ in range(12)]
        best = max(sum(x*use for x, use in zip(a, mask)) for mask in product((0, 1), repeat=12)
                   if all(sum(mask[i:i+3]) < 3 for i in range(10)))
        yield "random", "12\n" + lines(a), f"{best}\n"
        yield "limit", "10000\n" + "1000\n"*10000, "6667000\n"
    elif pid == 2164:
        for kind, n in (("boundary", 1), ("random", r(2, 50000)), ("limit", 500000)):
            deck = deque(range(1, n+1))
            while len(deck) > 1:
                deck.popleft()
                deck.rotate(-1)
            yield kind, f"{n}\n", f"{deck[0]}\n"
    else:
        raise ValueError(pid)
