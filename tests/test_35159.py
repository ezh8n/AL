"""Offline CLI tests for BOJ 35159 and 10799. No network or judge submissions."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import platform
import random
import shutil
import subprocess
import sys
import tempfile
from textwrap import indent

sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parents[1] / "solutions/extra/35159"
sys.path.insert(0, str(BASE))
from oracle import solve as bfs

SEED = 3515901
VARIANTS = ("reference", "imperative", "declarative", "prefix", "auto")
STRATEGY = {"declarative": "reference", "prefix": "prefix", "auto": "auto"}
LIMIT = {35159: 10**6, 10799: 100000}
SAMPLES = {
    35159: [("KCPC", 0), ("CPCK", 3), ("KCPCKCPC", 5), ("CKCCKCCKPCKPCKPCCCCCKP", 48)],
    10799: [("()(((()())(())()))(())", 17), ("(((()(()()))(())()))(()())", 24)],
}


def source(pid, name):
    root = BASE if pid == 35159 else BASE/"10799"
    return root/(name+(".cpp" if name == "reference" else ".ez"))


def digest(raw):
    return sha256(raw).hexdigest()


def by_swaps(word):
    """For each legal target, move the first remaining match forward by adjacent swaps."""
    k, c, p = (word.count(ch) for ch in "KCP")
    if k == 0 or c < 2 or p == 0:
        return -1
    best = len(word)**2
    for cut in range(1, c):
        target = "K"*k+"C"*cut+"P"*p+"C"*(c-cut)
        left, swaps = word, 0
        for ch in target:
            i = left.index(ch)
            left = left[:i]+left[i+1:]
            swaps += i
        best = min(best, swaps)
    return best


def all_splits(word):
    """Start with every C on the right, then evaluate every legal split by its cost delta."""
    k, c, p = (word.count(ch) for ch in "KCP")
    if k == 0 or c < 2 or p == 0:
        return -1
    cost = 0
    prev_c = 0
    for i,ch in enumerate(word):
        if ch == "C":
            prev_c += 1
        if ch == "P":
            cost += prev_c
        if ch == "K":
            cost += i
    cost -= k*(k-1)//2
    best, prev_p = len(word)**2, 0
    for ch in word:
        if ch == "P":
            prev_p += 1
        if ch == "C":
            c -= 1
            if not c:
                break
            cost += 2*prev_p-p
            best = min(best, cost)
    return best


def pieces(word):
    """For each matched bar, count lasers since its opening, plus the last piece."""
    stack = []
    lasers = answer = 0
    for i,ch in enumerate(word):
        if ch == "(":
            stack.append((i,lasers))
        else:
            start, old = stack.pop()
            if i == start+1:
                lasers += 1
            else:
                answer += lasers-old+1
    assert not stack
    return answer


def balanced(pairs):
    def generate(s, free, depth):
        if free == 0:
            yield s+")"*depth
            return
        yield from generate(s+"(", free-1, depth+1)
        if depth:
            yield from generate(s+")", free, depth-1)
    yield from generate("", pairs, 0)


def workload(pid, n, seed=SEED):
    """Deterministic nontrivial inputs valid also at the maximum lengths."""
    rng = random.Random(seed+pid+n)
    if pid == 35159:
        word = "".join(rng.choices("KCP", k=n-4))+"KCPC"
        return word, all_splits(word)
    assert pid == 10799 and n >= 4 and n%2 == 0
    left = right = n//2
    buf = []
    while left:
        if left == right or rng.getrandbits(1):
            buf.append("(")
            left -= 1
        else:
            buf.append(")")
            right -= 1
    word = "".join(buf)+")"*right
    return word, pieces(word)


def tiny(pid):
    rng = random.Random(SEED+pid)
    if pid == 35159:
        for n in range(1, 9):
            for letters in product("KCP", repeat=n):
                word = "".join(letters)
                expected = bfs(word)
                assert expected == by_swaps(word) == all_splits(word), word
                kind = "short" if n < 4 else "unreachable" if expected < 0 else "bfs"
                yield kind, word, expected
        for _ in range(160):
            a = list("KCPC")+rng.choices("KCP", k=rng.randint(5, 92))
            rng.shuffle(a)
            word = "".join(a)
            expected = by_swaps(word)
            assert expected == all_splits(word)
            yield "random", word, expected
    else:
        for k in range(1, 9):
            for word in balanced(k):
                yield "balanced", word, pieces(word)
        for i in range(160):
            yield "random", *workload(pid, 2*rng.randint(9, 100), SEED+i)


def standalone(pid):
    oracle = all_splits if pid == 35159 else pieces
    for word, answer in SAMPLES[pid]:
        assert oracle(word) == answer
        yield "sample", word, answer
    if pid == 35159:
        for word in ("KCCP", "KPCC", "PCPCK", "CCPPPCCKKK", "KPCPCPC", "KCCCCCCCCP", "CCPK"):
            yield "boundary", word, by_swaps(word)
        for word in ("CCCC", "KKKK", "KPPK", "KCPK"):
            yield "unreachable", word, -1
    else:
        for word in ("(())", "((()))", "(()())", "((()())(()))", "()(())()"):
            yield "boundary", word, pieces(word)
    for n in (1024, 4096, LIMIT[pid]):
        yield "maximum" if n == LIMIT[pid] else "scale", *workload(pid, n)
    if pid == 35159:
        # Every K crosses every other symbol. The last C must also cross all P's.
        cases = [("C"*250000+"P"*250000+"K"*500000, 250000250000),
                 ("K"+"C"*499999+"P"*499999+"C", 0),
                 ("P"*499999+"C"*500000+"K", 999999+499999)]
    else:
        cases = [("("*25000+"()"*25000+")"*25000, 25000*25001),
                 ("("*50000+")"*50000, 2*49999)]
    for word, answer in cases:
        assert len(word) == LIMIT[pid] and oracle(word) == answer
        yield "maximum", word, answer


def explain(ezc, pid, name):
    src = source(pid, name)
    report = json.loads(subprocess.check_output([ezc, "check", src, "--explain"], timeout=15))
    detail = json.loads(subprocess.check_output([ezc, "explain", src, "--json"], timeout=15))
    assert detail == report
    assert report["time"] == ("O(N^2)" if name == "declarative" else "O(N)"), report
    assert report["extra_space"] == "O(1)" and report["default_int"] == "i64"
    assert report["fused_loops"] == int(pid == 35159 and name in STRATEGY)
    items = report.get("aggregates", [])
    if name in STRATEGY:
        request = STRATEGY[name]
        selected = "reference" if request == "reference" else "prefix"
        assert len(items) == (2 if pid == 35159 else 1), items
        assert all(x["requested"] == request and x["selected"] == selected for x in items), items
    return report


def export(ezc, src, profile):
    return subprocess.check_output([ezc, "export", src, "--target", "cpp", "--"+profile], timeout=30)


def compile_program(ezc, cxx, wd, pid, name, profile, batched):
    src = source(pid, name)
    if name == "reference":
        code = src.read_bytes()
        if batched:
            # Keep the algorithm intact. Isolate each call's automatic storage.
            code = code.replace(b"int main()", b"int once()").rstrip()
            assert code.endswith(b"}")
            code = code[:-1]+b"""    return 0;
}
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int cases;
    if (!(std::cin >> cases)) return 1;
    while (cases--) if (once()) return 1;
}
"""
    else:
        if batched:
            data = src.read_text(encoding="utf8")
            src = wd/"batch.ez"
            src.write_text("read tests: int\nrepeat tests:\n"+indent(data, "    "), encoding="utf8")
        code = export(ezc, src, profile)
    tag = f"{pid}-{name}-{profile}-{'batch' if batched else 'single'}"
    cpp = wd/(tag+".cpp")
    cpp.write_bytes(code)
    exe = wd/(tag+".exe")
    subprocess.run([cxx, "-std=c++20", "-O2" if profile == "release" else "-O0", cpp, "-o", exe],
                   cwd=wd, check=True, timeout=180)
    return exe, digest(code)


def verify(exe, data, expected):
    run = subprocess.run([exe], input=data, capture_output=True, timeout=25)
    actual = run.stdout.replace(b"\r\n", b"\n")
    if run.returncode or actual != expected:
        got, want = actual.splitlines(), expected.splitlines()
        bad = next((i for i,pair in enumerate(zip(got,want)) if pair[0] != pair[1]), min(len(got), len(want)))
        raise AssertionError((exe.name, run.returncode, bad, want[bad:bad+1], got[bad:bad+1], run.stderr[:300]))


def check(ezc, cxx, wd, pid):
    corpus = list(tiny(pid))
    data = (str(len(corpus))+"\n"+"".join(s+"\n" for _,s,_ in corpus)).encode()
    expected = "".join(f"{v}\n" for _,_,v in corpus).encode()
    single = list(standalone(pid))
    result = dict(id=pid, batch=Counter(k for k,_,_ in corpus),
                  batch_input_sha256=digest(data), batch_output_sha256=digest(expected),
                  single=[dict(kind=k, length=len(s), sha256=digest((s+"\n").encode()), answer=v)
                          for k,s,v in single], variants={})
    for name in VARIANTS:
        entry = dict(source_sha256=digest(source(pid,name).read_bytes()), profiles={})
        if name != "reference":
            entry["explain"] = explain(ezc, pid, name)
        for profile in ("release", "debug") if name != "reference" else ("release",):
            exe, batch_hash = compile_program(ezc, cxx, wd, pid, name, profile, True)
            verify(exe, data, expected)
            exe, single_hash = compile_program(ezc, cxx, wd, pid, name, profile, False)
            counts = Counter()
            for kind, word, answer in single:
                if kind == "maximum" and name == "declarative":
                    continue  # Deliberately quadratic reference. Never time it at n=10^6.
                verify(exe, (word+"\n").encode(), f"{answer}\n".encode())
                counts[kind] += 1
            entry["profiles"][profile] = dict(batch_cpp_sha256=batch_hash, cpp_sha256=single_hash,
                                              batch=len(corpus), single=counts)
        result["variants"][name] = entry
        print("PASS", pid, name, dict(result["batch"]), flush=True)
    return result


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    if not __debug__ or args.out and args.out.exists():
        p.error("enable Python assertions and choose a new JSON file")
    ezc = args.ezc.resolve(strict=True)
    compiler = shutil.which(args.cxx)
    if not compiler:
        p.error("C++ compiler unavailable")
    cxx = Path(compiler).absolute()
    with tempfile.TemporaryDirectory(prefix="ez-count-") as tmp:
        results = [check(ezc, cxx, Path(tmp), pid) for pid in LIMIT]
    if args.out:
        summary = dict(version=1, seed=SEED, correct=True, accepted_boj=False,
                       compiler=subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
                       ezc=subprocess.check_output([ezc, "--version"], text=True).strip(),
                       ezc_sha256=digest(ezc.read_bytes()), python=platform.python_version(),
                       test_sha256=digest(Path(__file__).read_bytes()), oracle_sha256=digest((BASE/"oracle.py").read_bytes()),
                       results=results)
        with args.out.open("x", encoding="utf8") as f:
            json.dump(summary, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
