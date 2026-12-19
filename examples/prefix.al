read n, q: int
read a: int[1..=n]
p: int[0..=n] = 0
for i in indices(a):
    p[i] = p[i-1] + a[i]
repeat q:
    read l, r: int
    assert 1 <= l and l <= r and r <= n
    print p[r]-p[l-1]
