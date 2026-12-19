import sys
n,*a=map(int,sys.stdin.read().split());assert len(a)==n and n>=1
print(max(sum(a[i:j]) for i in range(n) for j in range(i+1,n+1)))
