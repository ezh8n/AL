"""Check trusted Windows artifacts in three phases: export, build, run. Use a dedicated private --work."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

import boj_test
from boj_progress import ROOT, CORPUS, paired_evidence, sources, variant_hashes

FLAGS = ["-std=c++20", "-O2", "-static"]


def digest(data):
    return sha256(data).hexdigest()


def normalized(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def save(path, data):
    with path.open("x", encoding="utf8", newline="\n") as out:
        json.dump(data, out, ensure_ascii=False, indent=2)
        out.write("\n")


def inventory():
    paired = paired_evidence()[0]
    records = []
    manifest = json.loads((CORPUS/"manifest.json").read_bytes())["problems"]
    for p in manifest:
        pid = p["id"]
        files = sorted((CORPUS/"boj"/str(pid)).glob("*.ez"))
        rows = [paired[c][pid] for c in ("gcc", "clang")]
        require(files and all(set(sources(r)) == {f.name for f in files} for r in rows), pid)
        for src in files:
            boj_test.pure(src.read_text(encoding="utf8"))
            raw = digest(normalized(src))
            require(all(sources(r)[src.name] == raw for r in rows), f"stale ez source {pid}/{src.name}")
            hashes = {variant_hashes(r, "cpp_sha256")[src.name] for r in rows}
            require(len(hashes) == 1, f"different reference exports for {pid}/{src.name}")
            records.append(dict(id=pid, source=src.name, source_sha256=raw, cpp_sha256=hashes.pop()))
    require(len({r["id"] for r in records}) == 320 and len(records) == 334, "incomplete manifest")
    return records


def combined(records):
    text = "".join(f"{r['id']}/{r['source']} {r['cpp_sha256']}\n" for r in records)
    return digest(text.encode())


def key(r):
    return f"{r['id']}-{Path(r['source']).stem}"


def parallel(jobs, items, work):
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        result = []
        for i, row in enumerate(pool.map(work, items), 1):
            result.append(row)
            if i % 25 == 0 or i == len(items):
                print(i, "/", len(items), flush=True)
    return result


def export(args, records):
    require(sys.platform == "win32", "the release export must run on Windows")
    ezc = args.ezc.resolve(strict=True)
    if args.stage == "export":
        args.work.mkdir(parents=True, exist_ok=True)
        (args.work/"cpp").mkdir()
    else:
        validate_exports(args, records)
    binary = digest(ezc.read_bytes())

    def emit(r):
        src = CORPUS/"boj"/str(r["id"])/r["source"]
        data = subprocess.check_output([ezc, "export", src, "--target", "cpp", "--release"],
                                       timeout=args.timeout)
        code = data.replace(b"\r\n", b"\n")
        require(digest(code) == r["cpp_sha256"], f"unexpected Windows export for {key(r)}")
        if args.stage == "export":
            (args.work/"cpp"/(key(r)+".cpp")).write_bytes(code)
        return data != code

    changed = parallel(args.jobs, records, emit)
    require(binary == digest(ezc.read_bytes()), "ezc changed during export")
    version = subprocess.check_output([ezc, "--version"], text=True, timeout=args.timeout).strip()
    data = dict(version=1, compiler=version, ezc_sha256=binary, checked=len(records),
                ordered_sha256=combined(records), normalized_crlf=sum(changed), platform=sys.platform)
    print(data, flush=True)
    if args.stage == "export":
        save(args.work/"exports.json", dict(data, sources=records))
    if args.out:
        save(args.out, data)


def validate_exports(args, records):
    meta = json.loads((args.work/"exports.json").read_bytes())
    require(meta["platform"] == "win32" and meta["sources"] == records
            and meta["checked"] == len(records) and meta["ordered_sha256"] == combined(records),
            "export metadata differs from the current corpus")
    return meta


def build(args, records):
    validate_exports(args, records)
    version = subprocess.check_output([args.cxx, "--version"], text=True).splitlines()[0]
    target = subprocess.check_output([args.cxx, "-dumpmachine"], text=True).strip()
    require("mingw" in target or "windows" in target, "expected a Windows cross compiler")
    bin_dir = args.work/"bin"
    bin_dir.mkdir(exist_ok=True)

    def compile_one(r):
        name = key(r)
        raw = (args.work/"cpp"/(name+".cpp")).read_bytes()
        require(digest(raw) == r["cpp_sha256"], f"stale staged C++ {name}")
        binary = bin_dir/(name+".exe")
        stamp = bin_dir/(name+".json")
        identity = dict(compiler=version, target=target, flags=FLAGS, cpp_sha256=r["cpp_sha256"])
        if stamp.is_file() and binary.is_file():
            cached = json.loads(stamp.read_bytes())
            if cached == dict(identity, binary_sha256=digest(binary.read_bytes())):
                return cached["binary_sha256"]
        with tempfile.TemporaryDirectory(prefix="ez-pe-") as tmp:
            src, exe = Path(tmp)/"main.cpp", Path(tmp)/"main.exe"
            src.write_bytes(raw)
            subprocess.run([args.cxx, *FLAGS, src, "-o", exe], check=True, timeout=args.timeout)
            data = exe.read_bytes()
        require(data.startswith(b"MZ"), f"expected PE {name}")
        binary.write_bytes(data)
        h = digest(data)
        part = stamp.with_suffix(".tmp")
        part.write_text(json.dumps(dict(identity, binary_sha256=h)), encoding="utf8")
        part.replace(stamp)
        return h

    hashes = parallel(args.jobs, records, compile_one)
    save(args.work/"builds.json", dict(compiler=version, target=target, flags=FLAGS,
         ordered_sha256=combined(records), files=dict(zip(map(key,records),hashes))))


def inputs(pid, module, official, intervals):
    for raw, answer in official[str(pid)]:
        yield "sample", raw, answer
    if pid in boj_test.INTERVALS:
        cases = intervals.small_cases(pid, intervals.SEED, 1)
        boundary = next(cases)
        yield "boundary", boundary.raw().decode(), boundary.answer().decode()
        random_case = next(c for c in cases if c.kind == "random")
        yield "random", random_case.raw().decode(), random_case.answer().decode()
        return
    # Stop at the first random example, never request a giant limit case
    # just to count additional boundaries. Two problems have a fixed output.
    seen = set()
    for kind, raw, answer in boj_test.generate(module, pid, {}):
        if kind in ("boundary", "random", "exhaustive") and kind not in seen:
            yield kind, str(raw), str(answer)
            seen.add(kind)
            if kind in ("random", "exhaustive"):
                break


def generators():
    modules = {}
    for path in sorted((ROOT / "tests/boj").glob("*.py")):
        module = boj_test.loader(path)
        for pid in module.IDS:
            require(pid not in modules, f"two generators for {pid}")
            modules[pid] = module
    return modules, boj_test.loader(ROOT / "tests/test_intervals.py")


def ready(path, args):
    # In follow mode the producer and consumer may run in different OSes.
    # A completed stamp always follows the last write of the executable.
    until = time.monotonic() + args.timeout
    while True:
        try:
            return json.loads(path.read_bytes())
        except (FileNotFoundError, json.JSONDecodeError):
            if not args.follow or time.monotonic() >= until:
                raise
            time.sleep(1)


def run(args, records):
    require(sys.platform == "win32", "run must execute the PE programs on Windows")
    # The optional second pass binds binaries to the shipping Windows ezc
    # only if all 334 re-exported source digests match the originals.
    exports = validate_exports(args, records)
    if args.verified:
        checked = json.loads(args.verified.read_bytes())
        require(all(checked.get(k) == exports[k] for k in ("platform","version","checked","ordered_sha256")),
                "different Windows export set")
        require(args.ezc and checked["ezc_sha256"] == digest(args.ezc.read_bytes()),
                "provide the same --ezc used for recheck")
        exports = checked
    programs = {}
    for record in records:
        programs.setdefault(record["id"], []).append(record)
    official = json.loads(args.samples.read_bytes())
    require(all(official.get(str(pid)) for pid in programs), "incomplete private sample set")
    modules, intervals = generators()

    def work(pid):
        module = modules.get(pid)
        cases = list(inputs(pid, module, official, intervals))
        counts = Counter(c[0] for c in cases)
        fixed = pid in (2557, 25083)
        require(counts["sample"] and counts["exhaustive" if fixed else "random"] == 1,
                f"missing generated inputs for {pid}")
        # The public report contains digests only. Neither the input bytes
        # nor a solver's output or diagnostics are written into the project.
        corpus = sha256()
        for kind, raw, want in cases:
            corpus.update(kind.encode() + sha256(raw.encode()).digest() + sha256(want.encode()).digest())
        verified = []
        for r in programs[pid]:
            name = key(r)
            exe = args.work/"bin"/(name+".exe")
            stamp = ready(exe.with_suffix(".json"), args)
            require(stamp["flags"] == FLAGS and stamp["cpp_sha256"] == r["cpp_sha256"],
                    f"stale build for {name}")
            expected = stamp["binary_sha256"]
            require(expected == digest(exe.read_bytes()), f"stale binary {name}")
            output = sha256()
            for index, (kind, raw, want) in enumerate(cases):
                result = subprocess.run([exe], input=raw.encode(), capture_output=True,
                                        cwd=exe.parent, timeout=args.timeout)
                tag = f"{name}: {kind} case {index}"
                require(result.returncode == 0, f"{tag} exit {result.returncode}")
                actual = result.stdout.replace(b"\r\n", b"\n")
                got = actual.decode()
                custom = module.judge(pid,raw,want,got) if hasattr(module, "judge") else NotImplemented
                valid = boj_test.check(pid,raw,want,got) if custom is NotImplemented else custom
                require(valid, f"{tag} wrong answer")
                output.update(sha256(actual).digest())
            verified.append(dict(source=r["source"], source_sha256=r["source_sha256"],
                                 cpp_sha256=r["cpp_sha256"], binary_sha256=expected,
                                 outputs_sha256=output.hexdigest(), executions=len(cases)))
        generator = intervals if pid in boj_test.INTERVALS else module
        return dict(id=pid, cases=dict(counts), corpus_sha256=corpus.hexdigest(),
                    generator_sha256=digest(normalized(Path(generator.__file__))), variants=verified)

    rows = parallel(args.jobs, list(programs), work)
    builds = ready(args.work/"builds.json", args)
    tested = {key(dict(id=r["id"], source=v["source"])): v["binary_sha256"]
              for r in rows for v in r["variants"]}
    require(builds["ordered_sha256"] == combined(records) and builds["flags"] == FLAGS
            and builds["files"] == tested, "PE builds and tested binaries differ")
    counts = sum((Counter(r["cases"]) for r in rows), Counter())
    launches = Counter()
    for r in rows:
        for _ in r["variants"]:
            launches.update(r["cases"])
    summary = dict(version=1, checked=True, accepted_boj=False, os=platform.system(),
                   platform_release=platform.release(), machine=platform.machine(),
                   ezc=exports["compiler"], ezc_sha256=exports["ezc_sha256"],
                   normalized_crlf=exports["normalized_crlf"], ordered_sha256=combined(records),
                   compiler=builds["compiler"], target=builds["target"], flags=FLAGS,
                   checks_sha256=digest(normalized(Path(__file__))),
                   judge_sha256=digest(normalized(Path(boj_test.__file__))),
                   seed=boj_test.SEED, interval_seed=intervals.SEED, problems=len(rows),
                   variants=len(records), cases=dict(counts), executions=dict(launches),
                   total_executions=sum(launches.values()), results=rows)
    save(args.out, summary)
    print("PASS", summary["problems"], summary["variants"], dict(counts), dict(launches))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["export", "build", "run", "recheck"])
    p.add_argument("--work", type=Path, required=True, help="Private build directory under your control")
    p.add_argument("--ezc", type=Path, help="Windows compiler for export or recheck")
    p.add_argument("--cxx", default="x86_64-w64-mingw32-g++-posix")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--samples", type=Path, help="Private sample file, required for run")
    p.add_argument("--verified", type=Path, help="Use a verified re-export by a shipping ezc")
    p.add_argument("--follow", action="store_true", help="Allow run to wait for an ongoing build")
    p.add_argument("--out", type=Path, help="New public summary file for run or recheck")
    args = p.parse_args()
    if args.jobs < 1 or args.timeout < 1 or args.out and args.out.exists():
        p.error("Use positive jobs and timeout and a fresh output file")
    args.work = args.work.resolve()
    if args.stage in ("export", "recheck") and not args.ezc:
        p.error("Windows export requires --ezc")
    if args.stage == "run" and (not args.samples or not args.out):
        p.error("Windows run requires --samples and --out")
    records = inventory()
    if args.stage in ("export", "recheck"):
        export(args, records)
    elif args.stage == "build":
        build(args, records)
    else:
        run(args, records)


if __name__ == "__main__":
    main()
