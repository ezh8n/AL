"""Compiler, native backend and seeded differential tests. No external packages."""
import argparse, os, random, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run(cmd, input=None, timeout=20):
    return subprocess.run([str(c) for c in cmd], input=input, text=True, capture_output=True, timeout=timeout)

def ok(r):
    assert r.returncode == 0, r.stderr
    return r.stdout

def main():
    p=argparse.ArgumentParser(); p.add_argument('--ezc',required=True); p.add_argument('--cxx',default=os.getenv('CXX','g++')); args=p.parse_args()
    ezc=Path(args.ezc).resolve(); rng=random.Random(20261219); cases=0
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); seq=0
        def build(src, debug):
            nonlocal seq
            seq+=1; cpp=d/f'p{seq}.cpp'; exe=d/(f'p{seq}.exe' if os.name=='nt' else f'p{seq}')
            if isinstance(src, str):
                path=d/f'p{seq}.ez'; path.write_text(src,encoding='utf-8')
            else: path=src
            ok(run([ezc,'emit',path,'--debug' if debug else '--release','-o',cpp]))
            ok(run([args.cxx,'-std=c++20','-O2',cpp,'-o',exe],timeout=60))
            return exe
        def check(exe, inp, expected):
            nonlocal cases
            result=run([exe],inp,timeout=2); assert ok(result).split()==str(expected).split(),(inp,expected,result.stdout); cases+=1
        for debug in (False,True):
            ex={n:build(ROOT/'examples'/f'{n}.ez',debug) for n in ('sum','prefix','kadane','negative_domain','gcd','multi_case')}
            check(ex['sum'],'0\n','0')
            check(ex['multi_case'],'3\n0\n3\n-2 8 1\n1\n5\n','0\n-2 8\n5 5')
            for _ in range(100):
                n=rng.randint(1,35); a=[rng.randint(-1000,1000) for _ in range(n)]; aa=' '.join(map(str,a)); inp=f'{n}\n{aa}\n'
                check(ex['sum'],inp,sum(a))
                qs=[tuple(sorted((rng.randint(1,n),rng.randint(1,n)))) for _ in range(5)]
                check(ex['prefix'],f'{n} {len(qs)}\n{aa}\n'+''.join(f'{l} {r}\n' for l,r in qs),'\n'.join(str(sum(a[l-1:r])) for l,r in qs))
                check(ex['kadane'],inp,max(sum(a[i:j]) for i in range(n) for j in range(i+1,n+1)))
                k=rng.randint(0,35); check(ex['negative_domain'],f'{k}\n',f'{k*k} 0 {k*k} {sum(i*i for i in range(-k,k+1))}')
                import math
                x,y=rng.randint(-10000,10000),rng.randint(-10000,10000); check(ex['gcd'],f'1\n{x} {y}\n',math.gcd(x,y))
            check(build('x = 0\nfor i in 0..<7:\n    if i == 3:\n        continue\n    if i == 5:\n        break\n    x += i\nwhile x < 10:\n    x += 1\nprint x, -7/3, -7%3, true and not false\n',debug),'','10 -2 -1 1')
            check(build('print -9223372036854775808, 00019\n',debug),'','-9223372036854775808 19')
            check(build('x = 3\nif true:\n    x: int = 4\n    print x\nelse:\n    print 0\nprint x\n',debug),'','4 3')
        failures=[('a: int[1..=2] = 0\nprint a[0]\n','index outside array domain'),('x = 9223372036854775807\nx += 1\nprint x\n','integer overflow'),('print 1/0\n','division by zero'),('assert false\n','assertion failed'),('read n: int\n','expected integer input'),('a: int[-1] = 0\n','reversed array domain'),('print -(-9223372036854775808)\n','integer overflow')]
        for src,msg in failures:
            r=run([build(src,True)],''); assert r.returncode==2 and msg in r.stderr,(src,r.stderr); cases+=1
        invalid=[('x = true+2\n','expected int'),('print x\n','unknown variable'),('if 1:\n    print 0\n','expected bool'),('read a: int[3]\n    print 2\n','unexpected indentation'),('for i in 1..=5:\n    i += 1\n','mutable'),('break\n','outside a loop'),('x = 1\nx: int = 2\n','duplicate'),('if true:\n    x = 2\nprint x\n','unknown variable'),('print 9223372036854775808\n','outside int64 range'),('if true:\nprint 1\n','expected indented block')]
        for src,msg in invalid:
            path=d/'invalid.ez';path.write_text(src,encoding='utf-8');r=run([ezc,'check',path]);assert r.returncode!=0 and msg in r.stderr,(src,r.stderr);cases+=1
        print(f'PASS: {cases} checks (release + debug + randomized oracle + diagnostics)')
if __name__=='__main__':main()
