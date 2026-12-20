"""Paired Linux experiment for matrix-chain interval kernels; no submission."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT/"tests"))
from test_matrix_cost import SEED, compare, matrix_input
from test_schedules import MANUAL, large

FLAGS = ["-std=c++20", "-O2"]
EZ_FLAGS = ["--release", "--opt"]
# One complete rotation after warmup. Preserve both earlier C++ controls.
NAMES = ("hand", "mirror", "direct", "tabulate", "chain", "plain", "mirror_only",
         "factor_only", "both", "separate", "bounded", "paired")


def digest(data):
    return sha256(data).hexdigest()


def mixed():
    # Different computation order and storage from the optimized module.
    # C[i,j] describes inclusive matrix indices. Python integers do not wrap.
    rng = Random(SEED+1)
    dims = [rng.randint(1, 500) for _ in range(501)]
    n = len(dims)-1
    cost = [[0]*n for _ in range(n)]
    for i in range(n-1, -1, -1):
        for j in range(i+1, n):
            cost[i][j] = min(cost[i][k]+cost[k+1][j]+dims[i]*dims[k+1]*dims[j+1]
                             for k in range(i, j))
    return matrix_input(dims), cost[0][-1]


def ablation(mode):
    # Keep exactly the same input handling, guard, fallback and interval order.
    # Only the hot loop is replaced. Never remove a run-time array check.
    original = (HERE/"bounded.ez").read_text(encoding="utf8")
    head, _ = original.split("            edge = ")
    mirror = mode not in ("plain", "factor_only")
    factor = mode not in ("plain", "mirror_only")
    safe = mode in ("bounded", "separate")
    if mode == "separate":
        head = head.replace("table: int[m+1,m] = 0", "table: int[m,m] = 0\n    v: int[m] = 0")
        head = head.replace("table[m,j]", "v[j]")
    right = "table[r,k]" if mirror else "table[k,r]"
    if factor:
        head += "            edge = table[m,l]*table[m,r]\n"
        product = "edge*table[m,k]"
    else:
        head += "            lhs = table[m,l]\n            rhs = table[m,r]\n"
        product = "lhs*table[m,k]*rhs"
    score = f"table[l,k]+{right}+{product}"
    if safe:
        score = f"wrapping_add(wrapping_add(table[l,k],{right}),wrapping_mul(edge,table[m,k]))"
    code = head + f"""            best = 9223372036854775807
            for k in l+1..<r:
                minimize best, {score}
            table[l,r] = best
"""
    if mirror:
        code += "            table[r,l] = best\n"
    if mode == "separate":
        code = code.replace("table[m,", "v[")
    return code+"    return table[0,m-1]\n"


def sources(name):
    if name == "hand":
        return {"main.cpp": MANUAL.encode()}
    if name == "mirror":
        return {"main.cpp": (HERE/"mirror.cpp").read_bytes()}
    if name == "direct":
        return {"main.ez": (ROOT/"solutions/boj/11049/manual.ez").read_bytes()}
    if name == "tabulate":
        return {"main.ez": (ROOT/"solutions/extra/11049/schedule.ez").read_bytes()}
    entry = "chain" if name == "chain" else "fast"
    files = {"main.ez": (HERE/(entry+".ez")).read_bytes(),
             "policy.ez": (HERE/"policy.ez").read_bytes()}
    if name == "paired":
        files["bounded.ez"] = (HERE/"bounded.ez").read_bytes()
    elif name != "chain":
        files["bounded.ez"] = ablation(name).encode()
    return files


def build(args, wd, name, old):
    files = sources(name)
    subdir = wd/(name+"_src")
    subdir.mkdir()
    for filename, content in files.items():
        (subdir/filename).write_bytes(content)
    ez = "main.ez" in files
    exe = wd/name
    cpp = wd/(name+".cpp")
    start = perf_counter_ns()
    raw = subprocess.check_output([args.ezc, "emit", subdir/"main.ez", *EZ_FLAGS],
                                  timeout=60) if ez else files["main.cpp"]
    emit = perf_counter_ns()-start if ez else 0
    cpp.write_bytes(raw)
    start = perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", exe], check=True, timeout=180)
    build_ns = perf_counter_ns()-start
    same = None
    if name in old["rows"]:
        same = old["rows"][name]["cpp_sha256"] == digest(raw)
        if not ez:
            assert same, name
    if ez:
        assert b"std::function" not in raw and b"ez_trace::" not in raw
    return dict(source_sha256={f:digest(src) for f,src in files.items()}, same_as_old=same,
                cpp_sha256=digest(raw), cpp_bytes=len(raw), binary_sha256=digest(exe.read_bytes()),
                binary_bytes=exe.stat().st_size, emit_ns=emit, compile_ns=build_ns)


def sample(wd, name, raw, expected):
    proc = subprocess.run([wd/"measure", wd/name], input=raw, capture_output=True, check=True, timeout=90)
    assert proc.stdout == expected, (name, proc.stdout, expected)
    result = list(map(int, proc.stderr.split()))
    assert len(result) == 4 and result[0] > 0 and result[3] > 0
    return result


def measure(wd, label, test, old):
    raw, want = test
    data, expected = raw.encode(), f"{want}\n".encode()
    if label == "original":
        assert digest(data) == old["input_sha256"] and want == old["expected"]
    order = list(NAMES)
    Random(SEED).shuffle(order)
    schedules = [order[::-1]] + [order[i:]+order[:i] for i in range(len(order))]
    series = {k: [] for k in NAMES}
    before = os.getloadavg()
    for names in schedules:
        for key in names:
            series[key].append(sample(wd, key, data, expected))
    rows = {}
    for key, samples in series.items():
        times = [r[0] for r in samples[1:]]
        mid = median(times)
        rows[key] = dict(samples=samples, wall_ns=mid, mad_ns=median(abs(t-mid) for t in times),
                         max_rss_bytes=max(r[3] for r in samples[1:]))
    for key, row in rows.items():
        wall = row["wall_ns"]/rows["hand"]["wall_ns"]
        rss = row["max_rss_bytes"]/rows["hand"]["max_rss_bytes"]
        row.update(time_ratio=wall, rss_ratio=rss, time_pass=wall <= 1.20, rss_pass=rss <= 1.20)
    print(label, "PASS output", want, "time ratios", {k: round(r["time_ratio"],3) for k,r in rows.items()},
          flush=True)
    return dict(label=label, n=500, answer=want, input_sha256=digest(data), output_sha256=digest(expected),
                correct=True, load_before=before, load_after=os.getloadavg(), schedule=schedules, rows=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--cpu", type=int)
    args = p.parse_args()
    if platform.system() != "Linux" or not __debug__ or args.out.exists():
        p.error("requires Linux, assertions and an unused output path")
    args.ezc = args.ezc.resolve(strict=True)
    allowed = os.sched_getaffinity(0)
    cpu = min(allowed) if args.cpu is None else args.cpu
    if cpu not in allowed:
        p.error(f"allowed CPUs: {sorted(allowed)}")
    os.sched_setaffinity(0, {cpu})
    compiler = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    tool = "clang" if "clang" in compiler.lower() else "gcc"
    previous = ROOT/"benchmarks/results"/f"interval-{tool}.json"
    old = json.loads(previous.read_text(encoding="utf8"))
    assert old["flags"] == FLAGS and old["ez_flags"] == EZ_FLAGS
    launcher = ROOT/"benchmarks/measure.cpp"
    with tempfile.TemporaryDirectory(prefix="matrix-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, launcher, "-o", wd/"measure"], check=True)
        builds = {}
        verified = None
        for key in NAMES:
            builds[key] = build(args, wd, key, old)
            proof = compare(wd/key)
            if verified:
                assert verified == proof
            verified = proof
            print(compiler.split()[0], "verified", key, proof["counts"], flush=True)
        inputs = [("original", large(11049)), ("mixed", mixed())]
        runs = [measure(wd, label, data, old) for label,data in inputs]
    model = next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                  if s.startswith("model name")), "unknown")
    result = dict(version=1, problem=11049, compiler=compiler, cpu=model, logical_cpu=cpu,
                  flags=FLAGS, ez_flags=EZ_FLAGS, platform=platform.platform(), python=platform.python_version(),
                  seed=SEED, ezc_sha256=digest(args.ezc.read_bytes()), old_sha256=digest(previous.read_bytes()),
                  ezc=subprocess.check_output([args.ezc,"--version"], text=True).strip(),
                  script_sha256=digest(Path(__file__).read_bytes()), launcher_sha256=digest(launcher.read_bytes()),
                  helpers={k:digest((ROOT/"tests"/k).read_bytes()) for k in
                           ["test_schedules.py","test_matrix_cost.py","test_traversal.py"]},
                  verified=verified, verified_modes=list(NAMES), builds=builds, runs=runs,
                  baseline="hand", target=1.20, warmups=1, trials=len(NAMES),
                  sample_columns=["wall_ns","user_us","system_us","peak_bytes"],
                  note="First sample is a checked warmup, excluded from medians and maxima. No submission.")
    with args.out.open("x", encoding="utf8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
