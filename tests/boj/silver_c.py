"""Independent local inputs for the Silver C group. All sizes follow the BOJ manifest."""
from collections import Counter, deque
from itertools import combinations, permutations
from math import comb
import re


def row(xs):
    return " ".join(map(str, xs)) + "\n"


def rows(xss):
    return "".join(row(xs) for xs in xss)


def lines(xs):
    return "".join(f"{x}\n" for x in xs)


def numeric(pid, r, big):
    if pid == 9934:
        h = 10 if big else r.randint(1, 6)
        order = list(range(1, 2**h))
        r.shuffle(order)
        levels = [[] for _ in range(h)]

        def visit(xs, d):
            if xs:
                mid = len(xs)//2
                levels[d].append(xs[mid])
                visit(xs[:mid], d+1)
                visit(xs[mid+1:], d+1)
        visit(order, 0)
        return f"{h}\n"+row(order), rows(levels)
    if pid == 11403:
        n = 100 if big else r.randint(1, 9)
        graph = [[int(i != j and r.randrange(3) == 0) for j in range(n)] for i in range(n)]
        ans = []
        for start in range(n):
            seen, stack = set(), [start]
            while stack:
                for v, edge in enumerate(graph[stack.pop()]):
                    if edge and v not in seen:
                        seen.add(v)
                        stack.append(v)
            ans.append([int(v in seen) for v in range(n)])
        return f"{n}\n"+rows(graph), rows(ans)
    if pid in (11650, 11651):
        n = 100000 if big else r.randint(2, 60)
        coords = [(-100000, 100000), (100000, -100000)]
        coords.extend((x//501-250, x%501-250) for x in r.sample(range(501**2), n-2))
        return f"{n}\n"+rows(coords), rows(sorted(coords, key=lambda xy: xy if pid == 11650 else xy[::-1]))
    if pid == 11659:
        if big:
            return ("100000 100000\n"+row([1000]*100000)+"1 100000\n50000 50000\n"*50000,
                    "100000000\n1000\n"*50000)
        xs = [r.randint(1, 1000) for _ in range(r.randint(2, 30))]
        asks = [sorted(r.choices(range(1, len(xs)+1), k=2)) for _ in range(25)]
        return f"{len(xs)} 25\n"+row(xs)+rows(asks), lines(sum(xs[a-1:b]) for a,b in asks)
    if pid == 11660:
        if big:
            return ("1024 100000\n"+row([1000]*1024)*1024+"1 1 1024 1024\n1024 1 1024 1\n"*50000,
                    "1048576000\n1000\n"*50000)
        n = r.randint(2, 12)
        grid = [[r.randint(1, 1000) for _ in range(n)] for _ in range(n)]
        queries, ans = [], []
        for _ in range(21):
            a, b = sorted(r.choices(range(n), k=2))
            c, d = sorted(r.choices(range(n), k=2))
            queries.append((a+1, c+1, b+1, d+1))
            ans.append(sum(sum(xs[c:d+1]) for xs in grid[a:b+1]))
        return f"{n} 21\n"+rows(grid)+rows(queries), lines(ans)
    if pid == 11724:
        if big:
            return "1000 499500\n"+rows(combinations(range(1, 1001), 2)), "1\n"
        n = r.randint(2, 18)
        edges = [e for e in combinations(range(1, n+1), 2) if r.randrange(6) == 0]
        todo, count = set(range(1, n+1)), 0
        while todo:
            count += 1
            stack = [todo.pop()]
            while stack:
                v = stack.pop()
                for a,b in edges:
                    if v in (a,b) and a+b-v in todo:
                        todo.remove(a+b-v)
                        stack.append(a+b-v)
        return f"{n} {len(edges)}\n"+rows(edges), f"{count}\n"
    if pid in (11725, 14675):
        n = 100000 if big else r.randint(2, 35)
        parents = [v-1 if big else r.randrange(1, v) for v in range(2, n+1)]
        edges = [(v, p) if r.randrange(2) else (p, v) for v, p in enumerate(parents, 2)]
        r.shuffle(edges)
        raw = f"{n}\n"+rows(edges)
        if pid == 11725:
            return raw, lines(parents)
        if big:
            return (raw+"100000\n"+"1 1\n1 2\n2 99999\n1 100000\n"*25000,
                    "no\nyes\nyes\nno\n"*25000)
        # Delete a vertex or edge, then search the remaining graph.
        asks, result = [], []
        for kind in (1, 2):
            for k in range(1, n+2-kind):
                asks.append((kind, k))
                vertices = set(range(1, n+1)) - ({k} if kind == 1 else set())
                stack = [vertices.pop()]
                while stack:
                    v = stack.pop()
                    for j, (a,b) in enumerate(edges, 1):
                        if not (kind == 2 and j == k) and v in (a,b) and a+b-v in vertices:
                            vertices.remove(a+b-v)
                            stack.append(a+b-v)
                result.append("yes" if vertices else "no")
        return raw+f"{len(asks)}\n"+rows(asks), lines(result)
    if pid in (11726, 11727):
        n = 1000 if big else r.randint(1, 60)
        count = sum(comb(n-k, k)*(2 if pid == 11727 else 1)**k for k in range(n//2+1))
        return f"{n}\n", f"{count%10007}\n"
    if pid == 13305:
        if big:
            return ("100000\n"+row([1]*99998+[10**9-99998])+row([10**9]*100000), f"{10**18}\n")
        n = r.randint(2, 12)
        roads = [r.randint(1, 9) for _ in range(n-1)]
        price = [r.randint(1, 50) for _ in range(n)]
        dp = [0]
        for i in range(1, n):
            dp.append(min(dp[j]+price[j]*sum(roads[j:i]) for j in range(i)))
        return f"{n}\n"+row(roads)+row(price), f"{dp[-1]}\n"
    if pid == 14501:
        n = 15 if big else r.randint(1, 11)
        work = [(r.randint(1, 5), r.randint(1, 1000)) for _ in range(n)]
        def profit(i):
            if i >= n:
                return 0 if i == n else -100000
            return max(profit(i+1), work[i][1]+profit(i+work[i][0]))
        return f"{n}\n"+rows(work), f"{profit(0)}\n"
    if pid == 14888:
        n = 11 if big else r.randint(2, 8)
        xs = [r.randint(1, 7) for _ in range(n)]
        ops = [3, 3, 2, 2] if big else [0]*4
        if not big:
            for _ in range(n-1):
                ops[r.randrange(4)] += 1
        def results(at, value, left):
            if at == n:
                yield value
                return
            x = xs[at]
            for op, count in enumerate(left):
                if count:
                    nxt = left.copy()
                    nxt[op] -= 1
                    candidate = (value+x, value-x, value*x, int(value/x))[op]
                    yield from results(at+1, candidate, nxt)
        values = list(results(1, xs[0], ops))
        return f"{n}\n"+row(xs)+row(ops), lines([max(values), min(values)])
    if pid == 14889:
        n = 20 if big else 2*r.randint(2, 5)
        if big:
            # A common baseline cancels. The team containing player 0 scores 9 extra.
            grid = [[int(i != j) for j in range(n)] for i in range(n)]
            for j in range(1, n):
                grid[0][j] = 2
            return f"{n}\n"+rows(grid), "9\n"
        grid = [[r.randint(1, 100) if i != j else 0 for j in range(n)] for i in range(n)]
        def score(group):
            return sum(grid[i][j] for i in group for j in group)
        ids = set(range(n))
        result = min(abs(score(t)-score(ids-set(t))) for t in combinations(range(n), n//2))
        return f"{n}\n"+rows(grid), f"{result}\n"
    if pid in (15649, 15650):
        n = 8 if big else r.randint(1, 6)
        m = n if big else r.randint(1, n)
        method = permutations if pid == 15649 else combinations
        return f"{n} {m}\n", rows(method(range(1, n+1), m))
    if pid == 18870:
        if big:
            return "1000000\n"+row(range(999999, -1, -1)), row(range(999999, -1, -1))
        xs = [r.randint(-9, 9) for _ in range(50)] + [-10**9, 10**9]
        return f"{len(xs)}\n"+row(xs), row(sum(y < x for y in set(xs)) for x in xs)
    raise ValueError(pid)


def key(i, width):
    tail = ""
    while i:
        tail = chr(97+i%26)+tail
        i //= 26
    return tail.rjust(width, "a")


def strings(pid, r, big):
    if pid == 1018:
        h, w = (50, 50) if big else (r.randint(8, 14), r.randint(8, 14))
        board = ["".join(r.choices("BW", k=w)) for _ in range(h)]
        answer = min(sum(board[x+i][y+j] != colors[(i+j)%2] for i in range(8) for j in range(8))
                     for x in range(h-7) for y in range(w-7) for colors in ("BW", "WB"))
        return f"{h} {w}\n"+lines(board), f"{answer}\n"
    if pid == 1120:
        b = "".join(r.choices("abc", k=50 if big else 17))
        a = "".join(r.choices("abc", k=50 if big else r.randint(1, 16)))
        distance = min(sum(x != y for x, y in zip(a, b[i:])) for i in range(len(b)-len(a)+1))
        return f"{a} {b}\n", f"{distance}\n"
    if pid in (1181, 1302):
        n = (20000 if pid == 1181 else 1000) if big else 35
        words = [key(r.randrange(n), 50) if big else "".join(r.choices("abc", k=r.randint(1, 5))) for _ in range(n)]
        if pid == 1181:
            answer = lines(sorted(set(words), key=lambda x: (len(x), x)))
        else:
            freq = Counter(words)
            answer = min(freq, key=lambda x: (-freq[x], x))+"\n"
        return f"{n}\n"+lines(words), answer
    if pid == 1213:
        s = "BCDA"*12+"ZZ" if big else "".join(r.choices("ABC", k=r.randint(2, 7)))
        if big:
            left = "A"*6+"B"*6+"C"*6+"D"*6+"Z"
            ans = left+left[::-1]
        else:
            ans = min(("".join(p) for p in permutations(s) if p == p[::-1]), default="I'm Sorry Hansoo")
        return s+"\n", ans+"\n"
    if pid == 1316:
        n = 100 if big else 23
        words = [key(i, 2)+"".join(r.choices("abcdef", k=98 if big else r.randint(0, 6))) for i in range(n)]
        answer = sum(all(s.count(c) == s.rindex(c)-s.index(c)+1 for c in set(s)) for s in words)
        return f"{n}\n"+lines(words), f"{answer}\n"
    if pid == 1541:
        if big:
            return "99"+"-00001+99999"*4+"\n", "-399901\n"
        # All possible parenthesizations, computed independently of the greedy grouping.
        xs = [r.randrange(500) for _ in range(6)]
        ops = r.choices("+-", k=5)
        def values(l, h):
            if l == h:
                yield xs[l]
                return
            for i in range(l, h):
                for a in values(l, i):
                    for b in values(i+1, h):
                        yield a+b if ops[i] == "+" else a-b
        return "".join(f"{x:03}{op}" for x,op in zip(xs, ops+[""]))+"\n", f"{min(values(0, 5))}\n"
    if pid == 1543:
        word = " ab  "*10 if big else "".join(r.choices("a b", k=r.randint(1, 6)))
        doc = word*50 if big else "".join(r.choices("ab ", k=30))+word
        return doc+"\n"+word+"\n", str(doc.count(word))+"\n"
    if pid in (1764, 14425):
        n, width = (500000, 20) if pid == 1764 else (10000, 500)
        if big:
            words = lines(key(i, width) for i in range(n))
            other = lines(key(n-1-i, width) for i in range(n))
            return f"{n} {n}\n"+other+words, f"{n}\n"+(words if pid == 1764 else "")
        source = r.sample(range(55), 29)
        other = r.sample(range(55), 24) if pid == 1764 else r.choices(range(55), k=24)
        ans = (lines(key(i, 3) for i in sorted(set(source)&set(other))) if pid == 1764 else "")
        return "29 24\n"+lines(key(i, 3) for i in source+other), f"{sum(i in source for i in other)}\n"+ans
    if pid == 1991:
        n = 26 if big else r.randint(1, 12)
        children = [[".", "."] for _ in range(n)]
        slots = [(0, 0), (0, 1)]
        for i in range(1, n):
            p, side = slots.pop(-1 if big else r.randrange(len(slots)))
            children[p][side] = chr(65+i)
            slots.extend([(i, 0), (i, 1)])
        def walk(x, when):
            if x == ".":
                return ""
            l, h = children[ord(x)-65]
            seq = [walk(l, when), walk(h, when)]
            seq.insert(when, x)
            return "".join(seq)
        return f"{n}\n"+rows((chr(65+i), *p) for i,p in enumerate(children)), lines(walk("A", i) for i in range(3))
    if pid == 2941:
        tokens = ["dz=", "c=", "c-", "d-", "lj", "nj", "s=", "z=", "a", "x"]
        word = "dz=lj"*20 if big else "".join(r.choices(tokens, k=23))
        return word+"\n", f"{len(re.findall('dz=|[csz]=|[cd]-|[ln]j|.', word))}\n"
    if pid in (4949, 9012):
        if pid == 4949:
            items = ["".join(r.choices("abc ()[]", k=99 if big else r.randint(1, 33)))+"." for _ in range(40)]
        else:
            items = ["".join(r.choices("()", k=50 if big else r.randint(2, 34))) for _ in range(40)]
        def valid(s):
            s = re.sub(r"[^()\[\]]", "", s)
            while "()" in s or "[]" in s:
                s = s.replace("()", "").replace("[]", "")
            return not s
        answer = lines("yes" if valid(s) else "no" for s in items)
        if pid == 4949:
            return lines(items)+".\n", answer
        return "40\n"+lines(items), answer.upper()
    if pid == 10814:
        n = 100000 if big else 30
        members = [(r.randint(1, 200 if big else 5), key(i, 100 if big else 3)) for i in range(n)]
        return f"{n}\n"+rows(members), rows(sorted(members, key=lambda x: x[0]))
    if pid in (10828, 10845, 10866):
        commands = {10828: "push pop size empty top", 10845: "push pop size empty front back",
                    10866: "push_front push_back pop_front pop_back size empty front back"}[pid].split()
        ops, ans, data = [], [], deque()
        for _ in range(10000 if big else 90):
            c = r.choice(commands)
            if c.startswith("push"):
                x = r.randint(1, 100000)
                (data.appendleft if c == "push_front" else data.append)(x)
                c += f" {x}"
            elif c == "size":
                ans.append(len(data))
            elif c == "empty":
                ans.append(int(not data))
            elif not data:
                ans.append(-1)
            elif c.startswith("pop"):
                ans.append(data.pop() if pid == 10828 or c == "pop_back" else data.popleft())
            else:
                ans.append(data[0] if c == "front" else data[-1])
            ops.append(c)
        return f"{len(ops)}\n"+lines(ops), lines(ans)
    if pid in (11478, 11656):
        word = "abcd"*250 if big else "".join(r.choices("abc", k=r.randint(2, 35)))
        n = len(word)
        if pid == 11656:
            return word+"\n", lines(sorted(word[i:] for i in range(n)))
        count = sum(min(4, k) for k in range(1, n+1)) if big else len(
            {word[i:j] for i in range(n) for j in range(i+1, n+1)})
        return word+"\n", f"{count}\n"
    if pid == 11723:
        if big:
            return ("3000000\n"+"all\ncheck 20\ntoggle 20\ncheck 20\nremove 1\nempty\n"*500000,
                    "1\n0\n"*500000)
        state, commands, output = set(), [], []
        for _ in range(125):
            cmd = r.choice(["all", "empty", "toggle", "add", "remove", "check"])
            x = r.randint(1, 20)
            commands.append(cmd if cmd in ("all", "empty") else f"{cmd} {x}")
            if cmd == "empty":
                state.clear()
            elif cmd == "all":
                state = set(range(1, 21))
            elif cmd == "toggle":
                state ^= {x}
            elif cmd == "add":
                state.add(x)
            elif cmd == "remove":
                state.discard(x)
            else:
                output.append(int(x in state))
        return "125\n"+lines(commands), lines(output)
    if pid == 17413:
        s = "<abc>xy123"*10000 if big else "<go here>"+" ".join(
            "".join(r.choices("x8cd", k=r.randint(1, 11))) for _ in range(15))+"<end>z"
        pieces = re.findall(r"<[^>]+>|[a-z0-9]+| ", s)
        return s+"\n", "".join(w if w.startswith("<") else w[::-1] for w in pieces)+"\n"
    raise ValueError(pid)


BOUNDARY = {
    1018: ("8 8\n"+("BWBWBWBW\nWBWBWBWB\n"*4), "0\n"),
    1120: ("z z\n", "0\n"),
    1181: ("4\nz\nab\na\nz\n", "a\nz\nab\n"),
    1213: ("ABC\n", "I'm Sorry Hansoo\n"),
    1302: ("2\nz\na\n", "a\n"),
    1316: ("3\na\naba\nbb\n", "2\n"),
    1541: ("00000\n", "0\n"),
    1543: ("aaaaa\naa\n", "2\n"),
    1764: ("1 1\na\nb\n", "0\n"),
    1991: ("1\nA . .\n", "A\nA\nA\n"),
    2941: ("ddz=z=\n", "3\n"),
    4949: (" .\n([)].\n([]).\n.\n", "yes\nno\nyes\n"),
    9012: ("3\n()\n)(\n(()\n", "YES\nNO\nNO\n"),
    9934: ("1\n1\n", "1\n"),
    10814: ("2\n200 Z\n200 A\n", "200 Z\n200 A\n"),
    10828: ("2\npop\ntop\n", "-1\n-1\n"),
    10845: ("2\npop\nback\n", "-1\n-1\n"),
    10866: ("2\npop_front\npop_back\n", "-1\n-1\n"),
    11403: ("1\n0\n", "0\n"),
    11478: ("aaaa\n", "4\n"),
    11650: ("1\n-100000 -100000\n", "-100000 -100000\n"),
    11651: ("1\n100000 100000\n", "100000 100000\n"),
    11656: ("a\n", "a\n"),
    11659: ("1 1\n1000\n1 1\n", "1000\n"),
    11660: ("1 1\n1000\n1 1 1 1\n", "1000\n"),
    11723: ("1\ncheck 1\n", "0\n"),
    11724: ("1 0\n", "1\n"),
    11725: ("2\n2 1\n", "1\n"),
    11726: ("1\n", "1\n"),
    11727: ("1\n", "1\n"),
    13305: ("2\n1\n1000000000 1\n", "1000000000\n"),
    14425: ("1 2\na\na\na\n", "2\n"),
    14501: ("1\n2 1000\n", "0\n"),
    14675: ("2\n1 2\n2\n1 1\n2 1\n", "no\nyes\n"),
    14888: ("3\n1 8 3\n0 1 0 1\n", "-2\n-3\n"),
    14889: ("4\n0 1 1 1\n1 0 1 1\n1 1 0 1\n1 1 1 0\n", "0\n"),
    15649: ("1 1\n", "1\n"),
    15650: ("1 1\n", "1\n"),
    17413: ("<a>xy<z z>21\n", "<a>yx<z z>12\n"),
    18870: ("6\n5 5 1 1 1 3\n", "2 2 0 0 0 1\n"),
}


IDS = tuple(BOUNDARY)


def cases(pid, rng):
    generator = numeric if pid in {9934, 11403, 11650, 11651, 11659, 11660, 11724, 11725, 11726,
                                   11727, 13305, 14501, 14675, 14888, 14889, 15649, 15650, 18870} else strings
    yield "boundary", *BOUNDARY[pid]
    for _ in range(4):
        yield "random", *generator(pid, rng, False)
    yield "limit", *generator(pid, rng, True)
