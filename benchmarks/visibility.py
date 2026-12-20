"""Linux. Compare the same declarations inline and across public module boundaries."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import tempfile
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/visibility"
ORDER = ("law", "fold", "parity", "main")
EZ_FLAGS = ["--release", "--opt"]
FLAGS = ["-std=c++20", "-O2"]
FORMS = ("local", "modules")


def digest(data):
    return sha256(data).hexdigest()


def single():
    # Keep read and checked arithmetic on their original lines. Locations
    # become integer operands of the error paths even in Release.
    parts = []
    for name in ORDER:
        src = (EXAMPLE/(name+".ez")).read_text(encoding="utf8")
        body = [line for line in src.splitlines() if not line.startswith(("import ", "from "))]
        parts.append("\n".join(body).replace("Symbol", "Digit").replace("Bit", "Digit")
                     .replace("digits", "repeat_value"))
    lines = "\n".join(parts).splitlines()
    assert not lines[3] and lines.count("read n: int") == 1
    lines[3] = lines.pop(lines.index("read n: int"))
    return ("\n".join(lines)+"\n").encode()


def oracle(n):
    # 7 * (10^n - 1) / 9, with exact division after taking a multiple of 9.
    digits = 7*((pow(10, n, 9*1000003)-1)//9) % 1000003
    return f"{digits} {n % 2}\n".encode()


def stats(series):
    mid = median(series)
    return {"median":mid, "mad":median(abs(x-mid) for x in series)}


def orders(count):
    return [list(reversed(FORMS))] + [list(FORMS[::1 if i%2 == 0 else -1]) for i in range(count)]


def timed(cmd, cwd):
    start = perf_counter_ns()
    value = subprocess.check_output(cmd, cwd=cwd, timeout=180)
    return value, perf_counter_ns()-start


def benchmark(ezc, cxx, wd):
    launcher = ROOT/"benchmarks/measure.cpp"
    subprocess.run([cxx, *FLAGS, launcher, "-o", wd/"measure"], check=True, timeout=120)
    builds = {}
    files = {}
    for form in FORMS:
        sub = wd/form
        sub.mkdir()
        src = ({"main.ez": single()} if form=="local" else
               {name+".ez":(EXAMPLE/(name+".ez")).read_bytes() for name in ORDER})
        for k, v in src.items():
            (sub/k).write_bytes(v)
        builds[form] = dict(source_sha256={k:digest(v) for k,v in src.items()},
                            bytes=sum(map(len,src.values())), emit_ns=[], compile_ns=[])
    schedule = orders(4)
    for trial, pair in enumerate(schedule):
        for form in pair:
            sub = wd/form
            row = builds[form]
            code, emit = timed([ezc, "emit", "main.ez", *EZ_FLAGS], sub)
            assert files.setdefault(form, code) == code
            assert b"std::function" not in code and b"virtual " not in code
            (sub/"source.cpp").write_bytes(code)
            _, compile_time = timed([cxx, *FLAGS, "source.cpp", "-o", "program"], sub)
            binary = (sub/"program").read_bytes()
            assert row.setdefault("binary_sha256",digest(binary)) == digest(binary)
            row.update(cpp_sha256=digest(code), cpp_bytes=len(code), binary_bytes=len(binary))
            row["emit_ns"].append(emit)
            row["compile_ns"].append(compile_time)
    # No source rewriting before compilation. Compare separately after stripping
    # only trailing ez line-number comments from copies of the generated code.
    clean = [re.sub(rb" // ez:\d+$", b"", files[v], flags=re.M) for v in FORMS]
    assert clean[0] == clean[1]
    identical = builds["local"]["binary_sha256"] == builds["modules"]["binary_sha256"]
    for row in builds.values():
        row["emit_summary"] = stats(row["emit_ns"][1:])
        row["compile_summary"] = stats(row["compile_ns"][1:])
        row["total_summary"] = stats([a+b for a,b in zip(row["emit_ns"][1:],row["compile_ns"][1:])])

    runs = []
    for n in (0, 8_000_001):
        raw, expected = f"{n}\n".encode(), oracle(n)
        series = {form:[] for form in FORMS}
        seq = orders(12)
        load = os.getloadavg()
        for pair in seq:
            for form in pair:
                p = subprocess.run([wd/"measure", wd/form/"program"], input=raw,
                                   capture_output=True, check=True, timeout=30)
                assert p.stdout == expected
                sample = [int(x) for x in p.stderr.split()]
                assert len(sample) == 4 and sample[0]>0 and sample[3]>0
                series[form].append(sample)
        rows = {k:dict(samples=v, wall_ns=stats([x[0] for x in v[1:]]),
                       max_rss_bytes=max(x[3] for x in v[1:])) for k,v in series.items()}
        a,b = (rows[k] for k in FORMS)
        runs.append(dict(n=n, expected=expected.decode().strip(), input_sha256=digest(raw),
                         output_sha256=digest(expected), complete=True, schedule=seq, rows=rows,
                         load_before=load, load_after=os.getloadavg(),
                         time_ratio=b["wall_ns"]["median"]/a["wall_ns"]["median"],
                         rss_ratio=b["max_rss_bytes"]/a["max_rss_bytes"]))
    model = next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                  if line.startswith("model name")), "unknown")
    return dict(schema=1, platform=platform.platform(), cpu=model, affinity=sorted(os.sched_getaffinity(0)),
                compiler=subprocess.check_output([cxx,"--version"],text=True).splitlines()[0],
                ezc=subprocess.check_output([ezc,"--version"],text=True).strip(),
                ezc_sha256=digest(ezc.read_bytes()), ez_flags=EZ_FLAGS, flags=FLAGS,
                launcher_sha256=digest(launcher.read_bytes()), script_sha256=digest(Path(__file__).read_bytes()),
                build_order=schedule, builds=builds, same_binary=identical, same_cpp_without_line_comments=True,
                cpp_without_line_comments_sha256=digest(clean[0]), runs=runs,
                sample_columns=["wall_ns","user_us","system_us","max_rss_bytes"], baseline="local",
                warmups=1, note="First build and first run of each form included in raw data only.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc",required=True,type=Path)
    p.add_argument("--cxx",default="g++")
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    if not __debug__ or platform.system()!="Linux" or args.out.exists():
        p.error("requires Linux, enabled assertions and a fresh result path")
    if args.cpu not in os.sched_getaffinity(0):
        p.error("select a CPU from the current affinity mask")
    os.sched_setaffinity(0,{args.cpu})
    with tempfile.TemporaryDirectory(prefix="visibility-") as tmp:
        result=benchmark(args.ezc.resolve(strict=True),args.cxx,Path(tmp))
    with args.out.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print("PASS outputs, same binary:",result["same_binary"],"time ratios:",
          [round(r["time_ratio"],3) for r in result["runs"]])


if __name__=="__main__":
    main()
