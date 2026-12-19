#!/usr/bin/env python3
"""Seeded differential testing for local, trusted programs. Optional n + array reducer."""
import argparse, json, os, subprocess, sys, tempfile, time
from pathlib import Path

CAP=1<<20

def command(p):
    path=Path(p).resolve()
    return [sys.executable,str(path)] if path.suffix=='.py' else [str(path)]

def execute(cmd,data,timeout):
    with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        inp.write(data);inp.seek(0)
        start=time.monotonic()
        proc=subprocess.Popen(cmd,stdin=inp,stdout=out,stderr=err)
        cause=None
        try:
            while True:
                if os.fstat(out.fileno()).st_size>CAP or os.fstat(err.fileno()).st_size>CAP: cause='OLE';break
                if time.monotonic()-start>timeout: cause='TLE';break
                if proc.poll() is not None: break
                time.sleep(.002)
        finally:
            if proc.poll() is None: proc.kill()
            proc.wait()
        if os.fstat(out.fileno()).st_size>CAP or os.fstat(err.fileno()).st_size>CAP: cause='OLE'
        out.seek(0);err.seek(0)
        return cause or ('OK' if proc.returncode==0 else 'RE'),out.read(CAP),err.read(CAP)

def judge(cand,oracle,data,timeout):
    o=execute(oracle,data,timeout)
    if o[0]!='OK': return 'ORACLE_'+o[0],None,o
    c=execute(cand,data,timeout)
    if c[0]!='OK':return c[0],c,o
    return ('AC' if c[1].split()==o[1].split() else 'WA'),c,o

def array_reduce(data,interesting,min_n=1,budget=200):
    try:
        n,*a=map(int,data.split())
    except (ValueError,TypeError):return data,0
    if n!=len(a) or n<min_n:return data,0
    def pack(v):return (str(len(v))+'\n'+' '.join(map(str,v))+'\n').encode()
    used=0
    def accept(v):
        nonlocal used
        if used>=budget:return False
        used+=1;return interesting(pack(v))
    chunk=max(1,len(a)//2)
    while chunk and used<budget:
        changed=False
        i=0
        while i<len(a) and used<budget:
            b=a[:i]+a[i+chunk:]
            if len(b)>=min_n and accept(b):a=b;changed=True
            else:i+=chunk
        if chunk==1 and not changed:break
        if not changed:chunk//=2
        else:chunk=min(chunk,max(1,len(a)//2))
    for i in range(len(a)):
        while a[i] and used<budget:
            x=a[i]; vals=list(dict.fromkeys([0,1 if x>0 else -1,(abs(x)//2)*(1 if x>0 else -1)]))
            changed=False
            for y in vals:
                if abs(y)>=abs(x):continue
                b=a.copy();b[i]=y
                if accept(b):a=b;changed=True;break
            if not changed:break
    return pack(a),used

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',required=True);p.add_argument('--oracle',required=True);p.add_argument('--generator',required=True)
    p.add_argument('--seed',type=int,default=1);p.add_argument('--trials',type=int,default=1000);p.add_argument('--timeout',type=float,default=2)
    p.add_argument('--shrink',choices=['none','array'],default='none');p.add_argument('--min-n',type=int,default=1);p.add_argument('--shrink-budget',type=int,default=200);p.add_argument('--out',default='counterexample')
    a=p.parse_args()
    if a.trials<=0 or a.timeout<=0 or a.min_n<0 or a.shrink_budget<0:p.error('invalid bounds')
    c,o,g=map(command,(a.candidate,a.oracle,a.generator))
    for i in range(a.trials):
        seed=a.seed+i
        gr=execute(g+[str(seed)],b'',a.timeout)
        if gr[0]!='OK':sys.exit(f'generator failure at seed {seed}: {gr[0]}')
        data=gr[1];status,cr,orr=judge(c,o,data,a.timeout)
        if status=='AC':continue
        if status.startswith('ORACLE_'):sys.exit(f'oracle failure at seed {seed}: {status}; not a solver counterexample')
        original=data; attempts=0
        if status=='WA' and a.shrink=='array':
            data,attempts=array_reduce(data,lambda x:judge(c,o,x,a.timeout)[0]=='WA',a.min_n,a.shrink_budget)
            status,cr,orr=judge(c,o,data,a.timeout)
            if status!='WA':sys.exit('non-reproducible mismatch during shrinking')
        dest=Path(a.out);dest.mkdir(parents=True,exist_ok=False)
        (dest/'original.in').write_bytes(original);(dest/'reduced.in').write_bytes(data)
        (dest/'actual.txt').write_bytes(cr[1]);(dest/'expected.txt').write_bytes(orr[1]);(dest/'stderr.txt').write_bytes(cr[2]);
        (dest/'meta.json').write_text(json.dumps({'seed':seed,'trial':i+1,'verdict':status,'shrink_attempts':attempts,'timeout_s':a.timeout,'comparator':'whitespace tokens'},indent=2)+'\n')
        print(f'{status} at seed {seed}; saved {dest}');return 1
    print(f'PASS {a.trials} trials; seeds {a.seed}..{a.seed+a.trials-1}');return 0
if __name__=='__main__':sys.exit(main())
