read n, q, state: int
domain D = 0..<n
t: segtree[D]
for i in 0..<q:
    state = state * 48271 % 2147483647
    x = state % n
    state = state * 48271 % 2147483647
    if i % 2 == 0:
        set(t, index(D,x), state % 2001 - 1000)
    else:
        y = state % (n + 1)
        print query(t, min(x,y), max(x,y))
