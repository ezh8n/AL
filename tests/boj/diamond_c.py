"""Diamond C uses independent direct oracles, plus checked large constructions."""
from functools import lru_cache
from math import comb, isqrt

IDS = (8217, 8464, 14854, 17474, 17476)


def row(xs):
    return " ".join(map(str, xs))+"\n"


def rows(xss):
    return "".join(row(xs) for xs in xss)


def lines(xs):
    return "".join(f"{x}\n" for x in xs)


EDGE = {
    8217: ("3 3\n1 2 1\n8 2 1\n2\n3 1 4\n2 2 2\n", "1\n2\nNIE\n"),
    8464: ("1\n", "4\n"),
    14854: ("4\n1 0\n1000000000 1000000000\n27 1\n142857 1\n", "1\n1\n27\n0\n"),
    17474: ("3\n7 7 0\n5\n2 1 3\n1 1 3 0\n3 1 3\n2 2 2\n3 2 3\n", "7\n0\n0\n0\n"),
    17476: ("2\n8 9\n6\n2 1 2\n3 1 1\n3 1 2\n2 1 2\n1 1 1 7\n3 1 2\n", "2\n5\n9\n"),
}


def small(pid, r):
    if pid == 8217:
        n, m, q = r.randint(1, 10), r.randint(1, 18), r.randint(2, 30)
        owner = [r.randrange(n) for _ in range(m)]
        need = [r.randint(1, 100) for _ in range(n)]
        total = [0]*n
        answer = ["NIE"]*n
        raw = f"{n} {m}\n"+row(x+1 for x in owner)+row(need)+f"{q}\n"
        for day in range(1, q+1):
            l, h, x = r.randrange(m), r.randrange(m), r.randint(1, 10)
            raw += f"{l+1} {h+1} {x}\n"
            for j in range((h-l)%m+1):
                total[owner[(l+j)%m]] += x
            for c in range(n):
                if total[c] >= need[c] and answer[c] == "NIE":
                    answer[c] = day
        return raw, lines(answer)
    if pid == 8464:
        n = r.randint(2, 3000)
        bad = sorted({y for d in range(2, isqrt(4*n)+1) for y in range(d*d, 4*n+1, d*d)})
        return f"{n}\n", lines([bad[n-1]])
    if pid == 14854:
        pairs = [(i, r.randint(0, i)) for i in r.sample(range(1, 2000), 60)]
        return "60\n"+rows(pairs), lines(comb(n, k)%142857 for n,k in pairs)
    if pid not in (17474, 17476):
        raise KeyError(pid)

    n = r.randint(5, 55)
    a = [r.randint(0, 40) if pid == 17474 else r.randint(1, 100000) for _ in range(n)]
    raw = f"{n}\n"+row(a)+"120\n"
    ops, answer = [], []
    for step in range(120):
        typ = r.choice([1, 1, 2, 3]) if step < 118 else step-116
        l = r.randrange(n)
        h = r.randrange(l, n)+1
        if step%9 == 0:
            l, h = 0, n
        op = (typ, l+1, h)
        if typ == 1:
            x = r.randint(0, 40) if pid == 17474 else r.randint(1, 100000)
            a[l:h] = [min(t, x) if pid == 17474 else t+x for t in a[l:h]]
            op += (x,)
        elif typ == 3:
            answer.append(sum(a[l:h]))
        elif pid == 17474:
            answer.append(max(a[l:h]))
        else:
            a[l:h] = list(map(isqrt, a[l:h]))
        ops.append(op)
    return raw+rows(ops), lines(answer)


def limit(pid):
    if pid == 8217:
        n = 300000
        raw = f"{n} {n}\n"+row(range(1, n+1))*2+f"{n}\n"+"2 1 1\n"*n
        return raw, lines(range(1, n+1))
    if pid == 8464:
        # Unique decomposition as a square times a squarefree integer.
        @lru_cache(maxsize=None)
        def free(x):
            return x-sum(free(x//(d*d)) for d in range(2, isqrt(x)+1))
        y = 25505460948
        if y-free(y) != 10**10 or y-1-free(y-1) != 10**10-1:
            raise ValueError("Invalid rank certificate")
        return "10000000000\n", lines([y])
    if pid == 14854:
        n = 10**9
        pairs = [(n,k) for k in (0, 1, 2, n-127, n)]
        return "100000\n"+rows(pairs)*20000, lines(comb(n,k)%142857 for n,k in pairs)*20000
    if pid == 17474:
        n = 1000000
        raw = f"{n}\n"+row([2**31-1]*n)+f"{n}\n"
        ops = "1 1 999999 99999\n2 999999 1000000\n3 1 1000000\n1 1 1 0\n"
        subtotal = 99999*(n-1)+(2**31-1)
        return raw+ops*250000, lines([2**31-1, subtotal])+lines([2**31-1, subtotal-99999])*249999
    if pid == 17476:
        n = 100000
        raw = f"{n}\n"+row([100000]*n)+f"{n}\n"
        raw += "1 1 100000 100000\n"*(n-3)+"3 1 100000\n2 1 100000\n3 1 100000\n"
        value = n*(n-2)
        return raw, lines([value*n, isqrt(value)*n])
    raise KeyError(pid)


def cases(pid, rng):
    yield "boundary", *EDGE[pid]
    for _ in range(4):
        yield "random", *small(pid, rng)
    yield "limit", *limit(pid)
