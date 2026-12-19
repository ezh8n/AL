"""One offline Linux M3 stress run. Measure the CLI including both solution builds."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = "examples/kadane.ez"
ORACLE = "examples/stress_demo/oracle.cpp"
SCHEMA = "examples/stress_demo/arrays.ez"
SEED, CASES = 32, 1000


def expected_corpus():
    """Independent splitmix64-v1 replay for n in 1..20 and a[i] in -20..20."""
    state = SEED
    mask = (1 << 64) - 1

    def draw(width):
        nonlocal state
        while True:
            state = (state + 0x9E3779B97F4A7C15) & mask
            z = ((state ^ (state >> 30)) * 0xBF58476D1CE4E5B9) & mask
            z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
            z ^= z >> 31
            if z >= (1 << 64) % width:
                return z % width

    rows = []
    for _ in range(CASES):
        n = draw(20) + 1
        values = [draw(41) - 20 for _ in range(n)]
        rows.append(" ".join(map(str, [n, *values])) + "\n")
    return "".join(rows).encode("ascii")


def stress(ezc, cxx):
    args = [ezc, "stress", CANDIDATE, "--against", ORACLE, "--schema", SCHEMA,
            "--trials", str(CASES), "--seed", str(SEED), "--json", "--cxx", cxx]
    samples = []
    start = time.perf_counter_ns()
    with subprocess.Popen(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE) as proc:
        status = Path(f"/proc/{proc.pid}/status")
        while True:
            # CLI only. wait4's max RSS can include a compiler grandchild instead.
            try:
                for line in status.read_bytes().splitlines():
                    if line.startswith(b"VmHWM:"):
                        samples.append(int(line.split()[1]) * 1024)
                        break
            except OSError:
                pass  # Process exited or procfs unavailable.
            try:
                stdout, _ = proc.communicate(timeout=0.025)
                break
            except subprocess.TimeoutExpired:
                continue
        elapsed = time.perf_counter_ns() - start
    report = json.loads(stdout)
    required = {"verdict": "AC", "builds": 2, "cases": CASES, "seed": SEED,
                "generator": "splitmix64-v1", "boundary": False}
    if proc.returncode or any(report.get(k) != v for k, v in required.items()):
        raise SystemExit(f"unexpected stress result ({proc.returncode}): {report}")
    if not isinstance(report.get("max_child_bytes"), int) or report["max_child_bytes"] <= 0:
        raise SystemExit("missing Linux solver/oracle peak RSS")
    return {**required, "wall_including_builds_ns": elapsed,
            "cases_per_second_including_builds": round(CASES * 1e9 / elapsed, 3),
            "max_child_bytes": report["max_child_bytes"],
            "cli_sampled_vmhwm_bytes": max(samples, default=None), "cli_samples": len(samples),
            "ezc": report["ezc"], "compiler": report["compiler"],
            "limits": {k: report[k] for k in ("time_ms", "memory_bytes", "output_bytes")}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    parser.add_argument("--cxx", default="g++")
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        parser.error("Linux or WSL required for RSS measurements")
    ezc = args.ezc.resolve()
    # The replay and independent input checks are outside the timed interval.
    corpus = subprocess.check_output([ezc, "generate", SCHEMA, "--count", str(CASES),
                                      "--seed", str(SEED)], cwd=ROOT)
    if corpus != expected_corpus():
        raise SystemExit("input bytes differ from the fixed M3 corpus")
    subprocess.run([ezc, "validate", SCHEMA, "--count", str(CASES)], input=corpus,
                   cwd=ROOT, stdout=subprocess.PIPE, check=True)
    result = stress(ezc, args.cxx)
    result.update(corpus_sha256=hashlib.sha256(corpus).hexdigest(), corpus_bytes=len(corpus),
                  source_sha256={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                                 for p in (CANDIDATE, ORACLE, SCHEMA)},
                  ezc_sha256=hashlib.sha256(ezc.read_bytes()).hexdigest(),
                  harness_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  kernel=platform.release(), arch=platform.machine(), python=platform.python_version())
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
