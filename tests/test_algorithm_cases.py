"""Local differential checks for eight BOJ problems. No network or submissions."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations_with_replacement, permutations, product
import json
from pathlib import Path
import random
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SEED = 19_042
RAND = 20


def row(values):
    return " ".join(map(str, values)) + "\n"


def matrix(rows):
    return "".join(map(row, rows))


def paint(rng):
    def cost(kind, prices):
        n = len(prices)
        # Enumerate full colour assignments independently of the submitted DP.
        answer = min(sum(prices[i][colors[i]] for i in range(n))
                     for colors in product(range(3), repeat=n)
                     if all(a != b for a, b in zip(colors, colors[1:])))
        return kind, f"{n}\n" + matrix(prices), str(answer)

    for cells in product((1, 2), repeat=6):
        yield cost("exhaustive", (cells[:3], cells[3:]))
    yield cost("boundary", [[1000, 1000, 1000]] * 3)
    for _ in range(RAND):
        yield cost("random", [rng.choices(range(1, 1001), k=3) for _ in range(rng.randint(2, 7))])


def rectangles(rng):
    def check(kind, cells):
        n = len(cells)
        spans = list(combinations_with_replacement(range(n), 2))
        ops, answers = [], []
        for (top, bottom), (left, right) in product(spans, repeat=2):
            ops.append((top+1, left+1, bottom+1, right+1))
            answers.append(sum(cells[i][j] for i in range(top, bottom+1)
                               for j in range(left, right+1)))
        return kind, row((n, len(ops))) + matrix(cells) + matrix(ops), row(answers)

    for n in (1, 2):
        for a in product((1, 2), repeat=n*n):
            yield check("exhaustive", [a[k:k+n] for k in range(0, n*n, n)])
    yield check("boundary", [[1000]])
    for _ in range(RAND):
        n = rng.randint(1, 6)
        yield check("random", [rng.choices(range(1, 1001), k=n) for _ in range(n)])


def distances(rng):
    def check(kind, n, edges, start):
        # Positive weights imply that an optimal simple path exists.
        best = [None] * (n+1)

        def visit(u, seen, distance):
            if best[u] is None or distance < best[u]:
                best[u] = distance
            for a, b, w in edges:
                if a == u and b not in seen:
                    visit(b, seen | {b}, distance+w)

        visit(start, {start}, 0)
        return (kind, f"{n} {len(edges)}\n{start}\n" + matrix(edges),
                row(x if x is not None else "INF" for x in best[1:]))

    arcs = list(permutations(range(1, 4), 2))
    for mask in range(1, 1 << len(arcs)):
        edges = [(a, b, 1) for i, (a, b) in enumerate(arcs) if mask >> i & 1]
        for start in range(1, 4):
            yield check("exhaustive", 3, edges, start)
    yield check("boundary", 4, [(1, 2, 10), (1, 2, 1), (2, 3, 1), (1, 3, 8)], 1)
    for _ in range(RAND):
        n = rng.randint(2, 6)
        edges = [(*rng.sample(range(1, n+1), 2), rng.randint(1, 10))
                 for _ in range(rng.randint(1, 3*n))]
        yield check("random", n, edges, rng.randint(1, n))


def membership(rng):
    def check(kind, a, keys):
        return (kind, f"{len(a)}\n" + row(a) + f"{len(keys)}\n" + row(keys),
                row(int(k in a) for k in keys))

    for n in range(1, 4):
        for a in product((-1, 0, 1), repeat=n):
            yield check("exhaustive", a, range(-2, 3))
    yield check("boundary", [2**31-1, -2**31, -2**31], [-2**31, 0, 2**31-1])
    for _ in range(RAND):
        yield check("random", rng.choices(range(-15, 16), k=rng.randint(1, 40)),
                    rng.choices(range(-18, 19), k=35))


def paths(rng):
    def check(kind, n, m):
        return kind, f"{n} {m}\n", matrix(permutations(range(1, n+1), m))

    for n in range(1, 9):
        for m in range(1, n+1):
            yield check("exhaustive", n, m)
    # Repeated random selections are not counted as new input combinations.
    for _ in range(RAND):
        n = rng.randint(1, 8)
        yield check("random", n, rng.randint(1, n))


def subarrays(rng):
    def check(kind, a):
        n = len(a)
        best = max(sum(a[l:r]) for l in range(n) for r in range(l+1, n+1))
        return kind, f"{n}\n" + row(a), str(best)

    for n in range(1, 5):
        for a in product((-1, 0, 1), repeat=n):
            yield check("exhaustive", a)
    yield check("boundary", [-1000])
    yield check("boundary", [-7, -3, -8])
    for _ in range(RAND):
        yield check("random", rng.choices(range(-1000, 1001), k=rng.randint(1, 24)))


def ledger(rng, zero):
    def check(kind, initial, ops):
        cells = list(initial)
        writes = sum(op == 1 for op, _, _ in ops)
        if zero:
            data = row((len(cells), len(ops)))
        else:
            data = row((len(cells), writes, len(ops)-writes)) + "".join(f"{x}\n" for x in initial)
        expected = []
        for op, i, j in ops:
            if op == 1:
                cells[i-1] = j
            else:
                value = sum(cells[min(i, j)-1:max(i, j)])
                if not -2**63 <= value < 2**63:
                    raise ValueError("A generated query overflowed i64")
                expected.append(value)
        return kind, data + matrix(ops), row(expected)

    if zero:
        queries = [(0, i, j) for i, j in product((1, 2), repeat=2)]
        changes = list(product((1,), (1, 2), (1, 2)))
        for x, y in product(changes, repeat=2):
            yield check("exhaustive", [0, 0], queries + [x] + queries + [y] + queries)
        yield check("boundary", [0], [(0, 1, 1), (1, 1, 1), (0, 1, 1)])
    else:
        queries = [(2, 1, 1), (2, 2, 2), (2, 1, 2)]
        for a, b, value in product((-1, 0, 1), repeat=3):
            for index in (1, 2):
                yield check("exhaustive", [a, b], queries + [(1, index, value)] + queries)
        yield check("boundary", [2**63-1, 1, -1],
                    [(2, 1, 3), (1, 1, -2**63), (2, 1, 3), (2, 1, 1)])
    for _ in range(RAND):
        n = rng.randint(1, 22)
        cells = [0] * n if zero else rng.choices(range(-10**9, 10**9), k=n)
        ops = []
        for step in range(32):
            a, b = rng.randint(1, n), rng.randint(1, n)
            if step == 0 or (step > 1 and rng.randrange(2)):
                ops.append((1, a, rng.randint(1, 10000) if zero else rng.randint(-10**9, 10**9)))
            elif zero:
                ops.append((0, a, b))
            else:
                ops.append((2, min(a, b), max(a, b)))
        yield check("random", cells, ops)


GENERATORS = {
    1149: paint,
    11660: rectangles,
    1753: distances,
    1920: membership,
    15649: paths,
    1912: subarrays,
    2042: lambda rng: ledger(rng, False),
    2268: lambda rng: ledger(rng, True),
}
EXTRA = {1149: ["rolling"], 11660: ["domains"], 1753: ["contracts"], 1920: ["sorted", "hash"],
         15649: ["restore"], 1912: ["reference", "prefix"], 2042: ["auto"], 2268: ["manual", "auto"]}

def variants(pid):
    # (source, profile, additional compiler switches, textual replacement, expected plan)
    for file in sorted((ROOT / f"solutions/boj/{pid}").glob("*.ez")):
        yield file, "release", [], None, None
    for name in EXTRA[pid]:
        file = ROOT / f"solutions/extra/{pid}/{name}.ez"
        decision = "rolling" if name == "rolling" else "Fenwick" if name == "auto" else None
        yield file, "release", [], None, decision
        if name in ("contracts", "sorted", "restore"):
            yield file, "debug", [], None, None
        if name == "rolling":
            yield file, "release", ["--strategy", "reference"], None, "reference"
            yield file, "release", ["--opt"], ("using rolling", "using auto"), "rolling"
        if name == "auto":
            yield file, "release", ["--strategy", "reference"], None, "Direct"
            yield file, "release", ["--opt"], ("using auto", "using SegmentTree"), "SegmentTree"


def checked(command, wd, *, reject=None, stdin=None):
    result = subprocess.run(command, cwd=wd, capture_output=True, input=stdin, timeout=45)
    if reject is not None:
        if result.returncode == 0 or reject not in result.stderr:
            raise AssertionError((command, reject, result.returncode, result.stderr[:600]))
    elif result.returncode != 0:
        raise AssertionError((command, result.returncode, result.stderr[:600]))
    return result.stdout


def digest(raw):
    return sha256(raw).hexdigest()


def build(args, wd, ez, flags):
    cpp, exe = wd / "test.cpp", wd / "test.exe"
    checked([args.ezc, "export", ez, "--target", "cpp", *flags, "-o", cpp], wd)
    checked([args.cxx, "-std=c++20", "-O0" if "--debug" in flags else "-O2", cpp, "-o", exe], wd)
    return exe, digest(cpp.read_bytes().replace(b"\r\n", b"\n"))


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Expected exactly one '{before}' in the source")
    return source.replace(before, after)


def run_variant(args, wd, pid, cases, spec, failures):
    file, profile, flags, edit, plan = spec
    source = file.read_text(encoding="utf8")
    code = replace_once(source, *edit) if edit else source
    ez = wd / "candidate.ez"
    ez.write_bytes(code.encode())
    path = file.relative_to(ROOT).as_posix()
    meta = {"source": path, "profile": profile, "flags": flags, "replace": edit,
            "source_sha256": digest(source.encode()), "input_source_sha256": digest(code.encode())}
    if plan:
        report = json.loads(checked([args.ezc, "plan", ez, "--json", *flags], wd))
        [decision] = report["dp" if pid == 1149 else "algorithms"]
        if decision["selected"] != plan or not decision["reason"]:
            raise AssertionError((meta, decision))
        meta["plan"] = {key: decision[key] for key in ("requested", "selected", "reason")}
        if pid in (2042, 2268):
            [cost] = report["costs"]
            expected_status = "PROVEN_VIOLATION" if plan == "Direct" else "PROVEN_WITHIN_BOUND"
            if cost["status"] != expected_status or cost["metric"] != "query":
                raise AssertionError((meta, cost))
            meta["cost"] = cost["status"]
    exe, meta["cpp_sha256"] = build(args, wd, ez, ["--" + profile, *flags])
    output = sha256()
    for number, (kind, raw, expected) in enumerate(cases):
        actual = checked([exe], wd, stdin=raw)
        if actual.split() != expected.split() or (pid == 15649 and actual.splitlines() != expected.splitlines()):
            raise AssertionError((meta, number, kind, raw[:500], actual[:200], expected[:200]))
        output.update(sha256(actual.replace(b"\r\n", b"\n")).digest())
    meta["outputs_sha256"] = output.hexdigest()
    if pid == 1753 and profile == "debug":
        checked([exe], wd, reject=b"contract nonnegative_edges", stdin=b"3 1\n1\n2 3 -1\n")
        failures.append("1753 unreachable negative edge")
    if pid == 1920 and profile == "debug":
        ez.write_bytes(replace_once(source, "sort(a)", "# missing sort").encode())
        broken, _ = build(args, wd, ez, ["--debug"])
        checked([broken], wd, reject=b"contract ordered_keys", stdin=b"3\n3 2 1\n1\n2\n")
        failures.append("1920 missing sort")
    if pid == 11660 and file.stem == "domains":
        ez.write_bytes(replace_once(source, "prefix[r1,c1]", "prefix[c1,r1]").encode())
        checked([args.ezc, "check", ez], wd, reject=b"expected index of 'row'")
        failures.append("11660 mixed axes")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", type=Path, help="Optional new JSON evidence file")
    args = parser.parse_args()
    args.ezc = args.ezc.resolve(strict=True)
    if args.out and args.out.exists():
        parser.error("Use a new --out path")
    if Path(args.cxx).parent != Path("."):
        args.cxx = str(Path(args.cxx).resolve(strict=True))
    compiler = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    failures = []
    report = {"version": 1, "seed": SEED, "compiler": compiler,
              "ezc_sha256": digest(args.ezc.read_bytes()),
              "script_sha256": digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
              "accepted_boj": False, "problems": [], "negative_diagnostics": failures}
    with tempfile.TemporaryDirectory(prefix="ez cases ") as td:
        for pid, generate in GENERATORS.items():
            cases = [(kind, data.encode(), want.encode()) for kind, data, want in generate(random.Random(SEED+pid))]
            counts = Counter(kind for kind, _, _ in cases)
            if not counts["exhaustive"] or counts["random"] != RAND:
                raise ValueError(f"Missing cases for {pid}")
            corpus = sha256()
            for kind, raw, expected in cases:
                corpus.update(kind.encode() + sha256(raw).digest() + sha256(expected).digest())
            results = [run_variant(args, Path(td), pid, cases, v, failures) for v in variants(pid)]
            if len({v["outputs_sha256"] for v in results}) != 1:
                raise AssertionError(f"{pid}: variants disagree on output formatting")
            report["problems"].append({"id": pid, "cases": dict(counts), "corpus_sha256": corpus.hexdigest(),
                                       "executions": len(results)*len(cases), "variants": results})
            print("PASS", pid, dict(counts), "variants", len(results), flush=True)
    if len(failures) != 3:
        raise AssertionError(("missing negative checks", failures))
    report["executions"] = sum(p["executions"] for p in report["problems"])
    report["correct"] = True
    print(f"PASS {report['executions']} output comparisons, {len(failures)} negative checks")
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as out:
            json.dump(report, out, indent=2, ensure_ascii=False)
            out.write("\n")


if __name__ == "__main__":
    main()
