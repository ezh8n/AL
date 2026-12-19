# Deliberately wrong for all-negative arrays: empty subarray is allowed.
read n: int
read a: int[n]
best = 0
s = 0
for i in indices(a):
    s = max(0,s+a[i])
    maximize best,s
print best
