"""M15 dependency proofs, rejections, runtime validation and independent result oracles."""
from functools import cache
from itertools import permutations, product
import json
import random
import subprocess

from test_jobs import Job, ROOT

HERE = ROOT / "examples/m15"
PLANS = {"critical_path": "topological", "subtrees": "topological",
         "adjacent_merge": "packed", "assignment": "set_bits"}
SEED = 151210


def line(values):
    return " ".join(map(str, values)) + "\n"


def edge_case(n, edges, duration):
    # Enumerate paths ending at v recursively, independently of queue scheduling.
    @cache
    def finish(v):
        starts = [0] + [finish(u) + lag for u, w, lag in edges if w == v]
        return duration[v] + max(starts)
    raw = line((n, len(edges))) + line(duration) + "".join(line(col) for col in zip(*edges))
    return raw, [finish(i) for i in range(n)]


def graphs(rng):
    yield edge_case(0, [], [])
    yield edge_case(4, [(3, 2, -2), (3, 2, 6), (2, 1, 0)], [1, 4, 0, 9])
    for bits in product([0, 1], repeat=6):
        order = [2, 0, 3, 1]
        pairs = [(v, w, -1) for i, v in enumerate(order) for w in order[i+1:]]
        yield edge_case(4, [e for e, take in zip(pairs, bits) if take], [2, 6, 1, 3])
    for _ in range(40):
        n = rng.randint(1, 13)
        order = rng.sample(range(n), n)
        pairs = [(order[i], order[j]) for i in range(n) for j in range(i+1, n)]
        edges = [(*rng.choice(pairs), rng.randint(-6, 8)) for _ in range(rng.randint(0, 3*n))] if pairs else []
        yield edge_case(n, edges, [rng.randrange(10) for _ in range(n)])


def trees(rng):
    for n in range(1, 35):
        order = rng.sample(range(n), n)
        edges = [(order[i], order[rng.randrange(i)]) for i in range(1, n)]
        rng.shuffle(edges)
        # Each node contributes once to each of its ancestors.
        parent, sizes = dict(edges), [0]*n
        for v in range(n):
            while True:
                sizes[v] += 1
                if v not in parent:
                    break
                v = parent[v]
        yield line([n]) + "".join(line(col) for col in zip(*edges)), sizes


def intervals(rng):
    # Enumerate sequences of adjacent merges, independently of a split recurrence.
    @cache
    def best(a):
        if len(a) == 1:
            return 0
        pairs = [(i, x + y) for i, (x, y) in enumerate(zip(a, a[1:]))]
        return min(cost + best(a[:i] + (cost,) + a[i+2:]) for i, cost in pairs)
    sizes = [a for n in range(1, 6) for a in product([0, 7], repeat=n)]
    sizes += [tuple(rng.randint(0, 10000) for _ in range(rng.randint(1, 8))) for _ in range(28)]
    for a in sizes:
        yield line([len(a)]) + line(a), [best(a)]


def assignments(rng):
    for n in [0, 1, 2, 7, 8] + [rng.randint(1, 6) for _ in range(26)]:
        price = [[rng.randint(-99, 99) for _ in range(n)] for _ in range(n)]
        best = min(sum(row[k] for row, k in zip(price, p)) for p in permutations(range(n)))
        yield line([n]) + "".join(map(line, price)), [best]


def main(j):
    def source(name):
        return (HERE/(name+".ez")).read_text(encoding="utf8")

    def decision(text, *more):
        path = j.file("plan.ez", text)
        out = subprocess.check_output([j.ezc, "check", path, "--explain", *more], timeout=20)
        rows = json.loads(out)["dp"]
        assert all(x["reason"] for x in rows)
        return [x["selected"] for x in rows]

    for name, optimized in PLANS.items():
        text = source(name).replace("using topological", "using auto")
        for strategy in ("auto", "reference", optimized):
            variant = text.replace("using auto", "using " + strategy)
            assert decision(variant) == [optimized if strategy == "auto" else strategy]
            assert decision(variant, "--strategy", "reference") == ["reference"]
        for other in ("rolling", "tails", "descending", "matrix_power"):
            assert decision(text.replace("using auto", "using " + other)) == ["reference"]
        assert decision(text.replace(" using auto", "")) == ["reference"]

    dag, tree, merge, mask = map(source, PLANS)
    for rejected in (
        dag.replace("finish[u]", "finish[v]"), dag.replace("finish[u]", "finish[e]"),
        dag.replace("finish[u]", "sum(finish)"), dag.replace("duration[v] then", "finish[u] then"),
        dag.replace("duration[v] then", "finish[v] then"),
        dag.replace("duration[v] then", "lag[e] then"), dag.replace("via e)", "via u)"),
        dag.replace("src: int[m]", "src: int[m,1]"), dag.replace("dag(src,dst)", "dag(src,1)"),
        dag.replace("via dag", "via cyclic"), tree.replace("size[u]", "size[u+1]"),
        "fn read_v(a: int[], x: int) -> int:\n    return a[x]\n" + dag.replace("finish[u]", "read_v(finish,u)"),
        "fn change(a: mut int[]) -> int:\n    a[0] = 1\n    return 0\n" + dag.replace("lag[e]", "change(src)"),
        merge.replace("cost[l,k]", "cost[l,r]"), merge.replace("cost[k+1,r]", "cost[k,r]"),
        merge.replace("= 0 then", "= cost[l,l] then"), merge.replace("cost[l,k]", "sum(cost)"),
        merge.replace("cost[l,k]", "cost[l,k+1]"), merge.replace("where k", "where l"),
        mask.replace("mask-shl(1,k)", "mask"), mask.replace("mask-shl(1,k)", "mask-shl(1,0)"),
        mask.replace("mask-shl(1,k)", "mask+shl(1,k)"), mask.replace("mask-shl(1,k)", "mask-k"),
        mask.replace("= 0 then", "= cost[0] then"), mask.replace("= 0 then", "= k then"),
    ):
        result = subprocess.run([j.ezc, "check", j.file("bad.ez", rejected)], capture_output=True, timeout=20)
        assert result.returncode and b"ez:" in result.stderr, (rejected, result.stderr)

    for variant in (
        merge.replace("1..=500", "0..=500"), merge.replace("1..=500", "1..=2000000000"),
        merge.replace("dp cost", "n += 0\ndp cost"), merge.replace("cost[0,n-1]", "cost[1,n-1]"),
        merge + "if false:\n    print cost[1,0]\n", merge + "print sum(cost)\n",
        merge + "observe history, 0, cost[0,0]\n", merge + "contract check, cost[0,0] == 0\n",
        merge + "if n > 1:\n    n -= 1\n    print cost[0,n-1]\n",
        merge + "for n2 in 0..<n:\n    print cost[0,n2-1]\n",
    ):
        assert decision(variant) == ["reference"], variant


    interpreter = j.path / "interpreter.exe"
    subprocess.run([j.cxx, "-std=c++20", "-O0", ROOT / "tests/reference.cpp", "-o", interpreter],
                   timeout=240, check=True)

    def build(text, name, mode):
        path = j.file(name+".ez", text)
        output = j.path / (name+".exe")
        j.invoke("OK", "build", path, "-o", output, mode, "--opt")
        return [[output], [interpreter, path, mode]]

    def evaluate(cmd, raw, want):
        run = subprocess.run(cmd, input=raw.encode(), capture_output=True, timeout=15)
        assert run.returncode == 0 and list(map(int, run.stdout.split())) == want, (
            cmd, raw, run.returncode, want, run.stdout[:300], run.stderr[:300])

    def reject(cmd, raw, *words):
        run = subprocess.run(cmd, input=raw.encode(), capture_output=True, timeout=15)
        assert run.returncode == 2 and not run.stdout and any(w.encode() in run.stderr for w in words), (
            cmd, raw, run.returncode, run.stdout[:300], run.stderr[:300])

    rng = random.Random(SEED)
    sets = [list(gen(rng)) for gen in (graphs, trees, intervals, assignments)]
    for mode in ("--debug", "--release"):
        for (name, policy), cases in zip(PLANS.items(), sets):
            text = source(name).replace("using topological", "using auto")
            for plan in ("auto", "reference"):
                variant = text.replace("using auto", "using " + plan)
                for cmd in build(variant, name+plan, mode):
                    for raw, want in cases:
                        evaluate(cmd, raw, want)
                    if name == "critical_path":
                        # Even a cycle in a disconnected component invalidates the plan.
                        reject(cmd, "3 2 1 1 1 1 2 2 1 0 0", "cyclic DP dependency")
                        reject(cmd, "1 1 7 0 0 9", "cyclic DP dependency")
                        reject(cmd, "2 1 1 1 -1 0 1", "endpoint out of bounds")
                        reject(cmd, "2 1 1 1 1 2 1", "endpoint out of bounds")
                    elif name == "subtrees":
                        reject(cmd, "3 1 1 2 0", "multiple parents")
                        reject(cmd, "3 1 2 2 1", "cyclic DP dependency")

    # Validate ordering, shape checks and base cases separately from ProblemSpec.
    # A reversed incoming chain can suppress the overflow of MAX + 1 - 1.
    probes = """read kind: int
if kind == 1:
    read n: int
    read src: int[3]
    read dst: int[3]
    read delta: int[3]
    dp g[v: n via dag(src,dst)] = 0 then sum(delta[e] where u via e) using auto
    print g[1]
if kind == 2:
    read n: int
    read m: int
    read lo_index: int
    a: int[lo_index..<lo_index] = 0
    b: int[m] = 0
    dp f[v: n via dag(a,b)] = 0 then min(f[u] where u via e) using auto
    print len(f)
if kind == 3:
    read n: int
    a: int[0] = 0
    dp f[v: n via tree(a,a)] = 1 then sum(f[u] where u via e) using auto
    print len(f)
if kind == 4:
    read n: int
    dp f[s: n via subsets] = s+2 then max(f[s-shl(1,k)]+k where k) using auto
    print f[shl(1,n)-1]
if kind == 5:
    read n: int
    dp f[l,r: interval(n)] = l+r then sum(f[l,k]+f[k+1,r] where k) using auto
    print f[0,n-1], f[n-1,0]
if kind == 6:
    read a: int[2]
    read b: int[2]
    dp f[v: 3 via dag(a,b)] = 1/0 then max(f[u] where u via e) using auto
    print f[2]
if kind == 7:
    dp f[l,r: interval(3)] = l+r then max(f[l,k]+f[k+1,r]+k where k) using auto
    print f[0,2]
if kind == 8:
    read p: int
    dp f[s: 2 via subsets] = p then sum(f[s-shl(1,k)] where k) using auto
    print f[3]
if kind == 9:
    read p: int
    dp f[l,r: interval(2)] = p then min(f[l,k]+f[k+1,r] where k) using auto
    print f[0,1]
if kind == 10:
    read a: int[2]
    read b: int[2]
    dp f[v: 3 via dag(a,b)] = 10-v then min(f[u]-3 where u via e) using auto
    print f[0], f[1], f[2]
"""
    assert decision(probes) == ["topological"]*3 + ["set_bits", "reference", "topological",
                                                      "packed", "set_bits", "packed", "topological"]
    for plan in ("auto", "reference"):
        for mode in ("--debug", "--release"):
            for cmd in build(probes.replace("using auto", "using "+plan), "probes", mode):
                huge = (1 << 63) - 1
                reject(cmd, f"1 2 0 0 0 1 1 1 {huge} 1 -1", "overflow", "invalid arithmetic")
                evaluate(cmd, f"1 2 0 0 0 1 1 1 {huge} -1 1", [huge])
                reject(cmd, "2 -1 0 0", "negative DP vertex count")
                reject(cmd, "2 1 0 1", "zero based")
                reject(cmd, "2 1 1 0", "lengths differ")
                reject(cmd, "3 0", "n-1 edges")
                reject(cmd, "3 2", "n-1 edges")
                evaluate(cmd, "3 1", [1])
                reject(cmd, "4 -1", "subset width")
                reject(cmd, "4 60", "subset width")
                evaluate(cmd, "4 4", [8])
                reject(cmd, "5 -1", "negative DP interval size")
                evaluate(cmd, "5 3", [12, 0])
                reject(cmd, "6 1 2 2 1", "cyclic DP dependency")
                evaluate(cmd, "7", [7])
                reject(cmd, f"8 {huge}", "overflow", "invalid arithmetic")
                reject(cmd, f"9 {huge}", "overflow", "invalid arithmetic")
                evaluate(cmd, "10 2 1 1 0", [2, 5, 8])

    trace = j.file("trace.ez", merge + "observe merged, 0, cost[0,n-1]\n")
    report = j.invoke("OK", "trace", trace, data=(HERE/"adjacent_merge.in").read_bytes())
    assert [x["after"] for x in report["trace"]["events"] if x["kind"] == "observe"] == [300]
    print("PASS:", dict(zip(PLANS, map(len, sets))),
          "x 2 plans x 2 profiles x native & IR, invalid dependencies, shape, ordering, overflow, trace")


if __name__ == "__main__":
    main(Job())
