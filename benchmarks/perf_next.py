"""Repeat the 18 missed Release rows from the five original composition reports."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import tempfile
from time import perf_counter_ns

sys.dont_write_bytecode = True
from intervals import HERE, digest, run, sizes, summary
import adapters
import composition
import knapsack_composed as pack
import restore_composed as restore

FLAGS = ["-std=c++20", "-O2"]
TARGET = 1.20
WARMUPS = 2
SEED = 181220
GROUPS = ("composition", "knapsack-composed", "restore-composed", "adapters")


def source(group, mode, wd):
    cpp = mode.startswith("cpp")
    if group == "composition":
        code = (composition.cpp_source("composition", mode) if cpp else
                composition.ez_source("composition", mode == "ez_direct"))
        return code.encode()
    if group == "knapsack-composed":
        if mode == "cpp_prefix":
            return pack.DIRECT.encode()
        return pack.dp_plans.source(12865, mode).read_bytes()
    if group == "restore-composed":
        return restore.programs(wd)[mode].read_bytes()
    assert group == "adapters"
    return adapters.MANUAL.encode() if cpp else adapters.EXAMPLE.read_bytes()


def workload(group, case):
    n = case["n"]
    if group == "composition":
        b = case["bias"]
        return f"{n} {b}\n".encode(), composition.expected("composition", n, b)
    if group == "knapsack-composed":
        return pack.knapsack.workload(pack.SEED, case["capacity"])[:2]
    if group == "restore-composed":
        rng = random.Random(restore.SEED+n)
        return restore.batch([[rng.randint(-1000, 1000) for _ in range(n)]
                              for _ in range(case["inputs"])])[:2]
    return f"{n}\n".encode(), f"{adapters.oracle(n)}\n".encode()


def misses(family):
    for group in GROUPS:
        path = HERE/"results"/f"{group}-{family}.json"
        original = json.loads(path.read_text(encoding="utf8"))
        report = original["workloads"]["composition"] if group == "composition" else original
        assert not original["quick"] and original["correct"] and original["warmups"] == WARMUPS
        assert original.get("flags", FLAGS) == FLAGS
        for case in report["cases"]:
            rows = case["results"]
            for mode, row in rows.items():
                if mode.startswith("cpp"):
                    continue
                baseline = (pack.BASE[mode] if group == "knapsack-composed" else
                            "cpp_direct" if group == "restore-composed" else "cpp")
                t = row["wall_ns"]["median"] / rows[baseline]["wall_ns"]["median"]
                if t > TARGET:
                    yield group, mode, baseline, t, case, report["builds"], digest(path.read_bytes())


def build(args, wd, group, mode, old):
    cpp = mode.startswith("cpp")
    assert old.get("flags", FLAGS) == FLAGS
    code = source(group, mode, wd)
    assert old["source"]["sha256"] == digest(code), (group, mode, "source")
    key = group + "-" + mode
    native = wd/(key+".cpp")
    src = native if cpp else wd/(key+".ez")
    src.write_bytes(code)
    exe = wd/key
    flags = [] if cpp else ["--release"] + (["--opt"] if mode == "ez_opt" else [])
    assert old.get("ez_flags", flags) == flags
    before = perf_counter_ns()
    if not cpp:
        subprocess.run([args.ezc, "export", src, "--target", "cpp", *flags, "-o", native],
                       check=True, cwd=wd, timeout=120)
    emitted = before if cpp else perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, native, "-o", exe], check=True, cwd=wd, timeout=240)
    end = perf_counter_ns()
    return dict(source_sha256=digest(code), generated=None if cpp else sizes(native.read_bytes(), True),
                ez_flags=flags, binary_sha256=digest(exe.read_bytes()), binary_bytes=exe.stat().st_size,
                emit_ns=emitted-before, cxx_ns=end-emitted, build_ns=end-before)


def prepare(args, wd, family):
    subprocess.run([args.cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
    builds, jobs = {}, {}
    for group, mode, ref, old_ratio, data, old_builds, sha in misses(family):
        for name in (ref, mode):
            key = group+"-"+name
            if key not in builds:
                builds[key] = build(args, wd, group, name, old_builds[name])
        sample = data.get("input_sha256", data.get("stdin_sha256"))
        if (group, sample, ref) not in jobs:
            raw, expected = workload(group, data)
            assert data["correct"] and digest(raw) == sample
            assert digest(expected) == data.get("output_sha256", data.get("stdout_sha256"))
            (wd/sample).write_bytes(raw)
            (wd/(sample+".out")).write_bytes(expected)
            spec = {k: data[k] for k in ("n", "capacity", "bias", "inputs") if k in data}
            jobs[group, sample, ref] = dict(group=group, shape=spec, ref=ref, old_ratio={},
                                            input_sha256=sample, output_sha256=digest(expected),
                                            previous_sha256=sha)
        jobs[group, sample, ref]["old_ratio"][mode] = old_ratio
    count = sum(len(x["old_ratio"]) for x in jobs.values())
    assert count == (14 if family == "gcc" else 4), count
    return dict(family=family, ezc_sha256=digest(args.ezc.read_bytes()), compiler=args.compiler,
                ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                rows=count, builds=builds, launcher_sha256=digest((wd/"measure").read_bytes()),
                script_sha256=digest(Path(__file__).read_bytes()), jobs=list(jobs.values()))


def measure(job, wd, trials, seed):
    group, ref, sample = job["group"], job["ref"], job["input_sha256"]
    raw = (wd/sample).read_bytes()
    expected = (wd/(sample+".out")).read_bytes()
    assert digest(raw) == sample and digest(expected) == job["output_sha256"]
    (wd/"stdin").write_bytes(raw)
    rng = random.Random(seed)
    order = [ref, *job["old_ratio"]]
    rows = {name: [] for name in order}
    schedule = []
    job["load_before"] = os.getloadavg()
    for i in range(WARMUPS + trials):
        if i % 2:
            order.reverse()
        else:
            rng.shuffle(order)
        schedule.append(order.copy())
        for name in order:
            rows[name].append(run(wd, group+"-"+name, expected))
    use_max = group in {"adapters", "restore-composed"}
    results = {}
    for name, data in rows.items():
        kept = data[WARMUPS:]
        results[name] = dict(wall_ns=summary([r[0] for r in kept]),
                             peak_bytes=summary([r[3] for r in kept]),
                             max_peak_bytes=max(r[3] for r in kept), samples=data)

    def rss(r):
        return r["max_peak_bytes"] if use_max else r["peak_bytes"]["median"]

    base = results[ref]
    for name, r in results.items():
        wall = r["wall_ns"]["median"]/base["wall_ns"]["median"]
        peak = rss(r)/rss(base)
        r.update(time_ratio=wall, rss_ratio=peak, max_rss_ratio=r["max_peak_bytes"]/base["max_peak_bytes"],
                 time_pass=wall <= TARGET, rss_pass=peak <= TARGET)
    print(group, job["shape"], ref, {k:round(r["time_ratio"],3) for k,r in results.items()}, flush=True)
    job.update(load_after=os.getloadavg(), correct=True, results=results, schedule=schedule,
               rss_stat="maximum" if use_max else "median")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--cpu", type=int)
    p.add_argument("--out", type=Path)
    p.add_argument("--trials", type=int, default=12)
    exclusive = p.add_mutually_exclusive_group()
    exclusive.add_argument("--prepare", type=Path, help="build only in a fresh directory")
    exclusive.add_argument("--prepared", type=Path, help="run previously prepared trusted binaries")
    args = p.parse_args()
    if platform.system() != "Linux" or not __debug__ or args.trials < 5:
        p.error("requires Linux, assertions and at least five measured rounds")
    if not args.prepare and (not args.out or args.out.exists()):
        p.error("supply --out with an unused output path")
    allowed = os.sched_getaffinity(0)
    cpu = min(allowed) if args.cpu is None else args.cpu
    if cpu not in allowed:
        p.error(f"select one CPU from {sorted(allowed)}")
    os.sched_setaffinity(0, {cpu})
    args.ezc = args.ezc.resolve(strict=True)
    args.compiler = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    family = "clang" if "clang" in args.compiler.lower() else "gcc"
    with tempfile.TemporaryDirectory(prefix="ez-next-") as tmp:
        wd = (args.prepare or args.prepared or Path(tmp)).resolve()
        if args.prepare:
            wd.mkdir()
        if not args.prepared:
            report = prepare(args, wd, family)
            if args.prepare:
                (wd/"prepared.json").write_text(json.dumps(report), encoding="utf8")
                return
        else:
            report = json.loads((wd/"prepared.json").read_text(encoding="utf8"))
            assert report["script_sha256"] == digest(Path(__file__).read_bytes())
            assert report["ezc_sha256"] == digest(args.ezc.read_bytes())
            assert report["compiler"] == args.compiler and report["family"] == family
            for name, build_info in report["builds"].items():
                assert digest((wd/name).read_bytes()) == build_info["binary_sha256"]
            assert digest((wd/"measure").read_bytes()) == report["launcher_sha256"]
        for i, job in enumerate(report["jobs"]):
            measure(job, wd, args.trials, SEED+i)
        model = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                      if s.startswith("model name")), "unknown")
        report.update(version=1, correct=True, logical_cpu=cpu, model=model, python=platform.python_version(),
                      platform=platform.platform(), flags=FLAGS, run_columns=["wall_ns","user_us","system_us","peak_bytes"],
                      warmups=WARMUPS, trials=args.trials, seed=SEED,
                      note="Each job starts with two warmup rows, excluded from summaries. "
                           "The RSS statistic used for each original goal is preserved; maxima are reported too.")
        with args.out.open("x", encoding="utf8") as f:
            json.dump(report, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
