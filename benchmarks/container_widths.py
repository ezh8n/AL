"""Compare checked u16/u64 vector storage with hand C++20. Linux wait4, no timing assertions."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys
import tempfile
import time

EZ = """read n: int
v = Vector[TYPE](n,TYPE(0))
for i in indices(v):
    v[i] = TYPE(i % 65521)
print sum(u64(x) for x in v)
"""
CPP = """#include <cstdint>
#include <iostream>
#include <vector>
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::int64_t n;
    if (!(std::cin >> n) || n < 0) return 2;
    std::vector<TYPE> v(n);
    for (std::int64_t i=0; i<n; ++i) v[i]=static_cast<TYPE>(i%65521);
    std::uint64_t sum=0;
    for (auto x:v) {
        if (__builtin_add_overflow(sum, std::uint64_t(x), &sum)) return 2;
    }
    std::cout << sum << '\\n';
}
"""
SEED = 360614
FLAGS = ["-std=c++20", "-O2"]


def digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ezc", type=Path, required=True)
    ap.add_argument("--cxx", default="g++")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if not sys.platform.startswith("linux"):
        ap.error("Linux with wait4 is required")
    ezc = args.ezc.resolve()
    measure = Path(__file__).with_name("measure.cpp")
    report = dict(version=1, seed=SEED, compiler=subprocess.check_output(
        [args.cxx, "--version"], text=True).splitlines()[0], flags=FLAGS,
        script_sha256=digest(Path(__file__).read_bytes()), measure_sha256=digest(measure.read_bytes()),
        execution="Linux wait4, wall time includes startup, one warmup per binary and size",
        builds={}, cases=[])
    with tempfile.TemporaryDirectory(prefix="ez_width_") as tmp:
        base = Path(tmp)
        run = base/"measure"
        subprocess.run([args.cxx, *FLAGS, measure, "-o", run], check=True, timeout=180)
        for bits in (16, 64):
            width = f"u{bits}"
            src = base/"bench.ez"
            src.write_text(EZ.replace("TYPE", width), encoding="ascii")
            generated = subprocess.check_output([ezc, "emit", src, "--release"], timeout=90)
            handwritten = CPP.replace("TYPE", f"std::uint{bits}_t").encode()
            assert f"std::vector<std::uint{bits}_t>".encode() in generated
            assert b"ez_key_hash" not in generated and b"std::function<" not in generated
            for language, code in (("ez", generated), ("cpp", handwritten)):
                label = f"{language}_{width}"
                unit = base/"main.cpp"
                unit.write_bytes(code)
                start = time.perf_counter_ns()
                subprocess.run([args.cxx, *FLAGS, unit, "-o", base/label], check=True, timeout=180)
                report["builds"][label] = dict(compile_ns=time.perf_counter_ns()-start,
                                               cpp_sha256=digest(code), cpp_bytes=len(code),
                                               binary_bytes=(base/label).stat().st_size)
        rng = random.Random(SEED)
        for n in (131072, 4194304):
            q, r = divmod(n, 65521)
            expected = q*(65521*65520//2)+r*(r-1)//2
            case = dict(n=n, expected=expected, order=[], observations={}, summary={})
            for idx in range(6):
                order = list(report["builds"])
                rng.shuffle(order)
                case["order"].append(order)
                for label in order:
                    p = subprocess.run([run, base/label], input=f"{n}\n", text=True,
                                       check=True, capture_output=True, timeout=90)
                    assert p.stdout == f"{expected}\n", (label,n,p.stdout)
                    wall, user, system, peak = map(int, p.stderr.split())
                    if idx:
                        case["observations"].setdefault(label, []).append(
                            dict(wall_ns=wall, cpu_us=user+system, peak_bytes=peak))
            for label, rows in case["observations"].items():
                case["summary"][label] = {field:statistics.median(r[field] for r in rows)
                                           for field in ("wall_ns", "cpu_us", "peak_bytes")}
            report["cases"].append(case)
            print(n, case["summary"])
        report["correct"] = True
        args.out.write_bytes((json.dumps(report, indent=2)+"\n").encode())


if __name__ == "__main__":
    main()
