"""Independent local aggregation checks. The generated inputs contain no judge data."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess
import tempfile

from test_intervals import ROOT, MOD, compile_source, digest, limit_case, lines, small_cases

IDS = (2042, 10868, 11505, 10999, 1395, 12844, 13925, 16993)
SEED = 26062
LAWS = """import ez.aggregation

struct Affine:
    scale: int
    offset: int

fn add(x: int, y: int) -> int:
    return x+y

fn sub(x: int, y: int) -> int:
    return x-y

fn minimum(x: int, y: int) -> int:
    return min(x,y)

fn maximum(x: int, y: int) -> int:
    return max(x,y)

fn negative(x: int) -> int:
    return -x

fn equal(x: int, y: int) -> bool:
    return x == y

fn same(f: Affine, g: Affine) -> bool:
    return f.scale == g.scale and f.offset == g.offset

fn apply(x: int, f: Affine, width: int) -> int:
    return f.scale*x+f.offset*width

fn wrong(x: int, f: Affine, width: int) -> int:
    return f.scale*x+f.offset

fn compose(f: Affine, g: Affine) -> Affine:
    return Affine(f.scale*g.scale,f.offset*g.scale+g.offset)

fn reverse(f: Affine, g: Affine) -> Affine:
    return compose(g,f)

fn increase(x: int, delta: int, width: int) -> int:
    return x+delta

fn join(x: string, y: string) -> string:
    return x+y

fn eq_text(x: string, y: string) -> bool:
    return x == y

fixed = Vector[int]()
push_back(fixed,-3)
push_back(fixed,0)
push_back(fixed,2)
idle = Affine(1,0)
changes = Vector[Affine]()
push_back(changes,idle)
push_back(changes,Affine(0,5))
push_back(changes,Affine(1,1))
push_back(changes,Affine(2,0))
print associative_on(fixed,sub,equal), commutative_on(fixed,add,equal)
print monoid_on(fixed,0,add,equal), monoid_on(fixed,1,add,equal), group_on(fixed,0,add,negative,equal)
print idempotent_on(fixed,add,equal), idempotent_on(fixed,minimum,equal)
print action_on(fixed,changes,idle,add,apply,compose,equal,same)
print action_on(fixed,changes,idle,add,apply,reverse,equal,same)
print action_on(fixed,changes,idle,add,wrong,compose,equal,same)
words = Vector[string]()
push_back(words,"a")
push_back(words,"b")
print monoid_on(words,"",join,eq_text), commutative_on(words,join,eq_text)
letters = segment_tree(7,"")
for i in 0..<7:
    segment_seed(letters,i,chr(97+i))
segment_build(letters,join)
print segment_query(letters,1,7,join)
zero = lazy_tree(0,0,idle)
range_apply(zero,0,0,Affine(0,1),add,apply,compose)
print range_query(zero,0,0,add,apply), segment_valid(zero,0,0), segment_valid(zero,0,1)

read n,q: int
data = Vector[int]()
a = lazy_tree(n,0,idle)
b = lazy_tree(n,-9223372036854775808,0)
for i in 0..<n:
    read value: int
    push_back(data,value)
    segment_seed(a,i,value)
    segment_seed(b,i,value)
segment_build(a,add)
segment_build(b,maximum)
pref = Vector[int]()
rmq = Vector[int]()
prefix_build(pref,data,0,add)
sparse_build(rmq,data,minimum)
repeat q:
    read op,l,r,x: int
    if op == 0:
        range_apply(a,l,r,Affine(0,x),add,apply,compose)
    if op == 1:
        range_apply(b,l,r,x,maximum,increase,add)
    if op == 2:
        print range_query(a,l,r,add,apply), range_query(b,l,r,maximum,increase), prefix_query(pref,l,r,add,negative)
        if l < r:
            print sparse_query(rmq,n,l,r,minimum)
"""
LAW_OUTPUT = b"0 1\n1 0 1\n0 1\n1\n0\n0\n1 0\nbcdefg\n0 1 0\n"


def words(values):
    return " ".join(map(str, values))+"\n"


def law_case(n, rng):
    data = [rng.randint(-500, 500) for _ in range(n)]
    assignment, additions = data.copy(), data.copy()
    answer, queries = [], []
    for i in range(600):
        l = rng.randint(0, n)
        r = rng.randint(l, n)
        if i % 13 == 0:
            l, r = 0, n
        op = i % 3
        x = rng.randint(-1000, 1000)
        queries.append(words([op, l, r, x]))
        if op == 0:
            assignment[l:r] = [x]*(r-l)
        elif op == 1:
            for j in range(l, r):
                additions[j] += x
        else:
            answer.append(words([sum(assignment[l:r]), max(additions[l:r], default=-(1 << 63)), sum(data[l:r])]))
            if l < r:
                answer.append(words([min(data[l:r])]))
    raw = words([n, len(queries)]) + words(data) + "".join(queries)
    return raw.encode(), LAW_OUTPUT + "".join(answer).encode()


def static_queries(pid, values, queries):
    # Inspect every nonempty subarray, without using node summaries.
    def direct(i, j):
        if pid == 10868:
            return min(values[i:j])
        return max(sum(values[a:b]) for a in range(i, j) for b in range(a+1, j+1))
    if pid == 10868:
        data = words([len(values),len(queries)]).encode() + lines(values)
    else:
        data = (words([len(values)]) + words(values) + words([len(queries)])).encode()
    data += "".join(words([l+1, r]) for l, r in queries).encode()
    return data, lines(direct(*q) for q in queries)


def product_case(values, rng):
    n = len(values)
    raw = words([n, 40, 40]).encode() + lines(values)
    result = []
    for k in range(40):
        i = rng.randrange(n)
        values[i] = 0 if k == 0 else rng.randint(0, 10**6)
        raw += words([1, i+1, values[i]]).encode()
        a, b = (0, n) if k % 5 == 0 else sorted(rng.sample(range(n+1), 2))
        mul = 1
        for x in values[a:b]:
            mul = (mul*x) % MOD
        raw += words([2, a+1, b]).encode()
        result.append(mul)
    return raw, lines(result)


def extra_limit(pid, rng):
    if pid == 11505:
        # First m positions change from 2 to 4. Evaluate a range by its exponent.
        n, m = 10**6, 10000
        raw = bytearray(words([n, m, m]).encode() + b"2\n"*n)
        answer = []
        for i in range(1,m+1):
            a,b = rng.randrange(1,i+1), rng.randrange(i,n+1)
            raw.extend(f"1 {i} 4\n2 {a} {b}\n".encode())
            answer.append(pow(2, b-a+1+i-a+1, MOD))
        return bytes(raw), lines(answer)
    n = 100000
    if pid == 10868:
        raw = bytearray(words([n, n]).encode() + lines(10**9-i for i in range(n)))
    else:
        # Any nonsingleton contains +500. Extending over -1000 cannot improve it.
        raw = bytearray(words([n]).encode() + b"500 -1000 "*(n//2) + b"\n100000\n")
    answer = []
    for i in range(n):
        l, r = sorted(rng.sample(range(n+1), 2)) if i%5 else (i,i+1)
        raw.extend(words([l+1, r]).encode())
        if pid == 10868:
            answer.append(10**9-r+1)
        else:
            answer.append(-1000 if r == l+1 and l%2 else 500)
    return bytes(raw), lines(answer)


def corpus(pid, quick):
    rng = random.Random(SEED+pid)
    count = 4 if quick else 64
    if pid in (10868, 16993):
        values = ([10**9, 1, 1, 10**9] if pid == 10868 else [-1000, -9, -1, -9, -1000])
        for edge in ([values[0]], values):
            queries = [(i, j) for j in range(1,len(edge)+1) for i in range(j)]
            yield "boundary", *static_queries(pid, edge, queries)
        for _ in range(count):
            n = rng.randrange(1, 21)
            low, high = (1,10**9) if pid == 10868 else (-1000,1000)
            xs = [rng.randint(low, high) for _ in range(n)]
            queries = [sorted(rng.sample(range(n+1), 2)) for _ in range(40)]
            yield "random", *static_queries(pid, xs, queries)
    elif pid == 11505:
        for edge in ([10**6], [0, 0, 10**6, 1, 10**6]):
            yield "boundary", *product_case(edge, rng)
        for _ in range(count):
            xs = [rng.randint(0, 10**6) for _ in range(rng.randrange(1, 51))]
            yield "random", *product_case(xs, rng)
    else:
        for case in small_cases(pid, SEED, count):
            yield case.kind, case.raw(), case.answer()
        if not quick:
            case = limit_case(pid, SEED)
            yield "limit", case.raw(), case.answer()
        return
    if not quick:
        yield "limit", *extra_limit(pid, rng)

REJECT = (
    "segment_query(lazy_tree(1,0,0),0,1,add)",
    "range_query(segment_tree(1,0),0,1,add,increase)",
    "segment_query(segment_tree(1,0),0,1,equal)",
    "range_query(lazy_tree(1,0,0),0,1,add,apply)",
    "range_apply(a,0,1,idle,add,apply,add)",
    "segment_set(a,0,7,add)",
)


def evaluate(args, wd, pid, src, cases):
    executables = {}
    for mode in ("debug", "release"):
        binary = wd / f"run{pid}-{mode}.exe"
        info = compile_source(args, src, binary, mode == "debug")
        cpp = binary.with_suffix(".cpp").read_bytes()
        assert b"std::function" not in cpp and b"std::bind" not in cpp
        if mode == "release":
            assert b"assertion failed" not in cpp
        executables[mode] = binary, info
    counts = Counter()
    hasher = hashlib.sha256()
    for kind, raw, want in cases:
        for part in (raw,want):
            hasher.update(len(part).to_bytes(8, "little"))
            hasher.update(part)
        for mode, (binary, _) in executables.items():
            got = subprocess.run([binary], input=raw, capture_output=True, timeout=90)
            first = got.stdout.split()
            assert not got.returncode and first == want.split(), (
                pid, mode, kind, dict(counts), got.returncode, got.stderr[:240], first[:10], want.split()[:10])
        counts[kind] += 1
    if pid == "laws":
        debug = executables["debug"][0]
        bad = subprocess.run([debug], input=b"2 1\n1 2\n1 0 3 5\n", capture_output=True, timeout=20)
        assert bad.returncode == 2 and b"assertion failed" in bad.stderr
    print("PASS", pid, dict(counts), flush=True)
    return dict(id=pid, cases=dict(counts), corpus_sha256=hasher.hexdigest(), correct=True,
                profiles={k: d for k, (_,d) in executables.items()})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ezc", type=Path, required=True)
    ap.add_argument("--cxx", default="g++")
    ap.add_argument("--quick", action="store_true", help="smaller smoke suite without the limit cases")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if not __debug__ or (args.out and args.out.exists()):
        ap.error("enable assertions and choose a new output file")
    args.ezc = args.ezc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ez aggregation ") as tmp:
        wd = Path(tmp)
        bad = wd / "reject.ez"
        for statement in REJECT:
            # Place checks in an existing typed scope, so a missing name is never the intended error.
            index = LAWS.index("repeat q:")
            prefix = "" if statement.startswith(("range_apply", "segment_set")) else "print "
            bad.write_text(LAWS[:index] + prefix + statement + "\n", encoding="utf8")
            result = subprocess.run([args.ezc,"check",bad], capture_output=True, timeout=30)
            assert result.returncode == 1 and b"ez:" in result.stderr and b"unknown" not in result.stderr, (
                statement, result.stderr)
        laws = wd / "laws.ez"
        laws.write_bytes(LAWS.encode())
        rng = random.Random(SEED)
        generated = (("property", *law_case(n, rng)) for n in (1, 2, 3, 5, 8, 13, 33, 64))
        checks = [evaluate(args,wd,"laws",laws,generated)]
        for pid in IDS:
            src = ROOT / "solutions/extra" / str(pid) / "aggregation.ez"
            checks.append(evaluate(args, wd, pid, src, corpus(pid,args.quick)))
    total = sum(sum(c["cases"].values()) for c in checks)
    print("PASS aggregation", total, "cases per profile,",len(REJECT),"type rejections + Debug bounds")
    if args.out:
        result = dict(version=1, seed=SEED, quick=args.quick, correct=True, submitted=False,
                      cases_per_profile=total, type_rejections=len(REJECT), debug_bounds=True,
                      ezc_sha256=digest(args.ezc.read_bytes()), test_sha256=digest(Path(__file__).read_bytes()),
                      helper_sha256=digest((ROOT/"tests/test_intervals.py").read_bytes()),
                      module_sha256=digest((ROOT/"stdlib/aggregation.ez").read_bytes()),
                      compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
                      flags=["-std=c++20","-O0 (debug)","-O2 (release)"], checks=checks)
        with args.out.open("x", encoding="utf8") as output:
            json.dump(result,output,indent=2)
            output.write("\n")


if __name__ == "__main__":
    main()
