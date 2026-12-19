"""Linux native M6 instrumentation cost, same program/input/flags, paired order."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import re
from statistics import median
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = ROOT / "examples/m6/prefix.ez"
SEED = 611
MODES = ("release", "contracts", "budget0", "trace")
FLAGS = ["-std=c++20", "-O2"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(ezc, cxx, folder):
    subprocess.run([cxx, *FLAGS, HERE / "measure.cpp", "-o", folder / "measure"], check=True)
    clean = folder / "unannotated.ez"
    text = SOURCE.read_text(encoding="utf-8")
    clean.write_text(re.sub(r"^[ \t]*(?:contract|invariant|decreases|ensures|track|observe) .*$",
                            "", text, flags=re.M), encoding="utf-8")
    builds = {}
    for name, profile in (("release", "--release"), ("contracts", "--debug"), ("trace", "--trace")):
        data = subprocess.check_output([ezc, "emit", SOURCE, profile])
        if name == "release":
            assert data == subprocess.check_output([ezc, "emit", clean, profile])
            assert b"ez_contract" not in data and b"ez_trace" not in data
        cpp, exe = folder / (name + ".cpp"), folder / name
        cpp.write_bytes(data)
        subprocess.run([cxx, *FLAGS, cpp, "-o", exe], check=True)
        builds[name] = {"source_bytes": len(data), "source_sha256": digest(data),
                        "binary_bytes": exe.stat().st_size, "binary_sha256": digest(exe.read_bytes())}
    return builds


def check_log(path, mode, ending, best):
    data = path.read_bytes()
    lines = data.splitlines()
    assert lines[0] == b"EZTRACE 1" and lines[-1] == b"F"
    if mode == "budget0":
        assert len(lines) == 8 and lines[1] == b"L"
    else:
        assert len(lines) == 2 * len(ending) + 7
        for i, (current, maximum) in enumerate(zip(ending, best)):
            for j, kind, obj, value in ((1, b"T", b"dp", current), (2, b"O", b"prefix", maximum)):
                tag, name, line, col, key, after = lines[i * 2 + j].split()
                assert (tag, name, int(key), int(after)) == (kind, obj, i, value)
                assert int(line) > 0 and int(col) > 0
    counts = [1, len(best) + 1, len(best) + 1, 1, len(best)]
    for row, count in zip(lines[-6:-1], counts):
        assert row.startswith(b"C ") and row.endswith(b"passed " + str(count).encode())
    return {"bytes": len(data), "sha256": digest(data)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--n", type=int, default=50000)
    p.add_argument("--trials", type=int, default=11)
    args = p.parse_args()
    if platform.system() != "Linux" or not 1 <= args.n <= 50000 or args.trials < 3:
        p.error("requires Linux, n=1..50000, trials >= 3")
    rng = random.Random(SEED)
    xs = [rng.randint(-1000, 1000) for _ in range(args.n)]
    raw = (str(args.n) + "\n" + " ".join(map(str, xs)) + "\n").encode()
    # Independent prefix-minimum oracle for each nonempty suffix and prefix.
    prefix = minimum = 0
    ending, best = [], []
    for x in xs:
        prefix += x
        ending.append(prefix - minimum)
        best.append(max(best[-1], ending[-1]) if best else ending[-1])
        minimum = min(minimum, prefix)
    answer = (str(best[-1]) + "\n").encode()
    ezc = args.ezc.resolve()
    host = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                 if s.startswith("model name")), "unknown")
    compiler = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    rows, logs = [], {}
    with tempfile.TemporaryDirectory(prefix="ez-m6-") as tmp:
        wd = Path(tmp)
        builds = prepare(ezc, args.cxx, wd)
        (wd / "input").write_bytes(raw)
        for trial in range(-2, args.trials):
            order = list(MODES)
            rng.shuffle(order)
            for position, mode in enumerate(order):
                trace = mode in ("trace", "budget0")
                exe = "trace" if trace else mode
                cmd = ["./measure", "./" + exe]
                if trace:
                    cmd += ["events.txt", "0" if mode == "budget0" else str(2 * args.n)]
                with (wd / "input").open("rb") as stdin:
                    child = subprocess.run(cmd, cwd=wd, stdin=stdin, capture_output=True, check=True, timeout=30)
                assert child.stdout == answer, (trial, mode, child.stdout)
                wall, user, system, peak = map(int, child.stderr.split())
                assert wall > 0 and peak > 0
                if trace:
                    record = check_log(wd / "events.txt", mode, ending, best)
                    assert record == logs.setdefault(mode, record)
                rows.append(dict(trial=trial, position=position, mode=mode, wall_ns=wall,
                                 user_us=user, system_us=system, peak_bytes=peak))
    summary = {}
    for mode in MODES:
        part = [r for r in rows if r["trial"] >= 0 and r["mode"] == mode]
        summary[mode] = {col: median(r[col] for r in part) for col in ("wall_ns", "peak_bytes")}
    data = dict(platform=platform.platform(), cpu=host, cores=os.cpu_count(),
                memory=Path("/proc/meminfo").read_text().splitlines()[0], python=platform.python_version(),
                ezc=subprocess.check_output([ezc, "--version"], text=True).strip(), compiler=compiler,
                ezc_sha256=digest(ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                flags=FLAGS, source_sha256=digest(SOURCE.read_bytes()), n=args.n, seed=SEED,
                stdin_sha256=digest(raw), stdout_sha256=digest(answer), answer=best[-1],
                warmups=2, trials=args.trials, events=2 * args.n, logs=logs,
                builds=builds, samples=rows, median=summary)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print("PASS", len(rows), "native executions", summary, logs)


if __name__ == "__main__":
    main()
