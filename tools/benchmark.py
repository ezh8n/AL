"""Measure the paired BOJ Release and Debug comparisons on Linux, one compiler per run."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from time import strftime

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {10999: ("intervals.py", "interval"), 12865: ("knapsack.py", "dp")}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--all", action="store_true")
    mode.add_argument("--problem", type=int, choices=TARGETS)
    p.add_argument("--ezc", type=Path, default=ROOT/"build/ezc")
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", type=Path, help="output directory, never replaces results")
    p.add_argument("--quick", action="store_true", help="smoke only, do not publish timings")
    args = p.parse_args()
    if not __debug__ or sys.platform != "linux":
        p.error("requires Linux and Python assertions")
    compiler = shutil.which(args.cxx)
    if not compiler or not args.ezc.is_file():
        p.error("check --ezc and --cxx")
    compiler = Path(compiler).absolute()
    version = subprocess.check_output([compiler, "--version"], text=True)
    tag = "clang" if "clang" in version.lower() else "gcc" if "Free Software Foundation" in version else "cxx"
    dest = args.out or ROOT/"benchmarks/results"/strftime("local-%Y%m%d-%H%M%S")
    selected = TARGETS if args.all else [args.problem]
    commands = []
    for pid in selected:
        script, key = TARGETS[pid]
        out = dest/f"ps-{key}-bench-{tag}.json"
        if out.exists():
            p.error(f"results already exist: {out}")
        cmd = [sys.executable, "-B", ROOT/"benchmarks"/script, "--ezc", args.ezc.resolve(),
               "--cxx", compiler, "--out", out]
        commands.append(cmd+["--quick"] if args.quick else cmd)
    dest.mkdir(parents=True, exist_ok=True)
    for command in commands:
        subprocess.run(command, check=True)
    print(dest.resolve())


if __name__ == "__main__":
    main()
