"""Platinum C. Compare small cases with direct simulations, then exercise input limits."""
from bisect import insort
from collections import Counter
from math import comb

IDS = (2243, 3653, 7578, 11658, 12899, 13263, 13537, 13547, 13548, 13977,
       14245, 16903, 16978, 17408)


def row(xs):
    return " ".join(map(str, xs))+"\n"


def rows(xss):
    return "".join(row(xs) for xs in xss)


def lines(xs):
    return "".join(f"{x}\n" for x in xs)


EDGE = {
    2243: ("4\n2 1000000 2000000000\n1 2000000000\n2 1000000 -1999999998\n1 1\n", "1000000\n1000000\n"),
    3653: ("2\n1 2\n1 1\n2 3\n2 1 1\n", "0 0\n1 1 0\n"),
    7578: ("2\n0 1000000\n1000000 0\n", "1\n"),
    11658: ("1 3\n1\n1 1 1 1 1\n0 1 1 1000\n1 1 1 1 1\n", "1\n1000\n"),
    12899: ("4\n1 1999999\n1 1999999\n2 2\n2 1\n", "1999999\n1999999\n"),
    13263: ("1\n1\n0\n", "0\n"),
    13537: ("2\n1 1000000000\n2\n1 2 1000000000\n1 2 1\n", "0\n1\n"),
    13547: ("1\n1000000\n1\n1 1\n", "1\n"),
    13548: ("1\n100000\n1\n1 1\n", "1\n"),
    13977: ("2\n1 0\n1 1\n", "1\n1\n"),
    14245: ("1\n0\n3\n1 0 0 100000\n1 0 0 100000\n2 0\n", "0\n"),
    16903: ("7\n3 1\n1 7\n1 7\n2 7\n3 1\n2 7\n3 1\n", "1\n6\n1\n"),
    16978: ("1\n1\n4\n1 1 9\n1 1 7\n2 2 1 1\n2 0 1 1\n", "7\n1\n"),
    17408: ("2\n1 1\n2\n1 2 1000000000\n2 1 2\n", "1000000001\n"),
}


def small(pid, r):
    ops, ans = [], []
    if pid in (2243, 12899):
        a = []
        for j in range(70):
            if a and (j == 69 or r.random() < .45):
                k = r.randrange(len(a))
                ops.append((1 if pid == 2243 else 2, k+1))
                ans.append(a.pop(k))
            elif pid == 2243 and a and r.random() < .25:
                ops.append((2, a.pop(r.randrange(len(a))), -1))
            else:
                x = r.randint(1, 10)
                count = r.randint(1, 4) if pid == 2243 else 1
                ops.append((2, x, count) if pid == 2243 else (1, x))
                for _ in range(count):
                    insort(a, x)
        return f"{len(ops)}\n"+rows(ops), lines(ans)
    if pid == 3653:
        raw, expected = "4\n", ""
        for _ in range(4):
            n, m = r.randint(1, 20), r.randint(5, 40)
            pos = list(range(1, n+1))
            seq = r.choices(pos, k=m)
            ranks = []
            for x in seq:
                i = pos.index(x)
                ranks.append(i)
                pos.insert(0, pos.pop(i))
            raw += f"{n} {m}\n"+row(seq)
            expected += row(ranks)
        return raw, expected
    if pid == 7578:
        n = r.randint(5, 60)
        a = r.sample(range(1000001), n)
        b = r.sample(a, n)
        perm = [b.index(x) for x in a]
        return f"{n}\n"+row(a)+row(b), lines([sum(x > y for i,x in enumerate(perm) for y in perm[i+1:])])
    if pid == 11658:
        n = r.randint(3, 12)
        a = [[r.randint(1, 1000) for _ in range(n)] for _ in range(n)]
        raw = f"{n} 60\n"+rows(a)
        for j in range(60):
            x, y = r.randrange(n), r.randrange(n)
            if j % 3 == 0:
                a[x][y] = r.randint(1, 1000)
                ops.append((0, x+1, y+1, a[x][y]))
            else:
                u, v = r.randrange(x, n), r.randrange(y, n)
                ops.append((1, x+1, y+1, u+1, v+1))
                ans.append(sum(sum(s[y:v+1]) for s in a[x:u+1]))
        return raw+rows(ops), lines(ans)
    if pid == 13263:
        n = r.randint(3, 50)
        bound = r.choice([80, 10**9])
        a = [1]+sorted(r.sample(range(2, bound+1), n-1))
        b = sorted(r.sample(range(1, bound+1), n-1), reverse=True)+[0]
        dp = [0]
        for i in range(1, n):
            dp.append(min(dp[j]+a[i]*b[j] for j in range(i)))
        return f"{n}\n"+row(a)+row(b), lines([dp[-1]])
    if pid == 13977:
        for _ in range(60):
            n = r.randint(1, 500)
            ops.append((n, r.randint(0, n)))
        return "60\n"+rows(ops), lines(comb(n, k)%1000000007 for n,k in ops)
    if pid == 16903:
        bag = [0]
        for j in range(90):
            x = r.randint(1, r.choice([10, 10**9]))
            if j%3 == 2:
                ops.append((3, x))
                ans.append(max(y^x for y in bag))
            elif len(bag)>1 and r.random()<.4:
                ops.append((2, bag.pop(r.randrange(1, len(bag)))))
            else:
                ops.append((1, x))
                bag.append(x)
        return "90\n"+rows(ops), lines(ans)

    n = r.randint(5, 60)
    a = [r.randint(1, 10) for _ in range(n)]
    raw = f"{n}\n"+row(a)+"70\n"
    history = [a[:]]
    for j in range(70):
        l = r.randrange(n)
        h = r.randrange(l, n)
        if pid == 13537:
            k = r.randint(1, 10)
            ops.append((l+1, h+1, k))
            ans.append(sum(x > k for x in a[l:h+1]))
        elif pid in (13547, 13548):
            ops.append((l+1, h+1))
            freq = Counter(a[l:h+1])
            ans.append(len(freq) if pid == 13547 else max(freq.values()))
        elif pid == 14245:
            if j%3 == 0:
                ops.append((2, l))
                ans.append(a[l])
            else:
                x = r.randint(0, 100000)
                ops.append((1, l, h, x))
                for i in range(l, h+1):
                    a[i] ^= x
        elif pid in (16978, 17408):
            if j%2 == 0:
                a[l] = r.randint(1, 10**6)
                ops.append((1, l+1, a[l]))
                history.append(a[:])
            elif pid == 16978:
                k = r.randrange(len(history))
                ops.append((2, k, l+1, h+1))
                ans.append(sum(history[k][l:h+1]))
            else:
                l, h = sorted(r.sample(range(n), 2))
                ops.append((2, l+1, h+1))
                ans.append(sum(sorted(a[l:h+1])[-2:]))
        else:
            raise KeyError(pid)
    return raw+rows(ops), lines(ans)


def limit(pid):
    n = 100000
    if pid == 2243:
        ops = "2 1000000 2\n2 1 1\n1 2\n1 1\n2 1000000 -1\n"
        return "100000\n"+ops*20000, "1000000\n1\n"*20000
    if pid == 12899:
        return "2000000\n"+"1 2000000\n1 1\n2 2\n2 1\n"*500000, "2000000\n1\n"*500000
    if pid == 3653:
        return (f"100\n{n} {n}\n"+row(range(n, 0, -1))+"1 1\n1\n"*99,
                row([n-1]*n)+"0\n"*99)
    if pid == 7578:
        n = 500000
        return f"{n}\n"+row(range(n))+row(reversed(range(n))), lines([n*(n-1)//2])
    if pid == 11658:
        ops = "0 1024 1024 1\n1 1 1 1024 1024\n0 1024 1024 1000\n1 1024 1024 1024 1024\n"
        return ("1024 100000\n"+row([1000]*1024)*1024+ops*25000,
                lines([1024**2*1000-999, 1000])*25000)
    if pid == 13263:
        # Via tree j>0 the possible saving j*n is smaller than reaching j.
        b = [10**9-j for j in range(n-1)]+[0]
        return f"{n}\n"+row(range(1, n+1))+row(b), lines([10**9*n])
    if pid == 13977:
        return ("100000\n"+"4000000 2\n4000000 3999999\n"*50000,
                lines([comb(4000000, 2)%1000000007, 4000000])*50000)
    if pid == 16903:
        a = [i*5000 for i in range(1, 200000)]
        return "200000\n"+rows((1,x) for x in a)+"3 1000000000\n", lines([max(x^10**9 for x in [0]+a)])
    if pid == 14245:
        ops = "1 0 499999 99999\n2 0\n1 0 499999 99999\n2 499999\n"
        return "500000\n"+row([100000]*500000)+"500000\n"+ops*125000, lines([100000^99999, 100000])*125000
    if pid == 16978:
        ops = "1 1 1\n"*50000+"2 50000 1 100000\n2 0 1 100000\n"*25000
        return "100000\n"+row([10**6]*n)+"100000\n"+ops, lines([(n-1)*10**6+1, n*10**6])*25000
    if pid == 17408:
        ops = "1 1 1000000000\n2 1 100000\n1 1 1\n2 1 2\n"
        return "100000\n"+row([1]*n)+"100000\n"+ops*25000, "1000000001\n2\n"*25000
    raw = "100000\n"+row([1,2]*(n//2))+"100000\n"
    if pid == 13537:
        return raw+"1 100000 1\n2 2 2\n"*50000, "50000\n0\n"*50000
    if pid in (13547, 13548):
        return (raw+rows((i, n) for i in range(1, n+1)),
                lines(min(2, x) if pid == 13547 else (x+1)//2 for x in range(n, 0, -1)))
    raise KeyError(pid)


def cases(pid, rng):
    yield "boundary", *EDGE[pid]
    for _ in range(4):
        yield "random", *small(pid, rng)
    yield "limit", *limit(pid)
