"""Native checks for the pure ez sequence and integer-geometry modules."""
from fractions import Fraction
from itertools import product
from random import Random

from test_jobs import Job


PROGRAM = """import ez.string
import ez.geometry

read cases: int
repeat cases:
    read n, m: int
    read t: int[-2..<n-2]
    read p: int[1..=m]
    pi: int[7..<m+7] = -9
    positions: int[-1..<n] = -9
    radius: int[3..<2*n+4] = -9
    print prefix_function(p,pi)
    for i in indices(pi):
        print pi[i]
    count = kmp(t,p,positions)
    print count
    for i in 0..<count:
        print positions[i-1]
    print manacher(t,radius)
    for i in indices(radius):
        print radius[i]

read words: int
tr: int[-1..<trie_size(4)-1] = 0
repeat words:
    read n: int
    read word: int[-1..<n-1]
    print trie_insert(tr,word)
    print trie_node(tr,word), trie_count(tr,word), tr[-1]

read lines: int
repeat lines:
    read ax, ay, bx, by, cx, cy, dx, dy: int
    print dot(ax,ay,bx,by), cross(ax,ay,bx,by), ccw(ax,ay,bx,by,cx,cy)
    print on_segment(ax,ay,bx,by,cx,cy), segments_intersect(ax,ay,bx,by,cx,cy,dx,dy)
print ccw(0,0,4000000000,1,1,4000000000)
print ccw(0,0,4000000000,4000000000,4000000000,3999999999)

read sets: int
repeat sets:
    read n: int
    read x: int[-7..<n-7]
    read y: int[-7..<n-7]
    result: int[2..<n+2] = 0
    count = convex_hull(x,y,result)
    print count
    for i in 0..<count:
        print result[2+i]

a: int[4] = 7
b: int[4] = 7
mismatch: int[1..=4] = 7
out: int[1] = 999
empty: int[0] = 0
print prefix_function(a,out), kmp(a,empty,out), manacher(a,out)
print convex_hull(a,b,out), convex_hull(a,mismatch,b), out[0], b[0]
"""


def on(a, b, p):
    return ((a[0]-p[0])*(b[1]-p[1]) == (a[1]-p[1])*(b[0]-p[0])
            and all(min(i, j) <= k <= max(i, j) for i, j, k in zip(a, b, p)))


def intersects(a, b, c, d):
    # Solve two implicit line equations. Include collapsed segments.
    if on(a, b, c) or on(a, b, d) or on(c, d, a) or on(c, d, b):
        return True
    u, v = b[1]-a[1], a[0]-b[0]
    x, y = d[1]-c[1], c[0]-d[0]
    h, k = u*a[0]+v*a[1], x*c[0]+y*c[1]
    det = u*y-v*x
    if not det:
        return False
    p = Fraction(h*y-v*k, det), Fraction(u*k-h*x, det)
    return on(a, b, p) and on(c, d, p)


def vertices(points):
    # Gift wrapping, retaining the first input coordinate for coincident points.
    unique = sorted(set(points))
    if len(unique) < 2:
        return unique
    result = [unique[0]]
    while True:
        x, y = result[-1]
        chosen = None
        for a, b in unique:
            if (a, b) == (x, y):
                continue
            u, v = a-x, b-y
            if all(u*(j-y) >= v*(i-x) for i, j in unique):
                chosen = max(chosen or (0, None), (u*u+v*v, (a, b)))
        if chosen[1] == result[0]:
            return result
        result.append(chosen[1])


def vectors():
    data, expected = [], []
    texts = [t for n in range(6) for t in product((-1, 65), repeat=n)]
    patterns = [t for t in texts if len(t) <= 3]
    data.append(len(texts)*len(patterns))
    for t, p in product(texts, patterns):
        n, m = len(t), len(p)
        data.extend([n, m, *t, *p])
        expected.append(m)
        for i in range(1, m+1):
            expected.append(max(k for k in range(i) if p[:k] == p[i-k:i]))
        starts = [i-2 for i in range(n-m+1) if t[i:i+m] == p]
        expected.extend([len(starts), *starts])
        radii = [0]*(2*n+1)
        for i in range(n):
            for j in range(i+1, n+1):
                if t[i:j] == t[i:j][::-1]:
                    radii[i+j] = max(radii[i+j], j-i)
        expected.extend([max(radii), *radii])

    # An unsuccessful insertion must leave enough capacity for a different word.
    sequence = [("", (1, 1, 1, 1)), ("ab", (3, 3, 1, 3)), ("ab", (3, 3, 2, 3)),
                ("axy", (0, 0, 0, 3)), ("0", (-1, -1, -1, 3)), ("z", (4, 4, 1, 4)),
                ("a", (2, 2, 1, 4)), ("b", (0, 0, 0, 4)), ("z", (4, 4, 2, 4))]
    data.append(len(sequence))
    for word, result in sequence:
        data.extend([len(word), *map(ord, word)])
        expected.extend(result)

    grid = list(product(range(-1, 2), repeat=2))
    data.append(len(grid)**4)
    for a, b, c, d in product(grid, repeat=4):
        data.extend([*a, *b, *c, *d])
        det = sum(p[0]*q[1]-p[1]*q[0] for p, q in [(a, b), (b, c), (c, a)])
        expected.extend([a[0]*b[0]+a[1]*b[1], a[0]*b[1]-a[1]*b[0],
                         (det > 0)-(det < 0), int(on(a, b, c)), int(intersects(a, b, c, d))])
    expected.extend([1, -1])
    data.append(1 << len(grid))
    rng = Random(17081786)
    for mask in range(1 << len(grid)):
        points = [p for i, p in enumerate(grid) if mask >> i & 1]
        points += points[:2]
        rng.shuffle(points)
        data.extend([len(points), *(p[0] for p in points), *(p[1] for p in points)])
        hull = vertices(points)
        expected.extend([len(hull), *(points.index(p)-7 for p in hull)])
    expected.extend([-1, -1, -1, -1, -1, 999, 7])
    return (" ".join(map(str, data))+"\n").encode(), expected


def main(job):
    src = job.file("string_geometry.ez", PROGRAM)
    raw, expected = vectors()
    for profile in ("--debug", "--release"):
        report = job.invoke("OK", "run", src, profile, "--time-ms", "20000", data=raw)
        actual = list(map(int, report["stdout"].split()))
        for i, (got, want) in enumerate(zip(actual, expected)):
            assert got == want, (profile, i, got, want)
        assert len(actual) == len(expected), (profile, len(actual), len(expected))
    print("PASS 945 text/pattern pairs, 9 trie inserts, 6561 segment pairs, 512 point sets, guards")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
