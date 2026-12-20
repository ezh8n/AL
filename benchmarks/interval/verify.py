"""Check the recorded interval sources and Release C++ exports without timing."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from measure import HERE, ROOT, NAMES, EZ_FLAGS, digest, sources


def verify(ezc, results):
    reports = [json.loads((results/f"matrix-cost-{cc}.json").read_text(encoding="utf8"))
               for cc in ("gcc", "clang")]
    with tempfile.TemporaryDirectory(prefix="matrix-export-") as tmp:
        for name in NAMES:
            wd = Path(tmp)/name
            wd.mkdir()
            files = sources(name)
            for file, data in files.items():
                (wd/file).write_bytes(data)
            code = files.get("main.cpp")
            if code is None:
                code = subprocess.check_output([ezc, "emit", wd/"main.ez", *EZ_FLAGS], timeout=60)
            for report in reports:
                old = report["builds"][name]
                assert report["ez_flags"] == EZ_FLAGS and digest(code) == old["cpp_sha256"], name
                assert {k:digest(v) for k,v in files.items()} == old["source_sha256"], name
    # The simpler measured variant is also distributed as a directly usable module.
    scalar = sources("bounded")
    assert (HERE/"single.ez").read_bytes() == scalar["bounded.ez"]
    assert (HERE/"one.ez").read_bytes() == scalar["main.ez"].replace(b"from bounded ", b"from single ")
    code = subprocess.check_output([ezc, "emit", HERE/"one.ez", *EZ_FLAGS], timeout=60)
    assert all(digest(code) == t["builds"]["bounded"]["cpp_sha256"] for t in reports)
    print("PASS", len(NAMES), "source sets and paired exports, including one.ez")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", required=True, type=Path)
    p.add_argument("--results", type=Path, default=ROOT/"benchmarks/results")
    args = p.parse_args()
    if not __debug__:
        p.error("keep Python assertions enabled")
    verify(args.ezc.resolve(strict=True), args.results)
