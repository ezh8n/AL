read n, q, state: int
domain D = 0..<n
f: fenwick[D]
for i in 0..<q:
    state = state * 48271 % 2147483647
    x = state % n
    state = state * 48271 % 2147483647
    if i % 2 == 0:
        add(f, index(D,x), state % 2001 - 1000)
    else:
        print prefix(f, state % (n + 1))
