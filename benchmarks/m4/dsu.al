read n, q, state: int
domain D = 0..<n
d: dsu[D]
for i in 0..<q:
    state = state * 48271 % 2147483647
    x = state % n
    state = state * 48271 % 2147483647
    y = state % n
    if i % 2 == 0:
        unite(d, index(D,x), index(D,y))
    else:
        print same(d, index(D,x), index(D,y))
