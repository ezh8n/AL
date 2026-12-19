"""Compare DP plans over multiple sizes on an optionally pinned Linux CPU."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import tempfile

from dp_expansion import FLAGS, HERE, PLANS, SEED, WARMUPS, build, compare, digest

WIDTHS = {
    "critical_path": [16, 64, 128, 256, 512, 1024, 3600],
    "subtrees": [16, 64, 128, 256, 512, 1024, 6000],
    "adjacent_merge": [8, 32, 64, 128, 256, 384, 500],
    "assignment": [4, 8, 10, 12, 14, 16, 19],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if platform.system() != "Linux" or not __debug__ or args.out.exists():
        parser.error("requires Linux, assertions and a fresh path")
    args.ezc = args.ezc.resolve(strict=True)
    rng = random.Random(SEED)
    trials = 12
    programs = {}
    with tempfile.TemporaryDirectory(prefix="ez-sweep-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
        for name, plan in PLANS.items():
            modes = ["reference", plan]
            builds = {p: build(args, wd, name, p) for p in modes}
            cases = [compare(wd, name, n, modes, trials, rng) for n in WIDTHS[name]]
            programs[name] = dict(builds=builds, cases=cases)
    record = dict(version=1, correct=True, seed=SEED, trials=trials, warmups=WARMUPS,
                  flags=FLAGS, cpu_affinity=sorted(os.sched_getaffinity(0)), os=platform.platform(),
                  compiler=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                  ezc_sha256=digest(args.ezc.read_bytes()),
                  run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                  files={n:digest((HERE/n).read_bytes()) for n in
                         ("dp_sweep.py", "dp_expansion.py", "measure.cpp", "intervals.py")},
                  programs=programs)
    with args.out.open("x", encoding="utf8") as stream:
        json.dump(record, stream, separators=(",", ":"))
        stream.write("\n")


if __name__ == "__main__":
    main()
