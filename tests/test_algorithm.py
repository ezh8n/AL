"""One independent stream over many live plans. No implementation calls the oracle."""
import argparse
import itertools
import json
import random
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RANGE = (ROOT / "examples/algorithm/range.ez").read_text()
HI = (1 << 63) - 1
LO = -(1 << 63)


def wrap(x):
    return (x - LO) % (1 << 64) + LO


def dataset():
    rng = random.Random(81047)
    n = 19
    initial = [LO, HI, 0] + [rng.randrange(-500, 500) for _ in range(n-3)]
    a, b = initial.copy(), initial.copy()
    steps = []
    answers = []
    small = list(itertools.combinations_with_replacement(range(n+1), 2))
    for k in range(10000):
        l, r = small[k] if k < len(small) else sorted(rng.choices(range(n+1), k=2))
        v = rng.choice([HI, LO, rng.randrange(LO, HI + 1)])
        j = rng.randrange(n)
        steps.append(f"{l} {r} {v} {j}")
        a[l:r] = [wrap(x + v) for x in a[l:r]]
        b[j] = v
        row = [wrap(sum(a[l:r]))]*3 + [a[j]]*2 + [wrap(sum(b[l:r]))]*3
        row += [wrap(sum(initial[l:r]))]*2
        if l != r:
            row += [min(initial[l:r])]*3 + [min(b[l:r])]*2
        answers.extend(row)
    return f"{n} {len(steps)}\n" + " ".join(map(str, initial)) + "\n" + "\n".join(steps) + "\n", answers


def matrix():
    parts, ops, prints = [], [], []
    for ix, (update, query, plans) in enumerate([
        ("add", "sum", ["Direct", "auto", "LazySegmentTree"]),
        ("add", "get", ["Direct", "auto"]),
        ("set", "sum", ["Direct", "auto", "SegmentTree"]),
        ("", "sum", ["Direct", "auto"]),
        ("", "min", ["Direct", "auto", "SegmentTree"]),
        ("set", "min", ["Direct", "auto"]),
    ]):
        parts += [f"algorithm Model{ix}:", "    state a: int[] wrapping"]
        args = "l, r, x" if update == "add" else "i, x"
        if update:
            parts += [f"    update {update}({args})"]
        parts += [f"    query {query}(" + ("i)" if query == "get" else "l, r)")]
        for p, strategy in enumerate(plans):
            t = f"t{ix}_{p}"
            parts += [f"collection {t} = Model{ix}(a) using {strategy}"]
            if update:
                ops += [f"    {update}({t}, {args})"]
            call = f"{query}({t}, " + ("i)" if query == "get" else "l, r)")
            prints.append(("        " if query == "min" else "    ") + "print " + call)
    return "\n".join(["read n, q: int", "read a: int[n]"] + parts +
                     ["a[0] = 777", "repeat q:", "    read l, r, x, i: int"] +
                     ops + prints[:10] + ["    if l < r:"] + prints[10:]) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ezc", required=True, type=Path)
    ap.add_argument("--cxx", default="g++")
    args = ap.parse_args()
    cli = args.ezc.resolve()
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        file = tmp / "case.ez"

        def run(code, op, *flags, data="", ok=True):
            file.write_text(code)
            p = subprocess.run([cli, op, file, *flags], input=data, text=True, cwd=d,
                               capture_output=True, timeout=120)
            assert (p.returncode == 0) == ok, (code[:200], p.stdout[:500], p.stderr)
            return p.stdout if ok else p.stderr

        data, expected = dataset()
        cpp, exe = tmp / "single.cpp", tmp / "native.exe"
        interpreter = tmp / "oracle.exe"
        subprocess.run([args.cxx, "-std=c++20", ROOT / "tests/reference.cpp", "-o", interpreter], check=True)
        for mode in ("--release", "--debug"):
            cpp.write_text(run(matrix(), "emit", mode))
            subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], cwd=d, check=True)
            proc = subprocess.run([exe], input=data, capture_output=True, cwd=d, text=True, timeout=20)
            assert proc.returncode == 0, proc.stderr
            assert list(map(int, proc.stdout.split())) == expected
            reference = subprocess.run([interpreter, file, mode], input=data, text=True, capture_output=True, timeout=45)
            assert reference.returncode == 0 and reference.stdout == proc.stdout, reference.stderr
            bad = subprocess.run([exe], input="1 1 1 0 2 3 0\n", capture_output=True, text=True)
            assert bad.returncode and "invalid collection range" in bad.stderr

        p = json.loads(run(RANGE, "plan", "--json"))
        choices = p["algorithms"][0]
        assert choices["selected"] == "TwoFenwick"
        assert {c["name"] for c in choices["candidates"] if c["eligible"]} == {
            "TwoFenwick", "LazySegmentTree", "Direct"}
        assert len(p["costs"]) == 3 and all(c["status"] == "PROVEN_WITHIN_BOUND" for c in p["costs"])
        ref = json.loads(run(RANGE, "plan", "--json", "--strategy", "reference"))
        assert ref["algorithms"][0]["selected"] == "Direct"
        assert ref["costs"][0]["status"] == "PROVEN_VIOLATION"
        loose = json.loads(run(RANGE.replace("query log", "query constant"), "analyze", "--json"))
        assert loose["costs"][1]["status"] == "UPPER_BOUND_TOO_LOOSE"
        out = run(RANGE, "emit", "--release")
        assert "TwoFenwick" in out and not any(word in out for word in (
            "Direct", "LazySegmentTree", "ez_trace", "ez_cost", "verify", "virtual ", "std::function"))
        assert "TwoFenwick" not in run(RANGE, "emit", "--strategy", "reference")
        for old, new in [("wrapping", ""), ("sum(l", "min(l"), ("using auto", "using PrefixSum"),
                         ("int[n]", "int[n, 1]"), ("(l, r, x)", "(l, r, r)"),
                         ("update log", "update triple"), ("add(data,", "set(data,"),
                         ("Direct", "Faster"), ("RangeSum(a)", "Other(a)"),
                         ("print sum(data, l-1, r)", "print data"), ("query sum", "query bad")]:
            assert "ez:" in run(RANGE.replace(old, new), "check", ok=False)
        assert "cannot copy" in run(RANGE+"copy = data\n", "check", ok=False)
        demo = "3 1 1 1 2 3 1 1 2 7 2 1 3\n"
        compare = json.loads(run(RANGE.replace("using auto", "using Fast"), "compare",
                                 "--cxx", args.cxx, "--json", data=demo))
        assert compare["verdict"] == "AC" and compare["builds"] == 2
        for side, plan in (("reference", "Direct"), ("selected", "TwoFenwick")):
            assert compare[side]["strategy"] == plan and compare[side]["stdout"].strip() == "20"
        profile = json.loads(run(RANGE, "profile", "--cxx", args.cxx, "--json", data=demo))
        measured = {m["name"]: m for m in profile["profile"]["metrics"]}
        for metric in ("collection_update", "collection_query", "structure_allocations"):
            assert measured[metric]["actual"] == 1 and measured[metric]["measurement"] == "RUNTIME_MEASURED"
        assert measured["structure_points"]["actual"] == 3
        schema = (ROOT / "examples/algorithm/check.ez").read_text()
        check = json.loads(run(schema, "stress", "--boundary", "--trials", "64", "--reference",
                               "--shrink", "array", "--json", "--cxx", args.cxx))
        assert check["verdict"] == "AC" and check["builds"] == 2 and check["cases"] == 64
        print(f"algorithm plans: 15 bindings x 10000 steps, {len(expected)} queries per profile, {args.cxx}")


if __name__ == "__main__":
    main()
