"""Independent small oracles and maximum-size inputs for the second Silver set."""

from collections import Counter
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations, permutations, product
from math import comb, factorial, lcm

IDS = (
    2178, 2193, 2217, 2468, 2477, 2512, 2559, 2579, 2606, 2667,
    2751, 2805, 2839, 3273, 6064, 6603, 7562, 7568, 9095, 9372,
    9461, 10773, 10816, 10844, 11047, 11052, 11053, 11279, 11286, 11399,
)

STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))
KNIGHT = [(x, y) for x, y in product(range(-2, 3), repeat=2) if abs(x*y) == 2]


def row(values):
    return " ".join(map(str, values)) + "\n"


def lines(values):
    return "".join(f"{v}\n" for v in values)


def wave(start, stop, available, steps):
    frontier = {start}
    available.discard(start)
    distance = 0
    while frontier:
        if stop in frontier:
            return distance
        frontier = {(x+u, y+v) for x, y in frontier for u, v in steps} & available
        available -= frontier
        distance += 1
    return None


def groups(points):
    sizes = []
    while points:
        before = len(points)
        wave(points.pop(), None, points, STEPS)
        sizes.append(before - len(points))
    return sorted(sizes)


def random_case(pid, r):
    pick = r.randint
    if pid == 2178:
        n, m = pick(3, 10), pick(3, 10)
        cells = list(product(range(n), range(m)))
        while True:
            free = {p for p in cells if r.random() < .72} | {cells[0], cells[-1]}
            d = wave(cells[0], cells[-1], free.copy(), STEPS)
            if d is not None:
                grid = ["".join("1" if (x, y) in free else "0" for y in range(m)) for x in range(n)]
                return row((n, m)) + lines(grid), f"{d+1}\n"
    if pid == 2193:
        n = pick(2, 13)
        return f"{n}\n", f"{sum('11' not in '1'+''.join(t) for t in product('01', repeat=n-1))}\n"
    if pid == 2217:
        a = [pick(1, 100) for _ in range(10)]
        best = max(k*min(s) for k in range(1, 11) for s in combinations(a, k))
        return "10\n"+lines(a), f"{best}\n"
    if pid == 2468:
        n = pick(2, 10)
        heights = {(x, y): pick(1, 10) for x, y in product(range(n), repeat=2)}
        counts = [len(groups({p for p, v in heights.items() if v > w})) for w in range(11)]
        grid = "".join(row(heights[x, y] for y in range(n)) for x in range(n))
        return f"{n}\n"+grid, f"{max(counts)}\n"
    if pid == 2477:
        k, w, h = pick(1, 20), pick(2, 500), pick(2, 500)
        a, b = pick(1, w-1), pick(1, h-1)
        turns, start = pick(0, 3), pick(0, 5)
        compass = [1, 4, 2, 3]
        edges = [(0, w), (1, h-b), (2, a), (1, b), (2, w-a), (3, h)]
        shape = "".join(row((compass[(d+turns) % 4], l)) for d, l in edges[start:]+edges[:start])
        return f"{k}\n"+shape, f"{k*(w*h-a*b)}\n"
    if pid == 2512:
        a = [pick(1, 200) for _ in range(20)]
        m = pick(20, sum(a)+100)
        best = max(cap for cap in range(max(a)+1) if sum(min(cap, x) for x in a) <= m)
        return "20\n"+row(a)+f"{m}\n", f"{best}\n"
    if pid == 2559:
        a, k = [pick(-100, 100) for _ in range(48)], pick(1, 48)
        return f"48 {k}\n"+row(a), f"{max(sum(a[i:i+k]) for i in range(49-k))}\n"
    if pid == 2579:
        a = [pick(1, 10000) for _ in range(11)]
        best = max(sum(x for x, flag in zip(a, s) if flag == "1")
                   for p in product("01", repeat=10) for s in ["".join(p)+"1"]
                   if "00" not in s and "111" not in s)
        return "11\n"+lines(a), f"{best}\n"
    if pid == 2606:
        n = pick(5, 30)
        edges = r.sample(list(combinations(range(1, n+1), 2)), pick(1, n*2))
        reach = {1}
        for _ in range(n):
            for u, v in edges:
                if u in reach or v in reach:
                    reach.update((u, v))
        return lines([n, len(edges)])+"".join(map(row, edges)), f"{len(reach)-1}\n"
    if pid == 2667:
        n = pick(5, 25)
        grid = ["".join(r.choices("01", k=n)) for _ in range(n)]
        sizes = groups({(x, y) for x, y in product(range(n), repeat=2) if grid[x][y] == "1"})
        return f"{n}\n"+lines(grid), lines([len(sizes)]+sizes)
    if pid == 2751:
        a = r.sample(range(-10**6, 10**6+1), 128)
        return "128\n"+lines(a), lines(sorted(a))
    if pid == 2805:
        a = [pick(0, 200) for _ in range(24)] + [200]
        m = pick(1, sum(a))
        best = max(h for h in range(201) if sum(max(0, x-h) for x in a) >= m)
        return f"25 {m}\n"+row(a), f"{best}\n"
    if pid == 2839:
        n = pick(3, 5000)
        valid = [k+(n-5*k)//3 for k in range(n//5+1) if (n-5*k) % 3 == 0]
        return f"{n}\n", f"{min(valid, default=-1)}\n"
    if pid == 3273:
        a, x = r.sample(range(1, 200), 80), pick(1, 400)
        return "80\n"+row(a)+f"{x}\n", f"{sum(u+v == x for u,v in combinations(a, 2))}\n"
    if pid == 6064:
        cases, years = [], []
        for _ in range(15):
            m, n = pick(1, 35), pick(1, 35)
            x, y = pick(1, m), pick(1, n)
            cases.append(row((m, n, x, y)))
            years.append(next((k for k in range(1, lcm(m, n)+1)
                               if (k-x) % m == (k-y) % n == 0), -1))
        return "15\n"+"".join(cases), lines(years)
    if pid == 6603:
        return lottery([sorted(r.sample(range(1, 50), pick(7, 10))) for _ in range(3)])
    if pid == 7562:
        t, data, ans = 8, [], []
        for _ in range(t):
            n = pick(4, 20)
            cells = list(product(range(n), repeat=2))
            a, b = r.choice(cells), r.choice(cells)
            data.append(f"{n}\n"+row(a)+row(b))
            ans.append(wave(a, b, set(cells), KNIGHT))
        return f"{t}\n"+"".join(data), lines(ans)
    if pid == 7568:
        a = [(pick(10, 20), pick(10, 20)) for _ in range(25)]
        ans = [1+sum(x > w and y > h for x, y in a) for w, h in a]
        return "25\n"+"".join(map(row, a)), row(ans)
    if pid == 9095:
        a = r.sample(range(1, 11), 10)
        ways = Counter()
        for i, j, k in product(range(11), range(6), range(4)):
            ways[i+2*j+3*k] += factorial(i+j+k)//(factorial(i)*factorial(j)*factorial(k))
        return "10\n"+lines(a), lines(ways[n] for n in a)
    if pid == 9372:
        # Enumerate all edge subsets reaching every vertex in a small connected graph.
        n = pick(3, 6)
        edges = [(i, pick(1, i-1)) for i in range(2, n+1)]
        edges += [(y, x) for x, y in combinations(range(1, n+1), 2)
                  if (y, x) not in edges and r.random() < .25]
        def connected(pairs):
            reach = {1}
            for _ in range(n):
                for u, v in pairs:
                    if u in reach or v in reach:
                        reach.update((u, v))
            return len(reach) == n
        best = next(k for k in range(n) if any(map(connected, combinations(edges, k))))
        return f"1\n{n} {len(edges)}\n"+"".join(map(row, edges)), f"{best}\n"
    if pid == 9461:
        a = [pick(1, 100) for _ in range(30)]
        p = [0, 1, 1, 1, 2, 2]
        for i in range(6, 101):
            p.append(p[i-1]+p[i-5])
        return "30\n"+lines(a), lines(p[i] for i in a)
    if pid == 10773:
        history, stack = [], []
        for _ in range(200):
            if stack and r.random() < .46:
                stack.pop()
                history.append(0)
            else:
                history.append(pick(1, 10**6))
                stack.append(history[-1])
        return "200\n"+lines(history), f"{sum(stack)}\n"
    if pid == 10816:
        cards, queries = [pick(-10, 10) for _ in range(100)], [pick(-13, 13) for _ in range(50)]
        return "100\n"+row(cards)+"50\n"+row(queries), row(cards.count(x) for x in queries)
    if pid == 10844:
        n = pick(1, 100)
        return f"{n}\n", f"{stairs(n)}\n"
    if pid == 11047:
        a = [1]
        for _ in range(5):
            a.append(a[-1]*pick(2, 4))
        k = pick(1, 3000)
        best = [0]
        for i in range(1, k+1):
            best.append(1+min(best[i-x] for x in a if x <= i))
        return f"6 {k}\n"+lines(a), f"{best[k]}\n"
    if pid == 11052:
        prices = [pick(1, 10000) for _ in range(12)]
        def best(n, cap):
            if n == 0:
                return 0
            return max(prices[i-1]+best(n-i, i) for i in range(1, min(n, cap)+1))
        return "12\n"+row(prices), f"{best(12,12)}\n"
    if pid == 11053:
        a = [pick(1, 15) for _ in range(60)]
        lengths = []
        for i, x in enumerate(a):
            lengths.append(1+max((lengths[j] for j in range(i) if a[j] < x), default=0))
        return "60\n"+row(a), f"{max(lengths)}\n"
    if pid in (11279, 11286):
        a = [r.choice([0, 0, pick(1, 75), pick(1, 75) if pid == 11279 else pick(-75, -1)])
             for _ in range(256)]
        return heap(pid, a)
    if pid == 11399:
        a = [pick(1, 1000) for _ in range(7)]
        ans = min(sum(sum(p[:i]) for i in range(1, 8)) for p in permutations(a))
        return "7\n"+row(a), f"{ans}\n"
    raise ValueError(pid)


def lottery(groups):
    data = "".join(row([len(a), *a]) for a in groups)+"0\n"
    output = "\n".join("".join(map(row, combinations(a, 6))) for a in groups)
    return data, output


def heap(pid, a):
    q, out = [], []
    for x in a:
        if x:
            heappush(q, (-x if pid == 11279 else abs(x), x))
        else:
            out.append(heappop(q)[1] if q else 0)
    return f"{len(a)}\n"+lines(a), lines(out)


def stairs(n):
    # Count suffixes exactly and reduce just once, after all additions.
    @lru_cache(None)
    def paths(digit, left):
        if digit not in range(10):
            return 0
        if not left:
            return 1
        return paths(digit-1, left-1) + paths(digit+1, left-1)
    return sum(paths(d, n-1) for d in range(1, 10)) % 10**9


BOUNDARY = {
    2178: ("2 2\n11\n01\n", "3\n"),
    2193: ("1\n", "1\n"),
    2217: ("1\n1\n", "1\n"),
    2468: ("2\n1 1\n1 1\n", "1\n"),
    2477: ("1\n1 2\n4 1\n2 1\n4 1\n2 1\n3 2\n", "3\n"),
    2512: ("3\n4 7 3\n15\n", "7\n"),
    2559: ("2 1\n-100 -99\n", "-99\n"),
    2579: ("1\n3\n", "3\n"),
    2606: ("1\n0\n", "0\n"),
    2667: ("5\n"+"00000\n"*5, "0\n"),
    2751: ("2\n1000000\n-1000000\n", "-1000000\n1000000\n"),
    2805: ("2 1\n1 0\n", "0\n"),
    2839: ("4\n", "-1\n"),
    3273: ("1\n1000000\n2000000\n", "0\n"),
    6064: ("3\n1 1 1 1\n2 2 1 2\n3 6 3 6\n", "1\n-1\n6\n"),
    6603: lottery([range(1, 8)]),
    7562: ("1\n4\n2 3\n2 3\n", "0\n"),
    7568: ("2\n10 10\n10 10\n", "1 1\n"),
    9095: ("1\n1\n", "1\n"),
    9372: ("1\n2 1\n1 2\n", "1\n"),
    9461: ("5\n1\n2\n3\n4\n5\n", "1\n1\n1\n2\n2\n"),
    10773: ("2\n1000000\n0\n", "0\n"),
    10816: ("1\n-10000000\n2\n10000000 -10000000\n", "0 1\n"),
    10844: ("1\n", "9\n"),
    11047: ("1 1\n1\n", "1\n"),
    11052: ("1\n9999\n", "9999\n"),
    11053: ("5\n2 2 2 2 2\n", "1\n"),
    11279: heap(11279, [0, 2147483647, 2147483647, 0, 0, 0]),
    11286: heap(11286, [0, 2147483647, -2147483647, -1, 1, 0, 0, 0, 0, 0]),
    11399: ("1\n1000\n", "1000\n"),
}


def limit(pid):
    if pid == 2178:
        return "100 100\n"+("1"*100+"\n")*100, "199\n"
    if pid == 2193:
        return "90\n", f"{sum(comb(89-i, i) for i in range(45))}\n"
    if pid == 2217:
        return "100000\n"+"10000\n"*100000, "1000000000\n"
    if pid == 2468:
        grid = row([1, 100]*50)+row([100, 1]*50)
        return "100\n"+grid*50, "5000\n"
    if pid == 2477:
        return "20\n1 500\n4 499\n2 1\n4 1\n2 499\n3 500\n", "4999980\n"
    if pid == 2512:
        return "10000\n"+row([100000]*10000)+"1000000000\n", "100000\n"
    if pid == 2559:
        return "100000 100000\n"+row([-100]*100000), "-10000000\n"
    if pid == 2579:
        return "300\n"+"10000\n"*300, "2000000\n"
    if pid == 2606:
        edges = combinations(range(1, 101), 2)
        return "100\n4950\n"+"".join(map(row, edges)), "99\n"
    if pid == 2667:
        return "25\n"+("1"*25+"\n")*25, "1\n625\n"
    if pid == 2751:
        return "1000000\n"+lines(range(1000000, 0, -1)), lines(range(1, 1000001))
    if pid == 2805:
        return "1000000 2000000000\n"+"1000000000 "*999999+"1000000000\n", "999998000\n"
    if pid == 2839:
        return "5000\n", "1000\n"
    if pid == 3273:
        return "100000\n"+row(range(1, 100001))+"100001\n", "50000\n"
    if pid == 6064:
        return "2\n40000 39999 40000 39999\n40000 40000 2 1\n", "1599960000\n-1\n"
    if pid == 6603:
        return lottery([range(38, 50)])
    if pid == 7562:
        # The coordinate sum must grow by 598, at most 3 per move. A path exists
        # with 101 (1,2), 98 (2,1) and one (2,-1) inserted after the first move.
        return "1\n300\n0 0\n299 299\n", "200\n"
    if pid == 7568:
        return "50\n"+"10 10\n"*25+"200 200\n"*25, row([26]*25+[1]*25)
    if pid == 9095:
        return "1\n10\n", "274\n"
    if pid == 9372:
        # A spanning path plus 9,001 distinct chords, repeated for all 100 cases.
        edges = [(i, i+1) for i in range(1, 1000)]
        for i, j in combinations(range(1, 1001), 2):
            if j > i+1:
                edges.append((i, j))
            if len(edges) == 10000:
                break
        return "100\n"+("1000 10000\n"+"".join(map(row, edges)))*100, "999\n"*100
    if pid == 9461:
        return "1\n100\n", "888855064897\n"
    if pid == 10773:
        return "100000\n"+"1000000\n"*50000+"0\n"*50000, "0\n"
    if pid == 10816:
        a = "500000\n"+"10000000 -10000000 "*249999+"10000000 -10000000\n"
        return a+a, "250000 "*499999+"250000\n"
    if pid == 10844:
        return "100\n", f"{stairs(100)}\n"
    if pid == 11047:
        a = [1, 2, 5*2, 20, 100, 200, 1000, 10000, 100000, 1000000]
        return "10 100000000\n"+lines(a), "100\n"
    if pid == 11052:
        return "1000\n"+row([10000]*1000), "10000000\n"
    if pid == 11053:
        return "1000\n"+row(range(1, 1001)), "1000\n"
    if pid in (11279, 11286):
        a = list(range(1, 50001)) if pid == 11279 else list(range(25000, 0, -1))+list(range(-25000, 0))
        return heap(pid, a+[0]*50000)
    if pid == 11399:
        return "1000\n"+row([1000]*1000), "500500000\n"
    raise ValueError(pid)


def cases(pid, rng):
    yield "boundary", *BOUNDARY[pid]
    for _ in range(4):
        yield "random", *random_case(pid, rng)
    yield "limit", *limit(pid)
