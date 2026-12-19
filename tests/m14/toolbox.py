import re
from itertools import product


def case(rng,kind,raw,x,y,bound):
    n = len(raw)
    lo,hi = sorted([rng.randint(-3,3),rng.randint(-3,3)])
    seed = rng.randint(1,2147483646)
    l,r = sorted(rng.choices(range(n+1),k=2))
    a,b,c = -2**63<=x<2**63, y<2**63, lo<=x<hi
    expected = [a,x if a else 17,b,y if b else 23,c,x if c else 31]
    expected.extend([seed%100]*13)
    for p in (1000000007,1000000009):
        expected.append(sum((v+1)*pow(257,i,p) for i,v in enumerate(raw[l:r][::-1]))%p)
    value = 0
    for token in re.finditer(rb"[^ \t\r\n\f\v]+",raw):
        text = token.group()
        if not re.fullmatch(rb"[+-]?\d+",text):
            status = -1
        elif not -2**63<=int(text)<2**63:
            status = -2
        else:
            status = 1
            value = int(text)
        expected.extend((status,token.end()-2,value))
    expected.append(n-2)
    # Independent jump-ahead expression with direct exponentiation.
    turns = 0
    def draw(limit):
        nonlocal turns
        while True:
            turns += 1
            state = seed*pow(48271,turns,2147483647)%2147483647
            if state<=2147483646-(2147483646%limit):
                return (state-1)%limit,state
    selected,state = draw(bound)
    data = list(raw)
    for i in reversed(range(1,n)):
        j,state = draw(i+1)
        data[i],data[j] = data[j],data[i]
    expected.extend((selected,state,*data))
    return kind," ".join(map(str,[x,y,lo,hi,seed,bound,n,l,r,*raw])),expected


def cases(rng):
    huge = (2**127-1,2**128-1)
    for i,line in enumerate([b"", b" \t\n", b"+ - -0 0 +1", b"12345678 00000000000000000000002",
                             b"-9223372036854775808 9223372036854775807",
                             b"-9223372036854775809 9223372036854775808 3",
                             b"9"*70+b"x -3", b"\xff\x008118323 777",b"1234567: 1"]):
        yield case(rng,"boundary",line,*huge,2147483646-i)
    for x,y in product([-2**127,-2**63-1,-2**63,0,2**63-1,2**63],[0,2**63-1,2**63]):
        yield case(rng,"boundary",b"12",x,y,1)
    for i in range(8):
        for byte in (0,32,43,45,47,48,57,58,64,127,255):
            yield case(rng,"exhaustive",b"9"*i+bytes([byte])+b"1"*(7-i),0,0,31)
    for _ in range(250):
        vals = [str(rng.randint(-2**65,2**65)).encode() if rng.randrange(2)
                else bytes(rng.choices(b" 0123456789+-\v\n",k=rng.randrange(26)))
                for i in range(rng.randrange(1,6))]
        yield case(rng,"random",b" ".join(vals),rng.randint(-3,3),rng.randrange(2**64),rng.randint(1,2147483646))
