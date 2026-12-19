from itertools import product, combinations


def prefix(a,b):
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y), min(len(a),len(b)))


def contains(seq,sub):
    it = iter(seq)
    return all(x in it for x in sub)


def case(kind,a,b):
    n,m = len(a),len(b)
    sa = sorted(range(n),key=lambda i:a[i:])
    expected = []
    for i,j in enumerate(sa):
        expected.extend((prefix(a,a[i:]),j,prefix(a[j:],a[sa[i-1]:]) if i else 0))
    distinct = len({a[i:j] for i in range(n) for j in range(i+1,n+1)})
    starts = [i-3 for i in range(n-m+1) if len({x-y for x,y in zip(a[i:],b)})<=1]
    occ = sum(a[i:i+m]==b for i in range(n-m+1))
    expected.extend((distinct,1+int(a==b)))
    for j in range(1,m+1):
        expected.append(max(i for i in range(j) if b[:i]==b[j-i:j]))
    longest_pal = max((j-i for i in range(n) for j in range(i+1,n+1) if a[i:j]==a[i:j][::-1]),default=0)
    expected.extend([occ,*[i-3 for i in range(n-m+1) if a[i:i+m]==b],longest_pal])
    expected.extend([len(starts),*starts,2*occ+a.count(b[-1]) if m else 0,distinct,occ])
    longest = next(k for k in range(min(m,n),-1,-1) if any(contains(a,sub) for sub in combinations(b,k)))
    expected.append(longest)
    def check(actual):
        assert actual[:len(expected)] == expected
        tail = actual[len(expected):]
        assert len(tail)==longest and contains(a,tail) and contains(b,tail)
    return kind," ".join(map(str,[n,m,*a,*b])),check


def cases(rng):
    for a,b in [("", ""),("ababaa","ab"), ("a"*64,"a"*10), ("banana","ana"), ("zxyab","ab")]:
        yield case("boundary",a.encode(),b.encode())
    for n in range(6):
        for a in product([97,98],repeat=n):
            for b in ((),(97,),(98,97),(98,98,98)):
                yield case("exhaustive",a,b)
    for _ in range(230):
        alphabet = rng.choice([2,3,6,26])
        def word(n):
            return tuple(rng.randrange(97,97+alphabet) for _ in range(n))
        yield case("random",word(rng.randrange(31)),word(rng.randrange(12)))
