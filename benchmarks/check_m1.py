"""Audit the M1 schedule, workload fingerprints and summaries. No compilation."""
import argparse
import csv
import json
from pathlib import Path
import random

from m1 import EXAMPLES, SEED, digest, generate, summary


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return [{k: v if k in ("binary", "verdict") else int(v) for k, v in row.items()}
                for row in csv.DictReader(stream)]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(directory):
    info = json.loads((directory / "metadata.json").read_text())
    totals = json.loads((directory / "summary.json").read_text())
    runs = read_rows(directory / "runs.csv")
    wa = read_rows(directory / "wa.csv")
    quick = info["quick"]
    warmups, samples = (1, 2) if quick else (3, 21)
    require((info["warmups"], info["samples"], info["seed"]) == (warmups, samples, SEED),
            "unexpected trial configuration")
    expected = {f"{t}-{v}" for t in EXAMPLES for v in ("baseline", "current")}
    expected.update(("kadane-cpp", "kadane-rust", "kadane-nim"))
    builds = info["builds"]
    require(set(builds) == expected, "incomplete set of builds")
    require(len(runs) == len(expected) * (warmups+samples), "unexpected run count")
    require(len(wa) == warmups+samples, "unexpected WA trial count")
    rng = random.Random(SEED)
    order = list(builds)
    for i, event in enumerate(wa):
        trial = i-warmups+1
        require(event["trial"] == trial and event["verdict"] == "WA" and event["seed"] == 32
                and event["original_bytes"] == 12 and event["reduced_bytes"] == 5
                and event["attempts"] == 3, f"unexpected shrink trial {trial}")
        rng.shuffle(order)
        for j, binary in enumerate(order):
            row = runs[i*len(order)+j]
            require((row["trial"], row["position"], row["binary"]) == (trial, j+1, binary),
                    f"wrong order in trial {trial}")
            require(row["wall_ns"] > 0 and row["correct"] == 1, f"invalid timing for {binary}")
    require(summary(runs, wa, builds, quick) == totals, "summary differs from raw data")
    for task in EXAMPLES:
        data, answer = generate(task, quick)
        require(info["inputs"][task] == dict(bytes=len(data), sha256=digest(data.encode()),
                                             expected_sha256=digest(answer.encode())),
                f"generator or oracle changed for {task}")
    print(f"PASS: {len(builds)} builds, {len(runs)} runs, {len(wa)} WA trials, quick={quick}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    check(parser.parse_args().directory)
