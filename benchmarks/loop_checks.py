"""Isolate Release loop checks on the fixed 12865 workload. Linux, no changes to ezc."""
import argparse
import json
import platform
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from intervals import HERE, WARMUPS, digest, run, summary
from knapsack import SRC, workload

SEED, CAPACITY, TRIALS = 1286501, 100000, 20
FLAGS = ("-std=c++20", "-O2")
# Fail closed if the export changes. Do not apply these edits to arbitrary programs.
LOOP = """        while (v7 >= v5) { // ez:6
            auto& t2 = v3.at(v7, 7); auto t3 = ez::add(v3.at(ez::sub(v7, v5, 7), 7), v6, 7); t2 = std::max<ez::I>(t2, t3); // ez:7
            v7 = ez::sub(v7, 1LL, 8); // ez:8
        }"""


def variants(src):
    assert src.count(LOOP) == 1
    assert "ez::Arr v3{0LL, ez::add(v2, 1LL, 2), 0LL, 2};" in src
    yield "release", src
    for i in range(1, 8):
        loop = LOOP
        name = ""
        if i & 1:
            name += "B"
            loop = loop.replace("v3.at(v7, 7)", "v3.v[v7]").replace(
                "v3.at(ez::sub(v7, v5, 7), 7)", "v3.v[ez::sub(v7, v5, 7)]")
        if i & 2:
            name += "S"
            loop = loop.replace("ez::sub(v7, v5, 7)", "(v7 - v5)").replace(
                "ez::sub(v7, 1LL, 8)", "(v7 - 1LL)")
        if i & 4:
            name += "A"
            loop = loop.replace("ez::add(", "(").replace(", v6, 7)", " + v6)")
        yield name, src.replace(LOOP, loop)
        if name == "BS":
            # Fallback keeps the first failure intact. Only the index math is proven.
            guarded = ("        if (v3.lo == 0 && v5 >= 0 && v7 < v3.hi) {\n"
                       + loop + "\n        } else {\n" + LOOP + "\n        }")
            yield "guard", src.replace(LOOP, guarded)


def workload_checked():
    data, answer, steps = workload(SEED, CAPACITY)
    # Validate the actual bytes used for all variants. Each item is used at most once.
    lines = [list(map(int, row.split())) for row in data.splitlines()]
    assert lines[0] == [100, CAPACITY] and len(lines) == 101
    assert all(1 <= w <= 3000 and 1 <= v <= 1000 for w, v in lines[1:])
    return data, answer, steps


def validate_guard(wd):
    # Zero/empty loops, exact fit, repeated weights, negative weight, and value overflow.
    tests = [b"0 0\n", b"1 0\n0 4\n", b"2 3\n4 2\n3 9\n", b"3 4\n2 3\n2 4\n2 1\n",
             b"1 2\n-1 3\n", b"2 2\n1 9223372036854775807\n1 1\n", b"1 -1\n0 5\n",
             b"1 0\n-9223372036854775808 1\n"]
    def trial(name, data):
        p = subprocess.run([wd/name], input=data, capture_output=True, timeout=5)
        return p.returncode, p.stdout, p.stderr
    for i, data in enumerate(tests):
        ref = trial("release", data)
        assert (ref[0] == 0) == (i < 4) and ref == trial("guard", data)
    return len(tests)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if not __debug__ or platform.system() != "Linux" or args.out.exists():
        p.error("requires Linux, Python assertions and a new output path")
    cxx = shutil.which(args.cxx)
    src = subprocess.check_output([args.ezc.resolve(), "export", SRC/"manual.ez",
                                   "--target", "cpp", "--release"]).decode()
    data, answer, steps = workload_checked()
    sources = dict(variants(src))
    sources["reference"] = (SRC/"reference.cpp").read_text()
    assert len(set(sources.values())) == len(sources) == 10
    results = {}
    schedule = []
    with tempfile.TemporaryDirectory(prefix="ez-loop-study-") as tmp:
        wd = Path(tmp)
        subprocess.run([cxx, *FLAGS, HERE/"measure.cpp", "-o", wd/"measure"], check=True)
        for name, code in sources.items():
            cpp = wd/(name+".cpp")
            cpp.write_text(code)
            subprocess.run([cxx, *FLAGS, cpp, "-o", wd/name], check=True)
            results[name] = dict(cpp_sha256=digest(cpp.read_bytes()),
                                 binary_sha256=digest((wd/name).read_bytes()), samples=[])
        diagnostics = validate_guard(wd)
        (wd/"stdin").write_bytes(data)
        rng = random.Random(SEED)
        order = list(sources)
        for i in range(-WARMUPS, TRIALS):
            if i % 2 == 0:
                rng.shuffle(order)
            else:
                order.reverse()
            schedule.append(order.copy())
            for name in order:
                results[name]["samples"].append(run(wd, name, answer))
    for name, row in results.items():
        row["wall_ns"] = summary([t[0] for t in row["samples"][WARMUPS:]])
        row["peak_bytes"] = summary([t[3] for t in row["samples"][WARMUPS:]])
        print(name, *(round(t/1e6, 3) for t in row["wall_ns"].values()))
    study = dict(version=1, id=12865, seed=SEED, capacity=CAPACITY, transitions=steps,
                 compiler=subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
                 flags=FLAGS, ezc_sha256=digest(args.ezc.read_bytes()),
                 script_sha256=digest(Path(__file__).read_bytes()), stdin_sha256=digest(data),
                 stdout_sha256=digest(answer), correct=True, guard_diagnostics=diagnostics,
                 warmups=WARMUPS, trials=TRIALS, schedule=schedule, results=results,
                 run_columns=["wall_ns", "user_us", "system_us", "peak_bytes"],
                 note="Experimental exports on prevalidated input only. Removed checks: B bounds, "
                      "S index subtraction and decrement, A value addition. guard uses BS with "
                      "checked fallback. Neither modified compiler output nor guard is shipped.")
    with args.out.open("x", encoding="utf8") as f:
        json.dump(study, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
