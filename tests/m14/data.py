"""Direct arrays and adjacency walks for the persistent and dynamic structures."""


def sample(rng, kind, a, y, width, q):
    n = len(a)
    data = [n,q,width,*a,*y]
    expected = [sum(y[j] <= y[i] and a[j] <= a[i] for j in range(i)) for i in range(n)]
    values, parent = [], [0]
    for i in range(n):
        pos = rng.randrange(i+1)
        par = rng.randint(1,i) if i else 0
        values.insert(pos,y[i])
        parent.append(par)
        data.extend([pos,rng.randrange(20),par])
    expected.extend([1]*n)
    weights=y[:]
    ver = [[0]*n]
    points = [0]*n
    capped = a[:]
    distinct = []
    for j in range(q):
        l,r = sorted([rng.randrange(n+1) for _ in range(2)]) if j else (0,n)
        cap,p,b = rng.randrange(n+1), rng.randrange(n), rng.randrange(1<<width)
        delta = rng.randint(-50,50)
        prev = rng.randrange(j+1)
        u,v = rng.randint(1,n), rng.randint(1,n)
        par = rng.randint(1,n-1) if n>1 else 0
        bottom,top = sorted(rng.choices([*y,min(y)-1,max(y)+1],k=2))
        data.extend([l,r,cap,p,b,delta,prev,u,v,par,bottom,top])
        capped[l:r] = [min(x,cap) for x in capped[l:r]]
        ver.append(ver[prev][:])
        ver[-1][p] += delta
        points[p] += delta
        rectangle = sum(points[k] for k in range(n) if l <= a[k] < r and bottom <= y[k] < top)
        parent[n] = par
        # Root paths, remove the common prefix except its final vertex.
        def path(x):
            out = []
            while x:
                out.append(x)
                x = parent[x]
            return out
        x,y2 = path(u),path(v)
        while x and y2 and x[-1]==y2[-1]:
            common=x.pop()
            y2.pop()
        weights[p]=delta
        path_sum = sum(weights[t-1] for t in x+[common]+y2)
        expected.extend([sum(capped),sum(capped[l:r]),sum(ver[-1][l:r]),sum(ver[prev][l:r]),
                         rectangle,path_sum,max(x^b for x in a),p+1,values[p]])
        if l < r:
            expected.append(sorted(a[l:r])[p%(r-l)])
        expected.extend([sum(t<delta for t in y),sorted(y)[p],min(x^b for x in a),max(x^b for x in a),
                         sum((x^b)<cap for x in a)])
        distinct.append(len(set(a[l:r])))
    expected.extend(distinct)
    for i in range(n):
        expected.extend([int(i+1==n),1,n-1-i])
        if i+1<n:
            expected.append(max(a[i+1:]))
    return kind," ".join(map(str,data)),expected+[0]


def cases(rng):
    for n in (1,2,3,16,33,127):
        for a in ([0]*n, list(range(n)),list(reversed(range(n)))):
            yield sample(rng,"boundary",a,[-3]*n,63,20)
    yield sample(rng,"boundary",[0],[7],1,0)
    for _ in range(250):
        n = rng.randint(1,50)
        yield sample(rng,"random",[rng.randrange(n) for _ in range(n)],
                     [rng.randint(-8,8) for _ in range(n)],n.bit_length(),rng.randint(1,40))
