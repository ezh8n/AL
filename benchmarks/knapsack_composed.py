"""Paired, offline knapsack measurements. Compares equal update schedules separately."""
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
import dp_plans
from dp_plans import EXTRA, FLAGS, HERE, SEED, TRIALS, WARMUPS, digest, knapsack, run, sizes, summary

PID = 12865
SOURCE = EXTRA/str(PID)/"composed.ez"
TARGET = 1.20
BASE = dict(cpp_generic="cpp_prefix", manual="cpp_down", library="cpp_down", auto="cpp_down",
            reference="cpp_table", composed="cpp_prefix", unsorted="cpp_unsorted")
# All C++ references use signed 64-bit state. Positive weights <=100000,
# values <=1000 and n<=100 imply <=100000 for every reachable cell.
HEAD = r"""#include <algorithm>
#include <cstdint>
#include <iostream>
#include <utility>
#include <vector>
using I = std::int64_t;
using Item = std::pair<I,I>;
"""
MAIN = r"""int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n, capacity;
    std::cin >> n >> capacity;
    std::vector<Item> items(n);
    for (auto& [w,v]: items) std::cin >> w >> v;
    std::sort(items.begin(), items.end());
"""
# Independent implementation: extend the live row via a cursor, rather
# than using the interval definition or calling the ez implementation.
DIRECT = HEAD + MAIN + r"""    std::vector<I> dp(capacity+1);
    I last = 0;
    for (auto [w,v]: items) {
        if (w > capacity || v == 0) continue;
        I target = std::min(last+w, capacity);
        const I saturated = dp[last];
        while (last < target) dp[++last] = saturated;
        for (I j=last; j>=w; --j)
            dp[j] = std::max(dp[j], dp[j-w]+v);
    }
    std::cout << dp[last] << '\n';
}
"""
GENERIC = HEAD + r"""template<class Range, class Weight, class Value>
I pack(const Range& items, I capacity, Weight cost, Value reward) {
    std::vector<I> dp(capacity+1);
    I last = 0;
    for (const auto& item: items) {
        const I w = cost(item), v = reward(item);
        if (w > capacity || v == 0) continue;
        const I end = std::min(last+w, capacity);
        std::fill(dp.begin()+last+1, dp.begin()+end+1, dp[last]);
        last = end;
        for (I j=last; j>=w; --j)
            dp[j] = std::max(dp[j], dp[j-w]+v);
    }
    return dp[last];
}
""" + MAIN + r"""    std::cout << pack(items, capacity,
        [](const Item& x){return x.first;}, [](const Item& x){return x.second;}) << '\n';
}
"""
NATIVE = dict(cpp_prefix=DIRECT, cpp_generic=GENERIC,
              cpp_unsorted=DIRECT.replace("    std::sort(items.begin(), items.end());\n", ""))


def build(args, wd, name):
    native = name in NATIVE
    if not native and name not in ("composed", "unsorted"):
        return dp_plans.build(args, wd, PID, name)
    path = wd/(name+".cpp")
    exe = wd/name
    src = NATIVE[name] if native else SOURCE.read_text(encoding="utf8")
    if name == "unsorted":
        assert src.count("sort(items)\n") == 1
        src = src.replace("sort(items)\n", "")
    if native:
        path.write_text(src)
    else:
        ez = wd/(name+".ez")
        ez.write_text(src)
    start = perf_counter_ns()
    if not native:
        subprocess.run([args.ezc, "export", ez, "--release", "--target", "cpp", "-o", path],
                       check=True, timeout=60)
    emitted = start if native else perf_counter_ns()
    subprocess.run([args.cxx, *FLAGS, path, "-o", exe], check=True, timeout=180)
    end = perf_counter_ns()
    result = dict(source=sizes(src.encode(), native), flags=FLAGS,
                  binary_bytes=exe.stat().st_size, binary_sha256=digest(exe.read_bytes()),
                  build_ns=end-start, native_compile_ns=end-emitted, export_ns=emitted-start)
    if not native:
        code = path.read_bytes()
        assert all(item not in code for item in (b"std::function", b"ez_trace", b"ez_contract", b"ez_cost"))
        assert code.count(b"ez::Arr ") == 1 and b".v[" in code and b"std::max<ez::I>" in code
        assert b"const std::vector<" in code and (name == "composed") == (b"std::sort(" in code)
        assert b"std::vector<std::tuple<" in code
        result.update(generated=sizes(code, True), row_owners=1, vector_borrow=True,
                      function_wrappers=0, helper_functions=len(set(re.findall(rb"\bez_fn\d+\w*\(",code))))
    return result


def subsets(items, cap):
    return max(sum(v for _,v in group) for length in range(len(items)+1)
               for group in itertools.combinations(items,length) if sum(w for w,_ in group) <= cap)


def small_cases(quick):
    for items, cap in [
        ([(2, 3)],4), ([(1, 0)],1), ([(100000, 1000)],1), ([(2, 1),(2, 2)],2),
        ([(1, 2),(5, 3),(1, 4)],7), ([(2, 3),(3, 5),(5, 8)],4),
        ([(6, 13),(4, 8),(3, 6),(5, 12)],7),
    ]:
        yield "boundary", items, cap
    if quick:
        return
    for n in (1, 2, 3):
        for items in itertools.product(((1,0), (2,1), (3,3)), repeat=n):
            for cap in (1, 2, 4):
                yield "exhaustive", items, cap
    rng = random.Random(SEED+7)
    for _ in range(40):
        yield "random", [(rng.randint(1,30), rng.randint(0,1000)) for _ in range(rng.randint(1,12))], rng.randint(1,80)


def validate(args, wd, names):
    # Debug is deliberately kept out of timing.
    debug = wd/"debug.cpp"
    subprocess.run([args.ezc, "emit", SOURCE, "--debug", "-o", debug], check=True, timeout=60)
    subprocess.run([args.cxx, "-std=c++20", "-O0", debug, "-o", wd/"debug"], check=True, timeout=180)
    samples = bytearray()
    counts = {}
    for kind, items, cap in small_cases(args.quick):
        counts[kind] = counts.get(kind, 0)+1
        data = (f"{len(items)} {cap}\n"+"".join(f"{w} {v}\n" for w,v in items)).encode()
        answer = f"{subsets(items,cap)}\n".encode()
        samples.extend(data+answer)
        for name in [*names, "debug"]:
            reply = subprocess.check_output([wd/name], input=data, timeout=30)
            assert reply == answer, (kind, name, cap, len(items))
    return dict(counts=counts, corpus_sha256=digest(bytes(samples)), builds=[*names,"debug"])


def transition_counts(raw, cap):
    a = list(map(int, raw.split()))
    items = list(zip(a[2::2], a[3::2]))
    def count(rows):
        bound = transitions = 0
        for weight, value in rows:
            if weight <= cap and value > 0:
                bound = min(cap, bound+weight)
                transitions += bound-weight+1
        return dict(transitions=transitions, extensions=bound)
    return dict(sorted=count(sorted(items)), unsorted=count(items))


def instrument(args, wd, raw, expected, counts):
    # Separate profile build. The original tree and hash baselines stay immutable.
    result = subprocess.run([args.ezc, "profile", SOURCE, "--json", "--cxx", args.cxx,
                             "--time-ms", "30000"], cwd=wd, input=raw, capture_output=True,
                            check=True, timeout=150)
    report = json.loads(result.stdout)
    assert report["verdict"] == "OK" and report["stdout"].encode() == expected
    m = {row["name"]:row["actual"] for row in report["profile"]["metrics"]}
    n, cap = map(int,raw.split()[:2])
    assert m["iterations"] == 2*n + counts["extensions"] + counts["transitions"], (counts,m)
    assert m["array_cells"] == cap+1
    return {"iterations":m["iterations"], "array_cells":m["array_cells"]}


def previous(args, cap, raw, answer):
    links = {}
    for stem in ("12865-m15", "dp-plans"):
        path = HERE/"results"/f"{stem}-{args.baseline}.json"
        old = json.loads(path.read_bytes())
        assert old["correct"] and old["seed"] == SEED
        if stem == "12865-m15":
            case = next(c for c in old["cases"] if c["capacity"] == cap)
            assert case["stdin_sha256"] == digest(raw) and case["stdout_sha256"] == digest(answer)
            variants = ("manual-release","library-release")
        else:
            row = next(p for p in old["results"] if p["id"] == PID)
            case = next(c for c in row["cases"] if c["size"] == cap)
            assert case["input_sha256"] == digest(raw) and case["output_sha256"] == digest(answer)
            variants = ("reference","manual","library","auto")
        links[path.name] = dict(sha256=digest(path.read_bytes()), compiler=old["compiler"],
                                ratios={k:{f:case["results"][k][f] for f in ("time_ratio","memory_ratio")}
                                        for k in variants})
    return links


def measure(args, wd, names, cap):
    raw, expected, full = knapsack.workload(SEED, cap)
    counts = transition_counts(raw, cap)
    assert counts["sorted"]["transitions"] <= counts["unsorted"]["transitions"] <= full
    prior = previous(args, cap, raw, expected) if cap == 100000 else {}
    (wd/"stdin").write_bytes(raw)
    order = list(names)
    rng = random.Random(SEED+PID+cap)
    rows = {name:[] for name in order}
    schedule = []
    trials = 2 if args.quick else TRIALS
    before = os.getloadavg()
    for i in range(-WARMUPS, trials):
        if i % 2:
            order.reverse()
        else:
            rng.shuffle(order)
        schedule.append(order.copy())
        for name in order:
            rows[name].append(run(wd, name, expected))
    after = os.getloadavg()
    results = {}
    for name, values in rows.items():
        measured = values[WARMUPS:]
        results[name] = dict(samples=values, wall_ns=summary([z[0] for z in measured]),
                             cpu_us=summary([z[1]+z[2] for z in measured]),
                             peak_bytes=summary([z[3] for z in measured]),
                             max_peak_bytes=max(z[3] for z in measured))
    for name, ref in BASE.items():
        same, cpp = results[name], results[ref]
        t = same["wall_ns"]["median"] / cpp["wall_ns"]["median"]
        m = same["peak_bytes"]["median"] / cpp["peak_bytes"]["median"]
        same.update(baseline=ref, time_ratio=t, memory_ratio=m, time_goal_1_2=t<=TARGET, memory_goal_1_2=m<=TARGET)
    print(cap, {k:round(results[k]["time_ratio"],3) for k in BASE}, flush=True)
    return dict(capacity=cap, n=100, stdin_sha256=digest(raw), stdout_sha256=digest(expected),
                answer=int(expected), correct=True, full_transitions=full, counts=counts, previous=prior,
                profile=instrument(args, wd, raw, expected, counts["sorted"]) if not args.quick else None,
                loadavg_before=before, loadavg_after=after, schedule=schedule, results=results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--quick", action="store_true")
    args = p.parse_args()
    if not __debug__ or sys.platform!="linux" or args.out.exists():
        p.error("requires Linux, assertions and a new output path")
    args.ezc = args.ezc.resolve(strict=True)
    version = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    args.baseline = "clang" if "clang" in version.lower() else "gcc"
    cpu = next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    names = list(dict.fromkeys([*BASE.values(), *BASE]))
    order = names.copy()
    random.Random(SEED+PID).shuffle(order)
    with tempfile.TemporaryDirectory(prefix="ez-knapsack-composed-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True, timeout=120)
        builds = {name:build(args, wd, name) for name in order}
        checks = validate(args, wd, names)
        print("PASS", version, checks["counts"], flush=True)
        sizes_to_run = [1000] if args.quick else [1000, 100000]
        cases = [measure(args, wd, names, cap) for cap in sizes_to_run]
    # Written metrics reflect the actual lexical split; operation counts
    # exclude Array declarations, range notation and type parameter brackets.
    source = SOURCE.read_text()
    idx = source.index("fn weight(")
    kernel = source[:idx]
    assert kernel.count("items[") == 2 and kernel.count("best[") == 5
    parts = dict(kernel=sizes(kernel.encode()), application=sizes(source[idx:].encode()),
                 projections=2, user_record_types=0, explicit_subscripts=7,
                 reusable_token_share=sizes(kernel.encode())["tokens"]/sizes(source.encode())["tokens"],
                 reorder_changed_lines=1)
    paths = [Path(__file__), HERE/"dp_plans.py", HERE/"intervals.py", HERE/"knapsack.py", HERE/"measure.cpp"]
    result = dict(version=1, id=PID, seed=SEED, quick=args.quick, correct=True, accepted_boj=False,
                  compiler=version, ezc_sha256=digest(args.ezc.read_bytes()),
                  cpu=cpu, platform=platform.platform(), python=platform.python_version(),
                  warmups=WARMUPS, trials=2 if args.quick else TRIALS, build_order=order,
                  files_sha256={p.name:digest(p.read_bytes()) for p in paths},
                  run_columns=["wall_ns","user_us","system_us","peak_bytes"],
                  abstractions=parts, checks=checks, builds=builds, cases=cases)
    with args.out.open("x", encoding="utf8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
