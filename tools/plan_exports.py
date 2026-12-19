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
    for suite in ("range-plans", "dp-plans"):
        for compiler in ("gcc", "clang"):
            record = ROOT/"benchmarks/results"/f"{suite}-{compiler}.json"
            row = json.loads(record.read_bytes())
            cases = [row] if suite == "range-plans" else row["results"]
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
                    if actual != item["generated"]["sha256"]:
                        raise ValueError(f"measured C++ differs: {src}")
                    programs[item["path"]] = actual
    if not programs:
        raise ValueError("no measured programs")
    return {"ezc_sha256": sha(ezc.read_bytes()), "exports": programs}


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
