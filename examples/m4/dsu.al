read n, q: int
domain vertices = -2..<n-2
d: dsu[vertices]
repeat q:
    read op, x, y: int
    u = index(vertices,x)
    v = index(vertices,y)
    if op == 0:
        unite(d,u,v)
    else:
        print same(d,u,v), size(d,u), find(d,u)
