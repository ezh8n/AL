"""Independent differential checks of ordered DP, descending rows and modular series."""
from itertools import product
import json
from math import comb
import random
import subprocess

from test_jobs import Job, ROOT

EXTRA = ROOT/"solutions/extra"
SAMPLES = ROOT/"examples/aop"


def read(pid):
    return (EXTRA/str(pid)/"auto.ez").read_text(encoding="utf8")


def knapsack(items, capacity):
    best = 0
    for subset in range(1 << len(items)):
        w = v = 0
        for k,(weight,value) in enumerate(items):
            if subset >> k & 1:
                w += weight
                v += value
        if w <= capacity:
            best = max(best, v)
    return best


def packed(items, capacity):
    return str(len(items))+" "+str(capacity)+"\n"+"".join(f"{w} {v}\n" for w,v in items)


def tilings(n):
    # k pairs of horizontal tiles occupy 2k columns, mixed with n-2k vertical ones.
    return sum(comb(n-k,k) for k in range(n//2+1))%10007


def series(n):
    a, b = 2, 3
    for _ in range(n):
        a, b = b, (2*b + 3*a)%1000000007
    return a


def combine(s, name, methods):
    head, body = s.strip().split("dp ",1)
    return head + "".join("dp "+body.replace(name, name+str(i)).replace("using auto", "using "+m)+"\n"
                          for i,m in enumerate(methods))


def main(j):
    a, b = read(12865), read(11726)

    def decisions(s, *flags):
        src = j.file("plans.ez",s)
        raw = subprocess.check_output([j.ezc, "check", src, "--explain", *flags],timeout=30)
        rows = json.loads(raw)["dp"]
        assert rows and all(r["reason"] for r in rows)
        return [r["selected"] for r in rows]

    for pid, s, fast in ((12865,a,"descending"), (11726,b,"matrix_power")):
        for m in ("reference","rolling",fast,"auto"):
            variant = s.replace("using auto","using "+m)
            assert variant == (EXTRA/str(pid)/(m+".ez")).read_text(encoding="utf8")
            assert decisions(variant) == [fast if m == "auto" else m]
            assert decisions(variant, "--strategy","reference") == ["reference"]
        assert decisions(s.replace(" using auto","")) == ["reference"]
        for use in ("print sum(STATE)", "if false:\n    print STATE[OLD]",
                    "observe history, 0, STATE[OLD]", "contract history, STATE[OLD] == 0"):
            use = use.replace("STATE","best" if pid==12865 else "tiles").replace(
                "OLD","0,0" if pid==12865 else "0")
            assert decisions(s+"\n"+use) == ["reference"]
        assert decisions(s.replace("dp ", "n += 0\ndp ")) == ["reference"]

    # Only the exact checked shape may reorder the columns.
    for bad in (a.replace("0..=100000","-1..=100000"),
                a.replace("0..=100000","0..=9223372036854775807"),
                a.replace("dp best", "item[0,0] = 1\ndp best"),
                a.replace("j-item[i-1,0]", "j-item[i-1,1]"),
                a.replace("item: int[n,2]", "item: int[n,1]"),
                a.replace("j >= ", "j > "), a.replace("max(", "min("),
                a.replace("print best[n,capacity]","print best[n,capacity+1]")):
        assert decisions(bad) == ["rolling"], bad
        assert decisions(bad.replace("using auto","using descending")) == ["reference"]
    for bad in (b.replace("1, 1", "1, 10007"), b.replace("%10007","%2147483648"),
                b.replace("+tiles","-tiles"), b.replace("tiles[i-2]","tiles[i-1]")):
        assert decisions(bad) == ["rolling"], bad
        assert decisions(bad.replace("using auto","using matrix_power")) == ["reference"]
    for invalid in (b.replace("i-2","i"), b.replace("i-2","i-3"), b.replace("i-1","i+1"),
                    b.replace("1, 1","tiles[i-1], 1"), b.replace("1, 1","1, true"),
                    b.replace("1, 1","1"), b.replace("tiles[i-2]","sum(tiles)"),
                    b.replace("tiles[i:","i[i:"), b.replace("using auto","using magic")):
        r = subprocess.run([j.ezc,"check",j.file("bad.ez",invalid)],capture_output=True,timeout=10)
        assert r.returncode and b"ez:3:" in r.stderr, (invalid,r.stderr)

    def build(s, tag, mode="release"):
        src = j.file(tag+".ez",s)
        exe = j.path/(tag+".exe")
        j.invoke("OK","build",src,"--"+mode,"--opt","-o",exe)
        return exe

    def verify(exe, text, answer, times=1):
        out = subprocess.check_output([exe],input=text.encode(),timeout=60)
        assert out.split() == [str(answer).encode()]*times, (exe.name,text[:100],answer,out[:120])

    # Member slot 3 is not the input symbol with ID 3. A rejected take
    # must not speculatively read a value from the empty nested vector.
    member = """problem:
    n: int in 1..=10
    cap: int in 0..=10
    item: int[n]
    each(item) in 0..=1000
struct Box<T>:
    x: int
    y: int
    z: int
    values: T
b = Box(0,0,0,Vector[int]())
dp d[i: n+1, j: cap+1] = 0 then when(j >= item[i-1], max(d[i-1,j], d[i-1,j-item[i-1]] + b.values[i-1]), d[i-1,j]) using descending
print d[n,cap]
"""
    assert decisions(member) == ["reference"]
    verify(build(member,"member"), "1 1 2", 0)
    assert decisions(member.replace("using descending","using auto")) == ["rolling"]
    verify(build(member.replace("using descending","using auto"),"member_rolling"), "1 1 2", 0)

    # Both source files keep their BOJ bounds. The test copy includes empty cases.
    table = combine(a.replace("in 1..=", "in 0..="), "best", ("reference","rolling","descending","auto"))
    line = combine(b.replace("in 1..=", "in 0..="), "tiles", ("reference","rolling","matrix_power","auto"))
    assert decisions(table) == ["reference","rolling","descending","descending"]
    assert decisions(line) == ["reference","rolling","matrix_power","matrix_power"]
    rng = random.Random(1286511726)
    cases = [("4 7\n6 13\n4 8\n3 6\n5 12\n",14), ("1 4\n2 3\n",3),
             (packed([(0,7),(0,3),(2,6)],0),10)]
    alphabet = ((0,1),(1,0),(2,3))
    for size in range(4):
        for items in product(alphabet, repeat=size):
            for cap in range(4):
                cases.append((packed(items,cap),knapsack(items,cap)))
    for _ in range(64):
        items = [(rng.randint(1,16),rng.randint(0,1000)) for _ in range(rng.randint(1,10))]
        cap = rng.randint(1,50)
        cases.append((packed(items,cap),knapsack(items,cap)))
    for mode in ("release","debug"):
        exe = build(table, "table-"+mode, mode)
        for raw, want in cases:
            verify(exe,raw,want,4)
        if mode == "release":
            verify(exe,packed([(1000,1000)]*100,100000),100000,4)
        exe = build(line, "line-"+mode, mode)
        for n in [*range(30),1000,999]+[rng.randint(1,1000) for _ in range(32)]:
            verify(exe,str(n)+"\n",tilings(n),4)

    for sample, answer in (("backpack",11),("series",33)):
        s = (SAMPLES/(sample+".ez")).read_text(encoding="utf8")
        assert decisions(s) == ["descending" if sample=="backpack" else "matrix_power"]
        exe = build(s,sample)
        verify(exe,(SAMPLES/(sample+".in")).read_text(),answer)
        if sample=="series":
            for n in [0,1,2,16,999,20000]:
                verify(exe,f"{n}\n",series(n))

    # ProblemSpec assignment or a hidden view invalidates the value bound.
    two = (SAMPLES/"backpack.ez").read_text(encoding="utf8")
    alias = two.replace("dp d", "fn change(v: mut int[]) -> void:\n    v[0] = -1\nchange(weight)\ndp d")
    assert decisions(alias) == ["reference"]
    # Ordered overflow diagnostics and lazy seed evaluation survive compaction.
    for method in ("rolling","reference"):
        txt = """problem:
    n: int in 0..=4
dp z[i: n+1] = 9223372036854775807, 1 then z[i-1]+z[i-2] using METHOD
print z[n]
""".replace("METHOD",method)
        exe = build(txt,method)
        verify(exe,"0\n",2**63-1)
        r = subprocess.run([exe],input=b"2\n",capture_output=True,timeout=10)
        assert r.returncode and b"line 3" in r.stderr and b"arithmetic" in r.stderr
        exe = build("dp z[i: 1] = 7, 1/0 then z[i-1]+z[i-2] using "+method+"\nprint z[0]\n","seed"+method)
        verify(exe,"",7)

    # The optimized debug trace exposes only requested logical results.
    for text, raw, name, expected in [(a,b"1 4\n2 3\n","best[n,capacity]",3),(b,b"9\n","tiles[n]",55)]:
        src = j.file("trace.ez",text+"\nobserve final_state, n, "+name+"\n")
        report = j.invoke("OK","trace",src,data=raw)
        assert [e["after"] for e in report["trace"]["events"] if e["kind"]=="observe"] == [expected]
    print(f"PASS: {len(cases)} item cases x 4 plans x 2 profiles, maximum, 128 series inputs x 4 plans, "
          "diagnostics, liveness, aliases, independent expected values and traces")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
