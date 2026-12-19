"""Independent geometry, string, and sequence tests for the second Platinum group."""

from fractions import Fraction
from itertools import combinations
from math import dist, isclose, pi

IDS = (1305, 1517, 1708, 1786, 2261, 6549, 7420, 9248, 9250, 10254, 13275, 14003, 20149)


def row(xs):
    return " ".join(map(str, xs)) + "\n"


def lines(xs):
    return "".join(f"{x}\n" for x in xs)


def pairs(points):
    return "".join(map(row, points))


def squared(a, b):
    return (a[0]-b[0])**2 + (a[1]-b[1])**2


def judge(pid, raw, want, got):
    try:
        if pid == 10254:
            tokens = iter(map(int, raw.split()))
            count = next(tokens)
            actual, expected = list(map(int, got.split())), list(map(int, want.split()))
            if len(actual) != 4*count:
                return False
            for i in range(0, count*4, 4):
                n = next(tokens)
                points = {(next(tokens), next(tokens)) for _ in range(n)}
                a, b = tuple(actual[i:i+2]), tuple(actual[i+2:i+4])
                if (a not in points or b not in points or a == b
                        or squared(a, b) != squared(expected[i:i+2], expected[i+2:i+4])):
                    return False
            return True
        if pid == 14003:
            n, *sequence = map(int, got.split())
            source = iter(map(int, raw.split()))
            next(source)
            return (n == len(sequence) == int(want.split()[0])
                    and all(x < y for x, y in zip(sequence, sequence[1:]))
                    and all(x in source for x in sequence))
        if pid == 20149:
            expected, actual = want.split(), got.split()
            return (len(expected) == len(actual) and expected[0] == actual[0]
                    and all(isclose(float(x), float(y), rel_tol=1e-9, abs_tol=1e-9)
                            for x, y in zip(expected[1:], actual[1:])))
    except (ValueError, IndexError, StopIteration):
        return False
    return NotImplemented


def gift_wrap(points):
    # Select the next supporting line by testing every other point.
    hull = [min(points)]
    while True:
        a = hull[-1]
        b = next(v for v in points if v != a)
        for c in points:
            turn = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if turn < 0 or (turn == 0 and squared(a, c) > squared(a, b)):
                b = c
        if b == hull[0]:
            return hull
        hull.append(b)


def intersection(p):
    # Use implicit line equations and exact rational coordinates for the oracle.
    def line(a, b):
        return a[1]-b[1], b[0]-a[0], a[0]*b[1]-b[0]*a[1]

    def inside(pt, a, b):
        return all(min(u, v) <= x <= max(u, v) for x, u, v in zip(pt, a, b))

    a, b, c = line(*p[:2])
    u, v, w = line(*p[2:])
    det = a*v-b*u
    if det:
        point = Fraction(b*w-v*c, det), Fraction(c*u-a*w, det)
        if inside(point, *p[:2]) and inside(point, *p[2:]):
            return "1\n"+row(map(float, point))
        return "0\n"
    common = {q for q in p if a*q[0]+b*q[1]+c == 0 and u*q[0]+v*q[1]+w == 0
              and inside(q, *p[:2]) and inside(q, *p[2:])}
    if len(common) == 1:
        return "1\n"+row(common.pop())
    return f"{int(bool(common))}\n"


def sa(text):
    order = sorted(range(len(text)), key=lambda i: text[i:])
    lcp = ["x"]
    for a, b in zip(order, order[1:]):
        matches = zip(text[a:], text[b:])
        lcp.append(next((i for i, (x, y) in enumerate(matches) if x != y), len(text)-max(a, b)))
    return row(k+1 for k in order)+row(lcp)


def random_case(pid, r):
    pick = r.randint
    if pid == 1305:
        base = "".join(r.choices("abc", k=pick(1, 16)))
        text = (base*80)[:pick(1, 80)]
        period = next(i for i in range(1, len(text)+1) if (text[:i]*len(text)).startswith(text))
        return lines([len(text), text]), f"{period}\n"
    if pid == 1517:
        a = [pick(-20, 20) for _ in range(120)]
        return "120\n"+row(a), f"{sum(x > y for x, y in combinations(a, 2))}\n"
    if pid in (1708, 2261, 7420, 10254):
        points = [(x % 81-40, x//81-40) for x in r.sample(range(81**2), 35)]
        if pid == 2261:
            return "35\n"+pairs(points), f"{min(squared(a,b) for a,b in combinations(points,2))}\n"
        if pid == 10254:
            a, b = max(combinations(points, 2), key=lambda q: squared(*q))
            return "1\n35\n"+pairs(points), row(a+b)
        hull = gift_wrap(points)
        if pid == 1708:
            return "35\n"+pairs(points), f"{len(hull)}\n"
        offset = pick(1, 1000)
        perimeter = sum(dist(p, q) for p, q in zip(hull, hull[1:]+hull[:1]))
        return row((35, offset))+pairs(points), f"{int(perimeter+2*pi*offset+.5)}\n"
    if pid == 1786:
        text = "".join(r.choices("AB a", k=130))
        pattern = text[pick(0, 90):][:pick(1, 8)]
        pos = [i+1 for i in range(len(text)) if text.startswith(pattern, i)]
        return lines([text, pattern]), f"{len(pos)}\n"+row(pos)
    if pid == 6549:
        a = [pick(0, 1000) for _ in range(55)]
        best = max((j-i)*min(a[i:j]) for i, j in combinations(range(56), 2))
        return row([55]+a)+"0\n", f"{best}\n"
    if pid == 9248:
        text = "".join(r.choices("abcxyz", k=pick(1, 120)))
        return text+"\n", sa(text)
    if pid == 9250:
        words = ["".join(r.choices("abc", k=pick(4, 10))) for _ in range(25)]
        words = sorted(set(words))
        queries = ["".join(r.choices("abcd", k=80)) for _ in range(20)]
        return (lines([len(words), *words, len(queries), *queries]),
                lines("YES" if any(w in q for w in words) else "NO" for q in queries))
    if pid == 13275:
        s = "".join(r.choices("abcd", k=80))
        best = max(j-i for i, j in combinations(range(81), 2) if s[i:j] == s[i:j][::-1])
        return s+"\n", f"{best}\n"
    if pid == 14003:
        a = [pick(-10, 10) for _ in range(90)]
        best = []
        for x in a:
            best.append(max((t for t in best if t[-1] < x), key=len, default=[])+[x])
        longest = max(best, key=len)
        return "90\n"+row(a), f"{len(longest)}\n"+row(longest)
    if pid == 20149:
        points = [(x//31-15, x % 31-15) for x in r.sample(range(31*31), 4)]
        return row(points[0]+points[1])+row(points[2]+points[3]), intersection(points)
    raise ValueError(pid)


BOUNDARY = {
    1305: ("1\na\n", "1\n"),
    1517: ("3\n7 7 7\n", "0\n"),
    1708: ("5\n0 0\n0 1\n0 2\n-1 1\n1 1\n", "4\n"),
    1786: (" a a a \n a \n", "3\n1 3 5\n"),
    2261: ("2\n-1 0\n-1 0\n", "0\n"),
    6549: ("1 0\n3 1 2 1\n0\n", "0\n3\n"),
    7420: ("3 1\n-1 0\n0 0\n1 0\n", "10\n"),
    9248: ("z\n", "1\nx\n"),
    9250: ("2\nab\ncabd\n3\ncab\nca\nab\n", "YES\nNO\nYES\n"),
    10254: ("2\n2\n0 1\n1 2\n3\n2 3\n2 1\n2 2\n", "0 1 1 2\n2 1 2 3\n"),
    13275: ("abba\n", "4\n"),
    14003: ("3\n-1 -1 -1\n", "1\n-1\n"),
    20149: ("1 3 1 0\n1 5 1 3\n", "1\n1 3\n"),
}


def limit(pid):
    if pid == 1305:
        return "1000000\n"+"a"*999999+"b\n", "1000000\n"
    if pid == 1517:
        return "500000\n"+row(range(500000, 0, -1)), f"{500000*499999//2}\n"
    if pid in (1708, 2261, 7420, 10254):
        # Rectangular grids have four corners, unit closest pair and diagonal diameter.
        w, h = (40, 25) if pid == 7420 else (500, 400 if pid == 10254 else 200)
        header = "1\n200000\n" if pid == 10254 else ("1000 1000\n" if pid == 7420 else "100000\n")
        answers = {1708: "4\n", 2261: "1\n", 7420: "6409\n", 10254: "0 0 499 399\n"}
        return header+pairs((x, y) for x in range(w) for y in range(h)), answers[pid]
    if pid == 1786:
        return ("a"*1000000+"\n")*2, "1\n1\n"
    if pid == 6549:
        return "100000"+" 1000000000"*100000+"\n0\n", "100000000000000\n"
    if pid == 9248:
        return "a"*500000+"\n", row(range(500000, 0, -1))+"x "+row(range(1, 500000))
    if pid == 9250:
        words = ["".join(chr(97+(i//x) % 26) for x in (676, 26, 1))+"b"*97 for i in range(1000)]
        return "1000\n"+lines(words)+"1000\n"+("a"*10000+"\n")*1000, "NO\n"*1000
    if pid == 13275:
        return "a"*100000+"\n", "100000\n"
    if pid == 14003:
        return "1000000\n"+row(range(1000000, 0, -1)), "1\n1\n"
    if pid == 20149:
        return ("-1000000 -1000000 1000000 1000000\n"
                "1000000 -1000000 -1000000 1000000\n", "1\n0 0\n")
    raise ValueError(pid)


def cases(pid, rng):
    yield "boundary", *BOUNDARY[pid]
    if pid == 20149:
        yield "boundary", "0 0 2 2\n1 1 3 3\n", "1\n"
        yield "boundary", "0 0 2 2\n3 3 4 4\n", "0\n"
    for _ in range(8 if pid == 20149 else 4):
        yield "random", *random_case(pid, rng)
    yield "limit", *limit(pid)
