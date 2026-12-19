"""Differential checks against flat Python lists for both mutable structures."""
from itertools import product


def case(kind, which, init, operations):
    a = [] if which == 1 else list(init)
    capacity = len(a)
    out = []
    for op, l, r, x in operations:
        if which == 1:
            if op == 1:
                a.insert(l, x)
                capacity = max(capacity, len(a))
            elif op == 2:
                a.pop(l)
            elif op == 3:
                a[l:r] = [v+x for v in a[l:r]]
            elif op == 4:
                a[l:r] = reversed(a[l:r])
            elif op == 5:
                out.append(sum(a[l:r]))
            else:
                out.extend([l, len(a)-l])
                a = a[l:]+a[:l]
        elif op == 1:
            a[l:r] = [min(v, x) for v in a[l:r]]
        elif op == 2:
            a[l:r] = [max(v, x) for v in a[l:r]]
        elif op == 3:
            a[l:r] = [v+x for v in a[l:r]]
        else:
            out.append((sum, min, max)[op-4](a[l:r]))
    if which == 1:
        out.append(len(a))
    values = [which, capacity, len(operations), *init]
    for command in operations:
        values.extend(command)
    return kind, " ".join(map(str, values)), out+a


def cases(rng):
    yield case("boundary", 1, [1], [(6, 0, 0, 0), (5, 0, 0, 0)])
    yield case("boundary", 1, [2147483646],
               [(1, 0, 0, -7), (4, 0, 1, 0), (3, 0, 1, 11),
                (5, 0, 1, 0), (2, 0, 0, 0)]*250)
    yield case("boundary", 2, [0], [(1, 0, 1, -7), (2, 0, 1, 8),
              (3, 0, 0, 91), (4, 0, 0, 0), (5, 0, 1, 0), (6, 0, 1, 0)])
    yield case("boundary", 2, [-10**15, 10**15, 10**15, 0, -10**15],
               [(1, 0, 5, 0), (3, 0, 5, 10), (2, 0, 4, -123),
                (1, 0, 5, -123), (3, 1, 5, -72), (2, 1, 4, -150),
                (4, 0, 5, 0), (5, 1, 4, 0), (6, 2, 5, 0)])
    # Include thresholds equal to the current second extreme.
    for values in product(range(-1, 2), repeat=4):
        for op, x in product((1, 2), range(-1, 2)):
            edits = [(op, 0, 4, x), (3, 0, 4, -1), (3-op, 0, 3, -1)]
            queries = [(t, l, r, 0) for l in range(4) for r in range(l+1, 5)
                       for t in (4, 5, 6)]
            yield case("exhaustive", 2, values, edits+queries)
    for n in range(1, 7):
        initial = [(1, i, 0, i) for i in range(n)]
        for l in range(n+1):
            for r in range(l, n+1):
                for k in range(n+1):
                    yield case("exhaustive", 1, [17], initial+[
                        (4, l, r, 0), (3, l, r, 2), (6, k, 0, 0), (5, l, r, 0)])
    for _ in range(100):
        n = rng.randint(1, 64)
        values = [rng.randint(-20, 20) for _ in range(n)]
        commands = []
        for _ in range(200):
            l = rng.randrange(n)
            r = rng.randint(l+1, n)
            commands.append((rng.randint(1, 6), l, r, rng.randint(-50, 50)))
        yield case("random", 2, values, commands)
        operations = [(1, i, 0, v) for i, v in enumerate(values)]
        for _ in range(200):
            op = rng.randint(1, 6) if n else 1
            l = rng.randrange(n) if op == 2 else rng.randint(0, n)
            operations.append((op, l, rng.randint(l, n), rng.randint(-100, 100)))
            n += (op == 1)-(op == 2)
        yield case("random", 1, [rng.randint(1, 2147483646)], operations)
