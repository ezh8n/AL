"""Recheck normalized M2 exports and seeded input across OS and C++ builds."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "benchmarks/results/m2-portability.json"


def digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--alc", type=Path, required=True)
    args = parser.parse_args()
    alc = args.alc.resolve()

    def run(*argv, data=None):
        return subprocess.check_output([alc, *argv], input=data, timeout=90)

    checks = {}
    for source in sorted((ROOT / "examples").glob("*.al")):
        for profile in ("--debug", "--release"):
            for flags in ([], ["--opt"]):
                code = run("export", source, "--target", "cpp", profile, *flags)
                assert code == run("emit", source, profile, *flags)
                checks[source.name + profile + "".join(flags)] = digest(code)

    grid = ROOT / "examples/grid.al"
    for mode in ([], ["--boundary"]):
        raw = run("generate", grid, "--seed", "20261219", "--count", "10000", *mode)
        stats = run("validate", grid, "--stats", "--count", "10000", data=raw).splitlines()
        rows = raw.splitlines()
        assert len(stats) == len(rows) == 10000
        shapes = set()
        for case, (line, result) in enumerate(zip(rows, stats), 1):
            h, w, *values = map(int, line.split())
            shapes.add((h, w))
            assert 0 <= h <= 20 and 0 <= w <= 20 and len(values) == h*w
            assert all(-10 <= x <= 10 for x in values)
            assert json.loads(result) == dict(case=case, tokens=2+h*w, array_elements=h*w,
                                              array_bytes=8*h*w, time_ns=0, memory_bytes=0)
        checks["grid" + "".join(mode)] = dict(input_sha256=digest(raw), shapes=len(shapes))

    expected = json.loads(REFERENCE.read_text(encoding="utf-8"))
    diff = sorted(k for k in checks.keys() | expected.keys() if checks.get(k) != expected.get(k))
    if diff:
        raise AssertionError(("portability baseline changed", diff))
    print(f"PASS: {len(checks)-2} exports, 10,000 random and 10,000 boundary grids")


if __name__ == "__main__":
    main()
