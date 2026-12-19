"""Schoolbook multiplication over Python integers and direct field identities."""


def product(a,b,m):
    if not a or not b:
        return []
    result = [0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            result[i+j] += x*y
    return [x%m for x in result]


def sample(kind,p,x,y,a,b,m):
    base = 998244353
    expected=[(x+y)%p,(x-y)%p,(x*y)%p,x*pow(y,-1,p)%p]
    expected.extend(product(a,b,m))
    conv=product(a,b,base)
    size=1
    while size < max(len(conv),len(a),len(b)):
        size*=2
    expected.extend([x%base for x in a]+[0]*(size-len(a)))
    expected.extend(conv+[0]*(size-len(conv)))
    return kind," ".join(map(str,[p,x,y,len(a),len(b),m,*a,*b])),expected


def cases(rng):
    low,high=-(1<<63),(1<<63)-1
    for n in (0,1,2,15,16,17,256):
        for m in (1,2,1000,998244353,2147483647):
            yield sample("boundary",2,low,high,[high,-2]*n,[low]*n+[1],m)
    for p in (2,3,5,7):
        for x in range(p):
            for y in range(1,p):
                yield sample("exhaustive",p,x,y,[x,y],[y,x],p)
    for _ in range(300):
        p=rng.choice([2,5,17,101,998244353,2147483647])
        a=[rng.randint(low,high) for _ in range(rng.randrange(60))]
        b=[rng.randint(low,high) for _ in range(rng.randrange(60))]
        yield sample("random",p,rng.randint(low,high),rng.randrange(1,p),a,b,rng.randint(1,2147483647))
