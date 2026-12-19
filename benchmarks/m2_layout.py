"""Linux / WSL2. Compare AL2CPP array layouts with the same compiler and -O2.

Only the original Release output is timed. A separate, instrumented build checks
the storage of each generated program. Run only with trusted local compilers.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SEED = 20261219
FLAGS = ["-std=c++20", "-O2"]
SOURCES = {
    "anonymous_1d": """read n: int
a: int[n] = 0
for r in indices(a):
    a[r] = r
print sum(a)
""",
    "named_1d": """read n: int
domain row = 0..<n
a: int[row] = 0
for r in row:
    a[r] = r
print sum(a)
""",
    "named_2d": """read height, width: int
domain row = 0..<height
domain col = 0..<width
b: int[row,col] = 0
for r in row:
    for c in col:
        b[r,c] = r*width+c
print sum(b)
""",
}

# This probe deliberately depends on the generated storage contract. A change
# to the representation should require review instead of silently passing.
PROBE = r"""
    const auto& storage = CONTAINER.v;
    using Cell = typename std::remove_cvref_t<decltype(storage)>::value_type;
    static_assert(std::is_same_v<Cell, std::int64_t>);
    static_assert(std::is_same_v<decltype(CONTAINER.v), std::vector<Cell>>);
    for (std::size_t k = 0; k < storage.size(); ++k) {
        if (&storage[k] != storage.data() + k || storage[k] != static_cast<Cell>(k))
            return 71;
    }
    std::cerr << sizeof(CONTAINER) << ' ' << sizeof(Cell) << ' '
              << storage.size() << ' ' << storage.capacity() << '\n';
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(directory, *args, data=b""):
    result = subprocess.run(args, input=data, capture_output=True, cwd=directory, timeout=120)
    if result.returncode:
        raise RuntimeError(f"{args} exited {result.returncode}: {result.stderr.decode(errors='replace')}")
    return result


def tool(path):
    # Reproduction metadata must not expose an absolute user or temporary path.
    relative = path.relative_to(HERE.parent) if path.is_relative_to(HERE.parent) else Path(path.name)
    return dict(path=relative.as_posix(), sha256=digest(path.read_bytes()),
                version=run(HERE, path, "--version").stdout.decode().splitlines()[0])


def dimensions(quick):
    return [(3, 5), (32, 64)] if quick else [(256, 1024), (1024, 1024), (4096, 1024)]


def workload(name, h, w):
    n = h * w
    data = f"{h} {w}\n" if name == "named_2d" else f"{n}\n"
    return data.encode(), f"{n*(n-1)//2}\n".encode()


def instrument(code, name):
    kind = r"Grid\s*<\s*2\s*>" if name == "named_2d" else "Arr"
    pattern = rf"^\s*al::{kind}\s+(\w+)\s*[{{(]"
    found = re.findall(pattern, code, re.MULTILINE)
    body, marker, tail = code.rpartition("return 0;")
    if len(found) != 1 or not marker or tail.strip() != "}":
        raise ValueError(f"{name}: unexpected AL2CPP layout, review probe")
    return "#include <type_traits>\n" + body + PROBE.replace("CONTAINER", found[0]) + marker + tail


def build(directory, alc, cxx, name, shapes):
    (directory / (name + ".al")).write_text(SOURCES[name], encoding="utf-8")
    run(directory, alc, "emit", name + ".al", "--release", "-o", name + ".cpp")
    code = (directory / (name + ".cpp")).read_text(encoding="utf-8")
    run(directory, cxx, *FLAGS, name + ".cpp", "-o", name)
    (directory / "probe.cpp").write_text(instrument(code, name), encoding="utf-8")
    run(directory, cxx, *FLAGS, "probe.cpp", "-o", "probe")
    layouts = {}
    for h, w in shapes:
        data, answer = workload(name, h, w)
        result = run(directory, "./probe", data=data)
        obj, cell, size, capacity = map(int, result.stderr.split())
        if result.stdout != answer or cell != 8 or size != h*w or capacity < size:
            raise ValueError(f"{name}, {h}x{w}: layout or output mismatch")
        layouts[str(size)] = dict(stdin=data.decode(), expected_stdout=answer.decode(),
                                  object_bytes=obj, cell_bytes=cell, extra_bytes_per_cell=cell-8,
                                  payload_bytes=cell*size, capacity_bytes=cell*capacity,
                                  offsets_checked=size)
    return dict(source=SOURCES[name], generated_cpp_bytes=len(code.encode()),
                generated_cpp_sha256=digest(code.encode()),
                binary_sha256=digest((directory / name).read_bytes()), layouts=layouts)


def trials(directory, shapes, warmups, samples):
    rng = random.Random(SEED)
    jobs = [(name, h, w) for name in SOURCES for h, w in shapes]
    for trial in range(1 - warmups, samples + 1):
        rng.shuffle(jobs)
        for position, (name, h, w) in enumerate(jobs, 1):
            data, answer = workload(name, h, w)
            result = run(directory, "./measure", "./" + name, data=data)
            wall, user, system, rss = map(int, result.stderr.split())
            if result.stdout != answer or wall <= 0 or rss <= 0:
                raise ValueError(f"invalid output or timing for {name}, {h}x{w}, trial {trial}")
            yield dict(trial=trial, position=position, variant=name, cells=h*w,
                       wall_ns=wall, user_us=user, system_us=system, peak_rss_bytes=rss,
                       stdout_sha256=digest(result.stdout))


def summarize(rows, shapes):
    table = {}
    for h, w in shapes:
        n = h*w
        group = table[str(n)] = {}
        for name in SOURCES:
            timed = [r for r in rows if r["variant"] == name and r["cells"] == n and r["trial"] > 0]
            walls = sorted(r["wall_ns"] for r in timed)
            median = statistics.median(walls)
            rss = [r["peak_rss_bytes"] for r in timed]
            group[name] = dict(wall_median_ns=median, wall_p95_ns=walls[math.ceil(.95*len(walls))-1],
                               ns_per_cell=median/n, peak_rss_median_bytes=statistics.median(rss),
                               peak_rss_max_bytes=max(rss))
        base = group["anonymous_1d"]["wall_median_ns"]
        for row in group.values():
            row["wall_vs_anonymous_1d"] = row["wall_median_ns"] / base
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", type=Path, required=True, help="new JSON file")
    parser.add_argument("--quick", action="store_true", help="smoke test only")
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.error("requires Linux wait4 accounting, including WSL2")
    if args.out.exists():
        parser.error("choose a new output file")
    if not shutil.which(args.cxx):
        parser.error("C++ compiler not found")
    # Keep argv[0] as clang++ even when it is a symlink to clang.
    alc, cxx = args.alc.absolute(), Path(shutil.which(args.cxx)).absolute()
    shapes = dimensions(args.quick)
    warmups, samples = (1, 2) if args.quick else (3, 21)
    harness = HERE / "measure.cpp"
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), "unknown")
    report = dict(quick=args.quick, seed=SEED, shapes=shapes, warmups=warmups, samples=samples,
                  kernel=platform.release(), machine=platform.machine(), cpu=cpu,
                  cpus=len(os.sched_getaffinity(0)), python=platform.python_version(),
                  alc=tool(alc), cxx=tool(cxx), emit_flags=["--release"], cxx_flags=FLAGS,
                  scripts={p.name: digest(p.read_bytes()) for p in (Path(__file__), harness)},
                  method="steady_clock fork-to-wait4, fresh process, max RSS, trial<=0 warmup",
                  comparison="anonymous and named forms built with the same alc",
                  layout="separate probe, row-major [0..size), vector<int64_t>, object excludes payload")
    with tempfile.TemporaryDirectory(prefix="al-m2-layout-") as scratch:
        directory = Path(scratch)
        run(directory, cxx, *FLAGS, harness, "-o", "measure")
        report["builds"] = {name: build(directory, alc, cxx, name, shapes) for name in SOURCES}
        report["load_before"] = os.getloadavg()
        report["runs"] = list(trials(directory, shapes, warmups, samples))
        report["load_after"] = os.getloadavg()
    report["summary"] = summarize(report["runs"], shapes)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as fp:
        json.dump(report, fp, indent=2)
        fp.write("\n")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
