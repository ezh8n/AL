"""Compile standalone pure ez submissions, keep samples separate from generated oracles."""
import argparse
import collections
import concurrent.futures
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import re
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
            cpp = work/(src.stem + ".cpp")
            exe = work/(src.stem + ".exe")
            run = subprocess.run([args.ezc, "export", src, "--target", "cpp", "--release", "-o", cpp],
                                 capture_output=True, timeout=45)
            if run.returncode:
                raise ValueError(run.stderr.decode(errors="replace")[:500])
            code = cpp.read_bytes()
            key = digest(code)
            cache = args.cache / (key + Path(args.cxx).name) if args.cache else None
            if cache and cache.is_file():
                shutil.copy(cache, exe)
            else:
                r = subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], cwd=work,
                                   capture_output=True, timeout=150)
                if r.returncode:
                    raise ValueError(r.stderr.decode(errors="replace")[:500])
                if cache:
                    shutil.copy(exe, cache)
            builds.append((src.name,exe))
            report["variants"].append({"file":src.name,"source_sha256":digest(src.read_bytes()),
                                       "cpp_sha256": key,"cpp_bytes":len(code),"binary_bytes":exe.stat().st_size})
        if not builds:
            return dict(report, status="SELECTED")
        report["status"] = "COMPILED"
        counts = collections.Counter()
        corpus = hashlib.sha256()
        for kind, raw, want in generate(module, pid, samples):
            raw, want = str(raw), str(want)
            data = raw.encode()
            corpus.update(json.dumps([kind, digest(data),digest(want.encode())]).encode())
            for name,exe in builds:
                try:
                    run = subprocess.run([exe], input=data, capture_output=True, timeout=args.timeout, cwd=work)
                    got = run.stdout.decode()
                    verdict = module.judge(pid,raw,want,got) if hasattr(module, "judge") else NotImplemented
                    ok = run.returncode == 0 and (check(pid, raw, want, got) if verdict is NotImplemented else verdict)
                except (ValueError, subprocess.TimeoutExpired, UnicodeError) as error:
                    got = str(error)
                    ok = False
                if not ok:
                    failure = args.failures / str(pid) / (name + "-" + kind)
                    failure.mkdir(exist_ok=True, parents=True)
                    meta = dict(id=pid, seed=SEED+pid, kind=kind, index=counts[kind], variant=name,
                                compiler=args.version, revision=args.revision, error="wrong answer, timeout or nonzero exit")
                    (failure/"replay.json").write_text(json.dumps(meta,indent=2),encoding="utf8")
                    for file, content in (("case.in",raw),("expected.out",want),("actual.out",got)):
                        (failure/file).write_bytes(content.encode())
                    raise ValueError(f"{name} {kind} #{counts[kind]} expected {want[:80]!r}, got {got[:80]!r}")
            counts[kind] += 1
        report.update(cases=dict(counts), corpus_sha256=corpus.hexdigest())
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
    ap.add_argument("--out", type=Path)
    ap.add_argument("--failures", type=Path, default=ROOT/"build/boj-failures")
    opts = ap.parse_args()
    opts.ezc = opts.ezc.resolve()
    if opts.cache:
        opts.cache = opts.cache.resolve()
        opts.cache.mkdir(exist_ok=True, parents=True)
    opts.version = subprocess.check_output([opts.ezc,"--version"],text=True).strip()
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
    out = dict(version=1, ezc_sha256=digest(opts.ezc.read_bytes()), compiler=compiler, seed=SEED, problems=[])
    failed = False
    with tempfile.TemporaryDirectory(prefix="ez-boj-") as tmp:
        temp = Path(tmp)
        if interval:
            other = temp/"intervals.json"
            for ids in ([interval] if len(interval) == 6 else [[i] for i in interval]):
                args = [] if len(ids)==6 else ["--problem", str(ids[0])]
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
