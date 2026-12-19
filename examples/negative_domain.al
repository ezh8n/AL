read n: int
f: int[-n..=n] = 0
for i in indices(f):
    f[i] = i*i
print f[-n], f[0], f[n], sum(f)
