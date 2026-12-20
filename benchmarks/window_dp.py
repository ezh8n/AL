"""Compare inferred, forced rolling and reference storage of window_dp.ez on Linux."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time

from forward_dp import FLAGS, EZ_FLAGS, H, W, digest, summarize

SOURCE = "examples/functions/window_dp.ez"
PLANS = {"auto": ("ring", 3), "rolling": ("ring", 4), "reference": ("reference", H)}


def oracle(h, w):
    # Each three-step jump gains one point and one initial column over normal moves.
    return h - 1 + 2 * min((h-1)//3, w-1)


def build(args, wd, mode):
    source = (args.root / SOURCE).read_bytes().replace(b"using auto", b"using "+mode.encode())
    program = wd / "input.ez"
    program.write_bytes(source)
    plan, = json.loads(subprocess.check_output(
        [args.ezc, "check", program, "--explain"], timeout=60))["dp"]
    chosen, rows = PLANS[mode]
    if plan["selected"] != chosen or plan["requested"] != mode or (
            chosen == "ring" and f"ring_rows={rows}," not in plan["reason"]):
        raise ValueError(plan)
    start = time.perf_counter_ns()
    generated = subprocess.check_output([args.ezc, "emit", program, *EZ_FLAGS], timeout=60)
    cpp = wd / "program.cpp"
    cpp.write_bytes(generated)
    emitted = time.perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", wd / mode], check=True, timeout=240)
    built = time.perf_counter_ns()
    for h, w in ((1,1), (2,W), (H,1), (13,3), (4,9), (3,8)):
        got = subprocess.check_output([wd / mode], input=f"{h} {w}\n".encode(), timeout=30)
        if got != f"{oracle(h,w)}\n".encode():
            raise ValueError((mode,h,w,got))
    return dict(plan=plan, planned_table_cells=rows*W, source_sha256=digest(source),
                cpp_sha256=digest(generated), cpp_bytes=len(generated),
                binary_sha256=digest((wd / mode).read_bytes()), binary_bytes=(wd / mode).stat().st_size,
                emit_ns=emitted-start, compile_ns=built-emitted)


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
    data, expected = f"{H} {W}\n".encode(), f"{oracle(H,W)}\n".encode()
    launcher = args.root / "benchmarks/measure.cpp"
    compiler = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    modes = list(PLANS)
    order = [modes, modes[::-1]]
    for index in range(len(modes)):
        row = modes[index:]+modes[:index]
        order.extend([row, row[::-1]])
    with tempfile.TemporaryDirectory(prefix="ez-window-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, launcher, "-o", wd / "measure"], check=True, timeout=120)
        builds = {mode: build(args, wd, mode) for mode in modes}
        load_before = os.getloadavg()
        samples = {mode: [] for mode in modes}
        for row in order:
            for mode in row:
                run = subprocess.run([wd / "measure", wd / mode], input=data, capture_output=True,
                                     check=True, timeout=120)
                if run.stdout != expected:
                    raise ValueError((mode, run.stdout, expected))
                ns, user, system, rss = map(int, run.stderr.split())
                samples[mode].append([ns, user, system, rss])
        load_after = os.getloadavg()
    results = {mode: dict(wall_ns=summarize([r[0] for r in rows[2:]]),
                          peak_bytes=summarize([r[3] for r in rows[2:]]), samples=rows)
               for mode, rows in samples.items()}
    for mode, result in results.items():
        print(mode, result["wall_ns"], result["peak_bytes"])
    report = dict(version=1, correct=True, source=SOURCE, h=H, w=W, expected=int(expected),
                  oracle="h-1 + 2*min((h-1)//3, w-1)", extra_shapes_per_mode=6,
                  input_sha256=digest(data), output_sha256=digest(expected),
                  compiler=compiler, flags=FLAGS, ez_flags=EZ_FLAGS, machine=platform.machine(),
                  kernel=platform.release(), python=platform.python_version(),
                  ezc_sha256=digest(args.ezc.read_bytes()), launcher_sha256=digest(launcher.read_bytes()),
                  script_sha256=digest(Path(__file__).read_bytes()),
                  common_sha256=digest(Path(__file__).with_name("forward_dp.py").read_bytes()),
                  builds=builds, warmups=2, trials=6, order=order, load_before=load_before,
                  load_after=load_after, sample_columns=["wall_ns","user_us","system_us","peak_bytes"],
                  note="First two rows are warmups, excluded from summaries. Wall and RSS include "
                       "process startup and I/O under shared host load. Table cells inferred from plan.",
                  results=results)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
