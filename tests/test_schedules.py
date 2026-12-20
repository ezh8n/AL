"""Reuse three existing declarative solvers and exercise four static DP schedules."""
import argparse
from functools import lru_cache
from itertools import permutations, product
from math import comb
from pathlib import Path
from random import Random
import statistics
import subprocess
import sys
import tempfile

from test_traversal import ROOT, build, compile_cpp, lines, verify

SOURCES = {1149: "rolling", 11726: "auto", 12865: "auto", 11049: "schedule",
           2098: "schedule", 2533: "schedule", 1520: "schedule"}


@lru_cache(None)
def multiply(dims):
    # Choose an adjacent pair to multiply next, removing its shared dimension.
    if len(dims) == 2:
        return 0
    return min(dims[i-1]*dims[i]*dims[i+1] + multiply(dims[:i]+dims[i+1:])
               for i in range(1, len(dims)-1))


def tour(g):
    valid = []
    for perm in permutations(range(1, len(g))):
        path = (0,) + perm + (0,)
        costs = [g[u][v] for u, v in zip(path, path[1:])]
        if all(costs):
            valid.append(sum(costs))
    return min(valid)


def downhill(h):
    # Sort all vertices, propagate from the source. No recursion or padding.
    n, m = len(h), len(h[0])
    d = [[0]*m for _ in range(n)]
    d[0][0] = 1
    for value, r, c in sorted(((x, r, c) for r, row in enumerate(h)
                               for c, x in enumerate(row)), reverse=True):
        for i, j in [(r-1, c), (r+1, c), (r, c-1), (r, c+1)]:
            if 0 <= i < n and 0 <= j < m and h[i][j] < value:
                d[i][j] += d[r][c]
    return d[-1][-1]


def generate(pid):
    rng = Random(13000+pid)
    if pid == 11726:
        for n in list(range(1, 25)) + [rng.randrange(1, 1000) for _ in range(12)]:
            yield lines([n]), sum(comb(n-k, k) for k in range(n//2+1)) % 10007
        return
    if pid == 11049:
        for dims in product((1, 2), repeat=5):
            yield lines([4], *zip(dims, dims[1:])), multiply(dims)
    if pid == 1520:
        for flat in product(range(3), repeat=4):
            h = [flat[:2], flat[2:]]
            yield lines([2, 2], *h), downhill(h)
    for i in range(32):
        n = rng.randint(2, 7)
        if pid == 1149:
            prices = [[rng.randint(1, 1000) for _ in range(3)] for _ in range(n)]
            best = min(sum(p[c] for p, c in zip(prices, colors))
                       for colors in product(range(3), repeat=n)
                       if all(a != b for a, b in zip(colors, colors[1:])))
            yield lines([n], *prices), best
        elif pid == 12865:
            n, cap = rng.randint(1, 11), rng.randint(1, 20)
            items = [(rng.randint(1, 20), rng.randint(0, 15)) for _ in range(n)]
            if i == 0:
                n, cap, items = 1, 4, [(2, 3)]
            best = max(sum(t*v for t, (_, v) in zip(pick, items))
                       for pick in product(range(2), repeat=n)
                       if sum(t*w for t, (w, _) in zip(pick, items)) <= cap)
            yield lines([n, cap], *items), best
        elif pid == 11049:
            dims = tuple(rng.randint(1, 500) for _ in range(n+1 if i else 2))
            yield lines([len(dims)-1], *zip(dims, dims[1:])), multiply(dims)
        elif pid == 2098:
            g = [[rng.randint(0, 5) if x != y else 0 for x in range(n)] for y in range(n)]
            for u in range(n):
                g[u][(u+1) % n] = rng.randint(1, 1000000)
            yield lines([n], *g), tour(g)
        elif pid == 2533:
            n = rng.randint(2, 12)
            nodes = list(range(1, n+1))
            rng.shuffle(nodes)
            edges = [(v, rng.choice(nodes[:j])) for j, v in enumerate(nodes) if j]
            rng.shuffle(edges)
            best = min(mask.bit_count() for mask in range(1 << n)
                       if all(mask & ((1 << (u-1)) | (1 << (v-1))) for u, v in edges))
            yield lines([n], *edges), best
        else:
            assert pid == 1520
            n, m = (n, rng.randint(1, 7)) if i else (1, 1)
            h = [[rng.randint(1, 9) for _ in range(m)] for _ in range(n)]
            yield lines([n, m], *h), downhill(h)


def large(pid):
    if pid == 1149:
        return "1000\n" + "1000 1000 1000\n"*1000, 1000000
    if pid == 11726:
        return "1000\n", sum(comb(1000-k, k) for k in range(501)) % 10007
    if pid == 12865:
        return "100 100000\n" + "1000 1000\n"*100, 100000
    if pid == 11049:
        return "500\n" + "1 1\n"*500, 499
    if pid == 2098:
        return lines([16], *[[int(i != j)*1000000 for i in range(16)] for j in range(16)]), 16000000
    if pid == 2533:
        return "1000000\n" + "".join(f"{i} {i+1}\n" for i in range(1, 1000000)), 500000
    assert pid == 1520
    row = "10000 "*499
    return lines([500, 500], range(1000, 500, -1)) + "".join(
        row + f"{i}\n" for i in range(500, 1, -1)), 1


PROBE = """import ez.schedules

fn seed(mode: int, u: int) -> int:
    return 1

fn count(mode: int, u: int) -> int:
    return when(u == 0,0,1)

fn left(mode: int, u: int, j: int) -> int:
    return u-1

fn right(mode: int, u: int, j: int) -> int:
    if mode == 1 and u == 2:
        return 4
    if mode == 2 and u == 2:
        return 6
    if mode == 3:
        return -2
    return u-1

fn combine(mode: int, u: int, j: int, start: int, x: int, y: int) -> int:
    return start+x+y

d: int[6] = -1
for m in 0..=3:
    ok = memoize(m,d,5,seed,count,left,right,combine)
    print when(ok,d[5],-1)
    good = tabulate(m,d,seed,count,left,right,combine)
    print when(good,d[5],-1)
# The invalid branch at u=2 is unreachable from root 1.
ok = memoize(2,d,1,seed,count,left,right,combine)
print when(ok,d[1],-1)
bad = memoize(0,d,6,seed,count,left,right,combine)
print when(bad,1,0)
"""


def check_contracts(args, wd):
    src = wd / "contract.ez"
    src.write_text(PROBE, encoding="utf8")
    exe = build(args, wd, src, "probe", debug=True)
    verify(exe, "dependency checks", ("", "63\n63\n" + "-1\n"*6 + "3\n0\n"))
    src.write_text(PROBE.replace("left,right,combine", "left,right,count"), encoding="utf8")
    p = subprocess.run([args.ezc, "check", src], capture_output=True, timeout=30)
    assert p.returncode == 1 and b"callback" in p.stderr, p


MANUAL = r"""
#include <algorithm>
#include <iostream>
#include <limits>
#include <vector>
using I = long long;
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n;
    std::cin >> n;
    std::vector<I> d(n+1), cost(n*n);
    for (I i=0; i<n; ++i) std::cin >> d[i] >> d[i+1];
    for (I span=1; span<n; ++span) {
        for (I l=0; l+span<n; ++l) {
            I r=l+span, best=std::numeric_limits<I>::max();
            for (I k=l; k<r; ++k) {
                I candidate=cost[l*n+k]+cost[(k+1)*n+r]+d[l]*d[k+1]*d[r+1];
                best=std::min(best,candidate);
            }
            cost[l*n+r]=best;
        }
    }
    std::cout << cost[n-1] << '\n';
}
"""


def benchmark(args, wd, programs):
    if not sys.platform.startswith("linux"):
        raise RuntimeError("--bench uses Linux wait4")
    ref = wd / "baseline.cpp"
    ref.write_bytes(MANUAL.encode())
    cc = wd / "baseline.exe"
    compile_cpp(args.cxx, ref, cc)
    measure = wd / "measure"
    compile_cpp(args.cxx, ROOT / "benchmarks" / "measure.cpp", measure)
    direct = build(args, wd, ROOT / "solutions" / "boj" / "11049" / "manual.ez", "direct")
    data, expected = large(11049)
    engines = [cc, direct, *programs]
    samples = {exe: [] for exe in engines}
    for trial in range(6):
        for exe in engines[trial % 4:] + engines[:trial % 4]:
            proc = subprocess.run([measure, exe], input=data.encode(), capture_output=True,
                                  check=True, timeout=60)
            assert proc.stdout.strip() == str(expected).encode(), (exe, proc.stdout)
            ns, user, kernel, rss = map(int, proc.stderr.split())
            if trial:
                samples[exe].append((ns / 1e6, rss / 1024))
    for exe, rows in samples.items():
        mid = statistics.median(x for x, _ in rows)
        mad = statistics.median(abs(x-mid) for x, _ in rows)
        print(exe.name, f"wall_ms={mid:.3f} mad_ms={mad:.3f}",
              f"peak_KiB={max(mem for _, mem in rows):.0f}", rows, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--limits", action="store_true")
    parser.add_argument("--bench", action="store_true")
    args = parser.parse_args()
    args.ezc = args.ezc.resolve()
    with tempfile.TemporaryDirectory(prefix="ez schedules ") as directory:
        wd = Path(directory)
        check_contracts(args, wd)
        for pid, name in SOURCES.items():
            path = ROOT / "solutions" / "extra" / str(pid) / f"{name}.ez"
            programs = [build(args, wd, path, pid)]
            # Keep exactly the same callbacks. Switch only the scheduling call.
            if pid in (11049, 2098):
                original = path.read_text(encoding="utf8")
                text = original.replace("tabulate(dim,cost,", "memoize(dim,cost,(n-1)*n,")
                text = text.replace("memoize(graph,cost,root,", "tabulate(graph,cost,")
                assert text != original
                variant = wd / f"other-{pid}.ez"
                variant.write_text(text, encoding="utf8")
                programs.append(build(args, wd, variant, f"other-{pid}"))
            count = 0
            for raw, want in generate(pid):
                for exe in programs:
                    verify(exe, pid, (raw, str(want)))
                count += 1
            if args.limits:
                raw, want = large(pid)
                for exe in programs:
                    verify(exe, pid, (raw, str(want)))
            if pid == 11049 and args.bench:
                benchmark(args, wd, programs)
            print(f"PASS {pid} schedules={len(programs)} small={count} large={int(args.limits)}",
                  flush=True)


if __name__ == "__main__":
    main()
