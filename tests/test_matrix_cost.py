"""Exercise the positive product interval module with arbitrary input origins."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
import shutil
import subprocess
import tempfile

from test_schedules import ROOT, build, generate, large, multiply, verify

SOURCE = ROOT / "benchmarks/interval"
SEED = 1104904
MAX = (1 << 63)-1


def matrix_input(dim):
    return str(len(dim)-1)+"\n"+"".join(f"{a} {b}\n" for a,b in zip(dim, dim[1:]))


def cases():
    for raw, want in generate(11049):
        yield "original", raw, want
    rng = Random(SEED)
    for n in (2, 3, 4, 5, 6, 7, 8, 9):
        for _ in range(3):
            dim = tuple(rng.choice([1, 2, 499, 500, rng.randint(1, 500)]) for _ in range(n+1))
            yield "mixed", matrix_input(dim), multiply(dim)
    yield "limit", *large(11049)
    yield "limit", matrix_input([500]*501), 499*500**3


def compare(exe):
    counts = Counter()
    fingerprint = sha256()
    for kind, raw, want in cases():
        verify(exe, "product", (raw, str(want)))
        counts[kind] += 1
        fingerprint.update(f"{raw}\0{want}\n".encode())
    return {"counts": dict(counts), "corpus_sha256": fingerprint.hexdigest()}


def public_api(args, wd, debug):
    # Call the user module directly, including values outside the CLI's limits.
    for module in ("bounded", "policy"):
        shutil.copyfile(SOURCE/f"{module}.ez", wd/f"{module}.ez")
    src = wd/"probe.ez"
    src.write_text("""from bounded import product_cost
read m: int
read a: int[-7..<m-7]
print product_cost(a)
""", encoding="utf8")
    exe = build(args, wd, src, "probe_"+str(int(debug)), debug)
    tests = [(), (1,), (4, 9), (7, 1, 13, 4, 5), (1, MAX, 1), (1,1,1,MAX//2),
             (2097151,)*3, (10**12, 2, 3), (5, 0, 2), (-1, 8, 2)]
    for dims in tests:
        raw = str(len(dims))+"\n"+" ".join(map(str, dims))+"\n"
        want = (-1 if any(x <= 0 for x in dims) else
                0 if len(dims) < 3 else multiply(dims))
        verify(exe, "axis and bound", (raw, str(want)))
    for data in (b"3\n2097152 2097152 2097152\n", f"3\n{MAX} 2 2\n".encode()):
        failed = subprocess.run([exe], input=data, capture_output=True, timeout=10)
        assert failed.returncode != 0 and not failed.stdout and (b"integer overflow" if debug else b"invalid arithmetic") in failed.stderr, failed
    return len(tests), 2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--cxx", default="g++")
    args = p.parse_args()
    args.ezc = args.ezc.resolve(strict=True)
    if not __debug__:
        p.error("keep Python assertions enabled")
    invalid = ["0\n", "-1\n", "501\n", "1\n0 2\n", "1\n2 501\n",
               "2\n4 3\n1 2\n", "2\n1 2\n2 -5\n"]
    with tempfile.TemporaryDirectory(prefix="product-") as tmp:
        wd = Path(tmp)
        for debug in (True, False):
            exe = build(args, wd, SOURCE/"fast.ez", "chain_"+str(int(debug)), debug)
            summary = compare(exe)
            for raw in invalid:
                verify(exe, "invalid matrix chain", (raw, "-1"))
            api, errors = public_api(args, wd, debug)
            print("PASS", "Debug" if debug else "Release", summary["counts"],
                  len(invalid), "invalid inputs,", api, "module checks,", errors, "overflow diagnostics")


if __name__ == "__main__":
    main()

