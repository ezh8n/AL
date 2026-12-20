"""Independent small oracles for the same polymorphic traversal engine.

--limits exercises the larger generated cases. --bench additionally compares
one solution and handwritten C++20 on Linux. Nothing is submitted or downloaded.
"""
import argparse
import collections
import functools
import heapq
import itertools
import random
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDS = (1260, 2178, 2206, 14442, 16933, 1194, 7576, 13549, 1753)
SOURCES = {i: ROOT / "solutions" / "extra" / str(i) / "traversal.ez" for i in IDS}

# Same signed 64-bit storage, heap tiebreak and adjacency order as the ez path.
MANUAL = r"""
#include <cstdio>
#include <iostream>
#include <queue>
#include <utility>
#include <vector>
using I = long long;
using P = std::pair<I,I>;
I read_unsigned() {
    auto *p = std::cin.rdbuf();
    int c = p->sbumpc();
    while (c >= 0 && c <= 32) c = p->sbumpc();
    I n = 0;
    while ('0' <= c && c <= '9') {
        n = n*10 + (c-'0');
        c = p->sbumpc();
    }
    return n;
}
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n=read_unsigned(), m=read_unsigned(), s=read_unsigned();
    std::vector<std::vector<P>> g(n+1);
    while (m--) {
        I a=read_unsigned(), b=read_unsigned(), w=read_unsigned();
        g[a].emplace_back(b,w);
    }
    std::priority_queue<P> q;
    std::vector<I> d(n+1,-1);
    d[s] = 0;
    q.emplace(0,s);
    while (!q.empty()) {
        auto [neg,u] = q.top();
        q.pop();
        if (-neg != d[u]) continue;
        for (auto [v,w] : g[u]) {
            if (d[v] < 0 || d[v] > d[u]+w) {
                d[v] = d[u]+w;
                q.emplace(-d[v],v);
            }
        }
    }
    for (I i=1; i<=n; ++i)
        if (d[i] < 0) std::cout << "INF\n";
        else std::cout << d[i] << '\n';
}
"""


def compile_cpp(cxx, path, exe):
    begin = time.perf_counter()
    subprocess.run([cxx, "-std=c++20", "-O2", path, "-o", exe], check=True, timeout=150)
    return round(1000 * (time.perf_counter() - begin), 2)


def build(args, wd, src, name, debug=False):
    cpp = wd / f"{name}.cpp"
    exe = wd / f"{name}.exe"
    begin = time.perf_counter()
    if src:
        flags = ["--debug"] if debug else ["--release", "--opt"]
        generated = subprocess.check_output([args.ezc, "emit", src, *flags], timeout=60)
        assert b"std::function<" not in generated and b"virtual " not in generated
        cpp.write_bytes(generated)
    else:
        cpp.write_bytes(MANUAL.encode())
    emission = round(1000 * (time.perf_counter() - begin), 2)
    compilation = compile_cpp(args.cxx, cpp, exe)
    print(f"{name}: cpp={cpp.stat().st_size} exe={exe.stat().st_size} "
          f"emit_ms={emission if src else '-'} compile_ms={compilation}", flush=True)
    return exe


def large_graph():
    # Reachability guaranteed by the directed chain. The oracle iterates a set of
    # tentative distances with a min-heap; small cases use Floyd-Warshall.
    rng = random.Random(1753)
    n, m = 20000, 300000
    g = [[] for _ in range(n)]
    lines = [f"{n} {m}\n1\n"]
    for i in range(m):
        if i < n-1:
            u, v = i, i+1
        else:
            u = rng.randrange(n)
            v = (u+rng.randrange(1, n)) % n
        w = rng.randint(1, 10)
        g[u].append((v, w))
        lines.append(f"{u+1} {v+1} {w}\n")
    dist = [10**9] * n
    dist[0] = 0
    heap = [(0, 0)]
    while heap:
        d, u = heapq.heappop(heap)
        if dist[u] == d:
            for v, w in g[u]:
                if d+w < dist[v]:
                    dist[v] = d+w
                    heapq.heappush(heap, (d+w, v))
    return "".join(lines), "\n".join(map(str, dist)) + "\n"


def benchmark(args, wd, exe):
    assert sys.platform.startswith("linux"), "wait4 RSS measurement requires Linux"
    cc = build(args, wd, None, "manual")
    measure = wd / "measure"
    compile_cpp(args.cxx, ROOT / "benchmarks" / "measure.cpp", measure)
    raw, want = large_graph()
    inp = wd / "graph.in"
    inp.write_bytes(raw.encode())
    samples = {cc: [], exe: []}
    for i in range(10):
        for program in ([cc, exe] if i % 2 == 0 else [exe, cc]):
            with inp.open("rb") as stream:
                proc = subprocess.run([measure, program], stdin=stream, capture_output=True,
                                      check=True, timeout=60)
            assert proc.stdout == want.encode(), (i, program, proc.stdout[:100])
            ns, user, kernel, rss = map(int, proc.stderr.split())
            if i >= 2:
                samples[program].append((ns / 1e6, rss / 1024))
    for program, rows in samples.items():
        wall = [t for t, _ in rows]
        middle = statistics.median(wall)
        mad = statistics.median(abs(t - middle) for t in wall)
        print(program.name, f"wall_ms={middle:.3f} mad_ms={mad:.3f}",
              f"peak_KiB={max(k for _, k in rows):.0f}", rows, flush=True)


def order(n, edges, start):
    graph = [set() for _ in range(n+1)]
    for u, v in edges:
        graph[u].add(v)
        graph[v].add(u)
    dfs, seen = [], set()

    def visit(u):
        dfs.append(u)
        seen.add(u)
        for v in sorted(graph[u] - seen):
            if v not in seen:
                visit(v)

    visit(start)
    queue = collections.deque([start])
    bfs = [start]
    seen = {start}
    while queue:
        for v in sorted(graph[queue.popleft()] - seen):
            queue.append(v)
            bfs.append(v)
            seen.add(v)
    return lines([n, len(edges), start], *edges), lines(dfs, bfs)


def lines(*rows):
    return "".join(" ".join(map(str, row)) + "\n" for row in rows)


def adjacent(r, c, n, m):
    for y, x in ((r+1, c), (r-1, c), (r, c-1), (r, c+1)):
        if 0 <= y < n and 0 <= x < m:
            yield y, x


def maze(pid, rows, limit):
    # Unpadded cells, layers of sets, remaining budget. Walls encoded as '1'.
    n, m = len(rows), len(rows[0])
    waiting = pid == 16933
    header = [n, m] + ([limit] if pid in (14442, 16933) else [])
    cells = "\n".join(rows)
    if pid == 2178:
        cells = cells.translate(str.maketrans("01", "10"))
    raw = lines(header) + cells + "\n"
    layer = {(0, 0, limit)}
    past = [set(), set()]
    distance = 1
    while layer:
        past[distance % 2 if waiting else 0].update(layer)
        later = set()
        for r, c, left in layer:
            if (r, c) == (n-1, m-1):
                return raw, str(distance)
            if waiting:
                later.add((r, c, left))
            for y, x in adjacent(r, c, n, m):
                if rows[y][x] == "0":
                    later.add((y, x, left))
                elif left and (not waiting or distance % 2):
                    later.add((y, x, left-1))
        distance += 1
        layer = later - past[distance % 2 if waiting else 0]
    return raw, "-1"


def escape(rows):
    n, m = len(rows), len(rows[0])
    raw = lines([n, m]) + "\n".join(rows) + "\n"
    r, c = next((i, s.index("0")) for i, s in enumerate(rows) if "0" in s)
    q, seen = collections.deque([(r, c, frozenset(), 0)]), set()
    while q:
        r, c, keys, d = q.popleft()
        if rows[r][c] == "1":
            return raw, str(d)
        if (r, c, keys) in seen:
            continue
        seen.add((r, c, keys))
        for y, x in adjacent(r, c, n, m):
            tile = rows[y][x]
            if tile == "#" or (tile.isupper() and tile.lower() not in keys):
                continue
            q.append((y, x, keys.union(tile) if tile.islower() else keys, d+1))
    return raw, "-1"


def tomatoes(rows):
    n, m = len(rows), len(rows[0])
    unripe = {(i, j) for i in range(n) for j in range(m) if rows[i][j] == 0}
    days = 0
    raw = lines([m, n], *rows)
    while unripe:
        ripe = {(r, c) for r, c in unripe
                if any(rows[y][x] != -1 and (y, x) not in unripe
                       for y, x in adjacent(r, c, n, m))}
        if not ripe:
            return raw, "-1"
        unripe -= ripe
        days += 1
    return raw, str(days)


def teleport(start, target):
    # Consider no doubling, or work backwards to the closest even endpoint(s).
    @functools.lru_cache(None)
    def solve(t):
        if t <= start:
            return start-t
        if t == 1:
            return 1
        if t % 2:
            return min(t-start, 1+solve(t//2), 1+solve((t+1)//2))
        return min(t-start, solve(t//2))

    return lines([start, target]), str(solve(target))


def paths(n, edges, start):
    inf = 10**9
    d = [[inf if i != j else 0 for j in range(n)] for i in range(n)]
    for u, v, w in edges:
        d[u-1][v-1] = min(d[u-1][v-1], w)
    for k, i, j in itertools.product(range(n), repeat=3):
        d[i][j] = min(d[i][j], d[i][k]+d[k][j])
    return lines([n, len(edges)], [start], *edges), "\n".join(
        "INF" if x == inf else str(x) for x in d[start-1])


def small(pid):
    rng = random.Random(100000+pid)
    if pid == 1260:
        yield order(5, [(1, 2), (1, 2), (1, 3), (2, 4), (4, 3)], 1)
        for mask in range(1, 64):
            yield order(4, [e for j, e in enumerate(itertools.combinations(range(1, 5), 2))
                            if mask & 1 << j], 1)
        for _ in range(25):
            n = rng.randint(2, 15)
            edges = [rng.sample(range(1, n+1), 2) for _ in range(rng.randint(1, 40))]
            yield order(n, edges, rng.randint(1, n))
    elif pid in (2178, 2206, 14442, 16933):
        budgets = {2178: (0,), 2206: (1,), 14442: (1, 2, 3), 16933: (1, 2, 3)}[pid]
        for k in budgets:
            for board in (["0"], ["0010"], ["0110"], ["0000", "1110", "0000"]):
                yield maze(pid, board, k)
            for interior in itertools.product("01", repeat=4):
                s = "0" + "".join(interior) + "0"
                yield maze(pid, [s[:3], s[3:]], k)
        for _ in range(32):
            n, m = rng.randint(2, 8), rng.randint(2, 8)
            cells = "0" + "".join(rng.choices("0011", k=n*m-2)) + "0"
            yield maze(pid, [cells[i:i+m] for i in range(0, n*m, m)], rng.choice(budgets))
    elif pid == 1194:
        for rows in (["0abcdefABCDEF1"], ["a.0A1"], ["0#1"], ["0A1", "a#1"], ["10F1"]):
            yield escape(rows)
        for tiles in itertools.product("#.aA", repeat=3):
            yield escape(["0" + "".join(tiles) + "1"])
        for _ in range(40):
            n, m = rng.randint(2, 7), rng.randint(2, 7)
            data = ["0", "1"] + rng.choices(".....##aAbBcCfF1", k=n*m-2)
            rng.shuffle(data)
            yield escape(["".join(data[i:i+m]) for i in range(0, n*m, m)])
    elif pid == 7576:
        for tiles in itertools.product((-1, 0, 1), repeat=4):
            if max(tiles) != -1:
                yield tomatoes([tiles[:2], tiles[2:]])
        for _ in range(25):
            n, m = rng.randint(2, 8), rng.randint(2, 8)
            yield tomatoes([rng.choices((-1, 0, 0, 1), k=m) for _ in range(n)])
    elif pid == 13549:
        for x, y in [(0, 100000), (100000, 0), (50001, 100000), (5, 17), (0, 0)]:
            yield teleport(x, y)
        for x, y in itertools.product(range(9), repeat=2):
            yield teleport(x, y)
        for _ in range(25):
            yield teleport(rng.randint(0, 100000), rng.randint(0, 100000))
    else:
        assert pid == 1753
        yield paths(5, [(1, 2, 10), (1, 3, 1), (3, 2, 1), (2, 4, 2), (1, 2, 8)], 1)
        for mask in range(1, 64):
            yield paths(3, [(u, v, j+1) for j, (u, v) in
                            enumerate(itertools.permutations(range(1, 4), 2)) if mask & 1 << j], 1)
        for _ in range(25):
            n = rng.randint(2, 10)
            edges = [rng.sample(range(1, n+1), 2) + [rng.randint(1, 10)]
                     for _ in range(rng.randint(1, 4*n))]
            yield paths(n, edges, rng.randint(1, n))


def limit(pid):
    if pid == 1260:
        n = 1000
        edges = [(1, j) for j in range(2, n+1)] + [(i, i+1) for i in range(2, n)]
        edges += [(1, 2)] * (10000-len(edges))
        visits = range(1, n+1)
        return lines([n, 10000, 1], *edges), lines(visits, visits)
    if pid == 1194:
        grid = ["0abcdef" + "."*43] + ["."*50]*48 + ["."*43 + "ABCDEF1"]
        return lines([50, 50]) + "\n".join(grid) + "\n", "98"
    if pid == 7576:
        return "1000 1000\n1 " + "0 "*998 + "0\n" + ("0 "*999 + "0\n")*999, "1998"
    if pid == 13549:
        return teleport(99999, 100000)
    if pid == 1753:
        return large_graph()
    if pid == 2178:
        return "100 100\n" + ("1"*100 + "\n")*100, "199"
    # Straight route along the first row crosses every wall during the day.
    k = 1 if pid == 2206 else 10
    row = "01"*k + "0"*(1000-2*k)
    return lines([1000, 1000] + ([] if pid == 2206 else [k])) + (row+"\n")*1000, "1999"


def verify(exe, pid, case):
    raw, want = case
    proc = subprocess.run([exe], input=raw.encode(), capture_output=True, timeout=60)
    actual = [line.split() for line in proc.stdout.splitlines()]
    expected = [line.split() for line in want.encode().splitlines()]
    assert proc.returncode == 0 and actual == expected, (
        pid, proc.returncode, raw[:500], proc.stderr[:200], actual[:5], expected[:5])


POLICIES = """import ez.traversal

fn fan(n: int, x: int) -> int:
    return 2

fn branch(n: int, x: int, j: int) -> int:
    return 2*x+j

fn inside(n: int, x: int) -> bool:
    return x <= n

fn stage(q: mut Vector<Pair<int,int>>, x: int, w: int, d: int) -> void:
    push_back(q,Pair(x,d))

fn peek(q: Vector<Pair<int,int>>) -> Pair<int,int>:
    return back(q)

fn drop(q: mut Vector<Pair<int,int>>) -> void:
    pop_back(q)

fn save(log: mut int[], x: int, d: int, leaving: bool) -> void:
    log[1] += 1
    log[log[1]+1] = when(leaving,-1,1)*(10*x+d)

fn prune(old: int, d: int) -> bool:
    return d <= 2 and old == -1

roots = Vector[int](2,1)
q: Vector<Pair<int,int>>
d: int[32] = 9
log: int[64] = 0
search[int,int,Vector[Pair[int,int]],1](roots,31,q,d,log,node_id[int],fan,branch,inside,unit_cost[int,int],prune,stage,peek,drop,save,no_goal[int,int])
for i in 0..<log[1]:
    write log[i+2], " "
print ""
print d[1],d[7],d[8],log[0],len(q)
"""


def policies(args, wd):
    f = wd / "policies.ez"
    f.write_text(POLICIES, encoding="utf8")
    want = "10 21 42 -42 52 -52 -21 31 62 -62 72 -72 -31 -10\n0 2 -1 -1 0\n"
    exe = build(args, wd, f, "debug", debug=True)
    verify(exe, "custom depth/visit policy", ("", want))
    for old, new in [("fan,branch", "fan,inside"), ("prune,stage", "branch,stage"),
                     ("stage,peek", "stage,drop"), ("save,no_goal", "drop,no_goal")]:
        f.write_text(POLICIES.replace(old, new), encoding="utf8")
        result = subprocess.run([args.ezc, "check", f], capture_output=True, timeout=30)
        assert result.returncode == 1 and b"callback" in result.stderr, (old, result)


def source_stats():
    # Count nonblank/noncomment physical lines. Resolve references through
    # actual public names (including callbacks), once per reachable definition.
    lib = (ROOT / "stdlib" / "traversal.ez").read_text(encoding="utf8")
    defs = {}
    for line in lib.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("fn "):
            name = re.match(r"fn (\w+)", line).group(1)
            defs[name] = []
        defs[name].append(line)
    used = collections.Counter()
    for pid, path in SOURCES.items():
        source = "\n".join(line for line in path.read_text(encoding="utf8").splitlines()
                           if line.strip() and not line.lstrip().startswith("#"))
        names = set()
        pending = [source]
        while pending:
            found = (set(re.findall(r"\b\w+\b", pending.pop())) & defs.keys()) - names
            names.update(found)
            pending.extend("\n".join(defs[name]) for name in found)
        used.update(names)
        common = sum(len(defs[name]) for name in names)
        own = len(source.splitlines())
        tokens = len(re.findall(r'\w+|"[^"]*"|\.\.[=<]|->|==|!=|[+<>-]=|\S', source))
        # Count array / vector access syntax, omitting type and specialization brackets.
        indexing = len(re.findall(r"(?:\b(?:edges|tiles|cells|wall|open|dist|log)|\])\[", source))
        print(f"{pid} common={common} own={own} ratio={100*common/(common+own):.1f}% "
              f"tokens={tokens} indexing={indexing} records={source.count('struct ')}")
    assert set(defs) == set(used), set(defs)-set(used)
    print("library lines:", sum(map(len, defs.values())),
          "used by all:", sum(len(defs[name]) for name in defs if used[name] == len(IDS)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--limits", action="store_true")
    parser.add_argument("--bench", action="store_true")
    args = parser.parse_args()
    args.ezc = args.ezc.resolve()
    source_stats()
    with tempfile.TemporaryDirectory(prefix="ez traversal ") as name:
        wd = Path(name)
        policies(args, wd)
        for pid, path in SOURCES.items():
            exe = build(args, wd, path, pid)
            count = 0
            for case in small(pid):
                verify(exe, pid, case)
                count += 1
            if args.limits:
                verify(exe, pid, limit(pid))
            print(f"PASS {pid} small={count} large={int(args.limits)}", flush=True)
            if args.bench and pid == 1753:
                benchmark(args, wd, exe)


if __name__ == "__main__":
    main()
