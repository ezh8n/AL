"""Local-only interval differential checks. No submission or network access."""
import argparse
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import platform
import random
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BOJ = ROOT / "solutions/boj"
IDS = (10999, 2042, 1395, 12844, 13925, 16975)
SEED = 1099901
FLAGS = ["-std=c++20", "-O2"]
LOW, HIGH, MOD = -(1 << 63), (1 << 63)-1, 1000000007
QUERY = {10999: 2, 2042: 2, 1395: 1, 12844: 2, 13925: 4, 16975: 2}


def metadata(pid):
    return json.loads((BOJ / str(pid) / "problem.json").read_text(encoding="utf8"))


def digest(raw):
    return sha256(raw).hexdigest()


def lines(values):
    return "".join(f"{x}\n" for x in values).encode()


@dataclass
class Case:
    pid: int
    kind: str
    values: list
    # For a limit case each cell represents a constant block of this width.
    widths: list
    # Internal indices refer to blocks, zero-based and half-open.
    ops: list

    def raw(self):
        pid = self.pid
        edges = [0, *itertools.accumulate(self.widths)]
        n = edges[-1]
        if pid in (10999, 2042):
            updates = sum(op == 1 for op, *_ in self.ops)
            out = bytearray(f"{n} {updates} {len(self.ops)-updates}\n".encode())
            for value, width in zip(self.values, self.widths):
                out.extend(f"{value}\n".encode() * width)
        elif pid == 1395:
            out = bytearray(f"{n} {len(self.ops)}\n".encode())
        else:
            out = bytearray(f"{n}\n".encode())
            for value, width in zip(self.values, self.widths):
                out.extend(f"{value} ".encode() * width)
            out[-1:] = b"\n"
            out.extend(f"{len(self.ops)}\n".encode())
        for op, a, b, value in self.ops:
            l, r = edges[a]+1, edges[b]
            if pid == 12844:
                l, r = l-1, r-1
            if pid == 2042 and op == 1:
                row = f"1 {l} {value}"
            elif pid == 16975 and op == 2:
                row = f"2 {l}"
            elif pid == 1395 or op == QUERY[pid]:
                row = f"{op} {l} {r}"
            else:
                row = f"{op} {l} {r} {value}"
            out.extend((row + "\n").encode())
        return bytes(out)

    def answer(self):
        """Direct Python integer model. Never wrap an intermediate signed value."""
        pid, widths, cells = self.pid, self.widths, self.values.copy()
        result = []
        for op, a, b, value in self.ops:
            if op == QUERY[pid]:
                if pid == 16975:
                    total = cells[a]
                elif pid == 12844:
                    total = 0
                    for i in range(a, b):
                        if widths[i] % 2:
                            total ^= cells[i]
                else:
                    total = sum(cells[i] * widths[i] for i in range(a, b))
                    if pid == 13925:
                        total %= MOD
                assert LOW <= total <= HIGH
                result.append(total)
            elif pid == 2042:
                assert widths[a] == 1
                cells[a] = value
            else:
                for i in range(a, b):
                    if pid == 1395:
                        cells[i] = 1-cells[i]
                    elif pid == 12844:
                        cells[i] ^= value
                    elif pid == 13925:
                        if op == 1:
                            cells[i] = (cells[i]+value) % MOD
                        elif op == 2:
                            cells[i] = cells[i]*value % MOD
                        else:
                            cells[i] = value
                    else:
                        cells[i] += value
        return lines(result)


def number(pid, rng, initial=False):
    if pid == 1395:
        return 0
    if pid == 12844:
        return rng.randint(0, 100000)
    if pid == 13925:
        return rng.randint(1, 10**9)
    if pid == 16975:
        return rng.randint(1 if initial else -10**6, 10**6)
    return rng.randint(-10**9, 10**9)


def operations(pid, widths, count, rng):
    n = len(widths)
    singles = [i for i, width in enumerate(widths) if width == 1]
    for j in range(count):
        # Exactly half queries for M=K. Force full and singleton ranges too.
        a, b = sorted(rng.sample(range(n+1), 2))
        if j % 31 == 0:
            a, b = 0, n
        elif j % 31 == 1:
            a = rng.choice(singles)
            b = a+1
        if j % 2:
            yield QUERY[pid], a, b, 0
        else:
            if pid == 2042:
                a = rng.choice(singles)
                b = a+1
            update = rng.randint(1, 3) if pid == 13925 else int(pid != 1395)
            yield update, a, b, number(pid, rng)


def limit_case(pid, seed, size=None):
    # All operation boundaries align with these independent constant blocks.
    # Thus each block can be updated literally, even for half a million queries.
    spec = metadata(pid)
    n = size or spec["max_n"]
    rng = random.Random(seed+pid)
    cuts = {0, 1, n-1, n}
    for _ in range(512 if pid in (10999, 2042) else 48):
        x = rng.randrange(1, n)
        cuts.update((x, x+1))
    edges = sorted(cuts)
    widths = [b-a for a, b in zip(edges, edges[1:])]
    values = [number(pid, rng, True) for _ in widths]
    ops = list(operations(pid, widths, spec["max_operations"], rng))
    return Case(pid, "limit", values, widths, ops)


def small_cases(pid, seed, random_cases):
    def case(kind, values, ops):
        return Case(pid, kind, list(values), [1]*len(values), ops)

    if pid == 10999:
        # Parent sum, pending tag, weighted update and prefix differences overflow i64.
        yield case("i64", [HIGH, HIGH, LOW, LOW], [
            (2, 0, 4, 0), (1, 0, 4, HIGH), (2, 2, 3, 0), (1, 0, 4, 1),
            (2, 2, 4, 0), (1, 0, 4, LOW), (2, 0, 4, 0), (1, 0, 1, LOW),
            (2, 0, 1, 0), (1, 1, 2, LOW), (2, 0, 2, 0)])
    if pid == 2042:
        yield case("i64", [HIGH, HIGH, LOW], [
            (2, 0, 3, 0), (1, 0, 1, LOW), (2, 0, 2, 0), (2, 2, 3, 0)])
    # Exhaust all ordered pairs of update types and intervals on three cells.
    ranges = [(i, j) for i in range(3) for j in range(i+1, 4)]
    updates = []
    for i, j in ranges:
        if pid == 2042 and j != i+1:
            continue
        for op in ([1, 2, 3] if pid == 13925 else [int(pid != 1395)]):
            updates.append((op, i, j, [0, 1000000000, 7, 3][op] if pid == 13925 else 5))
    ops = []
    for first, last in itertools.product(updates, repeat=2):
        ops.extend((first, last))
        ops.extend((QUERY[pid], i, j, 0) for i, j in ranges if pid != 16975 or i+1 == j)
    yield case("pairs", [0]*3 if pid == 1395 else [1, 2, 3], ops)
    # Exhaust binary initial states of length 1 and 2 and inspect every range.
    q = QUERY[pid]
    for n in ([2] if pid == 1395 else [1, 2]):
        alphabet = [0] if pid == 1395 else [1, 2]
        for values in itertools.product(alphabet, repeat=n):
            ops = [(q, i, j, 0) for j in range(1, n+1) for i in range(j)
                   if pid != 16975 or j == i+1]
            update = {1395: 0, 13925: 3}.get(pid, 1)
            yield case("small", values, ops+[(update, 0, 1, 1)]+ops)
    if pid == 13925:
        yield case("composition", [1, 2, 3, 4], [
            (2, 0, 4, 10**9), (1, 0, 4, 123), (3, 1, 4, 10**9),
            (1, 1, 4, 7), (4, 1, 3, 0), (2, 0, 4, 10**9), (4, 0, 4, 0)])
    rng = random.Random(seed+pid)
    for _ in range(random_cases):
        n = rng.randint(2, 32)
        values = [number(pid, rng, True) for _ in range(n)]
        ops = list(operations(pid, [1]*n, 2*rng.randint(5, 80), rng))
        yield case("random", values, ops)


def compile_source(args, source, dest, debug=False):
    raw = source.read_bytes()
    if source.suffix == ".ez":
        assert b'import cpp' not in raw and b'extern cpp' not in raw and b'cpp {' not in raw
        subprocess.run([args.ezc, "check", source], check=True)
        cpp = dest.with_suffix(".cpp")
        subprocess.run([args.ezc, "export", source, "--target", "cpp",
                        "--debug" if debug else "--release", "-o", cpp], check=True)
    else:
        cpp = source
    subprocess.run([args.cxx, "-std=c++20", "-O0" if debug else "-O2", cpp, "-o", dest],
                   cwd=dest.parent, check=True, timeout=150)
    return {"source_sha256": digest(raw), "cpp_sha256": digest(cpp.read_bytes()),
            "binary_sha256": digest(dest.read_bytes())}


def save_failure(args, program, case, raw, expected, result):
    folder = Path(tempfile.mkdtemp(prefix="ez-interval-failure-"))
    (folder / "original.in").write_bytes(raw)
    (folder / "expected.out").write_bytes(expected)
    (folder / "actual.out").write_bytes(result.stdout)
    (folder / "error.txt").write_bytes(result.stderr)
    # Delete whole operations only. Keep output guarantees and operation counts valid.
    shrunk, smaller, want, got = case, raw, expected, result.stdout
    for _ in range(24):
        if not shrunk or len(shrunk.ops) < 2:
            break
        mid = len(shrunk.ops)//2
        for part in (shrunk.ops[:mid], shrunk.ops[mid:]):
            if not any(row[0] == QUERY[case.pid] for row in part):
                continue
            if case.pid in (10999, 2042) and all(row[0] == 2 for row in part):
                continue
            trial = replace(shrunk, ops=part)
            try:
                new_expected = trial.answer()
            except AssertionError:
                continue
            new_raw = trial.raw()
            check = subprocess.run([program], input=new_raw, capture_output=True, timeout=30)
            if check.returncode == result.returncode and (check.returncode or check.stdout.split() != new_expected.split()):
                shrunk, smaller, want, got = trial, new_raw, new_expected, check.stdout
                break
        else:
            break
    (folder / "reduced.in").write_bytes(smaller)
    (folder / "reduced.expected").write_bytes(want)
    (folder / "reduced.actual").write_bytes(got)
    (folder / "failure.json").write_text(json.dumps(dict(args.provenance, program=program.name,
        exit_code=result.returncode, reason="runtime" if result.returncode else "wrong output")), encoding="utf8")
    raise AssertionError(f"{program.name} failure evidence: {folder}")


def verify(args, wd, pid):
    spec, root = metadata(pid), BOJ / str(pid)
    programs, builds = {}, {}
    for name in [*spec["variants"], "reference.cpp"]:
        src = root / name
        profiles = ("release", "debug") if src.suffix == ".ez" else ("release",)
        for profile in profiles:
            key = src.stem + "-" + profile
            programs[key] = wd / f"{pid}-{key}.exe"
            builds[key] = compile_source(args, src, programs[key], profile == "debug")
    counts, limits, corpus = Counter(), {}, sha256()
    coverage = Counter()

    def compare(case, kind, raw, expected):
        corpus.update(sha256(raw).digest()+sha256(expected).digest())
        counts[kind] += 1
        for key, program in programs.items():
            if kind == "limit" and ("debug" in key or (pid != 10999 and key == "reference-release")):
                continue
            if kind == "limit" and platform.system() == "Linux":
                path = wd / "limit.in"
                path.write_bytes(raw)
                with path.open("rb") as f:
                    r = subprocess.run([wd / "measure", program], stdin=f, cwd=wd, capture_output=True, timeout=60)
                if not r.returncode:
                    wall, user, system, peak = map(int, r.stderr.split())
                    limits[key] = dict(wall_ns=wall, peak_bytes=peak, user_us=user, system_us=system,
                                       within_time=wall <= spec["time_ms"]*10**6,
                                       within_memory=0 < peak <= spec["memory_mb"]*2**20)
            else:
                r = subprocess.run([program], input=raw, cwd=wd, capture_output=True, timeout=60)
            if r.returncode or r.stdout.split() != expected.split():
                save_failure(args, program, case, raw, expected, r)
            coverage[key] += 1

    sample = spec["sample"]
    compare(None, "sample", (root / sample["input"]).read_bytes(), (root / sample["output"]).read_bytes())
    for case in small_cases(pid, args.seed, args.cases):
        compare(case, case.kind, case.raw(), case.answer())
    if pid == 10999:
        # Empty range is outside BOJ's input grammar. Exercise the actual implementations.
        for name, prefix in (("manual", ""), ("library", "import ez.ds\n")):
            if name == "manual":
                prefix = (root / "manual.ez").read_text(encoding="utf8").split("read n,", 1)[0]
                start, add, get = "build", "increase", "total"
            else:
                start, add, get = "lazy_build_wrap", "lazy_add_wrap", "lazy_sum_wrap"
            src = wd / (name + "-empty.ez")
            src.write_text(prefix + f"""
a: int[-1..=1] = 4
t: int[16] = 0
z: int[16] = 0
ignored = {start}(a,t,1,-1,2)
ignored = {add}(t,z,1,-1,2,0,0,-123)
print {get}(t,z,1,-1,2,-1,2), {get}(t,z,1,-1,2,0,0)
ignored = {add}(t,z,1,-1,2,-1,2,0)
print {get}(t,z,1,-1,2,-1,2)
""", encoding="utf8")
            target = wd / (name + "-empty.exe")
            compile_source(args, src, target)
            assert subprocess.check_output([target], cwd=wd).split() == [b"12", b"0", b"12"]
    maximum = None
    if args.max:
        case = limit_case(pid, args.seed)
        raw, answer = case.raw(), case.answer()
        compare(case, case.kind, raw, answer)
        maximum = dict(n=sum(case.widths), operations=len(case.ops), queries=len(answer.splitlines()),
                       stdin_bytes=len(raw), stdin_sha256=digest(raw), stdout_sha256=digest(answer), runs=limits)
    passed = bool(limits) and all(v["within_time"] and v["within_memory"] for v in limits.values())
    status = "VERIFIED_LOCAL" if passed else "LIMIT_TESTED" if args.max else "DIFFERENTIAL_PASSED"
    print(pid, status, dict(counts), {k: round(v["wall_ns"]/1e6, 2) for k,v in limits.items()}, flush=True)
    return dict(id=pid, variants=spec["variants"], status=status, accepted_boj=False, correct=True,
                cases=dict(counts), executions=dict(coverage), builds=builds, maximum=maximum,
                corpus_sha256=corpus.hexdigest(), empty_interval_checks=2 if pid == 10999 else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--problem", type=int, choices=IDS, action="append")
    parser.add_argument("--max", action="store_true", help="also run maximum N and operation counts")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--cases", type=int, default=20)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--revision", help="optional source revision for evidence")
    args = parser.parse_args()
    if not __debug__ or args.cases < 1 or (args.out and args.out.exists()):
        parser.error("enable Python assertions, use >=1 random case and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    args.cxx = Path(shutil.which(args.cxx)).absolute()
    args.provenance = dict(version=1, platform=platform.platform(), python=platform.python_version(),
                           ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                           ezc_sha256=digest(args.ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                           cxx=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                           seed=args.seed, revision=args.revision, flags={"debug": "-O0", "release": "-O2"})
    with tempfile.TemporaryDirectory(prefix="ez-intervals-") as tmp:
        wd = Path(tmp)
        if args.max and platform.system() == "Linux":
            subprocess.run([args.cxx, *FLAGS, ROOT / "benchmarks/measure.cpp", "-o", wd / "measure"], check=True)
        problems = [verify(args, wd, pid) for pid in dict.fromkeys(args.problem or IDS)]
    if args.out:
        with args.out.open("x", encoding="utf8") as stream:
            json.dump(dict(args.provenance, problems=problems), stream, indent=2)
            stream.write("\n")


if __name__ == "__main__":
    main()
