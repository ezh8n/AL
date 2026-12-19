from itertools import product
from math import gcd


def cases(rng):
    # Each buffer is paired with the expected ready, DAG, tree and weight flags.
    buffers = [
        ([], [0]*4), ([1,0], [0]*4), ([0,0,0], [0]*4), ([1,0,0], [1]*4),
        ([2,0,0,0], [1,1,0,1]), ([1,1,1,0,1,-8], [1,0,0,0]),
        ([2,2,1,2,0,2,3,0,1,4], [1,0,1,1]),
        ([2,1,1,0,0,2,-1], [1,1,0,0]),
        ([1,1,1,1,1,0], [0]*4), ([2,1,1,1,0,1,0], [0]*4),
        ([1,1,1,0,2,0], [0]*4), ([1,1,1,0,1], [0]*4),
        ([1,1,0,0,1,0], [0]*4), ([1,-1,0], [0]*4), ([1,1,-1,0,1,0], [0]*4),
        ([2**63-1,0,0], [0]*4), ([1,2**63-1,0], [0]*4),
    ]

    def case(kind, base, a, i, j, x, m, candidate):
        g, flags = candidate
        data = [base,len(a),*a,i,j,x,m,len(g),*g]
        ok = base <= i <= j <= base+len(a)
        expected = [sorted(a) == a, sorted(a) == list(range(base, base+len(a))),
                    sorted(a) == a and set(a) <= {0,1}, ok,
                    ok and all(v == 1 for v in a[i-base:j-base]),
                    m > 1 and gcd(x,m) == 1] + flags
        return kind, " ".join(map(str,data)), expected

    for index, pair in enumerate(buffers):
        yield case("boundary", -1, [1,0,-1], 2, 2, -2**63, [-1,0,1,3,2**63-1][index%5], pair)
    for n in range(6):
        for a in product(range(-1,3), repeat=n):
            yield case("exhaustive", 0, list(a), 0, n, n, 6, buffers[n])
    for _ in range(500):
        n, base = rng.randrange(18), rng.randint(-12,12)
        a = list(range(base,base+n)) if rng.randrange(3) else rng.choices([-1,0,1], k=n)
        rng.shuffle(a)
        i, j = (rng.randint(base-1,base+n+1) for _ in range(2))
        yield case("random", base, a, i, j, rng.randint(-100,100), rng.randint(-3,40), rng.choice(buffers))
