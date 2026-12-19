"""Supplement to kcpc.py. Recheck the bounded imperative variant on the same maximum input."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.dont_write_bytecode = True
import kcpc
import test_35159 as cases

PID = 35159
BOUNDED = "imperative_bounded"
NAMES = ("reference", "imperative", BOUNDED)
TRIALS = 12


def verify(ezc, cxx, wd, profiles):
    # Reuse the independent BFS, direct swap, split and large-case oracles.
    small = list(cases.tiny(PID))
    single = list(cases.standalone(PID))
    data = (str(len(small))+"\n"+"".join(w+"\n" for _,w,_ in small)).encode()
    expected = "".join(f"{a}\n" for _,_,a in small).encode()
    checks = {}
    for name, profile in profiles:
        exe, batch_sha = cases.compile_program(ezc, cxx, wd, PID, name, profile, True)
        cases.verify(exe, data, expected)
        if profile == "release":
            exe = wd/name
            cpp_sha = kcpc.digest((wd/(name+".cpp")).read_bytes())
        else:
            exe, cpp_sha = cases.compile_program(ezc, cxx, wd, PID, name, profile, False)
        for _, word, answer in single:
            cases.verify(exe, (word+"\n").encode(), f"{answer}\n".encode())
        checks[name+"-"+profile] = dict(correct=True, batch_cpp_sha256=batch_sha, cpp_sha256=cpp_sha)
    return dict(batch=Counter(k for k,_,_ in small), batch_input_sha256=kcpc.digest(data),
                batch_output_sha256=kcpc.digest(expected), profiles=checks,
                single=[dict(kind=k, length=len(s), sha256=kcpc.digest((s+"\n").encode()), answer=a)
                        for k,s,a in single])


def run(ezc, cxx, wd):
    launcher = kcpc.HERE/"measure.cpp"
    subprocess.run([cxx, *kcpc.FLAGS, launcher, "-o", wd/"measure"], check=True, timeout=120)
    builds = {}
    for name in NAMES:
        meta, timing = kcpc.build(ezc, cxx, wd, PID, name)
        builds[name] = dict(meta, export_ns=timing[0], cxx_ns=timing[1], total_ns=timing[2])
        if name != "reference":
            src = cases.source(PID, name)
            detail = subprocess.check_output([ezc,"check",src,"--explain"],timeout=30)
            builds[name]["explain"] = json.loads(detail)
    controls = [(name, "release") for name in NAMES]+[(BOUNDED, "debug")]
    tests = verify(ezc, cxx, wd, controls)
    body = (wd/(BOUNDED+".cpp")).read_bytes().split(b"int main(", 1)[1]
    assert body.count(b"ez::wrapping_add(") == 4
    assert body.count(b"ez::add(") >= 1  # in particular, answer += cost remains checked
    before = os.getloadavg()
    with patch.object(kcpc, "VARIANTS", NAMES):
        bench = kcpc.compare(wd, PID, cases.LIMIT[PID], TRIALS)
    after = os.getloadavg()
    for row in bench["results"].values():
        row["cpu_us"] = kcpc.summary([u+s for _,u,s,_ in row["samples"][kcpc.WARMUPS:]])
    sources = [Path(__file__), Path(kcpc.__file__), kcpc.HERE/"intervals.py", launcher,
               Path(cases.__file__), cases.BASE/"oracle.py"]
    return dict(version=1, id=PID, seed=cases.SEED, correct=True, accepted_boj=False, builds=builds,
                tests=tests, benchmark=bench, flags=kcpc.FLAGS, warmups=kcpc.WARMUPS, trials=TRIALS,
                sample_columns=["wall_ns","user_us","system_us","peak_bytes"],
                ezc=subprocess.check_output([ezc,"--version"],text=True).strip(),
                compiler=subprocess.check_output([cxx,"--version"],text=True).splitlines()[0],
                ezc_sha256=kcpc.digest(ezc.read_bytes()), platform=platform.platform(),
                python=platform.python_version(), cores=os.cpu_count(),
                linux_loadavg_before=before, linux_loadavg_after=after,
                helpers_sha256={f.name:kcpc.digest(f.read_bytes()) for f in sources})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if not __debug__ or sys.platform != "linux" or args.out.exists():
        p.error("requires Linux, Python assertions and a new output file")
    ezc = args.ezc.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="ez-bounded-") as temp:
        report = run(ezc, args.cxx, Path(temp))
    with args.out.open("x", encoding="utf8") as dest:
        json.dump(report, dest, indent=2)
        dest.write("\n")


if __name__ == "__main__":
    main()
