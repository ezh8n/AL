from cmath import exp, pi
from itertools import product


def case(kind,a,b):
    n,m = len(a),len(b)
    size = n+m-1 if n and m else 0
    product = [0]*size
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            product[i+j] += x*y
    k = 1
    while k < max(n,m):
        k *= 2
    vector = [complex(a[j] if j<n else 0,b[j] if j<m else 0) for j in range(k)]
    dft = [sum(x*exp(-2j*pi*i*j/k) for j,x in enumerate(vector)) for i in range(k)]
    scaled = [round(x*10000) for c in dft+vector for x in (c.real,c.imag)]
    def check(values):
        assert values[:size+1]==[size,*product]
        actual = values[size+1:]
        assert len(actual)==len(scaled) and all(abs(x-y)<=1 for x,y in zip(actual,scaled))
    return kind," ".join(map(str,[n,m,*a,*b])),check


def cases(rng):
    yield case("boundary",[],[])
    yield case("boundary",[2,3,4],[])
    yield case("boundary",[-10**6],[10**6])
    yield case("boundary",[10000,-10000]*32,[10000]*65)
    for xs in product([-1,0,1],repeat=4):
        yield case("exhaustive",xs[:2],xs[2:])
    for _ in range(140):
        yield case("random",rng.choices(range(-500,501),k=rng.randint(1,45)),
                   rng.choices(range(-500,501),k=rng.randint(1,45)))
