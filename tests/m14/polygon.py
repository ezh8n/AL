from fractions import Fraction
from itertools import product
from math import atan2, pi


def turn(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def d2(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def hull(points):
    pts = sorted(set(points))
    if len(pts)<2:
        return pts
    result = [pts[0]]
    while True:
        a = result[-1]
        candidate = next(p for p in pts if p!=a)
        for p in pts:
            sign = turn(a,candidate,p)
            if sign<0 or (sign==0 and d2(a,p)>d2(a,candidate)):
                candidate = p
        if candidate == result[0]:
            return result
        result.append(candidate)


def location(poly,q):
    winding = 0
    for a,b in zip(poly,poly[1:]+poly[:1]):
        cross = turn(a,b,q)
        if not cross and all(min(u,v)<=w<=max(u,v) for u,v,w in zip(a,b,q)):
            return 0
        if a[0]<=q[0]<b[0] and cross>0:
            winding += 1
        if b[0]<=q[0]<a[0] and cross<0:
            winding -= 1
    return 1 if winding else -1


def case(kind,poly,query,lines,convex=True):
    n = len(poly)
    a,b,c,d = lines
    den = turn(c,d,a)-turn(c,d,b)
    expected = [0,0,0]
    if den:
        t = Fraction(turn(c,d,a),den)
        expected = [1,t.numerator,t.denominator]
    sign = turn(a,b,c)
    parallel = not den and (location([a,b],c)==0 or location([a,b],d)==0
                            or location([c,d],a)==0 or location([c,d],b)==0)
    hit = bool(den) and 0<=t<=1 and turn(a,b,c)*turn(a,b,d)<=0
    expected.extend([sum(x*y for x,y in zip(a,b)),turn((0,0),a,b),(sign>0)-(sign<0),parallel or hit])
    h = hull(poly)
    expected.extend([len(h),*[poly.index(p) for p in h]])
    def angle(i):
        x,y = poly[i]
        return (int(bool(x or y)), atan2(y,x)%(2*pi), x*x+y*y)
    expected.extend(sorted(range(n),key=angle))
    area = sum(turn(poly[0],poly[i-1],poly[i]) for i in range(2,n))
    loc = location(poly,query)
    expected.extend((area,loc))
    if n>=3:
        axes = [range(min(xs),max(xs)+1) for xs in zip(*poly)]
        values = [location(poly,q) for q in product(*axes)]
        expected.extend([values.count(0),values.count(1)])
    if convex:
        expected.extend((loc,max((d2(u,v) for u in poly for v in poly), default=0)))
    body = [int(convex),n]+[x for axis in zip(*poly) for x in axis]+list(query)+[x for p in lines for x in p]
    return kind," ".join(map(str,body)),expected


def cases(rng):
    square = [(0,0),(3,0),(3,3),(0,3)]
    for n in range(5):
        yield case("boundary",square[:n],(0,0),square)
    for q in product(range(-1,5),repeat=2):
        yield case("exhaustive",square,q,square)
        yield case("exhaustive",list(reversed(square[:3]+[(1,1)]+square[3:])),q,square,False)
    for _ in range(260):
        point = lambda: (rng.randint(-6,6),rng.randint(-6,6))
        poly = hull([point() for i in range(rng.randrange(2,19))])
        yield case("random",poly,rng.choice([point(),rng.choice(poly)]),[point() for _ in range(4)])
