"""Local applications of ez.data, ez.advanced, ez.countmore and ez.residues, outside the 320 corpus."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from math import lcm
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

from test_m14 import ROOT, imports, sha, source_hash

SEED = 1412086
# Numeric fixtures from the linked BOJ pages. No problem text or downloaded scripts.
SAMPLES = {
    2086: [("4 10\n", "139\n"), ("2 2\n", "1\n")],
    6064: [("3\n10 12 3 9\n10 12 7 2\n13 11 5 6\n", "33\n-1\n83\n")],
    11658: [("4 5\n"+"".join(" ".join(str(i+j) for i in range(1,5))+"\n" for j in range(4))
             +"1 2 2 3 4\n0 2 3 7\n1 2 2 3 4\n0 3 4 5\n1 3 4 3 4\n", "27\n30\n5\n")],
    13172: [("1\n3 7\n", "333333338\n")],
    13504: [("2\n5\n3 7 7 7 0\n5\n3 8 2 6 4\n", "7\n15\n")],
    13547: [("5\n1 1 2 1 3\n3\n1 5\n2 4\n3 5\n", "3\n2\n3\n")],
    16978: [("5\n1 2 3 4 5\n7\n1 2 5\n2 0 1 3\n2 1 1 3\n1 4 2\n2 0 2 5\n2 1 2 5\n2 2 2 5\n",
             "6\n9\n14\n17\n15\n")],
    17474: [("5\n1 2 3 4 5\n5\n2 1 5\n3 1 5\n1 3 5 3\n2 1 5\n3 1 5\n", "5\n15\n3\n12\n")],
}
BOUNDARY = {
    2086: ("1 1\n", "1\n"),
    6064: ("3\n1 1 1 1\n2 2 1 2\n4 6 4 6\n", "1\n-1\n12\n"),
    11658: ("1 3\n1\n0 1 1 1000\n0 1 1 1\n1 1 1 1 1\n", "1\n"),
    13172: ("2\n1 1\n1 1000000000\n", "1000000001\n"),
    13504: ("3\n1\n0\n1\n2147483647\n3\n0 0 0\n", "0\n2147483647\n0\n"),
    13547: ("1\n1000000\n1\n1 1\n", "1\n"),
    16978: ("1\n7\n4\n1 1 1\n1 1 9\n2 0 1 1\n2 1 1 1\n", "7\n1\n"),
    17474: ("1\n2147483647\n3\n1 1 1 0\n2 1 1\n3 1 1\n", "0\n0\n"),
}


def row(xs):
    return " ".join(map(str, xs))+"\n"


def interval(rng, n):
    l = rng.randint(1, n)
    return l, rng.randint(l, n)


def small(pid, rng):
    n = rng.randint(1, 28)
    if pid == 2086:
        a, b = interval(rng, 500)
        first, second, answer = 1, 1, 0
        for i in range(1, b+1):
            if i >= a:
                answer += first
            first, second = second, first+second
        return f"{a} {b}\n", f"{answer%10**9}\n"
    if pid == 6064:
        m = rng.randint(1, 60)
        x, y = rng.randint(1, m), rng.randint(1, n)
        day = next((i for i in range(1, lcm(m,n)+1) if (i-x)%m == (i-y)%n == 0), -1)
        return f"1\n{m} {n} {x} {y}\n", f"{day}\n"
    if pid == 13172:
        dice = [(rng.randint(1, 10**9), rng.randint(1, 10**9)) for _ in range(n)]
        value = sum(Fraction(s, d) for d, s in dice)
        p = 1000000007
        return str(n)+"\n"+"".join(map(row,dice)), f"{value.numerator*pow(value.denominator,-1,p)%p}\n"
    if pid == 13504:
        a = [rng.randrange(2**31) for _ in range(n)]
        best = 0
        for i in range(n):
            v = 0
            for x in a[i:]:
                v ^= x
                best = max(best, v)
        return f"1\n{n}\n"+row(a), f"{best}\n"
    m = 64
    out = StringIO()
    if pid == 11658:
        a = [[rng.randint(1, 1000) for _ in range(n)] for _ in range(n)]
        raw = f"{n} {m}\n"+"".join(map(row, a))
        for i in range(m):
            l, r = interval(rng,n)
            b, t = interval(rng,n)
            if i and rng.getrandbits(1):
                x = rng.randint(1,1000)
                a[l-1][b-1] = x
                raw += f"0 {l} {b} {x}\n"
            else:
                raw += f"1 {l} {b} {r} {t}\n"
                print(sum(sum(line[b-1:t]) for line in a[l-1:r]), file=out)
        return raw, out.getvalue()
    a = [rng.randint(1, 12) for _ in range(n)]
    versions = [a.copy()]
    raw = f"{n}\n"+row(a)+f"{m}\n"
    for i in range(m):
        l, r = interval(rng,n)
        if pid == 13547:
            raw += f"{l} {r}\n"
            print(len(set(a[l-1:r])), file=out)
        elif pid == 16978:
            if i and rng.getrandbits(1):
                x = rng.randint(1, 10**6)
                a[l-1] = x
                versions.append(a.copy())
                raw += f"1 {l} {x}\n"
            else:
                k = rng.randrange(len(versions))
                raw += f"2 {k} {l} {r}\n"
                print(sum(versions[k][l-1:r]), file=out)
        else:
            assert pid == 17474
            op = rng.randint(1,3) if i >= 2 else i+2
            if op == 1:
                x = rng.randint(0,12)
                a[l-1:r] = [min(t,x) for t in a[l-1:r]]
                raw += f"1 {l} {r} {x}\n"
            else:
                raw += f"{op} {l} {r}\n"
                print((max if op == 2 else sum)(a[l-1:r]), file=out)
    return raw, out.getvalue()


def fib_total(k):
    # Apply (F_i, F_{i+1}, total_i) -> (F_{i+1}, F_i+F_{i+1}, total_i+F_{i+1}).
    def multiply(a, b):
        return [[sum(x*y for x,y in zip(row,col))%10**9 for col in zip(*b)] for row in a]
    state = [[0], [1], [0]]
    matrix = [[0,1,0], [1,1,0], [0,1,1]]
    while k:
        if k & 1:
            state = multiply(matrix, state)
        matrix = multiply(matrix, matrix)
        k //= 2
    return state[2][0]


def limit(pid, rng):
    if pid == 2086:
        end = 9_000_000_000_000_000_000
        return f"1 {end}\n", f"{fib_total(end)}\n"
    if pid == 6064:
        return ("3\n40000 40000 40000 40000\n40000 40000 40000 1\n40000 39999 40000 39999\n",
                "40000\n-1\n1599960000\n")
    if pid == 13172:
        return "10000\n"+"1000000000 1000000000\n1 1000000000\n"*5000, f"{(5000*1000000001)%1000000007}\n"
    if pid == 13504:
        # Two final complementary values attain the 31-bit upper bound.
        raw = StringIO()
        print(10, file=raw)
        for _ in range(10):
            print(100000, file=raw)
            x = rng.randrange(2**31)
            a = [rng.randrange(2**31) for _ in range(99998)]
            raw.write(row(a+[x, x ^ (2**31-1)]))
        return raw.getvalue(), "2147483647\n"*10
    raw, out = StringIO(), StringIO()
    n = 100000
    if pid == 11658:
        # All cells begin at 1000. Set the first k in row-major order to 1.
        side = 1024
        raw.write(f"{side} {n}\n"+row([1000]*side)*side)
        for k in range(1,n//2+1):
            i, j = divmod(k-1, side)
            raw.write(f"0 {i+1} {j+1} 1\n")
            l, r = interval(rng,side) if k%2 else (1, side)
            b, t = interval(rng,side)
            raw.write(f"1 {l} {b} {r} {t}\n")
            whole, part = divmod(k,side)
            changed = max(0,min(r,whole)-l+1)*(t-b+1)
            if l <= whole+1 <= r:
                changed += max(0,min(t,part)-b+1)
            print((r-l+1)*(t-b+1)*1000-999*changed, file=out)
    elif pid == 13547:
        period = 12347
        raw.write(f"{n}\n"+row(1000000-(i%period)*31 for i in range(n))+f"{n}\n")
        for _ in range(n):
            l, r = interval(rng,n)
            raw.write(f"{l} {r}\n")
            print(min(period,r-l+1), file=out)
    elif pid == 16978:
        raw.write(f"{n}\n"+row([1000000]*n)+f"{n}\n")
        for j in range(1,n//2+1):
            k = rng.randint(0,j)
            l, r = interval(rng,n)
            raw.write(f"1 {j} 1\n2 {k} {l} {r}\n")
            print((r-l+1)*1000000-max(0,min(k,r)-l+1)*999999, file=out)
    else:
        assert pid == 17474
        n = 1000000
        raw.write(f"{n}\n"+row([2**31-1]*n)+f"{n}\n")
        for k in range(1,n//4+1):
            cap = 2**31-1-k
            raw.write(f"1 1 {n} {cap}\n2 {k} {n}\n1 {k} {k} 0\n3 1 {n}\n")
            out.write(f"{cap}\n{(n-k)*cap}\n")
    return raw.getvalue(), out.getvalue()


def check(pid, args, wd):
    rng = random.Random(SEED+pid)
    source = ROOT/f"solutions/extra/{pid}/library.ez"
    modules = {}
    imports(source, modules)
    cases = [("sample", *case) for case in SAMPLES[pid]] + [("boundary", *BOUNDARY[pid])]
    for _ in range(20):
        cases.append(("random", *small(pid,rng)))
    cases.append(("limit", *limit(pid,rng)))
    corpus = sha256()
    data = []
    for kind, raw, answer in cases:
        blob, want = raw.encode(), answer.encode()
        corpus.update((kind+":"+sha(blob)+":"+sha(want)+"\n").encode())
        data.append((kind, blob, want))
    counts = Counter(kind for kind, _, _ in data)
    del cases
    cpp, exe, measure = wd/"solution.cpp", wd/"solution", wd/"measure"
    profiles = {}
    for mode, flag in (("release", "-O2"), ("debug", "-O0")):
        start = perf_counter_ns()
        subprocess.run([args.ezc, "export", source, "--target", "cpp", "--"+mode, "-o", cpp], check=True, timeout=90)
        subprocess.run([args.cxx, "-std=c++20", flag, cpp, "-o", exe], check=True, timeout=150)
        build = perf_counter_ns()-start
        samples = []
        for i,(kind, blob, want) in enumerate(data):
            is_limit = kind == "limit"
            command = [measure,exe] if is_limit else [exe]
            if is_limit:
                (wd/"input").write_bytes(blob)
            for _ in range(3 if is_limit and mode == "release" else 1):
                if is_limit:
                    with (wd/"input").open("rb") as f:
                        run = subprocess.run(command, stdin=f, capture_output=True, timeout=90, cwd=wd)
                else:
                    run = subprocess.run(command, input=blob, capture_output=True, timeout=30, cwd=wd)
                assert run.returncode == 0 and run.stdout == want, (
                    pid, mode, i, run.returncode, run.stderr[:300], run.stdout[:100], want[:100])
                if is_limit:
                    wall,user,system,peak = map(int,run.stderr.split())
                    assert wall > 0 and peak > 0
                    samples.append(dict(wall_ns=wall,user_us=user,system_us=system,peak_bytes=peak,
                                        stdin_sha256=sha(blob),stdout_sha256=sha(run.stdout)))
        profiles[mode] = dict(correct=True, cpp_sha256=source_hash(cpp), cpp_bytes=cpp.stat().st_size,
                              binary_bytes=exe.stat().st_size, binary_sha256=sha(exe.read_bytes()),
                              build_ns=build, limit=samples, flags=["-std=c++20",flag],
                              median_wall_ns=median(x["wall_ns"] for x in samples),
                              peak_bytes=max(x["peak_bytes"] for x in samples))
    print("PASS",pid,"Release ms",round(profiles["release"]["median_wall_ns"]/1e6,3),flush=True)
    return dict(id=pid, source=source.relative_to(ROOT).as_posix(), source_sha256=source_hash(source),
                source_url=f"https://acmicpc.net/problem/{pid}", cases=counts, modules=modules,
                corpus_sha256=corpus.hexdigest(), profiles=profiles)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if not __debug__ or sys.platform != "linux" or args.out.exists():
        p.error("requires Linux, Python assertions and a new output file")
    args.ezc = args.ezc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ez-apps-") as temp:
        wd = Path(temp)
        launcher = ROOT/"benchmarks/measure.cpp"
        subprocess.run([args.cxx,"-std=c++20","-O2",launcher,"-o",wd/"measure"],check=True)
        results = [check(pid,args,wd) for pid in SAMPLES]
    report = dict(version=1, correct=True, accepted_boj=False, seed=SEED, platform=platform.platform(),
                  python=platform.python_version(), results=results, ezc_sha256=sha(args.ezc.read_bytes()),
                  compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
                  script_sha256=source_hash(Path(__file__)), helpers_sha256=source_hash(ROOT/"tests/test_m14.py"),
                  launcher_sha256=source_hash(launcher))
    with args.out.open("x", encoding="utf8") as dest:
        json.dump(report,dest,indent=2)
        dest.write("\n")


if __name__ == "__main__":
    main()
