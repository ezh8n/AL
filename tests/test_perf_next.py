"""Positive and fallback paths for native Release loop proofs."""
import argparse
from itertools import product
from pathlib import Path
import random
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAX = (1 << 63) - 1
MIN = -(1 << 63)

SCALAR = """fn square(x: int) -> int:
    return x*x
fn offset(x: int, b: int) -> int:
    return (x+b)*2
read n, bias, x, count, token: int
total = 1
for i in 0..<n:
    total += square(offset(i%7,bias))
while x > 0:
    count += 1
    x /= 2
a: Vector<int>
push_back(a,0)
push_back(a,9)
while len(a) > token:
    pop_back(a)
print total, x, count, len(a)
"""
TABLE = (ROOT/"solutions/extra/12865/reference.ez").read_text(encoding="utf8").replace(
    "print best[n,capacity]", "print best[n,capacity], best[1,capacity], best[0,capacity]")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    args = p.parse_args()
    assert __debug__
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)

        def emit(code, *flags):
            src = wd/"test.ez"
            src.write_text(code, encoding="utf8")
            return subprocess.check_output([args.ezc, "emit", src, *flags], timeout=30).decode()

        def build(code):
            path = wd/"export.cpp"
            path.write_text(code, encoding="utf8")
            subprocess.run([args.cxx, "-std=c++20", "-O2", path, "-o", wd/"run"], check=True, timeout=240)

        def invoke(vals, expected=None, error_line=None):
            raw = (" ".join(map(str, vals))+"\n").encode()
            run = subprocess.run([wd/"run"], input=raw, capture_output=True, timeout=5)
            if error_line is None:
                assert run.returncode == 0 and list(map(int, run.stdout.split())) == expected, (raw, run)
            else:
                assert run.returncode and f"line {error_line}:".encode() in run.stderr, (raw, run)

        release = emit(SCALAR, "--release")
        debug = emit(SCALAR, "--debug")
        for marker in ("magnitude =", "std::bit_width", ".erase("):
            assert marker in release and marker not in debug
        for src in (SCALAR.replace("i%7", "i%0"), SCALAR.replace("i%7", "total%7"),
                    SCALAR.replace("return x*x", "return 3/x"),
                    SCALAR.replace("total += square", "bias += square")):
            assert "magnitude =" not in emit(src, "--release")
        assert ".erase(" not in emit(SCALAR.replace("pop_back(a)", "pop_back(a)\n    token += 1"), "--release")
        assert "std::bit_width" not in emit(SCALAR.replace("x /= 2", "x /= 3"), "--release")
        build(release)
        cases = 0
        for n, bias in product((-3, 0, 1, 4, 200), (-30, 0, 31, 10**6)):
            for x, count, token in [(0, MAX, 0), (MIN, -1, 1), (7, MAX-3, 2),
                                    (MAX, 0, 8), (1, MIN, MAX)]:
                expected = [1+sum(((i%7 + bias)*2)**2 for i in range(n)), min(x, 0),
                            count+max(0,x).bit_length(), min(2,token)]
                invoke([n,bias,x,count,token], expected)
                cases += 1
        invoke([0,MIN,0,0,0], [1,0,0,0])
        invoke([1,MAX,0,0,0], error_line=4)
        invoke([1,MIN,0,0,0], error_line=4)
        invoke([1,2_000_000_000,0,0,0], error_line=2)
        invoke([3,1_000_000_000,0,0,0], error_line=8)
        invoke([0,0,1,MAX,0], error_line=10)
        invoke([0,0,0,0,-1], error_line=16)
        table = emit(TABLE, "--release")
        def has_table_fast(code):
            return ".v.data() +" in code.split("int main()",1)[1]
        assert has_table_fast(table)
        for opts in [("--debug",), ("--release", "--strategy", "reference")]:
            assert not has_table_fast(emit(TABLE, *opts))
        for code in [TABLE.replace("0..=100000", "-1..=100000"),
                     TABLE.replace("dp best", "item[0,0] = -1\ndp best"),
                     TABLE.replace("0..=100000", f"0..={MAX}"),
                     TABLE.replace("i-1,0], max", "i-1,1], max")]:
            assert not has_table_fast(emit(code, "--release"))
        build(table)
        rng = random.Random(181220)
        workloads = [[(0, 20), (3, 9), (3, 0)], [(100000, 100000)], [(0, 100000)]*100]
        workloads += [[(rng.randint(0, 20), rng.randint(0, 200))
                       for _ in range(rng.randint(1, 9))] for _ in range(48)]
        for items in workloads:
            cap = rng.randint(1, 20)
            dp = [0]*(cap+1)
            for w,v in items:
                dp = [max(dp[j], dp[j-w]+v) if j >= w else dp[j] for j in range(cap+1)]
            first = items[0][1] if items[0][0] <= cap else 0
            invoke([len(items), cap, *[x for pair in items for x in pair]], [dp[cap], first, 0])
        tree = """fn mark(v: Vector<int>) -> int:
    return len(v)
fn undo(v: mut Vector<int>, n: int) -> void:
    while len(v) > n:
        pop_back(v)
fn search(d: int, path: mut Vector<int>, ans: mut int[]) -> void:
    if d == 0:
        ans[0] += back(path)
    else:
        with rollback(path, mark, undo):
            push_back(path, back(path)+2)
            search(d-1, path, ans)
        with rollback(path, mark, undo):
            push_back(path, back(path)-1)
            search(d-1, path, ans)
fn leaves(d: int, ans: mut int[]) -> void:
    if d == 0:
        ans[1] += 1
    else:
        leaves(d-1, ans)
        leaves(d-1, ans)
read depth, initial: int
path: Vector<int>
push_back(path, initial)
answer: int[2] = 0
search(depth, path, answer)
leaves(depth, answer)
print answer[0], answer[1], len(path), back(path)
"""
        released = emit(tree, "--release")
        assert released.count("static void ez_branch_") == 4
        assert "ez_branch_" not in emit(tree, "--debug")
        assert "ez_branch_" not in emit(tree, "--debug", "--trace")
        linear = tree.replace("        leaves(d-1, ans)\n        leaves(d-1, ans)", "        leaves(d-1, ans)")
        assert emit(linear, "--release").count("static void ez_branch_") == 2
        build(released)
        for d, initial in product(range(11), (-9, 0, 10)):
            total = sum(initial + 3*mask.bit_count() - d for mask in range(1 << d))
            invoke([d, initial], [total, 1 << d, 1, initial])
        invoke([1, MAX], error_line=11)
        invoke([1, MAX//2+1], error_line=8)
        print("PASS recursive entry: 33 paired traversals, restored borrows, 2 diagnostics")

        print("PASS", cases+1, "scalar cases, 6 traps,", len(workloads), "full tables and fallback checks")


if __name__ == "__main__":
    main()
