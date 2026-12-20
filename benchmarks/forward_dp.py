"""One-row, two-row and full-table evaluation of forward_dp.ez on Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import time

FLAGS = ["-std=c++20", "-O2"]
EZ_FLAGS = ["--release", "--opt"]
STRATEGIES = {"auto": "in_place", "rolling": "rolling", "reference": "reference"}
H, W = 1000, 10000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def summarize(values):
    median = statistics.median(values)
    return dict(median=median, mad=statistics.median(abs(x-median) for x in values),
                minimum=min(values), maximum=max(values))


def oracle(h, w):
    # A path of h-1 transitions earns h-1 plus the starting column's value.
    # To reach column zero, it can move left at most once per transition.
    return h-1 + min(h-1, w-1)


def build(args, wd, source, mode):
    text = source.replace(b"using auto", b"using " + mode.encode())
    ez = wd / "input.ez"
    ez.write_bytes(text)
    plan, = json.loads(subprocess.check_output(
        [args.ezc, "check", ez, "--explain"], timeout=60))["dp"]
    if plan["requested"] != mode or plan["selected"] != STRATEGIES[mode]:
        raise RuntimeError(f"unexpected plan {plan}")
    cpp = wd / "submission.cpp"
    start = time.perf_counter_ns()
    generated = subprocess.check_output([args.ezc, "emit", ez, *EZ_FLAGS], timeout=60)
    cpp.write_bytes(generated)
    emitted = time.perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", wd / mode], check=True, timeout=240)
    built = time.perf_counter_ns()
    executable = (wd / mode).read_bytes()
    # Logical table size follows from the selected layout, not from RSS.
    rows = {"in_place": 1, "rolling": 2, "reference": H}[plan["selected"]]
    for h, w in ((1, 1), (1, W), (H, 1), (13, 5), (4, 9)):
        got = subprocess.check_output([wd / mode], input=f"{h} {w}\n".encode(), timeout=30)
        if got != f"{oracle(h,w)}\n".encode():
            raise RuntimeError((mode, h, w, got))
    return dict(plan=plan, planned_table_cells=rows*W, source_sha256=digest(text),
                cpp_sha256=digest(generated), cpp_bytes=len(generated),
                binary_sha256=digest(executable), binary_bytes=len(executable),
                emit_ns=emitted-start, compile_ns=built-emitted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if platform.system() != "Linux" or args.out.exists():
        parser.error("use Linux and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    src = args.root / "examples/functions/forward_dp.ez"
    source = src.read_bytes()
    launcher = args.root / "benchmarks/measure.cpp"
    if source.count(b"using auto") != 1:
        raise RuntimeError("expected the original automatic plan")
    data = f"{H} {W}\n".encode()
    expected = f"{oracle(H,W)}\n".encode()
    order = list(STRATEGIES)
    # Three cyclic shifts paired with their reverses: twice in each position.
    rounds = [order, order[::-1]]
    for k in range(3):
        rotated = order[k:] + order[:k]
        rounds.extend([rotated, rotated[::-1]])
    compiler = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    with tempfile.TemporaryDirectory(prefix="ez-forward-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, launcher, "-o", wd / "measure"], check=True, timeout=120)
        builds = {mode: build(args, wd, source, mode) for mode in order}
        samples = {mode: [] for mode in order}
        load_before = os.getloadavg()
        for row in rounds:
            for mode in row:
                run = subprocess.run([wd / "measure", wd / mode], input=data, capture_output=True,
                                     check=True, timeout=120)
                if run.stdout != expected:
                    raise RuntimeError((mode, run.stdout, expected))
                ns, user, system, rss = map(int, run.stderr.split())
                samples[mode].append([ns, user, system, rss])
        load_after = os.getloadavg()
    results = {}
    for mode, rows in samples.items():
        results[mode] = dict(wall_ns=summarize([r[0] for r in rows[2:]]),
                             peak_bytes=summarize([r[3] for r in rows[2:]]), samples=rows)
    for mode, row in results.items():
        for field in ("wall_ns", "peak_bytes"):
            row[f"{field}_ratio_to_reference"] = (
                row[field]["median"] / results["reference"][field]["median"])
        print(mode, builds[mode]["plan"]["selected"], row["wall_ns"], row["peak_bytes"])
    report = dict(version=1, correct=True, source="examples/functions/forward_dp.ez",
                  h=H, w=W, expected=int(expected), oracle="h-1 + min(h-1, w-1)",
                  extra_shapes_per_mode=5, input_sha256=digest(data), output_sha256=digest(expected),
                  compiler=compiler, flags=FLAGS, ez_flags=EZ_FLAGS,
                  ezc_sha256=digest(args.ezc.read_bytes()), launcher_sha256=digest(launcher.read_bytes()),
                  script_sha256=digest(Path(__file__).read_bytes()), machine=platform.machine(),
                  kernel=platform.release(), python=platform.python_version(),
                  builds=builds, warmups=2, trials=6, order=rounds, load_before=load_before,
                  load_after=load_after, sample_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                  note="Warmups are included in samples and order, excluded from summaries. "
                       "Elapsed time and peak RSS include process startup and I/O. "
                       "Not isolated from host load. Planned table cells are inferred from the plan.",
                  results=results)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
