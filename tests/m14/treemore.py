"""Small independent oracles for ez.treemore. No graph packages required."""
from itertools import combinations, permutations, product
from math import prod


def encode(*items):
    return " ".join(map(str, items))


def groups(kind, values, commands):
    # Explicit membership and eager updates, independent of either join order.
    labels = list(range(len(values)))
    scores = list(values)
    expected = []
    for op, u, v in commands:
        a = labels[u]
        if op == 1:
            b = labels[v]
            expected.append(int(a != b))
            labels = [a if x == b else x for x in labels]
        elif op == 2:
            for i, x in enumerate(labels):
                if x == a:
                    scores[i] += v
        else:
            expected.extend([labels.count(a), scores[u]])
    for i, a in enumerate(labels):
        expected.extend([labels.count(a), scores[i]])
    data = encode(1, len(values), len(commands), *values, *(encode(*c) for c in commands))
    return kind, data, expected


def decoded(code):
    n = len(code)+2
    left = set(range(1, n+1))
    edges = []
    for i, v in enumerate(code):
        u = min(left-set(code[i:]))
        left.remove(u)
        edges.append((u, v))
    return edges + [tuple(sorted(left))]


def same_shape(n, first, second):
    # Try every relabeling on small trees. Normalize undirected edge endpoints.
    target = {tuple(sorted(e)) for e in second}
    for perm in permutations(range(1, n+1)):
        if all(tuple(sorted((perm[u-1], perm[v-1]))) in target for u, v in first):
            return True
    return False


def trees(kind, n, first, m, second, known=None):
    want = n == m and (same_shape(n, first, second) if known is None else known)
    adj = [set() for _ in range(n+1)]
    for u, v in first:
        adj[u].add(v)
        adj[v].add(u)

    def verify(result):
        # Multiple centers can be valid. Check each proposed cut directly.
        assert len(result) == n+1 and result[-1] == int(want)
        todo = [(0, set(range(1, n+1)))]
        while todo:
            parent, live = todo.pop()
            center, = [u for u in live if result[u-1] == parent]
            size = len(live)
            live.remove(center)
            while live:
                start = live.pop()
                piece = {start}
                search = [start]
                for u in search:
                    for v in adj[u] & live:
                        live.remove(v)
                        piece.add(v)
                        search.append(v)
                assert len(piece)*2 <= size
                todo.append((center, piece))

    data = encode(2, n, m, *(encode(*e) for e in first+second))
    return kind, data, verify


def merged(parts, edges):
    # Each occurrence of an edge has its own identity, including duplicates.
    labels = list(parts)
    for u, v in edges:
        a, b = labels[u], labels[v]
        if a == b:
            return None
        labels = [a if x == b else x for x in labels]
    return labels


def forests(kind, sizes, roots, modulus, large=False):
    n, c = sum(sizes), len(sizes)
    if large:
        ways = 1 if c == 1 else pow(n, c-2, modulus)*prod(sizes)
        rooted = 1 if n == roots else roots*pow(n, n-roots-1, modulus)
    else:
        parts = [i for i, size in enumerate(sizes) for _ in range(size)]
        edges = list(combinations(range(n), 2))
        ways = sum(merged(parts, subset) is not None for subset in combinations(edges, c-1))
        rooted = 0
        for subset in combinations(edges, n-roots):
            labels = merged(range(n), subset)
            if labels is not None and len(set(labels[:roots])) == roots:
                rooted += 1
    return kind, encode(3, c, roots, modulus, *sizes), [ways % modulus, rooted % modulus]


def weighted(kind, n, edges, prime):
    answer = 0
    for subset in combinations(edges, n-1):
        if merged(range(n), [(u-1, v-1) for u, v, _ in subset]) is not None:
            answer += prod(w for _, _, w in subset)
    return kind, encode(4, n, len(edges), prime, *(encode(*e) for e in edges)), [answer % prime]


def cases(rng):
    yield groups("boundary", [1], [(1, 0, 0), (2, 0, -2), (3, 0, 0)])
    yield groups("boundary", [2, 2, 2, 2], [
        (2, 0, 9), (2, 2, -3), (1, 2, 3), (1, 0, 2), (3, 0, 0),
        (2, 3, 17), (1, 3, 1), (1, 0, 1)])
    # All successful joins have equal-sized operands and nonzero offsets.
    commands = []
    for stride in (1, 2, 4, 8, 16, 32, 64, 128):
        for i in range(0, 256, 2*stride):
            commands.extend([(2, i, stride), (2, i+stride, -stride), (1, i, i+stride)])
    yield groups("boundary", [0]*256, commands)
    for _ in range(60):
        n = rng.randint(1, 24)
        commands = []
        for _ in range(100):
            op = rng.randint(1, 3)
            commands.append((op, rng.randrange(n),
                             rng.randrange(n) if op == 1 else rng.randint(-1000, 1000)))
        yield groups("random", [rng.randint(-3, 3) for _ in range(n)], commands)

    yield trees("boundary", 1, [], 1, [])
    yield trees("boundary", 1, [], 2, [(1, 2)])
    path = [(i, i+1) for i in range(1, 4096)]
    yield trees("boundary", 4096, path, 4096, list(reversed(path)), True)
    star = [(1, i) for i in range(2, 4097)]
    yield trees("boundary", 4096, star, 4096, path, False)
    labelled = [decoded(code) for code in product(range(1, 5), repeat=2)]
    for first in labelled:
        for second in labelled:
            yield trees("exhaustive", 4, first, 4, second)
    for _ in range(70):
        n = rng.randint(2, 7)
        first = decoded(rng.choices(range(1, n+1), k=n-2))
        if rng.getrandbits(1):
            perm = [0]+rng.sample(range(1, n+1), n)
            second = [(perm[v], perm[u]) for u, v in first]
            rng.shuffle(second)
        else:
            second = decoded(rng.choices(range(1, n+1), k=n-2))
        yield trees("random", n, first, n, second)

    for n in range(1, 6):
        for cuts in product((0, 1), repeat=n-1):
            sizes = [1]
            for cut in cuts:
                if cut:
                    sizes.append(1)
                else:
                    sizes[-1] += 1
            for k in range(1, n+1):
                yield forests("exhaustive", sizes, k, 1_000_000_007)
    yield forests("boundary", [1], 1, 1)
    yield forests("boundary", [10**18, 3, 17], 10**17, 3037000500, True)
    for _ in range(32):
        sizes = [rng.randint(1, 10**6) for _ in range(rng.randint(1, 12))]
        yield forests("random", sizes, rng.randint(1, sum(sizes)), rng.randint(1, 10**9), True)

    yield weighted("boundary", 1, [(1, 1, 42)], 2)
    yield weighted("boundary", 3, [(1, 2, 1), (1, 3, -1), (2, 3, 5)], 101)
    yield weighted("boundary", 2, [(1, 2, -2**63), (2, 1, 2**63-1)], 1_000_000_007)
    for mask in range(64):
        edges = [(u, v, 1) for i, (u, v) in enumerate(combinations(range(1, 5), 2)) if mask >> i & 1]
        yield weighted("exhaustive", 4, edges, 101)
    for _ in range(100):
        n = rng.randint(1, 6)
        edges = [(rng.randint(1, n), rng.randint(1, n), rng.randint(-10, 10))
                 for _ in range(rng.randint(0, 11))]
        yield weighted("random", n, edges, rng.choice([2, 3, 11, 998244353, 1_000_000_007]))
