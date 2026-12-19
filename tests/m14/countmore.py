"""Independent small-integer definitions for the ez.countmore example."""
from functools import lru_cache
from math import gcd, lcm


def fib(n):
    a, b = 0, 1
    values = []
    for _ in range(n+1):
        values.append(a)
        a, b = b, a+b
    return values


@lru_cache(None)
def period(modulus):
    x, y = 0, 1
    for step in range(1, modulus**2+1):
        x, y = y, (x+y) % modulus
        if (x, y) == (0, 1):
            return step
    raise AssertionError("missing return to (0,1)")


def identities(n, k, m, base, exponent):
    f = fib(max(n, k))
    prefix = f[:n+1]
    return [sum(prefix) % m, sum(x*x for x in prefix) % m,
            gcd(f[n], f[k]) % m, period(base**exponent)]


def schedules(a, b, m, n):
    def check(out):
        g, x, y, inverse, start, width = out
        assert g == gcd(a, b) == a*x+b*y
        if m <= 100:
            assert inverse == next((j for j in range(m) if (a*j-1) % m == 0), -1)
        elif gcd(a, m) == 1:
            assert 0 <= inverse < m and (a*inverse-1) % m == 0
        else:
            assert inverse == -1
        if lcm(m, n) <= 10000:
            matches = [j for j in range(lcm(m, n)) if (j-a) % m == (j-b) % n == 0]
            assert (start, width) == ((matches[0], lcm(m, n)) if matches else (-1, 0))
        elif (b-a) % gcd(m, n):
            assert (start, width) == (-1, 0)
        else:
            assert 0 <= start < width == lcm(m, n)
            assert (start-a) % m == (start-b) % n == 0
    return check


def tables(n):
    # Direct divisor lists and the two divisor recurrences, no prime sieve.
    result = [0]*7
    mu = [0]
    prime_count = 0
    for k in range(1, n+1):
        divisors = [i for i in range(1, k+1) if k % i == 0]
        spf = 0 if k == 1 else divisors[1]
        prime_count += len(divisors) == 2
        mu.append(int(k == 1)-sum(mu[d] for d in divisors[:-1]))
        result.extend([spf, sum(gcd(k, i) == 1 for i in range(1, k+1)),
                       mu[k], len(divisors), sum(divisors), int(k == 1), k])
    return result + [prime_count]


def rectangle(a, b, left):
    end = left
    while end < a and a//(end+1) == a//left:
        end += 1
    return [sum(gcd(i, j) == 1 for i in range(1, a+1) for j in range(1, b+1)),
            end, sum(b//d for d in range(1, b+1))]


def prefixes(n):
    # Subtract each proper divisor's contribution from all its larger multiples.
    phi = list(range(n+1))
    mu = [0]*(n+1)
    if n:
        mu[1] = 1
    for d in range(1, n//2+1):
        for k in range(2*d, n+1, d):
            phi[k] -= phi[d]
            mu[k] -= mu[d]
    return [sum(phi), sum(mu)]


def cases(rng):
    def fmt(*xs):
        return " ".join(map(str, xs))

    powers = [(a, e) for a, limit in ((2, 8), (5, 4), (10, 4)) for e in range(1, limit+1)]
    for base, exponent in powers:
        args = 0, 0, 1, base, exponent
        yield "boundary", fmt(1, *args), identities(*args)
    for _ in range(80):
        args = rng.randrange(300), rng.randrange(300), rng.choice([1, 7, 103, 2000000000]), *rng.choice(powers)
        yield "random", fmt(1, *args), identities(*args)
    for args in [(0, 0, 1, 1), (-1, 1, 2, 4), (1, 2, 4, 6), (6, -6, 6, 6),
                 (-1000000000, 999999999, 1000000000, 999999999),
                 (1000000000, -1, 1000000000, 999999998)]:
        yield "boundary", fmt(2, *args), schedules(*args)
    for m in range(1, 9):
        for n in range(1, 9):
            for a in range(m):
                for b in range(n):
                    yield "exhaustive", fmt(2, a, b, m, n), schedules(a, b, m, n)
    for _ in range(120):
        args = rng.randint(-500, 500), rng.randint(-500, 500), rng.randint(1, 64), rng.randint(1, 64)
        yield "random", fmt(2, *args), schedules(*args)
    for args in [(0, 1, 3, -5), (1, 7, -6, -2), (9, 4, -3, 5), (12, 1, -7, -9)]:
        n, m, a, b = args
        yield "boundary", fmt(3, *args), [sum((a*i+b)//m for i in range(n))]
    yield "boundary", "3 1000000 1 -1000000 -1000000", [-500000500000000000]
    for _ in range(150):
        n, m = rng.randrange(101), rng.randint(1, 1000)
        a, b = rng.randint(-5000, 5000), rng.randint(-5000, 5000)
        yield "random", fmt(3, n, m, a, b), [sum((a*i+b)//m for i in range(n))]
    for n in (0, 1, 2, 36, 97, 256):
        yield "boundary", fmt(4, n), tables(n)
    for _ in range(35):
        n = rng.randrange(100)
        yield "random", fmt(4, n), tables(n)
    for args in ((1, 1, 1), (15, 4, 15), (20, 21, 1), (4, 16, 3)):
        yield "boundary", fmt(5, *args), rectangle(*args)
    for _ in range(65):
        a, b = rng.randint(1, 80), rng.randint(1, 80)
        left = rng.randint(1, a)
        yield "random", fmt(5, a, b, left), rectangle(a, b, left)
    for n in (0, 1, 2, 8, 9, 27, 64, 100000):
        yield "boundary", fmt(6, n), prefixes(n)
    for _ in range(50):
        n = rng.randrange(5000)
        yield "random", fmt(6, n), prefixes(n)
    for n, values in ((1, []), (2, [2]), (16, [2]), (36, [3, 2]), (210, [2, 3, 5, 7])):
        yield "boundary", fmt(7, n, len(values), *values), [sum(gcd(n, i) == 1 for i in range(1, n+1))]
    for _ in range(45):
        values = rng.sample([2, 3, 5, 7, 11], rng.randrange(5))
        n = 1
        for p in values:
            n *= p
        if values:
            n *= rng.choice(values)
        yield "random", fmt(7, n, len(values), *values), [sum(gcd(n, i) == 1 for i in range(1, n+1))]
