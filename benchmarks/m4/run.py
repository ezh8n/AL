"""M4 Linux comparison: independent C++ builds, mutable and const STL views and three structures."""
import argparse
from bisect import bisect_left
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
STAGES = ("standalone", "block", "mixed", "dsu", "fenwick", "segtree")
FLAGS = ["-std=c++20", "-O2"]
SEED = 20261219


def fingerprint(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def sequence(seed):
    while True:
        seed = seed * 48271 % 2147483647
        yield seed


def dsu_answers(n, q, rng):
    # Independent oracle: eagerly relabel every member of the smaller component.
    label = list(range(n))
    groups = [[i] for i in range(n)]
    for i in range(q):
        a, b = label[next(rng) % n], label[next(rng) % n]
        if i % 2:
            yield int(a == b)
        elif a != b:
            if len(groups[a]) < len(groups[b]):
                a, b = b, a
            for x in groups[b]:
                label[x] = a
            groups[a].extend(groups[b])
            groups[b].clear()


def sum_answers(n, q, rng, fenwick):
    # Sqrt decomposition avoids reusing the Fenwick or segment tree logic.
    width = math.isqrt(n) + 1
    a = [0] * n
    blocks = [0] * ((n + width - 1) // width)

    def prefix(r):
        k = r // width
        return sum(blocks[:k]) + sum(a[k * width:r])

    for i in range(q):
        x, z = next(rng) % n, next(rng)
        if i % 2 == 0:
            value = z % 2001 - 1000
            delta = value if fenwick else value - a[x]
            a[x] += delta
            blocks[x // width] += delta
        else:
            y = z % (n + 1)
            yield prefix(y) if fenwick else prefix(max(x, y)) - prefix(min(x, y))


def workload(stage, quick):
    sorting = stage in ("block", "standalone")
    n = 97 if quick else (250_000 if sorting else 100_003)
    q = 0 if sorting else (256 if quick else 400_000)
    rng = sequence(SEED)
    text = f"{n} {q} {SEED}\n"
    if sorting:
        a = [next(rng) % 2001 - 1000 for _ in range(n)]
        text = f"{n}\n" + " ".join(map(str, a)) + "\n"
        answers = [sum(i * x for i, x in enumerate(sorted(a), 1))]
    elif stage == "mixed":
        values = sequence(SEED + 1)
        a = sorted(next(values) % 2_000_001 - 1_000_000 for _ in range(n))
        text += " ".join(map(str, a)) + "\n"
        answers = (1 + bisect_left(a, next(rng) % 2_000_001 - 1_000_000) for _ in range(q))
    elif stage == "dsu":
        answers = dsu_answers(n, q, rng)
    else:
        answers = sum_answers(n, q, rng, stage == "fenwick")
    expected = "".join(f"{x}\n" for x in answers).encode("ascii")
    return n, q, text.encode("ascii"), expected


def timed_command(command, directory):
    start = time.perf_counter_ns()
    out = subprocess.check_output(command, cwd=directory, timeout=180)
    return time.perf_counter_ns() - start, out


def build(stage, variant, alc, cxx, work):
    folder = work / variant
    folder.mkdir()
    direct = variant == "manual" or stage == "standalone"
    source = ("standalone" if stage == "block" else stage) + ".cpp" if direct else stage + ".al"
    files = [source]
    if stage == "mixed" and not direct:
        files.append("lookup.hpp")
    for f in files:
        shutil.copyfile(HERE / f, folder / f)
    meta = {"sources": {f: fingerprint((folder / f).read_bytes()) for f in files}}
    meta["source_bytes"] = sum(v["bytes"] for v in meta["sources"].values())
    exe = folder / "solution"
    phases = {}
    if variant == "manual":
        phases["g++"], _ = timed_command([cxx, *FLAGS, source, "-o", exe], folder)
    elif stage == "standalone":
        phases["alc_build"], out = timed_command(
            [alc, "build", source, "--release", "--cxx", cxx, "-o", exe, "--json"], folder)
        result = json.loads(out)
        if result["verdict"] != "OK" or result["builds"] != 1:
            raise RuntimeError(f"unexpected alc build result: {result}")
    else:
        # GCC sees just the exported source, away from the input headers.
        isolated = folder / "isolated"
        isolated.mkdir()
        cpp = isolated / "submission.cpp"
        phases["export"], _ = timed_command(
            [alc, "export", source, "--target", "cpp", "--release", "--cxx", cxx, "-o", cpp], folder)
        code = cpp.read_bytes()
        if re.search(rb'^\s*#\s*include\s*"', code, re.MULTILINE):
            raise RuntimeError(f"{stage}: local include still present in submission")
        meta["export_cpp"] = fingerprint(code)
        phases["g++"], _ = timed_command([cxx, *FLAGS, cpp.name, "-o", exe], isolated)
    meta.update(build_phases_ns=phases, build_wall_ns=sum(phases.values()),
                binary=fingerprint(exe.read_bytes()))
    return exe, meta


def run_one(meter, exe, data, expected, work):
    output = work / "output"
    with data.open("rb") as src, output.open("wb") as dest:
        proc = subprocess.run([meter, exe], cwd=work, stdin=src, stdout=dest,
                              stderr=subprocess.PIPE, timeout=120)
    if proc.returncode or output.read_bytes() != expected:
        raise RuntimeError(f"{exe.name}: failed or different stdout, {proc.stderr[:300]!r}")
    wall_ns, user_us, system_us, peak_bytes = map(int, proc.stderr.splitlines()[-1].split())
    if min(wall_ns, peak_bytes) <= 0:
        raise RuntimeError("wall or RSS measurement unavailable")
    return [wall_ns, user_us + system_us, peak_bytes]


def compare(stage, alc, cxx, meter, work, quick, warmups, samples):
    work.mkdir()
    n, q, data, expected = workload(stage, quick)
    input_file = work / "input"
    input_file.write_bytes(data)
    result = dict(n=n, operations=q, input=fingerprint(data), expected=fingerprint(expected),
                  output_lines=expected.count(b"\n"), matches=0)
    binaries = {}
    variants = ("manual", "candidate")
    for name in variants:
        binaries[name], result[name] = build(stage, name, alc, cxx, work)
        result[name]["runs"] = []
    for i in range(warmups + samples):
        order = variants if i % 2 == 0 else variants[::-1]
        for name in order:
            stats = run_one(meter, binaries[name], input_file, expected, work)
            result[name]["runs"].append(stats)
            result["matches"] += 1
    for name in variants:
        entry = result[name]
        wall, cpu, rss = zip(*entry["runs"][warmups:])
        entry.update(wall_median_ns=statistics.median(wall),
                     wall_p95_ns=sorted(wall)[math.ceil(0.95 * samples) - 1],
                     cpu_median_us=statistics.median(cpu),
                     peak_rss_median_bytes=statistics.median(rss), peak_rss_max_bytes=max(rss))
    for key in ("wall_median_ns", "peak_rss_median_bytes", "build_wall_ns", "source_bytes"):
        result[key + "_ratio"] = result["candidate"][key] / result["manual"][key]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--stage", action="append", choices=("all", *STAGES),
                        help="repeat to select a subset, default all")
    parser.add_argument("--quick", action="store_true", help="small correctness smoke check")
    parser.add_argument("--measure-source", type=Path, default=HERE.parent / "measure.cpp")
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.error("Linux or WSL2 required for wait4 peak RSS")
    alc = args.alc.resolve(strict=True)
    cxx = shutil.which(args.cxx)
    if not cxx:
        parser.error("C++ compiler not found")
    cxx = str(Path(cxx).absolute())
    selected = STAGES if not args.stage or "all" in args.stage else list(dict.fromkeys(args.stage))
    warmups, samples = (1, 2) if args.quick else (3, 21)
    helper = args.measure_source.resolve(strict=True)
    report = dict(quick=args.quick, seed=SEED, warmups=warmups, samples=samples,
                  run_columns=["wall_ns", "cpu_us", "peak_rss_bytes"],
                  order="manual first on zero-based even rounds, candidate first on odd rounds",
                  flags=FLAGS, profile="release", arch=platform.machine(), kernel=platform.release(),
                  python=platform.python_version(),
                  alc=subprocess.check_output([alc, "--version"], text=True).strip(),
                  cxx=subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
                  alc_sha256=fingerprint(alc.read_bytes())["sha256"],
                  meter_sha256=fingerprint(helper.read_bytes())["sha256"],
                  harness_sha256=fingerprint(Path(__file__).read_bytes())["sha256"],
                  stages={})
    with tempfile.TemporaryDirectory(prefix="al-m4-") as temp:
        base = Path(temp)
        meter = base / "measure"
        subprocess.run([cxx, *FLAGS, helper, "-o", meter], check=True, timeout=180)
        for stage in selected:
            report["stages"][stage] = compare(stage, alc, cxx, meter, base / stage,
                                               args.quick, warmups, samples)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
