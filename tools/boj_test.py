"""Compile standalone pure ez submissions, keep samples separate from generated oracles."""
import argparse
import collections
import concurrent.futures
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import re
import platform
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "solutions/manifest.json"
SEED = 32010999
INTERVALS = {10999, 1395, 12844, 13925, 2042, 16975}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def loader(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(pid, raw, want, got):
    if pid in (1546, 1008):
        return math.isclose(float(want), float(got), abs_tol=1e-9 if pid == 1008 else 1e-2,
                            rel_tol=1e-9 if pid == 1008 else 1e-2)
    if pid == 2309:
        heights = list(map(int, got.split()))
        return (len(heights) == 7 and sorted(set(heights)) == heights and sum(heights) == 100
                and set(heights) <= set(map(int, raw.split())))
    if pid == 2566:
        big, r, c = map(int, got.split())
        a = list(map(int, raw.split()))
        return 0 < r <= 9 and 0 < c <= 9 and big == max(a) == a[9*(r-1)+c-1]
    if pid in (2438, 2439, 25083, 2557, 17413, 1213):
        return want.replace("\r\n", "\n").rstrip("\n") == got.replace("\r\n", "\n").rstrip("\n")
    return want.split() == got.split()


def generate(module, pid, samples):
    for pair in samples.get(str(pid), []):
        yield "sample", *pair
    if module:
        yield from module.cases(pid, random.Random(SEED + pid))


def pure(src):
    for line in src.splitlines():
        line = line.lstrip()
        if re.match(r'cpp\b(?!\s*=)',line):
            raise ValueError("C++ block or header in pure solution")
        if re.match(r'(?:extern\s+cpp\b|import\s+cpp\b|cpp\s*\{)', line):
            raise ValueError("Foreign code in pure solution")
        if re.match(r'(?:from|import)\s', line) and not re.match(r'(?:from|import)\s+ez\.', line):
            raise ValueError("Inspect transitive user imports before adding to the corpus")


def verify(args, p, module, samples, temp):
    pid = p["id"]
    home = ROOT / "solutions/boj" / str(pid)
    work = temp / str(pid)
    work.mkdir()
    report = {"id": pid, "seed": SEED + pid, "variants": [], "accepted_boj": False}
    sources = sorted(home.glob("*.ez"))
    builds = []
    try:
        for src in sources:
            pure(src.read_text(encoding="utf8"))
            if module:
                report["generator_sha256"] = digest(Path(module.__file__).read_bytes())
            cpp = work/(src.stem + ".cpp")
            exe = work/(src.stem + ".exe")
            start = time.perf_counter_ns()
            run = subprocess.run([args.ezc, "export", src, "--target", "cpp", "--release", "-o", cpp],
                                 capture_output=True, timeout=45)
            if run.returncode:
                raise ValueError(run.stderr.decode(errors="replace")[:500])
            code = cpp.read_bytes()
            key = digest(code)
            translated = time.perf_counter_ns()
            compiled = None
            cache = args.cache / (key + Path(args.cxx).name) if args.cache else None
            if cache and cache.is_file():
                # A sibling subprocess may transiently inherit the writer of
                # a just-copied file until exec. On POSIX link the immutable
                # cache inode instead of opening the program for writing.
                if os.name == "posix" and cache.stat().st_dev == work.stat().st_dev:
                    os.link(cache, exe)
                else:
                    shutil.copy(cache, exe)
            else:
                r = subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], cwd=work,
                                   capture_output=True, timeout=150)
                if r.returncode:
                    raise ValueError(r.stderr.decode(errors="replace")[:500])
                compiled = time.perf_counter_ns() - translated
                if cache:
                    # Multiple submissions can generate identical C++. A cache
                    # hit must never observe a partially written executable.
                    with tempfile.TemporaryDirectory(dir=cache.parent) as staging:
                        ready = Path(staging)/"compiled"
                        shutil.copy(exe, ready)
                        os.replace(ready, cache)
            builds.append((src.name,exe))
            report["variants"].append({"translate_ns":translated-start, "compile_ns":compiled,
                                       "file":src.name,"source_sha256":digest(src.read_bytes()),
                                       "cpp_sha256": key,"cpp_bytes":len(code),"binary_bytes":exe.stat().st_size})
        if not builds:
            return dict(report, status="SELECTED")
        report["status"] = "COMPILED"
        counts = collections.Counter()
        times = {}
        corpus = hashlib.sha256()
        for kind, raw, want in generate(module, pid, samples):
            raw, want = str(raw), str(want)
            data = raw.encode()
            corpus.update(json.dumps([kind, digest(data),digest(want.encode())]).encode())
            for name,exe in builds:
                run = None
                try:
                    timed = args.measure and kind in ("limit","boundary")
                    cmd = [args.measure,exe] if timed else [exe]
                    run = subprocess.run(cmd, input=data, capture_output=True, timeout=args.timeout, cwd=work)
                    got = run.stdout.decode()
                    if timed and not run.returncode:
                        ns,user,system,peak = map(int,run.stderr.splitlines()[-1].split())
                        times.setdefault(name,[]).append(dict(kind=kind, wall_ns=ns, user_us=user,
                            system_us=system, peak_bytes=peak, within_time=ns<=p["time_ms"]*1000000,
                            within_memory=peak<=p["memory_mb"]*1048576))
                    verdict = module.judge(pid,raw,want,got) if hasattr(module, "judge") else NotImplemented
                    ok = run.returncode == 0 and (check(pid, raw, want, got) if verdict is NotImplemented else verdict)
                except (ValueError, subprocess.TimeoutExpired, UnicodeError, IndexError) as error:
                    got = str(error)
                    ok = False
                if not ok:
                    failure = args.failures / str(pid) / (name + "-" + kind)
                    failure.mkdir(exist_ok=True, parents=True)
                    smallest = (data,want,got)
                    # Stay in the valid domain. Re-run smaller deterministic inputs from
                    # the same independent generator. Keep the original if none fail.
                    if module and len(raw) <= 1000000 and run is not None and run.returncode == 0:
                        for subkind, small, goal in generate(module,pid,{}):
                            if len(small.encode()) >= len(smallest[0]):
                                continue
                            try:
                                alt = subprocess.run([exe],input=small.encode(),capture_output=True,
                                                     timeout=args.timeout,cwd=work)
                                if alt.returncode: continue
                                val = alt.stdout.decode()
                                verdict = module.judge(pid,small,str(goal),val) if hasattr(module,"judge") else NotImplemented
                                if not (check(pid,small,str(goal),val) if verdict is NotImplemented else verdict):
                                    smallest = (small.encode(),str(goal),val)
                            except (ValueError,subprocess.TimeoutExpired,UnicodeError):
                                continue
                    for file, data_bytes in (("reduced.in",smallest[0]),("reduced.expected",smallest[1].encode()),
                                             ("reduced.actual",smallest[2].encode())):
                        (failure/file).write_bytes(data_bytes)
                    meta = dict(id=pid, reduced=len(smallest[0]) < len(data), seed=SEED+pid, kind=kind, index=counts[kind], variant=name,
                                compiler=args.version, revision=args.revision, error="timeout" if run is None else f"exit {run.returncode}" if run.returncode else "wrong answer")
                    (failure/"replay.json").write_text(json.dumps(meta,indent=2),encoding="utf8")
                    for file, content in (("case.in",raw),("expected.out",want),("actual.out",got)):
                        (failure/file).write_bytes(content.encode())
                    raise ValueError(f"{name} {kind} #{counts[kind]} expected {want[:80]!r}, got {got[:80]!r}")
            counts[kind] += 1
        report.update(cases=dict(counts), resources=times, corpus_sha256=corpus.hexdigest())
        sample = counts["sample"] > 0
        diff = counts["random"] + counts["exhaustive"] + counts["oracle"] > 0
        limit = counts["limit"] > 0
        if diff and limit and sample:
            report["status"] = "VERIFIED_LOCAL"
        elif limit:
            report["status"] = "LIMIT_TESTED"
        elif diff:
            report["status"] = "DIFFERENTIAL_PASSED"
        elif sample:
            report["status"] = "SAMPLE_PASSED"
        return report
    except Exception as exc:
        return dict(report, status="BLOCKED", reason=str(exc).replace(str(work),"<build>").replace(str(ROOT),"<repo>")[:500])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    pick = ap.add_mutually_exclusive_group(required=True)
    pick.add_argument("--all", action="store_true")
    pick.add_argument("--problem", type=int, nargs="+")
    pick.add_argument("--tier", choices=["Bronze","Silver","Gold","Platinum","Diamond"])
    ap.add_argument("--ezc", type=Path, default=ROOT/"build/ezc")
    ap.add_argument("--cxx", default="g++")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--timeout", type=float, default=20)
    ap.add_argument("--cache", type=Path, help="Trusted local compilation cache, keyed by generated C++ digest and compiler")
    ap.add_argument("--samples", type=Path, help="Private official examples indexed by BOJ id")
    ap.add_argument("--measure", action="store_true", help="Linux wait4 wall time and peak RSS on boundary and limit cases")
    ap.add_argument("--revision", default="", help="repository revision when running against a copied source tree")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--failures", type=Path, default=ROOT/"build/boj-failures")
    opts = ap.parse_args()
    if sys.platform == "win32" and not opts.ezc.exists() and not opts.ezc.suffix:
        opts.ezc = opts.ezc.with_suffix(".exe")
    opts.ezc = opts.ezc.resolve(strict=True)
    if opts.cache:
        opts.cache = opts.cache.resolve()
        opts.cache.mkdir(exist_ok=True, parents=True)
    opts.version = subprocess.check_output([opts.ezc,"--version"],text=True).strip()
    if not opts.revision:
        opts.revision = subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,capture_output=True,text=True).stdout.strip() if shutil.which("git") else ""
    compiler = subprocess.check_output([opts.cxx, "--version"],text=True).splitlines()[0]
    manifest = json.loads(MANIFEST.read_bytes())
    selected = [p for p in manifest["problems"] if opts.all or p["difficulty"] == opts.tier or
                opts.problem and p["id"] in opts.problem]
    if not selected or opts.problem and len(set(opts.problem)) != len(selected):
        ap.error("Unknown BOJ id")
    interval = [p["id"] for p in selected if p["id"] in INTERVALS]
    samples = json.loads(opts.samples.read_bytes()) if opts.samples else {}
    modules = {}
    for path in sorted((ROOT / "tests/boj").glob("*.py")):
        m = loader(path)
        for pid in m.IDS:
            if pid in modules:
                raise ValueError(f"Duplicate test module for {pid}")
            modules[pid] = m
    out = dict(version=2, revision=opts.revision, version_string=opts.version, platform=platform.platform(),
               checks_sha256=digest(Path(__file__).read_bytes()), ezc_sha256=digest(opts.ezc.read_bytes()), compiler=compiler, seed=SEED, problems=[])
    failed = False
    with tempfile.TemporaryDirectory(prefix="ez-boj-") as tmp:
        temp = Path(tmp)
        if opts.measure:
            if platform.system() != "Linux":
                ap.error("--measure requires Linux wait4")
            opts.measure = temp/"measure"
            subprocess.run([opts.cxx,"-O2","-std=c++20",ROOT/"benchmarks/measure.cpp","-o",opts.measure],check=True)
        if interval:
            other = temp/"intervals.json"
            for ids in [interval]:
                args = [elem for pid in ids for elem in ("--problem",str(pid))]
                subprocess.run([sys.executable, ROOT/"tests/test_intervals.py","--max","--ezc",opts.ezc,
                                "--cxx",opts.cxx,"--out",other,*args],check=True)
                out["problems"].extend(json.loads(other.read_bytes())["problems"])
                other.unlink()
        with concurrent.futures.ThreadPoolExecutor(opts.jobs) as pool:
            jobs = [pool.submit(verify,opts,p,modules.get(p["id"]),samples,temp)
                    for p in selected if p["id"] not in INTERVALS]
            for job in concurrent.futures.as_completed(jobs):
                r = job.result()
                if "reason" in r:
                    print(r["id"],r["reason"],flush=True)
                    failed = True
                out["problems"].append(r)
    out["problems"].sort(key=lambda r:r["id"])
    print(dict(collections.Counter(r["status"] for r in out["problems"])))
    if opts.out:
        opts.out.write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+"\n").encode())
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
