"""Linux measurement of nested user-defined restoration in a recursive path search."""
import argparse
import itertools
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

SEED = 170031
FLAGS = ["-std=c++20", "-O2"]
SOURCES = HERE / "restore"


def programs(wd):
    # Isolate the effect of the scope guard from checkpoint and restore themselves.
    scoped = SOURCES / "scoped.ez"
    text = scoped.read_text(encoding="utf8")
    block = "            with rollback(state, checkpoint, restore):\n"
    head, tail = text.split(block)
    body, rest = tail.split("\n\n", 1)
    explicit = (head + "            mark = checkpoint(state)\n" +
                "\n".join(line[4:] for line in body.splitlines()) +
                "\n            restore(state, mark)\n\n" + rest)
    (wd / "explicit.ez").write_text(explicit, encoding="utf8")
    return {
        "cpp_direct": SOURCES / "direct.cpp",
        "cpp_scoped": SOURCES / "scoped.cpp",
        "ez_direct": SOURCES / "direct.ez",
        "ez_explicit": wd / "explicit.ez",
        "ez_scoped": scoped,
        "ez_opt": scoped,
    }


def oracle(weights):
    # Linear DP over path prefixes. Last vertex excluded/included, count and score.
    out, inside, out_sum, in_sum = 1, 0, 0, 0
    for w in weights:
        out, inside, out_sum, in_sum = out+inside, out, out_sum+in_sum, out_sum+w*out
    if len(weights) <= 9:
        scores = [sum(w for i, w in enumerate(weights) if mask >> i & 1)
                  for mask in range(1 << len(weights)) if not mask & (mask >> 1)]
        assert (out+inside, out_sum+in_sum) == (len(scores), sum(scores))
    return out+inside, out_sum+in_sum


def batch(data):
    raw = [str(len(data))]
    expected = []
    leaves = 0
    for row in data:
        raw.append(" ".join(map(str, [len(row), *row])))
        count, score = oracle(row)
        leaves += count
        expected.append(f"{score} 2 -2 0")
    src = ("\n".join(raw) + "\n").encode()
    ans = ("\n".join(expected) + "\n").encode()
    # The first leaf is all exclusions. Each inclusion edge leads to one
    # additional all-exclusions suffix, bijective with nonempty selections.
    info = dict(inputs=len(data), leaves=leaves, undo_calls=leaves-len(data),
                input_sha256=digest(src), output_sha256=digest(ans))
    return src, ans, info


def verify(wd, names):
    rng = random.Random(SEED)
    exhaustive = [w for n in range(6) for w in itertools.product((-1, 0, 1), repeat=n)]
    random_cases = [[rng.randint(-1000, 1000) for _ in range(rng.randrange(20))] for _ in range(100)]
    boundary = [[-1000]*23, [0]*23, [1000]*23, [1000, -1000]*12]
    raw, ans, meta = batch(exhaustive + random_cases + boundary)
    (wd / "stdin").write_bytes(raw)
    for name in names:
        run(wd, name, ans)
    return dict(meta, exhaustive=len(exhaustive), random=len(random_cases), boundary=len(boundary),
                modes=list(names), correct=True)


def build(args, wd, mode, src):
    manual = src.suffix == ".cpp"
    cpp = src if manual else wd / (mode + ".cpp")
    exe = wd / mode
    switches = ["--release"] + (["--opt"] if mode == "ez_opt" else [])
    start = perf_counter_ns()
    if not manual:
        subprocess.run([args.ezc, "export", src, "--target", "cpp", *switches, "-o", cpp],
                       cwd=wd, check=True, timeout=60)
    emitted = start if manual else perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", exe], cwd=wd, check=True, timeout=180)
    end = perf_counter_ns()
    code = cpp.read_bytes()
    info = dict(source=sizes(src.read_bytes(), manual), ez_flags=[] if manual else switches,
                generated=None if manual else sizes(code, True), binary_bytes=exe.stat().st_size,
                binary_sha256=digest(exe.read_bytes()))
    if not manual:
        # Structural checks on these particular Release exports, before GCC/Clang.
        search = code[code.index(b"void ez_fn", code.index(b"_visit(")+1):code.index(b"int main()")]
        info["inspection"] = dict(
            std_function=code.count(b"std::function"),
            trace_calls=code.count(b"ez_trace::"),
            reserve_sites=code.count(b".reserve("),
            state_by_reference=bool(re.search(rb"_visit\([^)]*std::vector<ez::I>&", code)),
            destructors_calling_restore=len(re.findall(rb"~\w+\(\)\s*\{\s*ez_fn\d+_restore\(", search)),
            push_sites=search.count(b".push_back("),
            checked_add_sites=search.count(b"ez::add("))
    return info, [emitted-start, end-emitted, end-start]


def measure(wd, names, n, count, trials):
    rng = random.Random(SEED+n)
    raw, ans, info = batch([[rng.randint(-1000, 1000) for _ in range(n)] for _ in range(count)])
    (wd / "stdin").write_bytes(raw)
    samples = {name: [] for name in names}
    order, schedule = list(names), []
    for i in range(trials+WARMUPS):
        if i % 2:
            order.reverse()
        else:
            rng.shuffle(order)
        schedule.append(order.copy())
        for name in order:
            samples[name].append(run(wd, name, ans))
    rows = {}
    for name, data in samples.items():
        kept = data[WARMUPS:]
        rows[name] = dict(samples=data, wall_ns=summary([r[0] for r in kept]),
                          peak_bytes=summary([r[3] for r in kept]),
                          max_peak_bytes=max(r[3] for r in kept))

    def ratio(a, b):
        return rows[a]["wall_ns"]["median"] / rows[b]["wall_ns"]["median"]

    for name, row in rows.items():
        wall = ratio(name, "cpp_direct")
        rss = row["max_peak_bytes"] / rows["cpp_direct"]["max_peak_bytes"]
        row.update(wall_ratio=wall, max_rss_ratio=rss, wall_pass=wall <= 1.20, rss_pass=rss <= 1.20)
    print("PASS", n, count, {k: round(r["wall_ratio"], 3) for k, r in rows.items()}, flush=True)
    return dict(info, n=n, correct=True, results=rows, schedule=schedule,
                scoped_vs_explicit=ratio("ez_scoped", "ez_explicit"),
                scoped_vs_direct=ratio("ez_scoped", "ez_direct"),
                scoped_vs_cpp_scoped=ratio("ez_scoped", "cpp_scoped"))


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
    trials, repeats = (2, 1) if args.quick else (12, 3)
    workloads = [(14, 10)] if args.quick else [(18, 320), (31, 1)]
    rng = random.Random(SEED)
    builds, orders = {}, []
    with tempfile.TemporaryDirectory(prefix="ez-restore-") as tmp:
        wd = Path(tmp)
        sources = programs(wd)
        subprocess.run([args.cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
        for _ in range(repeats):
            order = list(sources)
            rng.shuffle(order)
            orders.append(order)
            for mode in order:
                info, row = build(args, wd, mode, sources[mode])
                history = builds.setdefault(mode, dict(info, samples=[]))
                assert history["generated"] == info["generated"]
                history["samples"].append(row)
        for info in builds.values():
            for i, key in enumerate(("emit_ns", "cxx_ns", "build_ns")):
                info[key] = summary([row[i] for row in info["samples"]])
        verified = verify(wd, sources)
        cases = [measure(wd, sources, n, count, trials) for n, count in workloads]
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    report = dict(version=1, feature="user_rollback", quick=args.quick, correct=True,
                  seed=SEED, cpu=cpu, cores=os.cpu_count(), platform=platform.platform(),
                  python=platform.python_version(), flags=FLAGS,
                  compiler=subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0],
                  ezc=subprocess.check_output([args.ezc, "--version"], text=True).strip(),
                  ezc_sha256=digest(args.ezc.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                  helper_sha256=digest((HERE/"intervals.py").read_bytes()),
                  launcher_sha256=digest((HERE/"measure.cpp").read_bytes()), builds=builds,
                  build_repeats=repeats, build_order=orders, build_columns=["emit_ns", "cxx_ns", "build_ns"],
                  warmups=WARMUPS, trials=trials, run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                  note="Warmup rows appear first. Exclude these from medians and maxima. "
                       "Compare median wall and maximum RSS to cpp_direct. All outputs checked.",
                  verification=verified, cases=cases)
    with args.out.open("x", encoding="utf8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
