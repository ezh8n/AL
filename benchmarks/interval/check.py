"""Independent checks and optional paired Linux benchmarks for user-defined splits."""
import argparse
import json
import statistics
import subprocess
import sys
import tempfile
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/"tests"))
from test_schedules import MANUAL, build, compile_cpp, generate, large, verify


@lru_cache(None)
def adjacent(sizes):
    # Enumerate actual merges. No table indexing or split-cost recurrence.
    if len(sizes) < 2:
        return 0
    return min(a+b+adjacent(sizes[:j]+(a+b,)+sizes[j+2:])
               for j, (a,b) in enumerate(zip(sizes, sizes[1:])))


def check_merge(exe):
    rng = Random(11049)
    cases = [p for n in range(7) for p in product((1,4), repeat=n)]
    cases.extend(tuple(rng.randint(1,10000) for _ in range(rng.randint(2,8)))
                 for _ in range(32))
    for sizes in cases:
        raw = f"{len(sizes)}\n" + " ".join(map(str,sizes)) + "\n"
        verify(exe, "adjacent", (raw, str(adjacent(sizes))))
    return len(cases)


def check_chain(exe):
    cases = list(generate(11049))
    cases.extend([large(11049), ("500\n"+"500 500\n"*500, 499*500**3)])
    for raw, expected in cases:
        verify(exe, "chain", (raw, str(expected)))
    return len(cases)


def sample(measure, exe, data, expected):
    proc = subprocess.run([measure,exe], input=data, capture_output=True,
                          check=True, timeout=60)
    assert proc.stdout.split() == [str(expected).encode()]
    ns, user_us, system_us, peak = map(int, proc.stderr.split())
    return dict(ns=ns, user_us=user_us, system_us=system_us, peak_bytes=peak)


def benchmark(args, wd, chain, proof):
    (wd/"hand.cpp").write_text(MANUAL, encoding="utf8")
    measure = wd/"measure"
    compile_cpp(args.cxx, ROOT/"benchmarks"/"measure.cpp", measure)
    programs = {}
    for name, source in [("hand", wd/"hand.cpp"), ("mirror", HERE/"mirror.cpp")]:
        programs[name] = wd/name
        compile_cpp(args.cxx, source, programs[name])
    programs["direct"] = build(args, wd, ROOT/"solutions/boj/11049/manual.ez", "direct")
    programs["tabulate"] = build(args, wd, ROOT/"solutions/extra/11049/schedule.ez", "tabulate")
    programs["chain"] = chain
    for name, exe in programs.items():
        if name != "chain":
            assert check_chain(exe) == proof["matrix_cases"]
    rows = {}
    names = list(programs)
    for name, exe in programs.items():
        src = HERE/"mirror.cpp" if name == "mirror" else wd/(name+".cpp")
        rows[name] = dict(exe_bytes=exe.stat().st_size, cpp_bytes=src.stat().st_size,
                          cpp_sha256=sha256(src.read_bytes()).hexdigest(), trials=[])
    raw, expected = large(11049)
    data = raw.encode()
    for trial in range(1 + 2*len(names)):
        shift = trial % len(names)
        for key in names[shift:] + names[:shift]:
            result = sample(measure, programs[key], data, expected)
            if trial:
                rows[key]["trials"].append(result)
    for key, row in rows.items():
        times = [s["ns"]/1e6 for s in row["trials"]]
        mid = statistics.median(times)
        row.update(ms=round(mid,4), mad_ms=round(statistics.median(abs(v-mid) for v in times),4),
                   max_kib=max(s["peak_bytes"] for s in row["trials"])//1024)
        row["time_ratio"] = round(row["ms"]/rows["hand"]["ms"],4)
        row["rss_ratio"] = round(row["max_kib"]/rows["hand"]["max_kib"],4)
        print(key, row["ms"], row["mad_ms"], row["max_kib"], row["time_ratio"], row["rss_ratio"])
    return dict(compiler=subprocess.check_output([args.cxx,"--version"]).decode().splitlines()[0],
                flags=["-std=c++20","-O2"], ez_flags=["--release","--opt"], checks=proof,
                input_sha256=sha256(data).hexdigest(), n=500, expected=expected, warmups=1, rows=rows)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", type=Path, help="also run timed trials (Linux)")
    args = parser.parse_args()
    args.ezc = args.ezc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="interval ") as folder:
        wd = Path(folder)
        chain = build(args, wd, HERE/"chain.ez", "chain")
        merge = build(args, wd, HERE/"merge.ez", "merge")
        proof = dict(matrix_cases=check_chain(chain), adjacent_cases=check_merge(merge))
        print("PASS", proof, flush=True)
        if args.out:
            if not sys.platform.startswith("linux"):
                parser.error("--out needs Linux wait4")
            report = benchmark(args, wd, chain, proof)
            args.out.write_bytes((json.dumps(report,indent=2)+"\n").encode())


if __name__ == "__main__":
    main()
