"""Offline M1 comparison on Linux. Only run locally trusted compilers and programs."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools"))
import stress
from pilot import EXAMPLES

SEED = 20261219
FLAGS = ["g++", "-std=c++20", "-O2"]
TOKEN = re.compile(r'''"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|[a-zA-Z_0-9]+|\.\.<|\.{2}=|\.{2}|::|<<|>>|<=|>=|==|!=|\+=|-=|\+\+|--|\|\||&&|\S''')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def generate(name, quick):
    """Per-task deterministic input, plus an independent expected output."""
    rng = random.Random(f"{SEED}/{name}")
    scale = 1000 if quick else 1
    n = 1_000_000 // scale
    if name in ("sum", "kadane"):
        a = [rng.randint(-1000, 1000) for _ in range(n)]
        if name == "sum":
            answer = sum(a)
        else:
            low = 0
            answer = a[0]
            for total in itertools.accumulate(a):
                answer = max(answer, total - low)
                low = min(low, total)
        return f"{n}\n{' '.join(map(str, a))}\n", f"{answer}\n"
    if name == "negative_domain":
        k = 2_000_000 // scale
        return f"{k}\n", f"{k*k} 0 {k*k} {k*(k+1)*(2*k+1)//3}\n"
    lines, answers = [], []
    if name == "gcd":
        lines.append(str(250_000 // scale))
        for _ in range(250_000 // scale):
            x, y = (rng.randint(-10**9, 10**9) for _ in range(2))
            lines.append(f"{x} {y}")
            answers.append(str(math.gcd(x, y)))
    elif name == "prefix":
        n, q = 400_000 // scale, 200_000 // scale
        a = [rng.randint(1, 1000) for _ in range(n)]
        lines.extend([f"{n} {q}", " ".join(map(str, a))])
        prefix = list(itertools.accumulate(a, initial=0))
        for _ in range(q):
            left, right = sorted((rng.randint(1, n), rng.randint(1, n)))
            lines.append(f"{left} {right}")
            answers.append(str(prefix[right] - prefix[left-1]))
    elif name == "multi_case":
        cases = 5 if quick else 1000
        lines.append(str(cases))
        for i in range(cases):
            size = 0 if i == 0 else rng.randint(1, 2000)
            a = [rng.randint(-1000, 1000) for _ in range(size)]
            lines.extend([str(size), " ".join(map(str, a))])
            answers.append(f"{min(a)} {max(a)}" if a else "0")
    else:
        raise ValueError(name)
    return "\n".join(lines) + "\n", "\n".join(answers) + "\n"


def measured(command, data=subprocess.DEVNULL, output=subprocess.DEVNULL):
    result = subprocess.run(["./measure", *command], stdin=data, stdout=output,
                            stderr=subprocess.PIPE, timeout=180)
    if result.returncode:
        raise RuntimeError((command, result.stderr.decode(errors="replace")))
    stats = result.stderr.splitlines()[-1].split()
    return dict(zip(("wall_ns", "user_us", "system_us", "rss_bytes"), map(int, stats), strict=True))


def build(task, variant):
    """The per-solution build is one clean sample, independent of the run trials."""
    exe = f"{task}-{variant}"
    suffix = {"cpp": "cpp", "rust": "rs", "nim": "nim"}.get(variant, "ez")
    source = Path(f"{task}.{suffix}")
    origin = ROOT / "examples" if suffix == "ez" else HERE
    source.write_text((origin / source).read_text(encoding="utf-8"), encoding="utf-8")
    phases = []

    def phase(name, args):
        phases.append(dict(phase=name, command=args, **measured(args)))

    generated = []
    backend = None
    if suffix in ("ez", "cpp"):
        cpp = source
        if suffix == "ez":
            cpp = Path(exe + ".cpp")
            phase("emit", ["./" + variant, "emit", source.name, "--release", "-o", cpp.name])
            generated.append(cpp)
        phase("compile", FLAGS + ["-c", cpp.name, "-o", exe + ".o"])
        phase("link", FLAGS + [exe + ".o", "-o", exe])
    elif suffix == "rs":
        phase("driver", ["rustc", "--edition=2021", "-C", "opt-level=2", source.name, "-o", exe])
    elif suffix == "nim":
        phase("driver", ["nim", "cpp", "-d:release", "--cc:gcc", "--passC:-O2",
                         "--skipUserCfg:on", "--skipParentCfg:on", "--nimcache:nimcache",
                         "--out:" + exe, source.name])
        generated = list(Path("nimcache").glob("*.cpp"))
        if not generated:
            raise ValueError("no generated Nim C++ sources")
        # Preserve flag order (in particular the final -O level), omitting paths.
        for recipe in Path("nimcache").glob("*.json"):
            commands = json.loads(recipe.read_text()).get("compile", [])
            if commands:
                backend = sorted({tuple(a for a in shlex.split(cmd) if "/" not in a
                                        and a.startswith(("-O", "-f", "-std=", "-m", "-pthread")))
                                  for _, cmd in commands})
    code = source.read_bytes()
    return dict(task=task, variant=variant, phases=phases, nim_backend_flags=backend,
                source_sha256=digest(code),
                source_bytes=len(code), token_proxy=len(TOKEN.findall(code.decode())),
                generated_cpp_bytes=sum(p.stat().st_size for p in generated) if generated else None,
                executable_bytes=Path(exe).stat().st_size, executable_sha256=digest(Path(exe).read_bytes()))


def run_trials(builds, inputs, warmups, samples):
    rng = random.Random(SEED)
    binaries = list(builds)
    for i in range(warmups + samples):
        rng.shuffle(binaries)
        for position, exe in enumerate(binaries):
            task = builds[exe]["task"]
            with open(task + ".in", "rb") as data, open("stdout", "wb") as out:
                stats = measured(["./" + exe], data, out)
            actual = digest(Path("stdout").read_bytes())
            if actual != inputs[task]["expected_sha256"]:
                raise ValueError(f"{exe}, round {i}: wrong stdout, sha256 {actual}")
            yield dict(trial=i-warmups+1, position=position+1, binary=exe, **stats, correct=1)


def wa_trials(warmups, samples):
    demo = ROOT / "examples" / "stress_demo"
    for file in ("generator.py", "oracle.cpp", "buggy.ez"):
        shutil.copyfile(demo / file, file)
    subprocess.run(["./current", "emit", "buggy.ez", "--release", "-o", "buggy.cpp"], check=True)
    for name in ("buggy", "oracle"):
        subprocess.run(FLAGS + [name + ".cpp", "-o", name], check=True)

    def check(data):
        return stress.judge(["./buggy"], ["./oracle"], data, 2)

    for i in range(warmups + samples):
        start = time.perf_counter_ns()
        status, original, _ = stress.execute([sys.executable, "generator.py", "32"], b"", 2)
        if status != "OK" or original.split() != b"3 -7 -11 -1".split() or check(original)[0] != "WA":
            raise ValueError("seed 32 did not reproduce the original WA")
        detected = time.perf_counter_ns()
        reduced, attempts = stress.array_reduce(original, lambda b: check(b)[0] == "WA")
        shrunk = time.perf_counter_ns()
        verdict, actual, expected = check(reduced)
        end = time.perf_counter_ns()
        if (reduced.split() != b"1 -1".split() or verdict != "WA"
                or actual[1].strip() != b"0" or expected[1].strip() != b"-1"):
            raise ValueError("reduced case changed the failure")
        yield dict(trial=i-warmups+1, seed=32, detection_ns=detected-start, shrink_ns=shrunk-detected,
                   replay_ns=end-shrunk, attempts=attempts, original_bytes=len(original),
                   reduced_bytes=len(reduced), verdict=verdict)


def summary(records, wa, builds, quick):
    med = statistics.median
    runtime = {}
    for exe in builds:
        rows = [r for r in records if r["binary"] == exe and r["trial"] > 0]
        walls = sorted(r["wall_ns"] for r in rows)
        runtime[exe] = dict(wall_median_ns=med(walls), wall_p95_ns=walls[math.ceil(len(walls)*.95)-1],
                            cpu_median_us=med(r["user_us"] + r["system_us"] for r in rows),
                            peak_rss_median_bytes=med(r["rss_bytes"] for r in rows),
                            build_wall_ns=sum(p["wall_ns"] for p in builds[exe]["phases"]))
    ratios = {task: runtime[task+"-current"]["wall_median_ns"] /
              runtime[task+"-baseline"]["wall_median_ns"] for task in EXAMPLES}
    size = {v: sum(builds[f"{task}-{v}"]["generated_cpp_bytes"] for task in EXAMPLES)
            for v in ("baseline", "current")}
    cost = {k: med(r[k] for r in wa if r["trial"] > 0)
            for k in ("detection_ns", "shrink_ns", "replay_ns", "attempts")}
    return dict(runtime=runtime, wa_medians=cost, release_bytes=size, wall_ratios=ratios,
                median_ratio=med(ratios.values()), over_1_10=[k for k, v in ratios.items() if v > 1.10],
                time_pass=None if quick else med(ratios.values()) <= 1.10,
                size_pass=None if quick else size["current"] <= size["baseline"])


def environment():
    def line_start(file, key):
        return next((s.split(":", 1)[1].strip() for s in Path(file).read_text().splitlines()
                     if s.startswith(key)), "unknown")

    tools = {name: subprocess.check_output([name, "--version"], text=True).splitlines()[0]
             for name in ("./baseline", "./current", "g++", "nim", "rustc")}
    governor = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    return dict(tools=tools, python=platform.python_version(), kernel=platform.release(),
                arch=platform.machine(), cpu=line_start("/proc/cpuinfo", "model name"),
                cpus=len(os.sched_getaffinity(0)), memory=line_start("/proc/meminfo", "MemTotal"),
                governor=governor.read_text().strip() if governor.is_file() else "unknown",
                compilers={key: digest(Path(key).read_bytes()) for key in ("baseline", "current")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path, help="new directory for raw data and summaries")
    parser.add_argument("--quick", action="store_true", help="small smoke test, no gate result")
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        parser.error("requires Linux wait4 accounting")
    out = args.out.resolve()
    out.mkdir(parents=True)
    warmups, samples = (1, 2) if args.quick else (3, 21)
    with tempfile.TemporaryDirectory(prefix="ez-m1-") as tmp:
        shutil.copy2(args.baseline, Path(tmp) / "baseline")
        shutil.copy2(args.ezc, Path(tmp) / "current")
        os.chdir(tmp)
        info = environment()
        if info["tools"]["./baseline"] != "alc 0.1.0":
            raise ValueError("use the original 0.1.0 compiler for --baseline")
        subprocess.run(FLAGS + [str(HERE / "measure.cpp"), "-o", "measure"], check=True)
        inputs, builds = {}, {}
        for task in EXAMPLES:
            data, expected = generate(task, args.quick)
            Path(task + ".in").write_bytes(data.encode())
            inputs[task] = dict(bytes=len(data), sha256=digest(data.encode()),
                                expected_sha256=digest(expected.encode()))
            variants = ["baseline", "current"]
            if task == "kadane":
                variants.extend(["cpp", "rust", "nim"])
            for variant in variants:
                builds[f"{task}-{variant}"] = build(task, variant)
        files = [HERE / "m1.py", HERE / "pilot.py", HERE / "measure.cpp", ROOT / "tools/stress.py"]
        files.extend(ROOT / "examples/stress_demo" / name for name in ("generator.py", "oracle.cpp", "buggy.ez"))
        info.update(harness_sha256={p.relative_to(ROOT).as_posix(): digest(p.read_bytes())
                                    for p in files if p.is_file()},
                    seed=SEED, warmups=warmups, samples=samples, quick=args.quick,
                    inputs=inputs, builds=builds, load_before=os.getloadavg())
        runs = list(run_trials(builds, inputs, warmups, samples))
        info["load_after"] = os.getloadavg()
        wa = list(wa_trials(warmups, samples))
        totals = summary(runs, wa, builds, args.quick)
        for key, rows in (("runs", runs), ("wa", wa)):
            with (out / (key + ".csv")).open("w", newline="") as fp:
                writer = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        for key, obj in (("metadata", info), ("summary", totals)):
            (out / (key + ".json")).write_text(json.dumps(obj, indent=2) + "\n")
        print(json.dumps(totals, indent=2))
        os.chdir(HERE)


if __name__ == "__main__":
    main()
