"""Linux Release DP expansion measurements. Compare the same declaration under two plans."""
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
from intervals import HERE, WARMUPS, digest, run, sizes, summary

SEED = 151210
PLANS = {"critical_path": "topological", "subtrees": "topological",
         "adjacent_merge": "packed", "assignment": "set_bits"}
FLAGS = ["-std=c++20", "-O2"]


def line(a):
    return " ".join(map(str, a)) + "\n"


def workload(name, n, rng):
    if name == "critical_path":
        # The randomized permutation is an independent known schedule.
        order = rng.sample(range(n), n)
        duration = [rng.randint(1, 999) for _ in order]
        finish = duration[:]
        edges = []
        for i in range(1, n):
            v = order[i]
            for _ in range(3):
                u, lag = order[rng.randrange(i)], rng.randrange(40)
                edges.append((u, v, lag))
                finish[v] = max(finish[v], finish[u] + lag + duration[v])
        rng.shuffle(edges)
        raw = line([n, len(edges)]) + line(duration) + "".join(line(col) for col in zip(*edges))
        result = finish
    elif name == "subtrees":
        order = rng.sample(range(n), n)
        edges = [(order[i], order[rng.randrange(i)]) for i in range(1, n)]
        result = [1]*n
        for u, v in reversed(edges):
            result[v] += result[u]
        rng.shuffle(edges)
        raw = line([n]) + "".join(line(col) for col in zip(*edges))
    elif name == "adjacent_merge":
        a = [rng.randint(0, 10000) for _ in range(n)]
        raw = line([n]) + line(a)
        # Ordered left endpoint descending, right endpoint ascending.
        cost = [[0]*n for _ in range(n)]
        for i in reversed(range(n)):
            total = a[i]
            for j in range(i+1, n):
                total += a[j]
                cost[i][j] = total + min(cost[i][k] + cost[k+1][j] for k in range(i, j))
        result = [cost[0][-1]]
    else:
        # Row and column offsets give a certified lower bound on all assignments.
        # A random matching has zero residual cost and attains exactly that bound.
        rows = [rng.randint(-500, 500) for _ in range(n)]
        cols = [rng.randint(-500, 500) for _ in range(n)]
        perm = rng.sample(range(n), n)
        price = [[row + col + (0 if perm[i] == j else rng.randint(1, 1000))
                  for j, col in enumerate(cols)] for i, row in enumerate(rows)]
        raw = line([n]) + "".join(map(line, price))
        result = [sum(rows) + sum(cols)]
    return raw.encode(), "".join(f"{v}\n" for v in result).encode()


def build(args, wd, name, plan):
    src = HERE.parent / "examples/m15" / (name+".ez")
    options = ["--strategy", "reference"] if plan == "reference" else []
    rows = json.loads(subprocess.check_output([args.ezc, "check", src, "--explain", *options]))["dp"]
    assert len(rows) == 1 and rows[0]["selected"] == plan
    cpp = wd / (plan+".cpp")
    binary = wd / plan
    start = perf_counter_ns()
    subprocess.run([args.ezc, "export", src, "--target", "cpp", "--release", *options, "-o", cpp],
                   cwd=wd, timeout=90, check=True)
    compiled = perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", binary], cwd=wd, timeout=180, check=True)
    end = perf_counter_ns()
    return dict(decision=rows[0], source=sizes(src.read_bytes()), generated=sizes(cpp.read_bytes(), True),
                binary_bytes=binary.stat().st_size, binary_sha256=digest(binary.read_bytes()),
                emit_ns=compiled-start, cxx_ns=end-compiled, total_ns=end-start)


def compare(wd, name, n, plans, trials, rng):
    raw, expected = workload(name, n, rng)
    (wd/"stdin").write_bytes(raw)
    samples = {plan: [] for plan in plans}
    schedule = []
    for i in range(WARMUPS + trials):
        order = plans if i % 2 == 0 else plans[::-1]
        schedule.append(order)
        for plan in order:
            samples[plan].append(run(wd, plan, expected))
    results = {}
    for plan, data in samples.items():
        measured = data[WARMUPS:]
        results[plan] = dict(samples=data, wall_ns=summary([x[0] for x in measured]),
                             peak_bytes=summary([x[3] for x in measured]),
                             max_peak_bytes=max(x[3] for x in measured))
    if len(plans) == 2:
        ref, fast = (results[p] for p in plans)
        fast["wall_ratio"] = fast["wall_ns"]["median"]/ref["wall_ns"]["median"]
        fast["peak_ratio"] = fast["peak_bytes"]["median"]/ref["peak_bytes"]["median"]
    print(name, n, "PASS", [(k, v["wall_ns"]["median"], v["peak_bytes"]["median"])
                            for k, v in results.items()], flush=True)
    return dict(n=n, correct=True, stdin_bytes=len(raw), stdin_sha256=digest(raw),
                stdout_sha256=digest(expected), schedule=schedule, results=results)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--quick", action="store_true", help="smaller, two-trial smoke test")
    args = parser.parse_args()
    if not __debug__ or platform.system() != "Linux" or args.out.exists():
        parser.error("requires Linux, enabled assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    rng = random.Random(SEED)
    trials = 2 if args.quick else 10
    dimensions = (48, 64, 16, 6) if args.quick else (3600, 6000, 500, 19)
    cases = {}
    with tempfile.TemporaryDirectory(prefix="ez-dp-plans-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
        for (name, plan), n in zip(PLANS.items(), dimensions):
            modes = ["reference", plan]
            builds = {p: build(args, wd, name, p) for p in modes}
            inputs = [compare(wd, name, n, modes, trials, rng)]
            if not args.quick and plan == "topological":
                inputs.append(compare(wd, name, 100000, [plan], trials, rng))
            cases[name] = dict(builds=builds, cases=inputs)

    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    record = dict(version=1, correct=True, quick=args.quick, seed=SEED,
                  cpu=cpu, cores=os.cpu_count(), system=platform.platform(), python=platform.python_version(),
                  compiler=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                  flags=FLAGS, ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                  ezc_sha256=digest(args.ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                  launcher_sha256=digest((HERE/"measure.cpp").read_bytes()),
                  helper_sha256=digest((HERE/"intervals.py").read_bytes()),
                  profile="release", reference=["--strategy", "reference"],
                  warmups=WARMUPS, trials=trials, run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                  note="One build per plan. Warmups included in raw samples only. Ratios use medians vs "
                       "forced reference. Graph stress at 100000 vertices runs the indexed plan alone.",
                  programs=cases)
    with args.out.open("x", encoding="utf8") as f:
        json.dump(record, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
