"""Quadratic, exhaustive and direct-array checks for six advanced algorithms."""

from bisect import bisect_right
from itertools import combinations

IDS = (4008, 10067, 13538, 13546, 13554, 17410)


def row(xs):
    return " ".join(map(str, xs)) + "\n"


def lines(xs):
    return "".join(f"{v}\n" for v in xs)


def judge(pid, raw, want, got):
    if pid != 10067:
        return NotImplemented
    try:
        score, *splits = map(int, got.split())
        n, k, *a = map(int, raw.split())
        cuts = set(splits)
        if (score != int(want.split()[0]) or len(splits) != k or len(cuts) != k
                or not all(1 <= c < n for c in cuts)):
            return False
        # Every pair of pieces contributes once, independent of split order.
        prefix = part = total = 0
        for i, x in enumerate(a, 1):
            part += x
            if i in cuts or i == n:
                total += prefix*part
                prefix += part
                part = 0
        return score == total
    except (ValueError, IndexError):
        return False


def random_case(pid, rng):
    r = rng.randint
    if pid == 4008:
        n = r(2, 130)
        a, b, c = r(-5, -1), r(-10000000, 10000000), rng.choice([r(-20000, 20000), -30000000, 30000000])
        values = [r(1, 100) for _ in range(n)]
        dp = [0]
        for i in range(n):
            x = 0
            best = None
            for j in range(i, -1, -1):
                x += values[j]
                candidate = dp[j]+a*x*x+b*x+c
                if best is None or candidate > best:
                    best = candidate
            dp.append(best)
        return f"{n}\n"+row((a, b, c))+row(values), f"{dp[-1]}\n"
    if pid == 10067:
        n = r(4, 14)
        k = r(1, n-1)
        a = [rng.choice([0, 1, r(1, 10000)]) for _ in range(n)]
        def score(cuts):
            sums = [sum(a[l:h]) for l, h in zip((0,)+cuts, cuts+(n,))]
            return sum(x*y for x, y in combinations(sums, 2))
        best, chosen = max((score(c), c) for c in combinations(range(1, n), k))
        return row((n, k))+row(a), f"{best}\n"+row(chosen)
    if pid == 13538:
        a, operations, out = [], [], []
        for _ in range(300):
            op = rng.choice([1, 1, 1, 2, 3, 4, 5]) if a else 1
            if op == 1:
                x = rng.choice([1, 2, 500000, r(1, 500000)])
                a.append(x)
                operations.append(row((1, x)))
            elif op == 3:
                k = r(1, len(a))
                del a[-k:]
                operations.append(row((3, k)))
            else:
                l = r(1, len(a))
                h = r(l, len(a))
                values = a[l-1:h]
                x = r(1, len(values)) if op == 5 else rng.choice([1, r(1, 500000)])
                operations.append(row((op, l, h, x)))
                if op == 2:
                    out.append(max(values, key=lambda y: y ^ x))
                elif op == 4:
                    out.append(sum(y <= x for y in values))
                else:
                    out.append(sorted(values)[x-1])
        return "300\n"+"".join(operations), lines(out)
    if pid in (13546, 13554):
        n = r(750, 1200)
        a = [r(1, 220) for _ in range(n)]
        b = [r(1, 650) for _ in range(n)]
        operations, out = [], []
        for _ in range(120):
            l, h = sorted((r(1, n), r(1, n)))
            if pid == 13546:
                operations.append(row((l, h)))
                first = {}
                largest = 0
                for i in range(l-1, h):
                    largest = max(largest, i-first.setdefault(a[i], i))
                out.append(largest)
            else:
                k = r(1, 100000)
                operations.append(row((l, h, k)))
                ordered = sorted(b[l-1:h])
                out.append(sum(bisect_right(ordered, k//x) for x in a[l-1:h]))
        header = row((n, 220))+row(a) if pid == 13546 else f"{n}\n"+row(a)+row(b)
        return header+"120\n"+"".join(operations), lines(out)
    if pid == 17410:
        n = r(180, 1000)
        a = [r(1, 10000) for _ in range(n)]
        header = f"{n}\n"+row(a)
        operations, out = [], []
        for i in range(220):
            if i and r(0, 1):
                p, v = r(1, n), r(1, 10000)
                operations.append(row((1, p, v)))
                a[p-1] = v
            else:
                l, h = sorted((r(1, n), r(1, n)))
                k = r(1, 10000)
                operations.append(row((2, l, h, k)))
                out.append(sum(x > k for x in a[l-1:h]))
        return header+"220\n"+"".join(operations), lines(out)
    raise ValueError(pid)


BOUNDARY = {
    4008: ("1\n-5 -10000000 -30000000\n100\n", "-1030050000\n"),
    10067: ("5 4\n0 0 0 0 0\n", "0\n1 2 3 4\n"),
    13538: ("8\n1 1\n1 2\n3 1\n1 500000\n2 1 2 2\n4 1 2 1\n5 2 2 1\n4 2 2 1\n",
            "500000\n1\n500000\n0\n"),
    13546: ("1 1\n1\n1\n1 1\n", "0\n"),
    13554: ("2\n1 3\n3 1\n3\n1 2 1\n1 2 3\n1 2 9\n", "1\n3\n4\n"),
    17410: ("1\n1\n3\n2 1 1 1\n1 1 10000\n2 1 1 9999\n", "0\n1\n"),
}


def limit(pid):
    if pid == 4008:
        # For a negative square cost and no fixed charge, every split helps.
        return "1000000\n-1 0 0\n"+"100 "*999999+"100\n", "-10000000000\n"
    if pid == 10067:
        # Equal values minimize the sum of squared part totals when balanced.
        a, b = divmod(100000, 201)
        lengths = [a+1]*b+[a]*(201-b)
        score = (100000**2-sum(k*k for k in lengths))*10**8//2
        cuts = [sum(lengths[:i]) for i in range(1, 201)]
        return "100000 200\n"+"10000 "*99999+"10000\n", f"{score}\n"+row(cuts)
    if pid == 13538:
        data = "".join(f"1 {x}\n" for x in range(1, 499997))
        return ("500000\n"+data+"2 1 499996 1\n4 1 499996 500000\n5 1 499996 499996\n3 499996\n",
                "499996\n"*3)
    if pid in (13546, 13554):
        n = 100000
        if pid == 13546:
            # Values repeat at distance 1,000.
            raw = "100000 100000\n"+row((i % 1000)+1 for i in range(n))
        else:
            raw = "100000\n"+row([1]*n)+row([100000]*n)
        q, answers = [], []
        for i in range(n):
            l, h = sorted((1+(i*1559) % n, 1+(i*1249+99999) % n))
            if pid == 13546:
                q.append(row((l, h)))
                answers.append((h-l)//1000*1000)
            else:
                q.append(row((l, h, n)))
                answers.append((h-l+1)**2)
        return raw+"100000\n"+"".join(q), lines(answers)
    if pid == 17410:
        updates = "".join(f"1 {i} 10000\n2 1 100000 5000\n" for i in range(1, 100001))
        return "100000\n"+row([1]*100000)+"200000\n"+updates, lines(range(1, 100001))
    raise ValueError(pid)


def cases(pid, rng):
    yield "boundary", *BOUNDARY[pid]
    for _ in range(12 if pid in (4008, 10067) else 4):
        yield "random", *random_case(pid, rng)
    yield "limit", *limit(pid)
