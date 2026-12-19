# Copy a rectangular input into named axes and compute row sums.
problem:
    n: int in 0..=20
    m: int in 0..=20
    a: int[n,m]
    each(a) in -10..=10

domain row = 1..=n
domain col = 1..=m
b: int[row,col] = 0
totals: int[row] = 0
for i in row:
    for j in col:
        b[i,j] = a[i-1,j-1]
        totals[i] += b[i,j]
    print totals[i]
print sum(b)
