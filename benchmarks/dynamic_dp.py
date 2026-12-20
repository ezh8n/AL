"""Measure a runtime choice of row count using the same binary for every input."""
import argparse
import itertools
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time

from forward_dp import FLAGS, EZ_FLAGS, digest, summarize

SOURCE = "examples/functions/dynamic_dp.ez"
SHAPE = (1000, 10000, 7, 3)
MODES = {"auto": "max(1,k,p+1)", "rolling": "max(1+1,k+1,p+1)", "reference": None}


def oracle(h, w, k, p):
    # At column zero, u leftward jumps and v rightward jumps require
    # starting at u-v. For w>1: move left to zero, then pair right and left.
    t = h-1
    if w == 1:
        return t
    best = t
    for u in range(t//k+1):
        v = min(u, (t-u*k)//p)
        if u-v < w:
            best = max(best, t+2*u+v)
    return best


def stdin(shape):
    return (" ".join(map(str,shape))+"\n").encode()


def build(args, wd, mode):
    source = (args.root/SOURCE).read_bytes().replace(b"using auto", b"using "+mode.encode())
    src, cpp, exe = wd/"input.ez", wd/"test.cpp", wd/mode
    src.write_bytes(source)
    plan, = json.loads(subprocess.check_output([args.ezc, "check", src, "--explain"], timeout=60))["dp"]
    if plan["requested"] != mode or plan["selected"] != ("ring" if MODES[mode] else "reference"):
        raise ValueError(plan)
    if MODES[mode] and "ring_rows="+MODES[mode]+"," not in plan["reason"]:
        raise ValueError(plan)
    start = time.perf_counter_ns()
    output = subprocess.check_output([args.ezc, "emit", src, *EZ_FLAGS], timeout=60)
    cpp.write_bytes(output)
    emitted = time.perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", exe], check=True, timeout=240)
    built = time.perf_counter_ns()
    for shape in ((1,1,1,1), (1000,1,1,1), (80,2,2,2), (80,5,7,2), (80,5,2,7), (9,10,9,9)):
        got = subprocess.check_output([exe], input=stdin(shape), timeout=30)
        if got != f"{oracle(*shape)}\n".encode():
            raise ValueError((mode,shape,got))
    h,w,k,p = SHAPE
    rows = {"auto": max(k,p+1), "rolling": max(k,p)+1, "reference": h}[mode]
    return dict(plan=plan, planned_table_cells=min(h,rows)*w, source_sha256=digest(source),
                cpp_sha256=digest(output), cpp_bytes=len(output), binary_sha256=digest(exe.read_bytes()),
                binary_bytes=exe.stat().st_size, emit_ns=emitted-start, compile_ns=built-emitted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if platform.system() != "Linux" or args.out.exists():
        parser.error("use Linux and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    data, expected = stdin(SHAPE), f"{oracle(*SHAPE)}\n".encode()
    compiler = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    launcher = args.root/"benchmarks/measure.cpp"
    order = [list(MODES), list(reversed(MODES)), *itertools.permutations(MODES)]
    with tempfile.TemporaryDirectory(prefix="ez-dynamic-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx,*FLAGS,launcher,"-o",wd/"measure"],check=True,timeout=120)
        builds = {mode: build(args,wd,mode) for mode in MODES}
        samples = {mode: [] for mode in MODES}
        load_before = os.getloadavg()
        for row in order:
            for mode in row:
                run = subprocess.run([wd/"measure",wd/mode], input=data, capture_output=True,
                                     check=True, timeout=120)
                if run.stdout != expected:
                    raise ValueError((mode,run.stdout,expected))
                ns,user,system,rss = map(int,run.stderr.split())
                samples[mode].append([ns,user,system,rss])
        load_after = os.getloadavg()
    results = {mode: dict(wall_ns=summarize([r[0] for r in rows[2:]]),
                          peak_bytes=summarize([r[3] for r in rows[2:]]), samples=rows)
               for mode,rows in samples.items()}
    for mode,row in results.items():
        print(mode,row["wall_ns"],row["peak_bytes"])
    report = dict(version=1, correct=True, source=SOURCE, h=SHAPE[0], w=SHAPE[1], k=SHAPE[2], p=SHAPE[3],
                  expected=int(expected), oracle="enumerate counts of feasible jumps", extra_shapes_per_mode=6,
                  input_sha256=digest(data), output_sha256=digest(expected),
                  compiler=compiler, flags=FLAGS, ez_flags=EZ_FLAGS, machine=platform.machine(),
                  kernel=platform.release(), python=platform.python_version(),
                  ezc_sha256=digest(args.ezc.read_bytes()), launcher_sha256=digest(launcher.read_bytes()),
                  script_sha256=digest(Path(__file__).read_bytes()),
                  common_sha256=digest(Path(__file__).with_name("forward_dp.py").read_bytes()),
                  builds=builds, warmups=2, trials=6, order=order, load_before=load_before,
                  load_after=load_after, sample_columns=["wall_ns","user_us","system_us","peak_bytes"],
                  note="First two rows are warmups, excluded from summaries. Wall and peak RSS include "
                       "process startup and I/O under shared host load. Table cells inferred from plan.",
                  results=results)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
