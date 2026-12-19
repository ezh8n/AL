"""Gold C cases. Small independent oracles and constructed dimension limits."""
from collections import deque
from fractions import Fraction
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations, product
from math import comb, gcd, prod
from string import ascii_uppercase

IDS = (
    11054, 11066, 11401, 11404, 11437, 11444, 11505, 11657, 11689, 11758, 11779,
    12015, 12837, 12865, 13549, 14267, 14427, 14428, 14438, 14502, 14725, 15681,
    15686, 17298, 17386, 17387, 18436, 1918, 1759, 1701, 1987, 2166,
)
MOD = 1000000007


def row(xs):
    return " ".join(map(str, xs))+"\n"


def rows(xss):
    return "".join(row(xs) for xs in xss)


def lines(xs):
    return "".join(f"{x}\n" for x in xs)


def judge(pid, raw, want, got):
    if pid != 11779:
        return NotImplemented
    try:
        tokens = iter(map(int, raw.split()))
        n, m = next(tokens), next(tokens)
        edges = {}
        for _ in range(m):
            a, b, cost = next(tokens), next(tokens), next(tokens)
            edges[a,b] = min(edges.get((a,b), cost), cost)
        start, target = next(tokens), next(tokens)
        cost, count, *route = map(int, got.split())
        return (cost == int(want.split()[0]) and count == len(route) and 1 <= count <= n
                and route[0] == start and route[-1] == target
                and sum(edges[a,b] for a,b in zip(route, route[1:])) == cost)
    except (ValueError, IndexError, KeyError, StopIteration):
        return False


def arithmetic(pid, r, big):
    if pid == 11401:
        if not big:
            n = r.randint(1, 120)
            k = r.randint(0, n)
            return f"{n} {k}\n", f"{comb(n, k)%MOD}\n"
        fact = half = 1
        for i in range(1, 4000001):
            fact = fact*i % MOD
            if i == 2000000:
                half = fact
        return "4000000 2000000\n", f"{fact*pow(half*half, -1, MOD)%MOD}\n"
    if pid == 11444:
        n = 10**18 if big else r.randint(1, 1000)
        def multiply(a, b):
            return [[sum(a[i][k]*b[k][j] for k in range(2)) % MOD for j in range(2)] for i in range(2)]
        x, y, power = [[1, 1], [1, 0]], [[1, 0], [0, 1]], n
        while power:
            if power % 2:
                y = multiply(y, x)
            power //= 2
            x = multiply(x, x)
        return f"{n}\n", f"{y[0][1]}\n"
    if pid == 11689:
        if big:
            return "1000000000000\n", "400000000000\n"
        n = r.randint(1, 10000)
        return f"{n}\n", f"{sum(gcd(i,n)==1 for i in range(1,n+1))}\n"
    if pid == 11758:
        if big:
            return "-10000 -10000\n10000 10000\n10000 -10000\n", "-1\n"
        points = r.sample(list(product(range(-4, 5), repeat=2)), 3)
        area = sum(x*v-y*u for (x,y),(u,v) in zip(points, points[1:]+points[:1]))
        return rows(points), f"{(area>0)-(area<0)}\n"
    if pid in (17386, 17387):
        if big:
            return "-1000000 -1000000 1000000 1000000\n-1000000 1000000 1000000 -1000000\n", "1\n"
        # Exact rational intersection parameters for non-parallel segments.
        while True:
            points = r.sample(list(product(range(-7, 8), repeat=2)), 4)
            (x,y),(a,b),(u,v),(c,d) = points
            dx, dy, du, dv = a-x, b-y, c-u, d-v
            den = dx*dv-dy*du
            if not den:
                continue
            t = Fraction((u-x)*dv-(v-y)*du, den)
            s = Fraction((u-x)*dy-(v-y)*dx, den)
            if pid == 17386 and (t in (0, 1) or s in (0, 1)):
                continue
            return row([x,y,a,b])+row([u,v,c,d]), f"{int(0 <= t <= 1 and 0 <= s <= 1)}\n"
    if pid == 2166:
        if big:
            # Simple 10,000-vertex polygon with a zigzag upper edge.
            top = [(i, 100000-i%2) for i in range(9998)]
            points = [(0, -100000), (9997, -100000), *top[::-1]]
            return "10000\n"+rows(points), f"{9997*199999.5:.1f}\n"
        a, b = r.randint(1, 100), r.randint(1, 100)
        return "3\n"+rows([(0, 0), (0, a), (b, 0)]), f"{a*b/2:.1f}\n"
    raise ValueError(pid)


def sequences(pid, r, big):
    if pid in (11054, 12015):
        if big:
            if pid == 11054:
                return "1000\n"+row([*range(1,501), *range(500,0,-1)]), "999\n"
            return "1000000\n"+row(range(1,1000001)), "1000000\n"
        xs = r.choices(range(1, 9), k=r.randint(2, 12))
        def valid(seq):
            falling = False
            for a, b in zip(seq, seq[1:]):
                if a == b or (a < b and falling) or (a > b and pid == 12015):
                    return False
                falling |= a > b
            return True
        length = max(k for k in range(1,len(xs)+1) if any(map(valid, combinations(xs,k))))
        return f"{len(xs)}\n"+row(xs), f"{length}\n"
    if pid == 11066:
        if big:
            # Optimal equal-weight alphabetic tree has leaf depths 8 and 9.
            return "1\n500\n"+row([10000]*500), f"{(500*10-512)*10000}\n"
        xs = r.choices(range(1, 10001), k=r.randint(3, 11))
        @lru_cache(None)
        def merge(i, j):
            if j == i+1:
                return 0
            return sum(xs[i:j])+min(merge(i,k)+merge(k,j) for k in range(i+1,j))
        return f"1\n{len(xs)}\n"+row(xs), f"{merge(0,len(xs))}\n"
    if pid == 12865:
        if big:
            return "100 100000\n"+"1000 1000\n"*100, "100000\n"
        capacity = r.randrange(1, 50)
        items = [(r.randint(1, 30), r.randint(0, 1000)) for _ in range(10)]
        best = max(sum(v for w,v in part) for k in range(11) for part in combinations(items,k)
                   if sum(w for w,v in part) <= capacity)
        return f"10 {capacity}\n"+rows(items), f"{best}\n"
    if pid == 17298:
        if big:
            return "1000000\n"+row(range(1,1000001)), row([*range(2,1000001),-1])
        xs = r.choices(range(1, 10), k=50)
        return "50\n"+row(xs), row(next((b for b in xs[i+1:] if b > a),-1) for i,a in enumerate(xs))
    raise ValueError(pid)


def ranges(pid, r, big):
    if big:
        if pid == 11505:
            return ("1000000 10000 10000\n"+"1\n"*1000000+
                    "1 1 0\n2 1 1000000\n1 1 1000000\n2 1 1000000\n"*5000, "0\n1000000\n"*5000)
        if pid == 12837:
            return ("1000000 100000\n"+"1 1000000 2000000000\n2 1 1000000\n"*50000,
                    lines(i*2000000000 for i in range(1,50001)))
        start = "100000\n"+row([2]*100000)+"100000\n"
        if pid == 18436:
            return start+"1 2 1\n2 1 100000\n1 2 2\n3 1 100000\n"*25000, "99999\n0\n"*25000
        query = "2\n" if pid == 14427 else "2 1 100000\n"
        ops = "1 100000 1\n"+query+"1 100000 1000000000\n"+query
        return start+ops*25000, ("1\n2\n" if pid == 14438 else "100000\n1\n")*25000
    n = 15
    xs = [0]*n if pid == 12837 else r.choices(range(1, 6), k=n)
    start = {11505: f"{n} 40 40\n"+lines(xs), 12837: f"{n} 80\n"}.get(pid, f"{n}\n"+row(xs)+"80\n")
    ops, answers = [], []
    for _ in range(40):
        i = r.randrange(n)
        x = r.randint(-99, 99) if pid == 12837 else r.randint(int(pid != 11505), 7)
        ops.append((1, i+1, x))
        xs[i] = x+xs[i] if pid == 12837 else x
        l, h = sorted(r.choices(range(n), k=2)) if pid != 14427 else (0,n-1)
        segment = xs[l:h+1]
        op = r.choice([2,3]) if pid == 18436 else 2
        ops.append((2,) if pid == 14427 else (op,l+1,h+1))
        if pid == 11505:
            answers.append(prod(segment)%MOD)
        elif pid == 12837:
            answers.append(sum(segment))
        elif pid == 18436:
            answers.append(sum(v%2 == op-2 for v in segment))
        elif pid == 14438:
            answers.append(min(segment))
        else:
            answers.append(l+segment.index(min(segment))+1)
    return start+rows(ops), lines(answers)


def trees(pid, r, big):
    n = (50000 if pid == 11437 else 100000) if big else r.randint(3, 25)
    q = (10000 if pid == 11437 else 100000) if big else 30
    parent = [0, -1]+[v-1 if big else r.randrange(1, v) for v in range(2, n+1)]
    if pid == 14267:
        start = f"{n} {q}\n"+row(parent[1:])
        if big:
            return start+"2 1000\n"*q, row([0]+[q*1000]*(n-1))
        ops = [(r.randint(2, n), r.randint(1, 1000)) for _ in range(q)]
        def praise(v):
            total = 0
            while v > 1:
                total += sum(w for i,w in ops if i == v)
                v = parent[v]
            return total
        return start+rows(ops), row(praise(i) for i in range(1, n+1))
    edges = rows((v,parent[v]) for v in range(2,n+1))
    if pid == 11437:
        asks = [(r.randint(1,n),r.randint(1,n)) for _ in range(q)]
        def lca(a,b):
            if big:
                return min(a,b)
            while a != b:
                if a < b:
                    b = parent[b]
                else:
                    a = parent[a]
            return a
        return f"{n}\n"+edges+f"{q}\n"+rows(asks), lines(lca(a,b) for a,b in asks)
    if big:
        return f"{n} {n} {n}\n"+edges+lines(range(1,n+1)), lines(range(1,n+1))
    root = r.randint(1,n)
    adj = [[] for _ in range(n+1)]
    for i in range(2, n+1):
        adj[i].append(parent[i])
        adj[parent[i]].append(i)
    sizes = [0]*(n+1)
    def count(i, previous):
        sizes[i] = 1+sum(count(v, i) for v in adj[i] if v != previous)
        return sizes[i]
    count(root, 0)
    return f"{n} {root} {n}\n"+edges+lines(range(1,n+1)), lines(sizes[1:])


def graphs(pid, r, big):
    if pid == 13549:
        start, goal = (0, 100000) if big else (r.randrange(51),r.randrange(51))
        dist = [10**6]*(2*max(goal,start)+3)
        dist[start] = 0
        queue = deque([start])
        while queue:
            x = queue.popleft()
            if x == goal:
                break
            for y, w in ((2*x,0),(x-1,1),(x+1,1)):
                if 0 <= y < len(dist) and dist[x]+w < dist[y]:
                    dist[y] = dist[x]+w
                    (queue.append if w else queue.appendleft)(y)
        return f"{start} {goal}\n", f"{dist[goal]}\n"
    if big:
        if pid == 11657:
            edges = [(i, i+1, -10000) for i in range(499, 0, -1)]
            return "500 6000\n"+rows((edges*13)[:6000]), lines(-10000*i for i in range(1,500))
        if pid == 11404:
            edges = [(i+1,(i+1)%100+1,1) for i in range(100)]
            return "100\n100000\n"+rows(edges)*1000, rows([(j-i)%100 for j in range(100)] for i in range(100))
        edges = [(i,i+1,1) for i in range(1,1000)]
        return ("1000\n100000\n"+rows(edges)+"1 1000 99999\n"*99001+"1 1000\n",
                "999\n1000\n"+row(range(1,1001)))
    n = r.randint(3, 12)
    edges = []
    for i in range(1,n+1):
        for j in range(1,n+1):
            if i != j and r.randrange(4) == 0:
                edges.append((i,j,r.randint(-4 if pid == 11657 else 1, 12)))
    edges.append((1,n,31))
    if pid == 11657:
        inf = float("inf")
        cost = [[0 if i==j else inf for i in range(n)] for j in range(n)]
        for a,b,w in edges:
            cost[a-1][b-1] = min(cost[a-1][b-1], w)
        for k,i,j in product(range(n),repeat=3):
            cost[i][j] = min(cost[i][j],cost[i][k]+cost[k][j])
        cycle = any(cost[0][i] < inf and cost[i][i] < 0 for i in range(n))
        return f"{n} {len(edges)}\n"+rows(edges), "-1\n" if cycle else lines(
            x if x < inf else -1 for x in cost[0][1:])
    start = f"{n}\n{len(edges)}\n"+rows(edges)
    def paths(s):
        queue, found = [(0,s,[s])], {}
        while queue:
            d, node, path = heappop(queue)
            if node not in found:
                found[node] = (d,path)
                for u,v,w in edges:
                    if u == node:
                        heappush(queue,(d+w,v,path+[v]))
        return found
    if pid == 11779:
        d, route = paths(1)[n]
        return start+f"1 {n}\n", f"{d}\n{len(route)}\n"+row(route)
    ans = []
    for s in range(1,n+1):
        dist = paths(s)
        ans.append([dist.get(v,(0,))[0] for v in range(1,n+1)])
    return start, rows(ans)


def board(pid, r, big):
    if pid == 1987:
        if big:
            grid = ["ABCDEFGHIJKLMNOPQRST","AAAAAAAAAAAAZYXWVUAA"]+["A"*20]*18
            # Continue from T to U directly underneath it.
            grid[1] = "A"*14+"ZYXWVU"
            return "20 20\n"+lines(grid), "26\n"
        grid = ["".join(r.choices("ABCDE",k=5)) for _ in range(4)]
        states = {(0,0,grid[0][0])}
        depth = 0
        while states:
            depth += 1
            states = {(x,y,used+grid[x][y]) for i,j,used in states
                      for x,y in ((i-1,j),(i+1,j),(i,j-1),(i,j+1))
                      if 0 <= x < 4 and 0 <= y < 5 and grid[x][y] not in used}
        return "4 5\n"+lines(grid), f"{depth}\n"
    if pid == 14502:
        if big:
            return "8 8\n"+row([2,2]+[0]*6)+row([0]*8)*7, "59\n"
        cells = list(product(range(3),range(4)))
        r.shuffle(cells)
        source, free = set(cells[:2]), set(cells[4:])
        def survivors(walls):
            safe = free-set(walls)
            infected = source.copy()
            while True:
                spread = {(x,y) for x,y in safe if any(abs(x-i)+abs(y-j)==1 for i,j in infected)}
                if not spread:
                    return len(safe)
                safe -= spread
                infected |= spread
        result = max(map(survivors,combinations(free,3)))
        grid = [[2 if (i,j) in source else int((i,j) not in free) for j in range(4)] for i in range(3)]
        return "3 4\n"+rows(grid), f"{result}\n"
    n, m = (50,13) if big else (5, r.randint(1,4))
    cells = list(product(range(n),repeat=2))
    r.shuffle(cells)
    shops = cells[:13 if big else 5]
    homes = cells[-2*n:]
    grid = [[2 if (i,j) in shops else int((i,j) in homes) for j in range(n)] for i in range(n)]
    def cost(chosen):
        return sum(min(abs(x-i)+abs(y-j) for i,j in chosen) for x,y in homes)
    return f"{n} {m}\n"+rows(grid), f"{min(map(cost, combinations(shops,m)))}\n"


def strings(pid, r, big):
    if pid == 1701:
        if big:
            return "a"*5000+"\n", "4999\n"
        text = "".join(r.choices("abc", k=22))
        return text+"\n", f"{max(k for k in range(22) if len({text[i:i+k] for i in range(23-k)}) < 23-k)}\n"
    if pid == 1759:
        m, n = (15,15) if big else (r.randint(3,7),9)
        alphabet = r.sample("abcdefghijklmno",n)
        ans = ["".join(w) for w in combinations(sorted(alphabet), m) if 1 <= sum(c in "aeiou" for c in w) <= m-2]
        return f"{m} {n}\n"+row(alphabet), lines(ans)
    if pid == 1918:
        letters = iter(ascii_uppercase)
        def make(n):
            if n == 1:
                x = next(letters)
                return x, x
            cut = r.randrange(1,n)
            a, post_a = make(cut)
            b, post_b = make(n-cut)
            op = r.choice("+-*/")
            return f"({a}{op}{b})", post_a+post_b+op
        text, post = make(26 if big else 10)
        return text[1:-1]+"\n", post+"\n"
    paths = []
    trie = {}
    for _ in range(1000 if big else 20):
        path = (["".join(r.choices(ascii_uppercase, k=15)) for _ in range(15)] if big
                else r.choices(["A", "AA", "AB", "B", "C"], k=4))
        if path in paths:
            continue
        paths.append(path)
        branch = trie
        for label in path:
            branch = branch.setdefault(label,{})
    def dump(branch, depth):
        for key in sorted(branch):
            yield "--"*depth+key
            yield from dump(branch[key],depth+1)
    return f"{len(paths)}\n"+rows([len(p),*p] for p in paths), lines(dump(trie,0))


BOUNDARY = {
    11054: ("1\n7\n", "1\n"),
    11066: ("2\n3\n1 1 1\n3\n5 10 1\n", "5\n27\n"),
    11401: ("1 0\n", "1\n"),
    11404: ("2\n2\n1 2 7\n1 2 2\n", "0 2\n0 0\n"),
    11437: ("2\n1 2\n2\n2 2\n1 2\n", "2\n1\n"),
    11444: ("1\n", "1\n"),
    11505: ("1 1 1\n1\n1 1 0\n2 1 1\n", "0\n"),
    11657: ("3 3\n1 2 0\n2 3 -1\n3 2 0\n", "-1\n"),
    11689: ("1\n", "1\n"),
    11758: ("0 0\n1 1\n2 2\n", "0\n"),
    11779: ("3\n4\n1 2 8\n1 2 0\n2 3 3\n1 3 3\n1 3\n", "3\n2\n1 3\n"),
    12015: ("3\n1 1 1\n", "1\n"),
    12837: ("1 2\n1 1 -2000000000\n2 1 1\n","-2000000000\n"),
    12865: ("1 1\n2 3\n", "0\n"),
    13549: ("0 1\n", "1\n"),
    14267: ("2 2\n-1 1\n2 1\n2 3\n", "0 4\n"),
    14427: ("2\n2 2\n1\n2\n", "1\n"),
    14428: ("2\n2 2\n1\n2 1 2\n", "1\n"),
    14438: ("1\n1000000000\n1\n2 1 1\n", "1000000000\n"),
    14502: ("3 3\n2 2 1\n1 1 1\n0 0 0\n", "0\n"),
    14725: ("2\n2 A AB\n2 A A\n", "A\n--A\n--AB\n"),
    15681: ("2 2 2\n1 2\n1\n2\n", "1\n2\n"),
    15686: ("2 1\n1 0\n0 2\n", "2\n"),
    17298: ("3\n2 2 1\n", "-1 -1 -1\n"),
    17386: ("0 0 1 1\n2 1 3 2\n", "0\n"),
    17387: ("3 0 0 0\n2 0 4 0\n", "1\n"),
    18436: ("1\n1\n2\n2 1 1\n3 1 1\n","0\n1\n"),
    1918: ("A+B*C-D/E\n", "ABC*+DE/-\n"),
    1759: ("3 3\nb c a\n", "abc\n"),
    1701: ("a\n", "0\n"),
    1987: ("1 1\nZ\n", "1\n"),
    2166: ("3\n0 0\n1 0\n0 1\n", "0.5\n"),
}


def cases(pid, rng):
    if pid in (11401,11444,11689,11758,17386,17387,2166):
        generator = arithmetic
    elif pid in (11054,11066,12015,12865,17298):
        generator = sequences
    elif pid in (11505,12837,14427,14428,14438,18436):
        generator = ranges
    elif pid in (11437,14267,15681):
        generator = trees
    elif pid in (11404,11657,11779,13549):
        generator = graphs
    elif pid in (14502,15686,1987):
        generator = board
    else:
        generator = strings
    yield "boundary", *BOUNDARY[pid]
    for _ in range(4):
        yield "random", *generator(pid, rng, False)
    yield "limit", *generator(pid, rng, True)
