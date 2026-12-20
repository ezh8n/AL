"""Compare six BOJ 10999 implementations and count text shared by the eight aggregation clients."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import re
import subprocess
import sys
import tempfile
from time import perf_counter_ns

sys.dont_write_bytecode = True
from intervals import HERE, WARMUPS, digest, run, sizes, summary
from test_aggregation import IDS, SEED
from test_intervals import limit_case

ROOT = HERE.parent
OLD = ROOT/"solutions/boj/10999"
EXTRA = ROOT/"solutions/extra"
NEW = EXTRA/"10999"
PROGRAMS = {
    "cpp_direct": OLD/"reference.cpp",
    "cpp_template": NEW/"aggregation.cpp",
    "ez_direct": OLD/"manual.ez",
    "ez_library": OLD/"library.ez",
    "ez_composed": NEW/"aggregation.ez",
    "ez_auto": NEW/"auto.ez",
}
FLAGS = ["-std=c++20", "-O2"]


def code_lines(path):
    # All these source files have one statement per line, and no '#' strings.
    return [line for line in path.read_text(encoding="utf8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")]


def reuse():
    library = ROOT/"stdlib/aggregation.ez"
    groups = {}
    for line in code_lines(library):
        if line.startswith("fn "):
            name = re.match(r"fn (\w+)",line)[1]
            groups[name] = []
        groups[name].append(line)

    def calls(lines):
        return set(re.findall(r"\b(\w+)\s*\(", "\n".join(lines))) & groups.keys()

    def sloc(names):
        return sum(len(groups[f]) for f in names)

    union, by_problem = set(), []
    for pid in IDS:
        src = EXTRA/str(pid)/"aggregation.ez"
        user = code_lines(src)
        used = calls(user)
        while True:
            linked = used | {callee for name in used for callee in calls(groups[name])}
            if linked == used:
                break
            used = linked
        union.update(used)
        kernel = sloc(used)
        fragment = [x for x in user if x.startswith("fn ") or x.startswith("struct ")]
        start = next(i for i,x in enumerate(user) if x.startswith("read "))
        by_problem.append(dict(id=pid, source=sizes(src.read_bytes()), module_functions=sorted(used),
                               shared_lines=kernel, authored_lines=len(user),
                               shared_fraction=kernel/(kernel+len(user)),
                               callbacks=sum(x.startswith("fn ") for x in fragment),
                               record_types=sum(x.startswith("struct ") for x in fragment),
                               fragment_lines=start-1, io_and_calls=len(user)-start,
                               explicit_subscripts=len(re.findall(r"\b\w+\[","\n".join(user)))))
    shared = sum(row["shared_lines"] for row in by_problem)
    local = sum(row["authored_lines"] for row in by_problem)
    return dict(module_sha256=digest(library.read_bytes()), authored_lines=local,
                shared_lines_counting_each_client=shared, unique_shared_lines=sloc(union),
                weighted_shared_fraction=shared/(shared+local),
                duplication_avoided_fraction=(shared-sloc(union))/(shared+local), by_problem=by_problem)


def build(args, wd, mode):
    src = PROGRAMS[mode]
    native = src.suffix == ".cpp"
    cpp = src if native else wd/(mode+".cpp")
    binary = wd/mode
    start = perf_counter_ns()
    if not native:
        subprocess.run([args.ezc,"export",src,"--target","cpp","--release","-o",cpp],
                       cwd=wd, check=True, timeout=90)
    emitted = start if native else perf_counter_ns()
    subprocess.run([args.cxx,*FLAGS,cpp,"-o",binary], cwd=wd, check=True, timeout=180)
    end = perf_counter_ns()
    code = cpp.read_bytes()
    meta = dict(source=sizes(src.read_bytes(), native), generated=None if native else sizes(code,True),
                binary_bytes=binary.stat().st_size, binary_sha256=digest(binary.read_bytes()))
    if not native:
        for token in (b"std::function", b"std::bind", b"ez_cost::", b"ez_trace::", b"assertion failed"):
            assert token not in code, (mode, token)
    return meta, [emitted-start, end-emitted, end-start]


def compare(wd, rng, n, trials):
    case = limit_case(10999, SEED, n)
    raw, expected = case.raw(), case.answer()
    (wd/"stdin").write_bytes(raw)
    order = list(PROGRAMS)
    schedule = []
    samples = {p: [] for p in PROGRAMS}
    for i in range(trials+WARMUPS):
        if i%2 == 0:
            rng.shuffle(order)
        else:
            order.reverse()
        schedule.append(order.copy())
        for mode in order:
            samples[mode].append(run(wd, mode, expected))
    results = {}
    for mode,data in samples.items():
        kept = data[WARMUPS:]
        results[mode] = dict(samples=data, wall_ns=summary([row[0] for row in kept]),
                             peak_bytes=summary([row[3] for row in kept]),
                             max_peak_bytes=max(row[3] for row in kept))
    direct = results["cpp_direct"]
    for mode, row in results.items():
        time = row["wall_ns"]["median"]/direct["wall_ns"]["median"]
        space = row["max_peak_bytes"]/direct["max_peak_bytes"]
        row.update(time_ratio=time, max_rss_ratio=space, time_pass=time<=1.20, space_pass=space<=1.20)
    print("PASS", n, {m:(round(d["time_ratio"],3), round(d["max_rss_ratio"],3))
                      for m,d in results.items()}, flush=True)
    return dict(n=n, updates=10000, queries=10000, correct=True, input_bytes=len(raw),
                input_sha256=digest(raw), output_sha256=digest(expected), schedule=schedule, results=results)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    if not __debug__ or platform.system() != "Linux" or args.out.exists():
        parser.error("requires Linux, assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    trials, repeats = (2,1) if args.quick else (12,3)
    rng = random.Random(SEED)
    builds, orders = {}, []
    with tempfile.TemporaryDirectory(prefix="ez-composition-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx,*FLAGS,HERE/"measure.cpp","-o",wd/"measure"],check=True)
        for _ in range(repeats):
            order = list(PROGRAMS)
            rng.shuffle(order)
            orders.append(order)
            for mode in order:
                meta, row = build(args, wd, mode)
                history = builds.setdefault(mode, dict(meta, samples=[]))
                assert history["generated"] == meta["generated"]
                history["samples"].append(row)
        for info in builds.values():
            for i, key in enumerate(("emit_ns","cxx_ns","build_ns")):
                info[key] = summary([row[i] for row in info["samples"]])
        cases = [compare(wd, rng, n, trials) for n in ([32768] if args.quick else [32768,10**6])]
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    meta = dict(version=1, id=10999, quick=args.quick, correct=True, submitted=False,
                seed=SEED, cpu=cpu, cores=os.cpu_count(), platform=platform.platform(),
                python=platform.python_version(), flags=FLAGS, profile="release",
                compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
                ezc=subprocess.check_output([args.ezc,"--version"],text=True).strip(),
                ezc_sha256=digest(args.ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                helper_sha256=digest((HERE/"intervals.py").read_bytes()),
                generator_sha256=digest((ROOT/"tests/test_intervals.py").read_bytes()),
                launcher_sha256=digest((HERE/"measure.cpp").read_bytes()), builds=builds,
                build_repeats=repeats, build_order=orders, build_columns=["emit_ns","cxx_ns","build_ns"],
                warmups=WARMUPS, trials=trials, run_columns=["wall_ns","user_us","system_us","peak_bytes"],
                note="Warmup rows appear first in samples and are excluded from summaries. "
                     "Wall ratios use medians, memory ratios use maximum RSS, both vs cpp_direct.",
                cases=cases, reuse=reuse())
    with args.out.open("x",encoding="utf8") as output:
        json.dump(meta,output,indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
