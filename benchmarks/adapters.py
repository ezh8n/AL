"""Linux single-CPU Release comparison for examples/functions/adapters.ez."""
import argparse
from itertools import permutations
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

EXAMPLE = HERE.parent / "examples/functions/adapters.ez"
MODES = ("cpp", "default", "opt")
FLAGS = ["-std=c++20", "-O2"]
SEED = 181916
MANUAL = r"""#include <cstdint>
#include <iostream>
using I = std::int64_t;

I steps(I t) {
    I count = 0;
    while (t > 0) {
        count += 1;
        t /= 2;
    }
    return count;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n;
    std::cin >> n;
    I total = 0;
    for (I i = 0; i < n; ++i)
        total += steps(2*i+1);
    std::cout << total << '\n';
}
"""


def oracle(n):
    assert n >= 0
    return sum((2*i + 1).bit_length() for i in range(n))


def plan(ezc, flags):
    data = subprocess.check_output([ezc, "plan", EXAMPLE, "--json", *flags], timeout=60)
    result = json.loads(data)
    assert (result["time"], result["extra_space"]) == ("O(N log N)", "O(1)")
    graph = result["composition"]
    assert not graph["truncated"]
    steps, = [c for c in graph["calls"] if c["caller"] == "<main>" and c["callee"] == "steps"]
    assert steps["per_invocation"]["worst"] == "O(log N)"
    assert sorted(c["callee"] for c in graph["inlined"]) == (["double", "successor"] if flags else [])
    return {k: result[k] for k in ("time", "extra_space", "composition")}


def compile_one(args, wd, mode):
    exe = wd / mode
    cpp = wd / (mode + ".cpp")
    manual = mode == "cpp"
    flags = ["--release"] + (["--opt"] if mode == "opt" else [])
    if manual:
        cpp.write_text(MANUAL, encoding="utf8")
    start = perf_counter_ns()
    if not manual:
        subprocess.run([args.ezc, "export", EXAMPLE, "--target", "cpp", *flags, "-o", cpp],
                       cwd=wd, timeout=60, check=True)
    emitted = start if manual else perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", exe], cwd=wd, check=True, timeout=180)
    end = perf_counter_ns()
    code = cpp.read_bytes()
    info = dict(source=sizes(code, True) if manual else sizes(EXAMPLE.read_bytes()),
                generated=None if manual else sizes(code, True), ez_flags=[] if manual else flags,
                binary_bytes=exe.stat().st_size, binary_sha256=digest(exe.read_bytes()))
    if not manual:
        definitions = re.findall(rb"(?m)^ez::I (ez_fn\w*)\([^;\n]*\) \{", code)
        info["functions"] = [f.decode() for f in definitions]
        info["std_function_sites"] = code.count(b"std::function")
        info["trace_sites"] = code.count(b"ez_trace::")
    return info, [emitted-start, end-emitted, end-start]


def verify(wd):
    ns = sorted({0, 1, 2, 3, 997} | {(1 << k) + delta for k in range(1, 17) for delta in (-1, 0, 1)})
    checks = []
    for n in ns:
        answer = oracle(n)
        (wd / "stdin").write_text(f"{n}\n", encoding="ascii")
        for mode in MODES:
            run(wd, mode, f"{answer}\n".encode())
        checks.append([n, answer])
    return checks


def measure(wd, n, quick):
    data = f"{n}\n".encode()
    (wd / "stdin").write_bytes(data)
    answer = oracle(n)
    expected = f"{answer}\n".encode()
    rng = random.Random(SEED+n)
    order = list(permutations(MODES)) * 2
    rng.shuffle(order)
    schedule = [rng.sample(MODES, len(MODES)) for _ in range(WARMUPS)] + (order[:2] if quick else order)
    samples = {m: [] for m in MODES}
    for group in schedule:
        for mode in group:
            samples[mode].append(run(wd, mode, expected))
    rows = {}
    for name, data_rows in samples.items():
        kept = data_rows[WARMUPS:]
        rows[name] = dict(samples=data_rows, wall_ns=summary([r[0] for r in kept]),
                          peak_bytes=summary([r[3] for r in kept]),
                          max_peak_bytes=max(r[3] for r in kept))
    for row in rows.values():
        wall = row["wall_ns"]["median"] / rows["cpp"]["wall_ns"]["median"]
        rss = row["max_peak_bytes"] / rows["cpp"]["max_peak_bytes"]
        row.update(wall_ratio=wall, max_rss_ratio=rss, wall_pass=wall <= 1.20, rss_pass=rss <= 1.20)
    ratio = rows["opt"]["wall_ns"]["median"] / rows["default"]["wall_ns"]["median"]
    print("PASS", n, answer, {k: round(r["wall_ratio"], 3) for k, r in rows.items()}, flush=True)
    return dict(n=n, answer=answer, correct=True, input_sha256=digest(data), output_sha256=digest(expected),
                schedule=schedule, results=rows, opt_vs_default=ratio)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cpu", type=int, help="one allowed logical CPU; default is the first allowed")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    if not __debug__ or platform.system() != "Linux" or args.out.exists():
        parser.error("requires Linux, assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    allowed = os.sched_getaffinity(0)
    cpu = args.cpu if args.cpu is not None else min(allowed)
    if cpu not in allowed:
        parser.error(f"allowed CPUs: {sorted(allowed)}")
    os.sched_setaffinity(0, {cpu})
    assert os.sched_getaffinity(0) == {cpu}
    cases = (1000, 10000) if args.quick else (1_000_000, 8_000_000)
    plans = {"default": plan(args.ezc, []), "opt": plan(args.ezc, ["--opt"])}
    builds = {}
    order = [MODES[i:]+MODES[:i] for i in range(1 if args.quick else 3)]
    with tempfile.TemporaryDirectory(prefix="ez-adapters-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
        for group in order:
            for mode in group:
                info, sample = compile_one(args, wd, mode)
                record = builds.setdefault(mode, dict(info, samples=[]))
                assert record["generated"] == info["generated"]
                record["samples"].append(sample)
        for info in builds.values():
            for i, key in enumerate(("emit_ns", "cxx_ns", "build_ns")):
                info[key] = summary([s[i] for s in info["samples"]])
        checks = verify(wd)
        rows = [measure(wd, n, args.quick) for n in cases]
    model = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                  if s.startswith("model name")), "unknown")
    meta = dict(version=1, feature="adapters", quick=args.quick, correct=True, seed=SEED,
                example="examples/functions/adapters.ez", plans=plans, cpu=model, logical_cpu=cpu,
                platform=platform.platform(), python=platform.python_version(), flags=FLAGS,
                compiler=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                ezc_sha256=digest(args.ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                helper_sha256=digest((HERE/"intervals.py").read_bytes()),
                launcher_sha256=digest((HERE/"measure.cpp").read_bytes()), builds=builds, build_order=order,
                build_columns=["emit_ns", "cxx_ns", "build_ns"], warmups=WARMUPS, trials=2 if args.quick else 12,
                run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                note="Warmup rows appear first and are excluded from summaries. Compare median wall and "
                     "maximum RSS against cpp. Verify every run against the independent bit_length sum.",
                verified_n_answer=checks, cases=rows)
    with args.out.open("x", encoding="utf8") as output:
        json.dump(meta, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
