"""Run independent native oracles. Optional Linux reports time entire batches."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SEED = 14035159


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def source_hash(path):
    return sha(path.read_bytes().replace(b"\r\n", b"\n"))


def imports(path, found):
    for name in re.findall(r"(?m)^(?:from|import) ez\.([a-z]+)", path.read_text(encoding="utf8")):
        module = ROOT / "stdlib" / (name + ".ez")
        if name not in found:
            found[name] = source_hash(module)
            imports(module, found)


def build(source, wd, args, profile):
    cpp, exe = wd / "test.cpp", wd / "check.exe"
    start = time.perf_counter_ns()
    subprocess.run([args.ezc, "export", source, "--target", "cpp", "--" + profile, "-o", cpp],
                   check=True, cwd=wd, timeout=120)
    flag = "-O2" if profile == "release" else "-O0"
    subprocess.run([args.cxx, "-std=c++20", flag, cpp, "-o", exe], check=True, cwd=wd, timeout=160)
    meta = dict(build_ns=time.perf_counter_ns()-start, cpp_sha256=source_hash(cpp),
                cpp_bytes=cpp.stat().st_size, executable_bytes=exe.stat().st_size)
    return exe, meta


def batch(oracle, wd, args, measure):
    name = oracle.stem
    spec = importlib.util.spec_from_file_location(name, oracle)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    source = ROOT / "examples" / "m14" / (name + ".ez")
    cases = list(mod.cases(random.Random(SEED)))
    counts = {k: sum(kind == k for kind, _, _ in cases) for k in ("boundary", "random", "exhaustive")}
    assert sum(counts.values()) == len(cases) and counts["random"] and counts["boundary"]
    raw = ("\n".join([str(len(cases))] + [body for _,body,_ in cases])+"\n").encode()
    modules = {}
    imports(source, modules)
    group = dict(modules=modules, oracle_sha256=source_hash(oracle), example_sha256=source_hash(source),
                 cases=counts, input_sha256=sha(raw), profiles={})
    previous = None
    for profile in ("debug", "release"):
        exe, meta = build(source, wd, args, profile)
        command = [measure, exe] if measure else [exe]
        result = subprocess.run(command, input=raw, capture_output=True, cwd=wd, timeout=60)
        assert result.returncode == 0, (name, profile, result.returncode, result.stderr[:500])
        if measure:
            wall, user, system, peak = map(int, result.stderr.split())
            assert wall > 0 and peak > 0
            meta.update(wall_ns=wall, user_us=user, system_us=system, peak_bytes=peak)
        lines = result.stdout.splitlines()
        assert len(lines) == len(cases), (name, profile, len(lines), len(cases))
        for i, (line, (_, body, expected)) in enumerate(zip(lines, cases)):
            try:
                actual = list(map(int, line.split()))
                if callable(expected):
                    expected(actual)
                else:
                    assert actual == expected, (actual[:60], expected[:60])
            except Exception as exc:
                raise AssertionError((name, profile, i, body[:240], line[:260])) from exc
        meta["stdout_sha256"] = sha(result.stdout.replace(b"\r\n", b"\n"))
        assert previous is None or previous == meta["stdout_sha256"], (name, "profile disagreement")
        previous = meta["stdout_sha256"]
        group["profiles"][profile] = meta
    print("PASS", name, counts, flush=True)
    return group


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--group", action="append", help="Only the named example (repeatable)")
    parser.add_argument("--out", type=Path, help="Linux only, complete test suite including wait4 costs")
    args = parser.parse_args()
    if not __debug__ or (args.out and (args.group or sys.platform != "linux")):
        parser.error("requires Python assertions and a full Linux run for --out")
    args.ezc = args.ezc.resolve(strict=True)
    oracles = {p.stem:p for p in sorted((ROOT/"tests/m14").glob("*.py"))}
    if not oracles or args.group and not set(args.group) <= set(oracles):
        parser.error("unknown or missing oracle group")
    compiler = subprocess.check_output([args.cxx,"--version"], text=True).splitlines()[0]
    report = dict(version=1, seed=SEED, compiler=compiler, ezc_sha256=sha(args.ezc.read_bytes()),
                  harness_sha256=source_hash(Path(__file__)), groups={})
    with tempfile.TemporaryDirectory(prefix="ez m14 ") as tmp:
        wd = Path(tmp)
        measure = None
        if args.out:
            measure = wd / "measure"
            launcher = ROOT / "benchmarks/measure.cpp"
            subprocess.run([args.cxx, "-O2", "-std=c++20", launcher, "-o", measure], check=True)
            report["launcher_sha256"] = source_hash(launcher)
        for name in args.group or oracles:
            report["groups"][name] = batch(oracles[name], wd, args, measure)
    if args.out:
        args.out.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+"\n").encode())


if __name__ == "__main__":
    main()
