"""Recheck measured programs against a new ezc without substituting measurements."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(ezc):
    programs = {}
    reports = {}
    for suite in ("range-plans", "dp-plans"):
        for compiler in ("gcc", "clang"):
            record = ROOT/"benchmarks/results"/f"{suite}-{compiler}.json"
            row = json.loads(record.read_bytes())
            cases = [row] if suite == "range-plans" else row["results"]
            # One measured program was rebuilt in the paired follow-up.
            # Select its report by input identity before looking at the new C++.
            update = ROOT/"benchmarks/results"/f"perf-next-{compiler}.json"
            rebuilt = json.loads(update.read_bytes())["builds"]["knapsack-composed-reference"]
            if rebuilt["ez_flags"] != ["--release"]:
                raise ValueError(f"wrong measured profile: {update.name}")
            replacements = 0
            for case in cases:
                for item in case["builds"].values():
                    if "generated" not in item:
                        continue
                    src = ROOT/item["path"]
                    if src.suffix != ".ez" or not src.resolve().is_relative_to(ROOT/"solutions"):
                        raise ValueError(src)
                    source = sha(src.read_bytes().replace(b"\r\n", b"\n"))
                    if item["source"]["sha256"] != source:
                        raise ValueError(f"measured source differs: {src}")
                    data = subprocess.check_output([ezc, "export", src, "--target", "cpp", "--release"], timeout=20)
                    actual = sha(data.replace(b"\r\n", b"\n"))
                    expected = item["generated"]["sha256"]
                    measured = record
                    if rebuilt["source_sha256"] == source:
                        replacements += 1
                        expected = rebuilt["generated"]["sha256"]
                        measured = update
                    if actual != expected:
                        raise ValueError(f"measured C++ differs: {src}")
                    programs[item["path"]] = actual
                    reports.setdefault(item["path"], []).append(measured.name)
            if replacements != int(suite == "dp-plans"):
                raise ValueError(f"unexpected number of replacement records for {record.name}")
    if not programs:
        raise ValueError("no measured programs")
    return {"ezc_sha256": sha(ezc.read_bytes()), "exports": programs, "reports": reports}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--ezc", required=True, type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    result = verify(args.ezc.resolve(strict=True))
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as dest:
            json.dump(result, dest, indent=2, sort_keys=True)
            dest.write("\n")
    print("PASS", len(result["exports"]), "measured Release program hashes, both reports")
