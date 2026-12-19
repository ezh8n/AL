from itertools import product


def reach(n,edges,x):
    seen = {x}
    for _ in range(n):
        for u,v in edges:
            if u in seen or v in seen:
                seen.update([u,v])
    return seen


def case(kind,a,width,events):
    n = len(a)
    body = [n,len(events),width,*a]
    expected = []
    current = a[:]
    edges = []
    for event in events:
        body.extend(event)
        l,r,pos,value,k,key,u,v,on,off,x,y = event
        if l<r:
            expected.append(min(a[l:r]))
        expected.append(sum(z<key for z in a[l:r]))
        current[pos] = value
        expected.extend([sum(current[l:r])]*(3+int(l<r)))
        unfolded = [i for i,num in enumerate(current) for _ in range(num)]
        expected.append(unfolded[k-1] if 1<=k<=len(unfolded) else -1)
        new = v not in reach(n,edges,u)
        expected.append(new)
        edges.append((u,v))
        expected.append(len(reach(n,edges,x)))
        expected.extend([new,0,int(new),not new])
    for t,(*_,x,y) in enumerate(events):
        active = [(u,v) for *_,u,v,on,off,xx,yy in events if on<=t<off]
        expected.append(y in reach(n,active,x))
    return kind," ".join(map(str,body)),expected


def cases(rng):
    yield case("boundary",[],1,[])
    yield case("boundary",[0],2,[(0,1,0,0,1,0,0,0,0,0,0,0)])
    for n in range(1,6):
        for a in product([0,1,2],repeat=n):
            events = [(l,r,0,a[0],r,r,0,n-1,0,1,0,n-1)
                      for l in range(n+1) for r in range(l,n+1)]
            yield case("exhaustive",list(a),2,events)
    for _ in range(180):
        n,q = rng.randint(1,28),rng.randint(1,31)
        a = rng.choices(range(6),k=n)
        events = []
        for t in range(q):
            l,r = sorted(rng.choices(range(n+1),k=2))
            on,off = sorted(rng.choices(range(q+1),k=2))
            u,v,x,y = rng.choices(range(n),k=4)
            events.append((l,r,rng.randrange(n),rng.randrange(6),rng.randint(-2,4*n),rng.randint(-1,7),u,v,on,off,x,y))
        yield case("random",a,rng.randint(1,n+1),events)
