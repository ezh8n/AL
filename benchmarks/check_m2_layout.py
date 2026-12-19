"""Audit a saved M2 layout report without rebuilding or running any binaries."""
import argparse
import json
import math
from pathlib import Path, PureWindowsPath
import random
import re
import sys

sys.dont_write_bytecode = True
import m2_layout as bench


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    quick = doc["quick"]
    warmups, samples = (1, 2) if quick else (3, 21)
    shapes = bench.dimensions(quick)
    require(type(quick) is bool and doc["seed"] == bench.SEED and
            (doc["warmups"], doc["samples"]) == (warmups, samples) and
            doc["shapes"] == list(map(list, shapes)), "invalid schedule metadata")
    require(doc["emit_flags"] == ["--release"] and doc["cxx_flags"] == bench.FLAGS, "flags")
    for key in ("kernel", "machine", "cpu", "python", "method", "comparison", "layout"):
        require(isinstance(doc[key], str) and doc[key].strip(), key)
    require(type(doc["cpus"]) is int and doc["cpus"] > 0, "cpu count")
    for key in ("load_before", "load_after"):
        require(len(doc[key]) == 3 and all(math.isfinite(x) and x >= 0 for x in doc[key]), key)
    sha = re.compile("[a-f0-9]{64}").fullmatch
    for key in ("ezc", "cxx"):
        tool = doc[key]
        loc = PureWindowsPath(tool["path"])
        require(loc.name and not loc.anchor and ".." not in loc.parts and tool["version"].strip()
                and sha(tool["sha256"]), f"invalid {key} metadata")
    for key in ("measure.cpp", "m2_layout.py"):
        data = (bench.HERE / key).read_bytes()
        # Preserve the original M2 report's script hash. Only its CLI, source
        # suffix, temporary prefix and generated namespace were renamed in M5.
        if key == "m2_layout.py" and doc["ezc"]["version"] == "ezc 0.3.0":
            data = (data.replace(b"ez2cpp", b"AL2CPP").replace(b"ez::", b"al::")
                    .replace(b".ez", b".al").replace(b"ezc", b"alc").replace(b"ez-m2-", b"al-m2-"))
        require(doc["scripts"][key] in (bench.digest(data), bench.digest(data.replace(b"\r\n", b"\n"))),
                f"benchmark script changed: {key}")

    require(set(doc["builds"]) == set(bench.SOURCES), "incomplete builds")
    expected = {}
    for name, source in bench.SOURCES.items():
        build = doc["builds"][name]
        require(build["source"] == source and build["generated_cpp_bytes"] > 0 and
                sha(build["generated_cpp_sha256"]) and sha(build["binary_sha256"]), name)
        layouts = build["layouts"]
        require(set(layouts) == {str(h*w) for h, w in shapes}, f"{name}: shapes")
        require(len({v["object_bytes"] for v in layouts.values()}) == 1, f"{name}: object size")
        for h, w in shapes:
            n = h*w
            info = layouts[str(n)]
            data, answer = bench.workload(name, h, w)
            require(bench.digest(info["stdin"].encode()) == bench.digest(data) and
                    info["expected_stdout"].encode() == answer == f"{n*(n-1)//2}\n".encode(),
                    f"{name}/{n}: input or expected output")
            expected[name, n] = bench.digest(answer)
            require(info["object_bytes"] > 0 and info["cell_bytes"] == 8 and
                    info["extra_bytes_per_cell"] == 0 and info["offsets_checked"] == n and
                    info["payload_bytes"] == n*8 <= info["capacity_bytes"] and
                    info["capacity_bytes"] % 8 == 0, f"{name}/{n}: invalid layout")

    rng = random.Random(bench.SEED)
    jobs = list(expected)
    rows = doc["runs"]
    require(len(rows) == len(jobs)*(warmups + samples), "run count")
    stream = iter(rows)
    for trial in range(1-warmups, samples+1):
        rng.shuffle(jobs)
        for position, (name, n) in enumerate(jobs, 1):
            row = next(stream)
            require((row["trial"], row["position"], row["variant"], row["cells"]) ==
                    (trial, position, name, n), f"wrong order at {trial}/{position}")
            require(row["stdout_sha256"] == expected[name, n], f"{name}/{n}: output hash")
            for key, minimum in (("wall_ns", 1), ("peak_rss_bytes", 1), ("user_us", 0), ("system_us", 0)):
                require(type(row[key]) is int and row[key] >= minimum, key)
    require(bench.summarize(rows, shapes) == doc["summary"], "summary differs from raw trials")
    print(f"PASS: {len(jobs)} layouts, {len(rows)} runs, quick={quick}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    check(parser.parse_args().report)
