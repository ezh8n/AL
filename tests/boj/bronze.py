"""Deterministic constructive cases and independent Python answers for the 50 Bronze tasks."""
import calendar
from collections import Counter
from itertools import combinations
from math import prod

IDS = (1000,1001,1008,1085,1330,1546,1978,2231,2309,2438,2439,2480,2525,2557,2562,
       2566,2588,2738,2739,2741,2750,2752,2753,2798,2884,3052,5597,8393,9498,10039,
       10250,10430,10807,10810,10811,10813,10817,10818,10869,10871,10950,10951,10952,
       10998,11021,11022,14681,15552,25083,25304)


def row(a, sep=" "):
    return sep.join(map(str, a)) + "\n"


def cases(pid, rng):
    if pid in (25083, 2557):
        out = "Hello World!\n" if pid == 2557 else "\n".join((
            "         ,r'\"7", "r`-_   ,'  ,/", " \\. \". L_r'", "   `~\\/", "      |", "      |", ""))
        # Exactly one valid input for either constant-output task.
        for kind in ("exhaustive","limit"):
            yield kind, "", out
        return
    for k,kind in enumerate(["boundary"]+["random"]*7+["limit"]):
        def pick(lo,hi):
            return lo if k == 0 else hi if k == 8 else rng.randint(lo,hi)

        raw, out = case(pid, rng, k, pick)
        yield kind, raw, str(out)


def case(pid, rng, k, pick):
    if pid in (1000,1001,1008,10998,10869,1330):
        if pid == 1330:
            a,b = pick(-10000,10000),rng.randint(-10000,10000) if k else -10000
            return row([a,b]), {0:"==",1:">",-1:"<"}[(a>b)-(a<b)]
        top = 10000 if pid == 10869 else 9
        a,b = pick(1,top),rng.randint(1,top)
        return row([a,b]), {1000:a+b,1001:a-b,1008:a/b,10998:a*b,10869:row([a+b,a-b,a*b,*divmod(a,b)],"\n")}[pid]
    if pid == 1085:
        w,h = pick(2,1000),pick(2,1000)
        x,y = rng.randrange(1,w),rng.randrange(1,h)
        return row([x,y,w,h]),min(abs(v-q) for v,z in [(x,w),(y,h)] for q in (0,z))
    if pid == 1546:
        a = [rng.randrange(1,101)]+[rng.randrange(101) for _ in range(pick(1,1000)-1)]
        return row([len(a)])+row(a),sum(i/max(a)*100 for i in a)/len(a)
    if pid == 1978:
        a = rng.sample(range(1,1001),pick(1,100))
        return row([len(a)])+row(a),sum(sum(i%d==0 for d in range(1,i+1)) == 2 for i in a)
    if pid == 2231:
        n = pick(1,1000000)
        return row([n]),next((v for v in range(1,n) if v+sum(map(int,str(v)))==n),0)
    if pid == 2309:
        while True:
            a = rng.sample(range(1,22),6)
            last = 100-sum(a)
            if 0 < last < 99 and last not in a:
                break
        a += [last]
        a += rng.sample(sorted(set(range(1,100))-set(a)),2)
        rng.shuffle(a)
        return row(a,"\n"),row(sorted(next(c for c in combinations(a,7) if sum(c)==100)),"\n")
    if pid in (2438,2439):
        n = pick(1,100)
        return row([n]),row([("*"*i).rjust(n if pid==2439 else i) for i in range(1,n+1)],"\n")
    if pid == 2480:
        a = [pick(1,6) for _ in range(3)]
        x,f = Counter(a).most_common(1)[0]
        return row(a),{1:max(a)*100,2:1000+100*x,3:10000+1000*x}[f]
    if pid in (2525,2884):
        h,m = pick(0,23), pick(0,59)
        delta = pick(0,1000) if pid==2525 else -45
        return row([h,m])+(row([delta]) if delta>=0 else ""),row(divmod((60*h+m+delta)%1440,60))
    if pid == 2562:
        a = rng.sample(range(1,100),9)
        return row(a,"\n"),row([max(a),1+a.index(max(a))],"\n")
    if pid == 2566:
        a = [[pick(0,99) for _ in range(9)] for _ in range(9)]
        val,i,j = max((a[i][j],i,j) for i in range(9) for j in range(9))
        return "".join(map(row,a)),row([val,i+1,j+1])
    if pid == 2588:
        a,b = pick(100,999),pick(100,999)
        return row([a,b],"\n"),row([a*int(i) for i in reversed(str(b))]+[a*b],"\n")
    if pid == 2738:
        n,m = pick(1,100),pick(1,100)
        mat = [[rng.randint(-100,100) for _ in range(m)] for _ in range(2*n)]
        return row([n,m])+"".join(map(row,mat)),"".join(row(map(sum,zip(a,b))) for a,b in zip(mat,mat[n:]))
    if pid == 2739:
        n = pick(1,9)
        return row([n]),row([f"{n} * {i} = {n*i}" for i in range(1,10)],"\n")
    if pid in (2741,8393):
        n = pick(1,100000 if pid==2741 else 10000)
        return row([n]),row(range(1,n+1),"\n") if pid==2741 else sum(range(1,n+1))
    if pid == 2750:
        a = rng.sample(range(-1000,1001),pick(1,1000))
        return row([len(a)]+a,"\n"),row(sorted(a),"\n")
    if pid in (2752,10817):
        a = rng.sample(range(1,10001 if pid==10817 else 1000001),3)
        return row(a),sorted(a)[1] if pid==10817 else row(sorted(a))
    if pid == 2753:
        n = [1,4,100,400,1900,2000,2024,pick(1,4000),4000][k]
        return row([n]),int(calendar.isleap(n))
    if pid == 2798:
        a = rng.sample(range(1,100001),pick(3,100))
        m = rng.randint(max(10,sum(sorted(a)[:3])),300000)
        return row([len(a),m])+row(a),max(s for s in map(sum,combinations(a,3)) if s<=m)
    if pid == 3052:
        a = [pick(0,1000) for _ in range(10)]
        return row(a,"\n"),len({v%42 for v in a})
    if pid == 5597:
        a = rng.sample(range(1,31),28)
        return row(a,"\n"),row(sorted(set(range(1,31))-set(a)),"\n")
    if pid == 9498:
        n = [0,59,60,69,70,80,90,rng.randint(0,100),100][k]
        return row([n]),"FFFFFFDCBAA"[n//10]
    if pid == 10039:
        a = [pick(0,20)*5 for _ in range(5)]
        return row(a,"\n"),sum(max(40,v) for v in a)//5
    if pid == 10250:
        lines,answers = [],[]
        for _ in range(pick(1,100)):
            h,w = pick(1,99),pick(1,99)
            n = pick(1,h*w)
            lines.append(row([h,w,n]))
            answers.append([100*i+j for j in range(1,w+1) for i in range(1,h+1)][n-1])
        return row([len(lines)])+"".join(lines),row(answers,"\n")
    if pid == 10430:
        a,b,c = [pick(2,10000) for _ in range(3)]
        return row([a,b,c]),row([(a+b)%c]*2+[(a*b)%c]*2,"\n")
    if pid == 10807:
        a = [pick(-100,100) for _ in range(pick(1,100))]
        v = rng.choice(a) if k%2 else 100
        return row([len(a)])+row(a)+row([v]),a.count(v)
    if pid in (10810,10811,10813):
        n,m = pick(1,100),pick(1,100)
        a = [0]*n if pid==10810 else list(range(1,n+1))
        raw = row([n,m])
        for _ in range(m):
            x,y = sorted([rng.randint(1,n) for _ in range(2)])
            if pid == 10810:
                v = rng.randint(1,n)
                raw += row([x,y,v])
                a[x-1:y] = [v]*(y-x+1)
            else:
                raw += row([x,y])
                if pid == 10811:
                    a[x-1:y] = reversed(a[x-1:y])
                else:
                    a[x-1],a[y-1] = a[y-1],a[x-1]
        return raw,row(a)
    if pid == 10818:
        n = 1000000 if k==8 else pick(1,500)
        a = [-1000000,1000000]*500000 if k==8 else [rng.randint(-1000000,1000000) for _ in range(n)]
        return row([n])+row(a),row([min(a),max(a)])
    if pid == 10871:
        n,x = pick(1,10000),pick(2,10000)
        a = [1]+[rng.randint(1,10000) for _ in range(n-1)]
        return row([n,x])+row(a),row(y for y in a if y<x)
    if pid in (10950,10951,10952,11021,11022,15552):
        if k == 8 and pid == 15552:
            return "1000000\n"+"1000 999\n"*1000000, "1999\n"*1000000
        pairs = [(rng.randint(1,9),rng.randint(1,9)) for _ in range(pick(1,1000))]
        raw = "" if pid in (10951,10952) else row([len(pairs)])
        raw += "".join(map(row,pairs))+("0 0\n" if pid==10952 else "")
        return raw,row([(f"Case #{i}: " if pid in (11021,11022) else "")+
                        (f"{a} + {b} = " if pid==11022 else "")+str(a+b)
                        for i,(a,b) in enumerate(pairs,1)],"\n")
    if pid == 14681:
        a,b = pick(1,1000)*(-1)**(k%2),pick(1,1000)*(-1)**(k//2)
        return row([a,b],"\n"),[1,2,4,3][(a<0)+2*(b<0)]
    assert pid == 25304
    a = [(pick(1,1000000),pick(1,10)) for _ in range(pick(1,100))]
    bill = sum(map(prod,a))
    claimed = bill + (k%2)
    return row([claimed,len(a)],"\n")+"".join(map(row,a)),"Yes" if bill==claimed else "No"
