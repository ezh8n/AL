read n: int
read a: int[n]
assert n > 0
best = a[0]
s = a[0]
for i in 1..<n:
    s = max(a[i], s+a[i])
    maximize best, s
print best
