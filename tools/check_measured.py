"""Verify the code actually measured for fast loops and forward DP."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))
import perf_next
import escaping


def verify(ezc, directory):
    def check(name, source, source_hash, cmd, flags, expected):
        # The restoration generator writes temporary sources in host text mode.
        source = source.replace(b"\r\n", b"\n")
        if sha256(source).hexdigest() != source_hash:
            raise ValueError(f"{name}: measured source mismatch")
        if expected is None:
            return 0
        path = directory / "input.ez"
        path.write_bytes(source)
        result = subprocess.check_output([ezc, cmd, path, *flags], timeout=60)
        if sha256(result.replace(b"\r\n", b"\n")).hexdigest() != expected:
            raise ValueError(f"{name}: measured C++ mismatch")
        return 1

    reports = ROOT / "benchmarks/results"
    for family, expected in (("gcc", 9), ("clang", 4)):
        data = json.loads((reports / f"perf-next-{family}.json").read_bytes())
        count = 0
        for key, meta in data["builds"].items():
            group = next(s for s in perf_next.GROUPS if key.startswith(s+"-"))
            source = perf_next.source(group, key[len(group)+1:], directory)
            generated = meta["generated"]
            count += check(key, source, meta["source_sha256"], "export",
                           ["--target", "cpp", *meta["ez_flags"]],
                           generated and generated["sha256"])
        if count != expected:
            raise ValueError(f"{family}: {count} exports, expected {expected}")
        table = json.loads((reports / f"forward-dp-{family}.json").read_bytes())
        template = (ROOT / "examples/functions/forward_dp.ez").read_bytes()
        for mode in ("auto", "rolling", "reference"):
            row = table["builds"][mode]
            source = template.replace(b"using auto", b"using " + mode.encode())
            check(mode, source, row["source_sha256"], "emit", table["ez_flags"], row["cpp_sha256"])
        for name in ("window", "dynamic"):
            windows = json.loads((reports / f"{name}-dp-{family}.json").read_bytes())
            template = (ROOT / windows["source"]).read_bytes()
            for mode in ("auto", "rolling", "reference"):
                row = windows["builds"][mode]
                source = template.replace(b"using auto", b"using " + mode.encode())
                check(mode, source, row["source_sha256"], "emit", windows["ez_flags"], row["cpp_sha256"])
        sizes = json.loads((reports / f"axes-{family}.json").read_bytes())
        check("axes", (ROOT / "examples/cost/axes.ez").read_bytes(), sizes["source_sha256"],
              "emit", sizes["ez_flags"], sizes["cpp_sha256"])
        modules = json.loads((reports / f"visibility-{family}.json").read_bytes())
        example = ROOT / "examples/visibility"
        measured = modules["builds"]["modules"]
        actual = {p.name: sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                  for p in example.glob("*.ez")}
        if actual != measured["source_sha256"]:
            raise ValueError("module benchmark sources changed")
        code = subprocess.check_output([ezc, "emit", "main.ez", *modules["ez_flags"]],
                                       cwd=example, timeout=60)
        if sha256(code.replace(b"\r\n", b"\n")).hexdigest() != measured["cpp_sha256"]:
            raise ValueError("module benchmark C++ mismatch")
        functions = json.loads((reports / f"escaping-{family}.json").read_bytes())
        if sha256(escaping.CPP.encode()).hexdigest() != functions["source"]["cpp"]["cpp_sha256"]:
            raise ValueError("closure benchmark C++ oracle changed")
        check("escaping", (ROOT/"benchmarks/escaping.ez").read_bytes(), functions["ez_sha256"],
              "emit", ["--release", "--opt"], functions["source"]["ez"]["cpp_sha256"])
        print("PASS", family, count, "Release exports, 9 DP plans, independent axes, modules and escaping callbacks")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--ezc", required=True, type=Path)
    with tempfile.TemporaryDirectory(prefix="ez-measured-") as temp:
        verify(parser.parse_args().ezc.resolve(strict=True), Path(temp))
