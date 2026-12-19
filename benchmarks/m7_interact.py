"""Build two local solvers once and check every recorded exchange and replay."""
import argparse
from collections import Counter
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SEED = 20261219
NUMBERS = (4, 8, 15, 16, 23, 42)
SOURCES = {"cf1167b": "lost.ez", "sphinx": "sphinx.cpp"}
LIMIT = {"cf1167b": 4, "sphinx": 5}
PHASES = ("record", "replay")
SENDERS = ("solution", "judge")


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def cases(name, quick):
    if name == "cf1167b":
        for values in ((NUMBERS, NUMBERS[::-1]) if quick else itertools.permutations(NUMBERS)):
            yield values, 0
    else:
        for values in ([(1, 2, 3)] if quick else itertools.product(range(4), repeat=3)):
            for lie_at in range(6):
                yield values, lie_at


def expected(name, values, lie_at):
    """Oracle from the inputs and the known question order, independent of ezc."""
    if name == "cf1167b":
        questions = [f"? {i} {i+1}" for i in range(1, 5)]
        answers = [values[i] * values[i+1] for i in range(4)]
        prefix = "! "
    else:
        x, y, z = values
        questions = ["1 0 0", "0 1 0", "0 0 1", "1 1 1", "1 2 3"]
        answers = [x, y, z, x + y + z, x + 2*y + 3*z]
        if lie_at:
            require(answers[lie_at-1] != 100000, "lie would equal the truth")
            answers[lie_at-1] = 100000
        prefix = ""
    for turn, (query, reply) in enumerate(zip(questions, answers), 1):
        yield turn, "solution", query + "\n"
        yield turn, "judge", str(reply) + "\n"
    yield len(questions) + 1, "solution", prefix + " ".join(map(str, values)) + "\n"


def check(report, name, values, lie_at):
    require(report["verdict"] == "AC", "solver not accepted")
    it = report["interaction"]
    require(it["protocol"] == name and type(it["version"]) is int and it["version"] == 1,
            "wrong protocol or version")
    for key in ("queries", "limit"):
        require(type(it[key]) is int and it[key] == LIMIT[name], f"wrong {key}")
    messages = it["messages"]
    oracle = list(expected(name, values, lie_at))
    require(isinstance(messages, list) and len(messages) == len(oracle), "missing or extra messages")
    previous = 0
    for event, (turn, sender, text) in zip(messages, oracle):
        require(type(event["turn"]) is int and event["turn"] == turn and event["from"] == sender,
                f"wrong order at {turn} {sender}")
        actual = event["text"]
        require(actual == text or (sender == "solution" and actual == text[:-1] + "\r\n"),
                f"wrong bytes at {turn} {sender}: {actual!r}")
        require(event["delivered"] is True, f"undelivered {turn} {sender}")
        require(type(event["at_us"]) is int and event["at_us"] >= previous, "nonmonotone timestamp")
        require(type(event["delivery_us"]) is int and event["delivery_us"] >= 0, "invalid delay")
        previous = event["at_us"]
    return messages


def summary(rows):
    delays = sorted(delay for _, delay in rows)
    n = len(delays)
    return {"messages": n, "wire_bytes": sum(len(s.encode("ascii")) for s, _ in rows),
            "crlf_messages": sum(s.endswith("\r\n") for s, _ in rows),
            "median_us": median(delays), "p95_us": delays[(95*n + 99)//100 - 1],
            "max_us": delays[-1], "delivery_us_counts": sorted(Counter(delays).items())}


def invoke(ezc, folder, *args):
    child = subprocess.run([ezc, *args, "--json"], cwd=folder, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=180 if args[0] == "build" else 30)
    require(child.returncode == 0, f"{args[0]} failed {child.returncode}: "
            f"{child.stdout[-1500:]!r} {child.stderr[-500:]!r}")
    return json.loads(child.stdout)


def run(ezc, cxx, folder, name, quick):
    source = ROOT / "examples" / "m7" / SOURCES[name]
    executable = folder / (name + ".exe")
    build = invoke(ezc, folder, "build", source, "-o", executable, "--cxx", cxx)
    require(build["verdict"] == "OK" and executable.is_file(), "missing solver")
    samples = {phase: {sender: [] for sender in SENDERS} for phase in PHASES}
    digests = {phase: hashlib.sha256() for phase in PHASES}
    recorded_bytes = 0
    count = 0
    for count, (values, lie_at) in enumerate(cases(name, quick), 1):
        filename = folder / f"{name}-{count}.record"
        setup = ["--protocol", name, "--seed", str(SEED), "--hidden", ",".join(map(str, values))]
        if lie_at:
            setup += ["--lie-at", str(lie_at), "--lie-value", "100000"]
        recorded = None
        for phase in PHASES:
            opts = [*setup, "--record", filename] if phase == "record" else ["--replay", filename]
            try:
                reply = invoke(ezc, folder, "interact", executable, *opts)
                rows = check(reply, name, values, lie_at)
                raw = [r["text"] for r in rows]
                if phase == "record":
                    recorded = raw
                    size = filename.stat().st_size
                    require(size > 0, "empty recording")
                    recorded_bytes += size
                else:
                    require(raw == recorded, "replay bytes differ")
                normalized = []
                for r in rows:
                    samples[phase][r["from"]].append((r["text"], r["delivery_us"]))
                    normalized.append([r["turn"], r["from"], r["text"].replace("\r\n", "\n")])
                entry = [name, SEED, values, lie_at, reply["verdict"], normalized]
                data = json.dumps(entry, separators=(",", ":")) + "\n"
                digests[phase].update(data.encode("ascii"))
            except Exception as error:
                raise RuntimeError(f"{name} {phase} hidden={values} lie_at={lie_at}") from error
    target = {"cf1167b": 2 if quick else 720, "sphinx": 6 if quick else 384}
    require(count == target[name], "incomplete sweep")
    require(digests["record"].digest() == digests["replay"].digest(), "replay digest mismatch")
    return {"cases": count, "accepted": count, "replayed": count, "queries_each": LIMIT[name],
            "record_bytes": recorded_bytes, "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "normalized_sha256": digests["record"].hexdigest(),
            "replay_sha256": digests["replay"].hexdigest(),
            "delivery": {phase: {k: summary(v) for k, v in groups.items()}
                         for phase, groups in samples.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", type=Path, required=True)
    parser.add_argument("--cxx", default="g++")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--quick", action="store_true", help="2 CF permutations and 6 sphinx runs")
    args = parser.parse_args()
    ezc = args.ezc.resolve(strict=True)
    tool = shutil.which(args.cxx)
    if not tool:
        parser.error("C++ compiler not found")
    cxx = Path(tool).absolute()
    os.environ["PATH"] = str(cxx.parent) + os.pathsep + os.environ.get("PATH", "")
    report = {"version": 1, "mode": "quick" if args.quick else "full", "seed": SEED,
              "system": platform.system(), "machine": platform.machine(),
              "sphinx_lie_value": 100000, "p95": "nearest rank",
              "timing": "reported delivery_us per message, including final answer, excluding build",
              "digest": "SHA256 of compact JSON lines [protocol,seed,hidden,lie_at,verdict,"
                        "[[turn,from,text with LF],...]] in case order"}
    with tempfile.TemporaryDirectory(prefix="ez-m7-interact-") as tmp:
        report["protocols"] = {name: run(ezc, cxx, Path(tmp), name, args.quick) for name in SOURCES}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
