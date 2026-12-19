"""Paired Linux release measurements for BOJ 35159 and 10799. Offline only."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter_ns

sys.dont_write_bytecode = True
from intervals import HERE, WARMUPS, digest, run, sizes, summary
from test_35159 import LIMIT, SEED, VARIANTS, explain, export, source, workload

FLAGS = ("-std=c++20", "-O2")


def audit(code):
    """Static checks specific to the submitted single-string solutions."""
    forbidden = (b"std::vector", b"std::array", b"ez::Arr", b".substr(", b"ez::slice(",
                 b"ez_trace", b"ez_contract", b"malloc(", b"new ")
    assert not any(x in code for x in forbidden)
    body = code.split(b"int main(", 1)[1]
    strings = re.findall(rb"\bstd::string\s+\w+\s*=", body)
    assert len(strings) == 1 and body.count(b"ez::read_word(") == 1
    return dict(input_string_declarations=len(strings), array_or_slice_markers=0, trace_markers=0)


def build(ezc, cxx, wd, pid, name):
    src = source(pid, name)
    native = name == "reference"
    cpp = wd/(name+".cpp")
    out = wd/name
    if native:
        cpp.write_bytes(src.read_bytes())
    start = perf_counter_ns()
    if not native:
        cpp.write_bytes(export(ezc, src, "release"))
    emitted = start if native else perf_counter_ns()
    subprocess.run([cxx, *FLAGS, cpp, "-o", out], check=True, timeout=160, cwd=wd)
    end = perf_counter_ns()
    data = dict(source=sizes(src.read_bytes(), native), generated=None,
                binary_bytes=out.stat().st_size, binary_sha256=digest(out.read_bytes()))
    if not native:
        raw = cpp.read_bytes()
        data.update(generated=sizes(raw, True), release_audit=audit(raw))
    return data, [emitted-start, end-emitted, end-start]


def compare(wd, pid, n, trials):
    word, answer = workload(pid, n)
    data, expected = (word+"\n").encode(), f"{answer}\n".encode()
    (wd/"stdin").write_bytes(data)
    # Only run the quadratic reference on lengths shared by all variants.
    order = [name for name in VARIANTS if n <= 4096 or name != "declarative"]
    schedule = []
    rng = random.Random(SEED+pid+n)
    samples = {name: [] for name in order}
    for turn in range(-WARMUPS, trials):
        if turn%2 == 0:
            rng.shuffle(order)
        else:
            order.reverse()
        schedule.append(order.copy())
        for name in order:
            samples[name].append(run(wd, name, expected))
    results = {}
    for name, rows in samples.items():
        measured = rows[WARMUPS:]
        results[name] = dict(samples=rows, wall_ns=summary([r[0] for r in measured]),
                             peak_bytes=summary([r[3] for r in measured]),
                             max_peak_bytes=max(r[3] for r in measured))
    ref = results["reference"]
    for name,row in results.items():
        time = row["wall_ns"]["median"]/ref["wall_ns"]["median"]
        memory = row["peak_bytes"]["median"]/ref["peak_bytes"]["median"]
        row.update(time_ratio=time, memory_ratio=memory)
        if n == LIMIT[pid] and name != "reference":
            row.update(time_goal_1_2=time <= 1.2, memory_goal_1_2=memory <= 1.2)
    print("PASS", pid, n, {k:(round(v["time_ratio"],3),round(v["memory_ratio"],3))
                           for k,v in results.items()}, flush=True)
    return dict(length=n, stdin_sha256=digest(data), stdout_sha256=digest(expected), answer=answer,
                correct=True, results=results, schedule=schedule)


def measure(ezc, cxx, wd, pid, builds, trials, quick):
    records = {}
    rng = random.Random(SEED+pid)
    schedule = []
    for _ in range(builds):
        order = list(VARIANTS)
        rng.shuffle(order)
        schedule.append(order)
        for name in order:
            data, row = build(ezc, cxx, wd, pid, name)
            r = records.setdefault(name, dict(data, samples=[]))
            assert data["generated"] == r["generated"] and data["source"] == r["source"]
            r["samples"].append(row)
            r.update(binary_bytes=data["binary_bytes"], binary_sha256=data["binary_sha256"])
    for name,r in records.items():
        for i,key in enumerate(("emit_ns", "cxx_ns", "build_ns")):
            r[key] = summary([s[i] for s in r["samples"]])
        if name != "reference":
            r["explain"] = explain(ezc, pid, name)
    lengths = (1024, LIMIT[pid]) if quick else (1024, 4096, LIMIT[pid])
    cases = [compare(wd, pid, n, trials) for n in lengths]
    return dict(id=pid, build_order=schedule, builds=records, cases=cases)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--quick", action="store_true", help="smoke only")
    args = p.parse_args()
    if not __debug__ or platform.system() != "Linux" or args.out.exists():
        p.error("requires Linux, Python assertions, and a new output path")
    ezc = args.ezc.resolve(strict=True)
    compiler = shutil.which(args.cxx)
    if not compiler:
        p.error("C++ compiler unavailable")
    cxx = Path(compiler).absolute()
    repeats, trials = (1, 2) if args.quick else (3, 20)
    with tempfile.TemporaryDirectory(prefix="ez-prefix-") as tmp:
        wd = Path(tmp)
        subprocess.run([cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
        results = [measure(ezc, cxx, wd, pid, repeats, trials, args.quick) for pid in LIMIT]
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    report = dict(version=1, seed=SEED, quick=args.quick, correct=True, accepted_boj=False,
                  platform=platform.platform(), python=platform.python_version(), cpu=cpu, cores=os.cpu_count(),
                  ezc=subprocess.check_output([ezc, "--version"], text=True).strip(),
                  compiler=subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
                  ezc_sha256=digest(ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                  generator_sha256=digest((HERE.parent/"tests/test_35159.py").read_bytes()),
                  launcher_sha256=digest((HERE/"measure.cpp").read_bytes()),
                  helpers_sha256=digest((HERE/"intervals.py").read_bytes()), flags=FLAGS,
                  build_repetitions=repeats, build_columns=["export_ns", "native_compile_ns", "total_ns"],
                  warmups=WARMUPS, trials=trials, run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                  note="Reference is handwritten C++20. Declarative uses the quadratic reference strategy and "
                       "runs only through length 4096. Ratios use the same-input C++ median. "
                       "Goals apply only to linear ez variants on maximum input. Static audit is not an allocation count.",
                  results=results)
    with args.out.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
