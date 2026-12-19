read n, q: int
read a: int[n]
domain D = -2..<n-2
t: segtree[D] = a
repeat q:
    read op, x, y: int
    if op == 0:
        set(t,index(D,x),y)
    else:
        print query(t,x,y)
