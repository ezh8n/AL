"""Checked operation trees, selected plans and Direct vs independent point updates."""
import json
from pathlib import Path
import random
import shutil
import subprocess
from test_jobs import Job, ROOT

EXAMPLES = ROOT / "examples/bodies"
RANGE = (EXAMPLES / "range.ez").read_text()
ENERGY = (EXAMPLES / "energy.ez").read_text()
LOW, HIGH = -(1 << 63), (1 << 63)-1
SOURCE = RANGE.split("read n,")[0] + ENERGY.split("read samples:")[0] + """
algorithm Explicit:
    state row: int[] wrapping
    operation add(begin, end, delta):
        forall t in begin..<end:
            row[t] = delta + row[t]
    operation query(begin, end):
        return sum(row[t] for t in begin..<end)

strategy Levels for Explicit:
    implement using LazySegmentTree

algorithm Rewritten:
    state row: int[] wrapping
    operation add(begin, end, delta):
        forall t in begin..<end:
            row[t] = row[t] * delta + t
    operation sum(begin, end):
        return sum(row[begin..<end]) + max(row[begin..<end]) - min(row[begin..<end])

algorithm Points:
    state a: int[] wrapping
    operation change(i, value):
        a[i] = value
    operation fold(l, r):
        return sum(a[l..<r])

algorithm Marks:
    state a: int[]
    operation mark(i, value):
        a[i] = value
    operation lowest(l, r):
        return min(a[l..<r])

algorithm Frozen:
    state a: int[]
    operation least(l, r):
        return min(a[l..<r])

algorithm Totals:
    state a: int[] wrapping
    operation volume(l, r):
        return sum(a[l..<r])

algorithm PointRead:
    state a: int[] wrapping
    operation grow(l, r, delta):
        forall pos in l..<r:
            a[pos] += delta
    operation at(i):
        return a[i]

algorithm Checked:
    state a: int[]
    operation add(l, r, value):
        forall pos in l..<r:
            a[pos] += value
    operation query(l, r):
        return sum(a[l..<r])

algorithm Custom:
    state a: int[]
    operation set(pos, value):
        a[pos] = max(-8, min(8, a[pos] % 17 + value/3))
    operation writeback(pos):
        return -a[pos]*2 + pos

algorithm Extremes:
    state a: int[]
    operation high(l, r):
        return max(-a[i] for i in l..<r)

algorithm Ratio:
    state a: int[] wrapping
    operation scale(l, r, divisor):
        forall k in l..<r:
            a[k] /= divisor
    operation get(i):
        return a[i]

read init: int[-3..<4]
collection a = Balances(init) using auto
collection b = Explicit(init) using Levels
collection c = Rewritten(init) using auto
collection d = Points(init) using auto
collection e = Marks(init) using auto
collection f = Frozen(init) using auto
collection g = Totals(init) using auto
collection h = PointRead(init) using auto
collection j = Custom(init) using auto
collection q = Checked(init) using auto
collection z = Extremes(init) using auto
collection divs = Ratio(init) using auto
read part: int
if part == 0:
    repeat 10000:
        read l, r, k, x: int
        credit(a,l,r,x)
        add(b,l,r,x)
        add(c,l,r,x)
        change(d,k,x)
        mark(e,k,x)
        grow(h,l,r,x)
        set(j,k,x)
        print subtotal(a,l,r), query(b,l,r), at(h,k), fold(d,l,r), volume(g,l,r), writeback(j,k)
        if l < r:
            print sum(c,l,r), lowest(e,l,r), least(f,l,r)
if part == 1:
    credit(a,2,1,1)
if part == 2:
    print query(b,-4,3)
if part == 3:
    add(c,-1,5,1)
if part == 4:
    print high(z,1,1)
if part == 5:
    print least(f,-2,-2)
if part == 6:
    print writeback(j,4)
if part == 7:
    add(q,-3,-2,1)
if part == 8:
    print query(q,-3,0)
if part == 9:
    scale(divs,-2,-1,0)
if part == 10:
    scale(divs,-1,0,-1)
if part == 11:
    scale(divs,0,0,0)
    scale(divs,0,2,-3)
    print get(divs,0), high(z,0,2)
arr: int[-2..<-2] = 0
collection empty = Balances(arr) using auto
if part == 12:
    credit(empty,-2,-2,-9223372036854775808)
    print subtotal(empty,-2,-2)
"""
SHAPES = ["TwoFenwick", "LazySegmentTree", "Direct", "Fenwick", "SegmentTree", "SparseTable",
          "PrefixSum", "Fenwick", "Direct", "Direct", "Direct", "Direct", "TwoFenwick"]


def wrap(value):
    return (value - LOW) % (1 << 64) + LOW


def truncated(a, b):
    return abs(a)//abs(b) * (-1 if (a<0) != (b<0) else 1)


START = [HIGH, 1, LOW, -11, 9, 0, 7]
INIT = " ".join(map(str, START)) + "\n"


def workload():
    rng = random.Random(417957)
    values, changed, custom, points = [START.copy() for _ in range(4)]
    expected, rows = [], [INIT, "0\n"]
    for step in range(10000):
        first, last = sorted([rng.randrange(8), rng.randrange(8)])
        index = rng.randrange(7)
        x = rng.choice([LOW, HIGH, -1, 0, 1, rng.randrange(LOW, HIGH+1)])
        rows.append(f"{first-3} {last-3} {index-3} {x}\n")
        for i in range(first, last):
            values[i] = wrap(values[i] + x)
            changed[i] = wrap(changed[i]*x + i-3)
        points[index] = x
        old = custom[index]
        rem = old - truncated(old, 17)*17
        custom[index] = max(-8, min(8, rem + truncated(x, 3)))
        amount = wrap(sum(values[first:last]))
        expected.extend([amount, amount, values[index], wrap(sum(points[first:last])),
                         wrap(sum(START[first:last])), -2*custom[index]+index-3])
        if first < last:
            part = changed[first:last]
            expected.extend([wrap(sum(part)+max(part)-min(part)), min(points[first:last]), min(START[first:last])])
    return "".join(rows), expected


def negative(job):
    bad = [
        ("forall i", "forall a"), ("forall i", "forall x"), ("l, r, x):", "l, l, x):"),
        ("i in l..<r", "i in r..<l"), ("i in l..<r", "i in l..=r"),
        ("a[i] +=", "a[l] +="), ("a[i] +=", "b[i] +="), ("a[i] +=", "a[i+1] +="),
        ("+= x", "= a[i+1]"), ("+= x", "= a[l]"), ("+= x", "+= outer"),
        ("+= x", "+= mutate(x)"), ("+= x", "+= true"), ("+= x", "= 9223372036854775808"),
        ("+= x", "= "+"("*80+"x"+")"*80), ("+= x", "= "+"x+"*150+"x"),
        ("+= x", "+= x\n            a[i] *= 2"), ("+= x", "= sum(a[l..<r])"),
        ("sum(a[l..<r])", "sum(a[l..=r])"), ("sum(a[l..<r])", "sum(a[r..<l])"),
        ("sum(a[l..<r])", "sum(a[j] for j in l..<r) + j"),
        ("sum(a[l..<r])", "sum(sum(a[l..<r]) for j in l..<r)"),
        ("sum(a[l..<r])", "sum(a[j] for l in l..<r)"), ("sum(a[l..<r])", "a[l]"),
        ("operation subtotal", "operation credit"), ("cost space linear", "versions"),
        ("cost space linear", "query sum(l,r)"), ("credit(data,", "credit(data, true,"),
        ("credit(data, l-1", "credit(data, true"), ("credit(data,", "print credit(data,"),
        ("subtotal(data, l-1, r)", "subtotal(data, l-1)"),
    ]
    sources = []
    for a,b in bad:
        assert a in RANGE
        sources.append(RANGE.replace(a,b))
    for old, new in [(" wrapping",""), ("+= x","*= x"), ("+= x","+= x + 0"),
                     ("sum(a[l..<r])","sum(a[j]*a[j] for j in l..<r)")]:
        sources.append(RANGE.replace(old,new).replace("using auto","using TwoFenwick"))
    sources.append(SOURCE.replace("collection h = PointRead(init) using auto",
        "domain labels = -3..<4\nitems: int[labels] = 0\ncollection h = PointRead(items) using auto"))
    for source in sources:
        p = subprocess.run([job.ezc, "check", job.file("bad.ez", source)],
                           capture_output=True, text=True, timeout=15)
        assert p.returncode == 1 and "ez:" in p.stderr, (source[:400],p.stderr)
    return len(sources)


def main(job):
    # compare launches ezc in a temporary working directory.
    if compiler := shutil.which(job.cxx):
        job.cxx = str(Path(compiler).absolute())
    rejected = negative(job)
    path = job.file("bodies.ez", SOURCE)
    choices = json.loads(subprocess.check_output([job.ezc, "plan", path, "--json"]))["algorithms"]
    assert [c["selected"] for c in choices] == SHAPES
    assert choices[0]["update"] == "credit" and choices[1]["query"] == "query"
    for i in (2,8,9,10,11):
        assert [c["name"] for c in choices[i]["candidates"] if c["eligible"]] == ["Direct"]
    direct = [next(k for k in c["candidates"] if k["name"]=="Direct") for c in choices]
    for i, update, query in ((2,"O(N)","O(N)"), (8,"O(1)","O(1)"),
                             (9,"O(N)","O(N)"), (10,"-","O(N)"), (11,"O(N)","O(1)")):
        assert (direct[i]["update"],direct[i]["query"],direct[i]["space"]) == (update,query,"O(N)")
    variants = [
        ("sum(a[l..<r])","sum(a[t] * a[t] for t in l..<r)","O(N)","UPPER_BOUND_TOO_LOOSE"),
        ("sum(a[l..<r])","sum(a[l..<r]) + sum(a[l..<r])","O(N)","UPPER_BOUND_TOO_LOOSE"),
        ("sum(a[l..<r])","r-l","O(1)","PROVEN_WITHIN_BOUND"),
        (" wrapping","","O(N)","UPPER_BOUND_TOO_LOOSE"),
    ]
    for old,new,bound,status in variants:
        p = job.file("cost.ez", RANGE.replace(old,new))
        costs = json.loads(subprocess.check_output([job.ezc, "plan", p, "--json"]))
        assert costs["algorithms"][0]["selected"]=="Direct"
        assert (costs["costs"][1]["derived"],costs["costs"][1]["status"]) == (bound,status)
    assert choices[2]["body"]["update_shape"] == "change"
    assert choices[9]["body"]["arithmetic"] == "checked"
    ref = json.loads(subprocess.check_output([job.ezc,"plan",path,"--strategy","reference","--json"]))
    assert all(i["selected"]=="Direct" for i in ref["algorithms"])
    assert ref["costs"][0]["status"] == "PROVEN_VIOLATION"
    data, expected = workload()
    ir = job.path/"ir.exe"
    subprocess.run([job.cxx, "-std=c++20", ROOT/"tests/reference.cpp", "-o", ir], check=True, timeout=240)

    def check(cmd):
        p = subprocess.run(cmd, input=data, text=True, capture_output=True, timeout=90)
        assert p.returncode == 0 and list(map(int, p.stdout.split())) == expected, (cmd,p.stderr,p.stdout[:200])
        for i, reason in enumerate(("invalid collection range", "invalid collection range",
                                    "invalid collection range", "empty maximum", "empty minimum",
                                    "collection index out of bounds", "integer overflow", "integer overflow",
                                    "zero", "integer overflow", "3 11", "0"), 1):
            result = subprocess.run(cmd, input=INIT+str(i)+"\n", text=True, capture_output=True, timeout=10)
            if i<=10:
                assert result.returncode==2 and reason in result.stderr, (cmd,i,result)
            else:
                assert result.returncode==0 and result.stdout.strip()==reason, (cmd,i,result)

    for mode in ("--release", "--debug"):
        check([ir, path, mode])
        for flags in (["--opt"], ["--strategy", "reference"]):
            generated = subprocess.check_output([job.ezc, "emit", path, mode, *flags], timeout=30)
            assert (b"// TwoFenwick" in generated) == ("--opt" in flags)
            assert b"credit(" not in generated and b"writeback(" not in generated
            cpp, exe = job.file("native.cpp",generated), job.path/"native.exe"
            subprocess.run([job.cxx, "-std=c++20", "-O2", cpp, "-o", exe], check=True, timeout=180)
            check([exe])
    for source, raw, answer in [(RANGE,b"3 1 1\n1 2 3\n1 1 2 7\n2 1 3\n","20"), (ENERGY,b"1 2 3\n","26")]:
        report = job.invoke("AC", "compare", job.file("examples.ez", source), data=raw)
        for k in ("reference","selected"):
            assert report[k]["stdout"].strip() == answer
    print(f"PASS operation bodies: {rejected} negatives, {len(SHAPES)} plans, 10000 steps, "
          f"{len(expected)} results and 10 faults per run, Direct/selected/IR, {job.cxx}")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
