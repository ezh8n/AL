read n, q: int
read a: int[n]
domain D = -2..<n-2
f: fenwick[D] = a
repeat q:
    read op, x, y: int
    if op == 0:
        add(f,index(D,x),y)
    else:
        if op == 1:
            print prefix(f,x)
        else:
            print query(f,x,y)
