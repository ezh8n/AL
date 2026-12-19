"""Container/width combinations in Debug and Release, with Python integer oracles."""
from pathlib import Path
import random
import subprocess

from test_jobs import Job, ROOT

SEED = 186013
TYPES = [sign + str(n) for n in (8, 16, 32, 64, 128) for sign in "iu"]


def source():
    out = (ROOT/"examples/m9/widths.ez").read_text(encoding="utf8") + """
struct Plain:
    x: int
    y: int
struct Cell<T>:
    id: T
    index: u32

fn total<T: Integer>(v: Slice<T>) -> T:
    return sum(x for x in v)

read mode: int
if mode == 0:
    read n: int
    table: HashMap<Cell<Pair<i128,u128>>,int>
    flags: HashSet<Tuple<u128,string,i128>>
    marks: HashSet<Plain>
    for i in 0..<n:
        read a: i128
        read b: u128
        p = Cell(Pair(a,b),u32(2))
        put(table,p,i)
        insert(flags,Tuple(b,"X",a))
        insert(marks,Plain(i % 3,i % 5))
    print len(table), len(flags), len(marks)
    entries = keys(table)
    for i in indices(entries):
        entry = entries[i]
        print entry.id.first, entry.id.second, table[entry], contains(flags,Tuple(entry.id.second,"X",entry.id.first))
    print len(distinct(p.id for p in entries))
    print sum(p.index for p in entries)
    nums = Array[f32](3,f32("0.5"))
    weights = Deque[f64](2,f64("0.25"))
    print sum(x for x in nums), product(x for x in weights)
    alphabet = Vector[char](2,char("A"))
    print count(x in alphabet where x == char("A"))
"""
    for mode, t in enumerate(TYPES, 1):
        out += f"""if mode == {mode}:
    read action, n: int
    v: Vector<{t}>
    counts: HashMap<{t},int>
    for i in 0..<n:
        read x: {t}
        push_back(v,x)
        if contains(counts,x):
            counts[x] += 1
        else:
            put(counts,x,1)
    if action == 0:
        s = distinct(x for x in v)
        kv = keys(counts)
        ks = keys(s)
        picked = collect(x for (i,x) in v where i % 2 == 0)
        print len(kv), len(ks), len(picked)
        for i in indices(kv):
            print kv[i],ks[i],counts[kv[i]]
        for i in indices(picked):
            print picked[i]
        if n > 0:
            print min(x for x in v), max(x for x in v)
    if action == 1:
        print total(slice(v,0,n))
    if action == 2:
        print product(x for x in v)
    if action == 3:
        print sum(x for x in slice(v,0,n) where x == {t}(0))
"""
    return out


def cases():
    rng = random.Random(SEED)
    pairs = [(-(1 << 127), 0), ((1 << 127)-1, (1 << 128)-1)]
    pairs += [(rng.randint(-8, 8) << 70, (rng.randint(0, 9) << 80)+17) for _ in range(514)]
    last = {p: i for i, p in enumerate(pairs)}
    answer = [len(last), len(last), 15]
    for (a, b), i in sorted(last.items()):
        answer.extend((a, b, i, 1))
    answer.extend((len(last), 2*len(last), "1.5", "0.0625", 2))
    yield [0, len(pairs), *(v for p in pairs for v in p)], answer
    for mode, t in enumerate(TYPES, 1):
        bits = int(t[1:])
        low = -(1 << (bits-1)) if t[0] == "i" else 0
        high = (1 << (bits-int(t[0]=="i")))-1
        sample = [low, 0, high, high, low] + [rng.randint(low, high) for _ in range(113)]
        for a in ([], sample):
            ordered = sorted(set(a))
            expect = [len(ordered), len(ordered), len(a[::2])]
            for x in ordered:
                expect.extend((x, x, a.count(x)))
            expect.extend(a[::2])
            if a:
                expect.extend((min(a), max(a)))
            yield [mode, 0, len(a), *a], expect
        for action, seq, expect in [
                (1, [], 0), (2, [], 1), (1, [high, 0], high), (1, [low, 0], low),
                (2, [high, 1], high), (1, [high, 1], None), (2, [high, 2], None),
                (3, [high, high, 0], 0)]:
            yield [mode, action, len(seq), *seq], None if expect is None else [expect]


def verify(job):
    tests = list(cases())
    for code, error in (
        ("x: HashSet<Vector<i128>>", "hash key"),
        ("x: HashMap<Tuple<int,Box<u8>>,i8>", "hash key"),
        ("x: HashMap<i128,int>\nput(x,u128(2),0)", "i128"),
        ("x: Vector<u16>\nprint sum(x+i for (i,x) in x)", "ez:"),
        ("x: Vector<u8>\nprint sum(x for x in x where x)", "ez:"),
        ("x: Vector<bool>\nprint sum(x for x in x)", "ez:"),
        ("x: Vector<char>\nprint product(x for x in x)", "ez:"),
        ("x: Vector<i8>\nprint sum(y for y in x) + i16(1)", "ez:"),
    ):
        r = subprocess.run([job.ezc, "check", job.file("bad.ez", code+"\n")],
                           capture_output=True, text=True, timeout=30)
        assert r.returncode == 1 and error in r.stderr, (code, r.stderr)
    simple = job.file("basic.ez", "d: HashMap<int,string>\nput(d,0,\"ok\")\nprint d[0]\n")
    assert b"ez_key_hash" not in subprocess.check_output([job.ezc, "emit", simple])
    src = job.file("widths.ez", source())
    for mode in ("--debug", "--release"):
        cpp = subprocess.check_output([job.ezc, "emit", src, mode], timeout=40)
        assert cpp.count(b"struct ez_key_hash {") == 1 and b"std::apply(" in cpp
        exe = job.path/"widths.exe"
        subprocess.run([job.cxx, "-std=c++20", "-O0", job.file("widths.cpp", cpp),
                        "-o", exe], check=True, timeout=180)
        for i, (data, expected) in enumerate(tests):
            r = subprocess.run([exe], input=" ".join(map(str, data))+"\n",
                               text=True, capture_output=True, timeout=30)
            if expected is None:
                assert r.returncode == 2 and "integer overflow" in r.stderr, (mode, i, r.stderr)
            else:
                wanted = ["42", "1", "7", "18446744073709551617", "50", *map(str, expected)]
                assert r.returncode == 0 and r.stdout.split() == wanted, (mode, i, r.stderr, r.stdout[:120])
    print("PASS", len(tests), "native cases per profile, 10 integer widths, 8 rejected programs")


if __name__ == "__main__":
    job = Job()
    try:
        verify(job)
    finally:
        job.temp.cleanup()
