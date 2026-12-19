from fractions import Fraction as F
from itertools import combinations, product
from math import atan2, pi


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def distance(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def wrap(points):
    pts = sorted(set(points))
    if len(pts)<2:
        return pts
    boundary = [pts[0]]
    while True:
        a = boundary[-1]
        b = next(p for p in pts if p!=a)
        for p in pts:
            if cross(a,b,p)<0 or (not cross(a,b,p) and distance(a,p)>distance(a,b)):
                b = p
        if b==pts[0]:
            return boundary
        boundary.append(b)


def circle(points):
    # Exhaust all one-, two- and three-point supports with exact rationals.
    if not points:
        return []
    centers = list(points)
    for a,b in combinations(points,2):
        centers.append(tuple(F(x+y,2) for x,y in zip(a,b)))
    for a,b,c in combinations(points,3):
        det = 2*cross(a,b,c)
        if det:
            center = []
            for i in (0,1):
                val = sum((p[0]**2+p[1]**2)*(q[1-i]-r[1-i])
                          for p,q,r in [(a,b,c),(b,c,a),(c,a,b)])
                center.append(F(val*(-1)**i,det))
            centers.append(tuple(center))
    r2,x,y = min((max(distance(c,p) for p in points),*c) for c in centers)
    return [x,y,r2]


def intersection(a,b,c,d):
    den = cross(c,d,a)-cross(c,d,b)
    if not den:
        return None
    t = F(cross(c,d,a),den)
    return tuple(u+t*(v-u) for u,v in zip(a,b))


def area2(pts):
    return sum(cross(pts[0],pts[i-1],pts[i]) for i in range(2,len(pts)))


def box_intersection(lines):
    corners = [(-8,-8),(8,-8),(8,8),(-8,8)]
    constraints = lines+list(zip(corners,corners[1:]+corners[:1]))
    feasible = []
    for first,second in combinations(constraints,2):
        pt = intersection(*first,*second)
        if pt and all(cross(a,b,pt)>=0 for a,b in constraints):
            feasible.append(pt)
    return wrap(feasible)


def case(kind,pts,ab,cd,lines):
    a,b = ab
    c,d = cd
    def angle(i):
        x,y = pts[i]
        return (int(bool(x or y)),atan2(y,x)%(2*pi),x*x+y*y)
    def on(u,v,p):
        return not cross(u,v,p) and all(min(x,y)<=z<=max(x,y) for x,y,z in zip(u,v,p))
    sign = cross(a,b,c)
    meet = intersection(a,b,c,d)
    hit = on(a,b,meet) and on(c,d,meet) if meet else any(
        on(*edge,p) for edge,pair in ((ab,cd),(cd,ab)) for p in pair)
    hull = wrap(pts)
    remaining = [p for p in hull if cross(a,b,p)>=0]
    for p,q in zip(hull,hull[1:]+hull[:1]):
        cut = intersection(a,b,p,q)
        if cut and on(p,q,cut):
            remaining.append(cut)
    disk = circle(pts)
    region = box_intersection(lines)
    expected = []
    strict = set()
    def exact(*items):
        strict.update(range(len(expected),len(expected)+len(items)))
        expected.extend(items)
    def scaled(*items):
        expected.extend(round(v*1000000) for v in items)
    scaled(a[0]*b[0]+a[1]*b[1],cross((0,0),a,b))
    exact((sign>0)-(sign<0),hit,2 if meet else 0)
    if meet:
        scaled(*meet)
    exact(*sorted(range(len(pts)),key=angle),len(hull),*[pts.index(pt) for pt in hull])
    scaled(area2(hull),area2(wrap(remaining)))
    exact(len(disk))
    scaled(*disk)
    exact(not region)
    scaled(area2(region))

    def check(actual):
        assert len(actual)==len(expected)
        for i,(v,w) in enumerate(zip(actual,expected)):
            assert abs(v-w)<=int(i not in strict), (i,v,w)
    raw = [len(pts), *[x for p in pts+[a,b,c,d] for x in p],len(lines),
           *[x for line in lines for p in line for x in p]]
    return kind," ".join(str(float(x)) if isinstance(x,F) else str(x) for x in raw),check


def cases(rng):
    left = ((0,-1),(0,1))
    right = left[::-1]
    up = ((-1,0),(1,0))
    for points in ([],[(0,0)],[(0,0),(0,0),(1,1)],[(1,1),(0,0),(-1,-1)],[(0,0),(3,0),(1,2)]):
        yield case("boundary",points,left,right,[left,right])
        yield case("boundary",points,left,up,[left,right,up,up[::-1]])
        yield case("boundary",points,left,up,[left,((1,1),(1,-1))])
    # Scale-aware absolute thresholds, distinct from exact polar ordering.
    yield "boundary","0 0 0 1 0 0 1e-12 1 2e-12 0",[0,0,0,1,0,0,0,0,0,0,512000000]
    grid = list(product((-1,0,1),repeat=2))
    for pts in combinations(grid,3):
        yield case("exhaustive",list(pts),up,left,[left,up])
    def point():
        return (F(rng.randint(-17,17),4),F(rng.randint(-17,17),4))
    def line():
        a,b = point(),point()
        return (a,b) if a!=b else left
    for _ in range(180):
        yield case("random",[point() for i in range(rng.randrange(9))],line(),line(),
                   [line() for i in range(rng.randrange(6))])
