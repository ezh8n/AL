"""Small independent models, constructive maximum inputs, and witness checks."""

from functools import lru_cache
from itertools import combinations, permutations, product

IDS = (
    2206, 2213, 2252, 2263, 2268, 2293, 2294, 2343, 2357, 2467, 2470, 2493,
    2533, 2580, 2629, 5052, 5430, 5639, 6086, 7453, 7569, 7576, 7662, 9251,
    9252, 9663, 9935, 10026, 10830, 10986, 11000, 11003, 11049,
)
CROSS = ((0, 1), (0, -1), (-1, 0), (1, 0))


def row(xs):
    return " ".join(map(str, xs)) + "\n"


def lines(xs):
    return "".join(f"{x}\n" for x in xs)


def rows(xss):
    return "".join(map(row, xss))


def subsequence(s, text):
    it = iter(text)
    return all(c in it for c in s)


def sudoku(raw, got):
    clues = list(map(int, raw.split()))
    x = list(map(int, got.split()))
    if len(x) != 81 or any(g and g != y for g, y in zip(clues, x)):
        return False
    groups = [x[i:i+9] for i in range(0, 81, 9)] + [x[i::9] for i in range(9)]
    groups += [[x[i+j+k] for j in (0, 9, 18) for k in range(3)]
               for i in (0, 3, 6, 27, 30, 33, 54, 57, 60)]
    return all(sorted(g) == list(range(1, 10)) for g in groups)


def judge(pid, raw, want, got):
    try:
        if pid == 2213:
            n, *data = map(int, raw.split())
            val, *vs = map(int, got.split())
            if val != int(want.split()[0]) or not vs or not 1 <= min(vs) <= max(vs) <= n:
                return False
            chosen = set(vs)
            return (sorted(chosen) == vs and val == sum(data[i-1] for i in vs)
                    and all(u not in chosen or v not in chosen
                            for u, v in zip(data[n::2], data[n+1::2])))
        if pid == 2252:
            n, m, *edges = map(int, raw.split())
            order = list(map(int, got.split()))
            if len(order) != n or set(order) != set(range(1, n+1)):
                return False
            rank = {v: i for i, v in enumerate(order)}
            return all(rank[u] < rank[v] for u, v in zip(edges[::2], edges[1::2]))
        if pid in (2467, 2470):
            x, y = map(int, got.split())
            values = set(map(int, raw.split()[1:]))
            return x < y and {x, y} <= values and abs(x+y) == abs(sum(map(int, want.split())))
        if pid == 2580:
            return sudoku(raw, got)
        if pid == 9252:
            a, b = raw.split()
            n, *rest = got.split()
            length = int(want.split()[0])
            return (int(n) == length and len(rest) == int(length > 0)
                    and (not rest or (len(rest[0]) == length and subsequence(rest[0], a)
                                      and subsequence(rest[0], b))))
        if pid == 11003 and len(want) > 1_000_000:
            # Avoid allocating two lists of five million Python objects.
            return got.strip() == want.strip()
    except (ValueError, IndexError):
        return False
    return NotImplemented


def maze(grid):
    # Try each wall removal separately, without a two-layer state space.
    free = {(i, j) for i, s in enumerate(grid) for j, x in enumerate(s) if x == "0"}
    walls = set(product(range(len(grid)), range(len(grid[0])))) - free
    best = []
    for opened in walls | {None}:
        unseen = free | {opened}
        frontier = {(0, 0)}
        steps = 1
        while frontier:
            if (len(grid)-1, len(grid[0])-1) in frontier:
                best.append(steps)
                break
            unseen -= frontier
            frontier = {(x+i, y+j) for x, y in frontier for i, j in CROSS} & unseen
            steps += 1
    return min(best, default=-1)


def tree(keys):
    if not keys:
        return [], []
    root = keys[0]
    lp, lq = tree([x for x in keys if x < root])
    rp, rq = tree([x for x in keys if x > root])
    return [root]+lp+rp, lq+rq+[root]


def tomato(pid, r):
    n, m = r.randint(2, 6), r.randint(2, 6)
    h = r.randint(1, 5) if pid == 7569 else 1
    grid = {(z, i, j): r.choice([-1, 0, 0, 0, 1])
            for z, i, j in product(range(h), range(n), range(m))}
    grid[0, 0, 0] = r.randint(0, 1)
    dims = (m, n, h) if pid == 7569 else (m, n)
    raw = row(dims) + rows([grid[z, i, j] for j in range(m)]
                           for z in range(h) for i in range(n))
    day = 0
    while 0 in grid.values():
        ripe = {p for p, value in grid.items() if value == 1}
        new = [p for p, value in grid.items() if value == 0
               and any(sum(abs(x-y) for x, y in zip(p, q)) == 1 for q in ripe)]
        if not new:
            return raw, "-1\n"
        day += 1
        for p in new:
            grid[p] = 1
    return raw, f"{day}\n"


def puzzle(r, blanks):
    a = r.sample(range(1, 10), 9)
    values = [a[(i//3+3*i+j) % 9] for i in range(9) for j in range(9)]
    known = values.copy()
    for i in r.sample(range(81), blanks):
        known[i] = 0
    return tuple(rows(x[i:i+9] for i in range(0, 81, 9)) for x in (known, values))


def areas(grid):
    remain = {(x, y) for x in range(len(grid)) for y in range(len(grid))}
    count = 0
    while remain:
        count += 1
        walk = [remain.pop()]
        for x, y in walk:
            for i, j in CROSS:
                p = x+i, y+j
                if p in remain and grid[p[0]][p[1]] == grid[x][y]:
                    walk.append(p)
                    remain.remove(p)
    return count


def random_case(pid, r):
    pick = r.randint
    if pid == 2206:
        n, m = pick(2, 8), pick(2, 8)
        bits = "0"+"".join(r.choices("0011", k=n*m-2))+"0"
        grid = [bits[i:i+m] for i in range(0, len(bits), m)]
        return row((n, m))+lines(grid), f"{maze(grid)}\n"
    if pid in (2213, 2533):
        n = pick(3, 11)
        edges = [(i, pick(1, i-1)) for i in range(2, n+1)]
        r.shuffle(edges)
        weights = [pick(1, 40) if pid == 2213 else 1 for _ in range(n)]
        best, vertices = max((sum(a*b for a, b in zip(state, weights)),
                              [i+1 for i, selected in enumerate(state) if selected])
                             for state in product((0, 1), repeat=n)
                             if all(state[u-1]+state[v-1] < 2 for u, v in edges))
        if pid == 2213:
            return f"{n}\n"+row(weights)+rows(edges), f"{best}\n"+row(vertices)
        return f"{n}\n"+rows(edges), f"{n-best}\n"
    if pid == 2252:
        order = r.sample(range(1, 31), 30)
        edges = r.sample(list(combinations(order, 2)), 110)
        return "30 110\n"+rows(edges), row(order)
    if pid in (2263, 5639):
        keys = r.sample(range(1, 51), 50)
        pre, post = tree(keys)
        if pid == 5639:
            return lines(pre), lines(post)
        # Relabel to avoid constraining the general binary tree to BST key order.
        labels = [0]+r.sample(keys, len(keys))
        return "50\n"+row(labels[1:])+row(labels[k] for k in post), row(labels[k] for k in pre)
    if pid in (2268, 2357):
        n = 40
        a = [pick(1, 10**9) if pid == 2357 else 0 for _ in range(n)]
        raw = row((n, 100)) + (lines(a) if pid == 2357 else "")
        out = []
        for _ in range(100):
            l, h = pick(1, n), pick(1, n)
            s, t = sorted((l, h))
            if pid == 2357:
                raw += row((s, t))
                out.append(row((min(a[s-1:t]), max(a[s-1:t]))))
            elif r.random() < .5:
                a[l-1] = pick(1, 100000)
                raw += row((1, l, a[l-1]))
            else:
                raw += row((0, l, h))
                out.append(f"{sum(a[s-1:t])}\n")
        return raw, "".join(out)
    if pid in (2293, 2294):
        coins = r.sample(range(1, 16), 4)
        target = pick(5, 30)
        valid = [sum(q) for q in product(*(range(target//c+1) for c in coins))
                 if sum(x*c for x, c in zip(q, coins)) == target]
        ans = len(valid) if pid == 2293 else min(valid, default=-1)
        return row((4, target))+lines(coins), f"{ans}\n"
    if pid == 2343:
        a, m = [pick(1, 10000) for _ in range(11)], pick(1, 11)
        best = min(max(sum(a[i:j]) for i, j in zip((0,)+cuts, cuts+(11,)))
                   for cuts in combinations(range(1, 11), m-1))
        return row((11, m))+row(a), f"{best}\n"
    if pid in (2467, 2470):
        a = r.sample([v for v in range(-120, 121) if v], 50)
        if pid == 2467:
            a.sort()
        return "50\n"+row(a), row(sorted(min(combinations(a, 2), key=lambda t: abs(sum(t)))))
    if pid == 2493:
        h = r.sample(range(1, 10**8), 120)
        out = [max((j+1 for j in range(i) if h[j] > x), default=0) for i, x in enumerate(h)]
        return "120\n"+row(h), row(out)
    if pid == 2580:
        return puzzle(r, pick(30, 63))
    if pid == 2629:
        a = sorted(pick(1, 30) for _ in range(8))
        measured = {sum(x*k for x, k in zip(a, state)) for state in product((-1, 0, 1), repeat=8)}
        query = [pick(1, 180) for _ in range(7)]
        return "8\n"+row(a)+"7\n"+row(query), row("Y" if x in measured else "N" for x in query)
    if pid == 5052:
        data, out = [], []
        for _ in range(5):
            phones = [str(i).zfill(6) for i in r.sample(range(10**6), 70)]
            if r.random() < .5:
                phones.append(phones[pick(0, 69)][:3])
            r.shuffle(phones)
            data.append(f"{len(phones)}\n"+lines(phones))
            out.append("NO" if any(a.startswith(b) for a, b in permutations(phones, 2)) else "YES")
        return "5\n"+"".join(data), lines(out)
    if pid == 5430:
        data, out = [], []
        for _ in range(10):
            a = [pick(1, 100) for _ in range(pick(0, 25))]
            cmd = "".join(r.choices("RD", k=pick(1, 30)))
            data.append(f"{cmd}\n{len(a)}\n{str(a).replace(' ', '')}\n")
            for c in cmd:
                if c == "R":
                    a.reverse()
                elif a:
                    a.pop(0)
                else:
                    out.append("error")
                    break
            else:
                out.append(str(a).replace(" ", ""))
        return "10\n"+"".join(data), lines(out)
    if pid == 6086:
        labels = "AbCdeFZ"
        edges = [(*r.sample(labels, 2), pick(1, 30)) for _ in range(18)]
        cut = min(sum(c for a, b, c in edges if (a in side) != (b in side))
                  for k in range(6) for subset in combinations(labels[1:-1], k)
                  for side in ["A"+"".join(subset)])
        return "18\n"+rows(edges), f"{cut}\n"
    if pid == 7453:
        a = [[pick(-10, 10) for _ in range(4)] for _ in range(9)]
        count = sum(sum(p) == 0 for p in product(*zip(*a)))
        return "9\n"+rows(a), f"{count}\n"
    if pid in (7569, 7576):
        return tomato(pid, r)
    if pid == 7662:
        a, data = [], []
        for _ in range(100):
            if r.random() < .5:
                x = pick(-10, 10)
                a.append(x)
                data.append(f"I {x}")
            else:
                direction = r.choice([-1, 1])
                data.append(f"D {direction}")
                if a:
                    a.remove((max if direction > 0 else min)(a))
        return "1\n100\n"+lines(data), row((max(a), min(a))) if a else "EMPTY\n"
    if pid in (9251, 9252):
        a, b = ("".join(r.choices("ABCD", k=11)) for _ in range(2))
        longest = next("".join(s) for k in range(11, -1, -1)
                       for s in combinations(a, k) if subsequence(s, b))
        return lines((a, b)), f"{len(longest)}\n"+(longest+"\n" if pid == 9252 and longest else "")
    if pid == 9663:
        n = pick(3, 8)
        ways = sum(len({i+x for i, x in enumerate(p)}) == n == len({i-x for i, x in enumerate(p)})
                   for p in permutations(range(n)))
        return f"{n}\n", f"{ways}\n"
    if pid == 9935:
        text = "".join(r.choices("abc1", k=250))
        pattern = "".join(r.sample("abc1", pick(1, 4)))
        raw = lines([text, pattern])
        while pattern in text:
            text = text.replace(pattern, "")
        return raw, (text or "FRULA")+"\n"
    if pid == 10026:
        n = pick(2, 20)
        grid = ["".join(r.choices("RGB", k=n)) for _ in range(n)]
        return f"{n}\n"+lines(grid), row((areas(grid), areas([s.replace("G", "R") for s in grid])))
    if pid == 10830:
        n, power = pick(2, 5), pick(1, 20)
        a = [[pick(0, 1000) for _ in range(n)] for _ in range(n)]
        b = a
        for _ in range(power-1):
            b = [[sum(x*y for x, y in zip(v, w)) for w in zip(*a)] for v in b]
        return row((n, power))+rows(a), rows([x % 1000 for x in v] for v in b)
    if pid == 10986:
        a, m = [pick(0, 10**9) for _ in range(60)], pick(2, 100)
        count = sum(sum(a[i:j]) % m == 0 for i, j in combinations(range(61), 2))
        return row((60, m))+row(a), f"{count}\n"
    if pid == 11000:
        pairs = [sorted(r.sample(range(80), 2)) for _ in range(70)]
        return "70\n"+rows(pairs), f"{max(sum(s <= t < e for s, e in pairs) for t in range(80))}\n"
    if pid == 11003:
        a, w = [pick(-8, 8) for _ in range(300)], pick(1, 80)
        return row((300, w))+row(a), row(min(a[max(0, i-w):i]) for i in range(1, 301))
    if pid == 11049:
        dims = tuple(pick(1, 50) for _ in range(9))
        @lru_cache(None)
        def cost(s):
            if len(s) <= 2:
                return 0
            # Try each possible next adjacent multiplication.
            return min(s[i-1]*s[i]*s[i+1]+cost(s[:i]+s[i+1:]) for i in range(1, len(s)-1))
        return "8\n"+rows(zip(dims, dims[1:])), f"{cost(dims)}\n"
    raise ValueError(pid)


BOUNDARY = {
    2206: ("1 1\n0\n", "1\n"),
    2213: ("1\n10000\n", "10000\n1\n"),
    2252: ("2 1\n2 1\n", "2 1\n"),
    2263: ("1\n1\n1\n", "1\n"),
    2268: ("2 4\n0 2 1\n1 1 9\n1 1 7\n0 2 1\n", "0\n7\n"),
    # An unreachable odd total, despite huge counts at smaller even totals.
    2293: ("100 9999\n"+lines(range(2, 201, 2)), "0\n"),
    2294: ("2 5\n2\n2\n", "-1\n"),
    2343: ("1 1\n10000\n", "10000\n"),
    2357: ("1 1\n1000000000\n1 1\n", "1000000000 1000000000\n"),
    2467: ("3\n-3 -1 2\n", "-1 2\n"),
    2470: ("3\n2 -1 -3\n", "-1 2\n"),
    2493: ("1\n1\n", "0\n"),
    2533: ("2\n2 1\n", "1\n"),
    2629: ("1\n1\n2\n1 40000\n", "Y N\n"),
    5052: ("2\n3\n012\n345\n01\n2\n1\n12\n", "NO\nNO\n"),
    5430: ("2\nR\n0\n[]\nD\n0\n[]\n", "[]\nerror\n"),
    5639: ("999999\n", "999999\n"),
    6086: ("3\nZ a 4\na A 3\nA a 2\n", "4\n"),
    7453: ("1\n-1 1 1 -1\n", "1\n"),
    7569: ("2 2 1\n1 -1\n-1 0\n", "-1\n"),
    7576: ("2 2\n-1 1\n1 -1\n", "0\n"),
    7662: ("2\n2\nD 1\nD -1\n3\nI -2147483648\nI 2147483647\nD 1\n",
           "EMPTY\n-2147483648 -2147483648\n"),
    9251: ("A\nB\n", "0\n"),
    9252: ("A\nB\n", "0\n"),
    9663: ("1\n", "1\n"),
    9935: ("aaabbb\nab\n", "FRULA\n"),
    10026: ("1\nG\n", "1 1\n"),
    10830: ("2 1\n1000 0\n0 1000\n", "0 0\n0 0\n"),
    10986: ("1 2\n0\n", "1\n"),
    11000: ("2\n0 1\n1 2\n", "1\n"),
    11003: ("1 1\n-1000000000\n", "-1000000000\n"),
    11049: ("1\n500 500\n", "0\n"),
}


def limit(pid, rng):
    if pid == 2206:
        # A stripe of walls forces the one allowed removal.
        blank = "0"*1000+"\n"
        return "1000 1000\n"+blank*500+"1"*1000+"\n"+blank*499, "1999\n"
    if pid == 2213:
        return ("10000\n"+row([10000]*10000)+rows((i, i+1) for i in range(1, 10000)),
                "50000000\n"+row(range(2, 10001, 2)))
    if pid == 2252:
        pairs = [(i, i+k) for k in range(1, 5) for i in range(1, 32001-k)]
        return "32000 100000\n"+rows(pairs[:100000]), row(range(1, 32001))
    if pid == 2263:
        ordered = row(range(1, 100001))
        return "100000\n"+ordered+row(range(100000, 0, -1)), ordered
    if pid == 2268:
        return "1000000 1000000\n"+"1 1000000 100000\n0 1000000 1\n"*500000, "100000\n"*500000
    if pid in (2293, 2294):
        return "100 10000\n"+lines(range(9901, 10001)), "1\n"
    if pid == 2343:
        return "100000 1\n"+row([10000]*100000), "1000000000\n"
    if pid == 2357:
        return ("100000 100000\n"+"1\n1000000000\n"*50000+"1 100000\n"*100000,
                "1 1000000000\n"*100000)
    if pid in (2467, 2470):
        a = [*range(-50000, 0), *range(1, 50001)]
        if pid == 2470:
            a.reverse()
        return "100000\n"+row(a), "-1 1\n"
    if pid == 2493:
        return "500000\n"+row(range(500000, 0, -1)), row(range(500000))
    if pid == 2533:
        return "1000000\n"+"".join(f"{i} {i+1}\n" for i in range(1, 1000000)), "500000\n"
    if pid == 2580:
        return puzzle(rng, 81)
    if pid == 2629:
        return ("30\n"+row([500]*30)+"7\n500 501 15000 15500 1000 1 40000\n", "Y N Y N Y N N\n")
    if pid == 5052:
        numbers = "".join(f"{x:010d}\n" for x in range(10000))
        return "50\n"+("10000\n"+numbers)*50, "YES\n"*50
    if pid == 5430:
        # Both operation count and element count together stay below 700,000.
        a = "["+"100,"*99999+"100]\n"
        return "100\n"+("R"*100000+"\n100000\n"+a)*3+"D\n1\n[1]\n"*97, a*3+"[]\n"*97
    if pid == 5639:
        return lines(range(1, 10001)), lines(range(10000, 0, -1))
    if pid == 6086:
        return "700\n"+"A a 2\na Z 1\n"*350, "350\n"
    if pid == 7453:
        # Both nonnegative encoded pair keys hit 2^30. Every quadruple sums to zero.
        return "4000\n"+"268435456 268435456 -268435456 -268435456\n"*4000, f"{4000**4}\n"
    if pid in (7569, 7576):
        m, h, header, result = ((100, 10000, "100 100 100\n", "297\n") if pid == 7569 else
                                (1000, 1000, "1000 1000\n", "1998\n"))
        line = row([0]*m)
        return header+"1"+line[1:]+line*(h-1), result
    if pid == 7662:
        return ("1\n1000000\n"+"I -2\nI 1\nD -1\nD 1\n"*249999+"I -7\nI -7\nI 9\nD -1\n",
                "9 -7\n")
    if pid in (9251, 9252):
        return ("A"*1000+"\n")*2, "1000\n"+("A"*1000+"\n" if pid == 9252 else "")
    if pid == 9663:
        return "14\n", "365596\n"  # Independent count, https://oeis.org/A000170
    if pid == 9935:
        s = "abcdefghijklmnopqrstuvwxyz0123456789"
        return s*27777+s[:28]+"\n"+s+"\n", s[:28]+"\n"
    if pid == 10026:
        return "100\n"+("RG"*50+"\n"+"GR"*50+"\n")*50, "10000 1\n"
    if pid == 10830:
        # The all-ones matrix J satisfies J^b = 5^(b-1) J.
        x = pow(5, 10**11-1, 1000)
        return "5 100000000000\n"+"1 1 1 1 1\n"*5, row([x]*5)*5
    if pid == 10986:
        return "1000000 1000\n"+"1000000000 "*999999+"1000000000\n", "500000500000\n"
    if pid == 11000:
        return "200000\n"+"0 1000000000\n"*200000, "200000\n"
    if pid == 11003:
        a = "1 "*4999999+"1\n"
        return "5000000 5000000\n"+a, a
    if pid == 11049:
        return "500\n"+"160 160\n"*500, f"{499*160**3}\n"
    raise ValueError(pid)


def cases(pid, rng):
    yield "boundary", *(puzzle(rng, 0) if pid == 2580 else BOUNDARY[pid])
    for _ in range(4):
        yield "random", *random_case(pid, rng)
    yield "limit", *limit(pid, rng)
