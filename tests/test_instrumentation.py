"""Check profile erasure at source, executable, and actual execution boundaries."""
import re
import subprocess
from test_jobs import Job, ROOT

DIRECTIVES = re.compile(r"^\s*(?:contract|invariant|decreases|ensures|monoid|sorted|monotone|"
                        r"nonnegative|topological|track|observe)\s+\w+\s*,")
MARKERS = (b"ez_cost", b"EZCOST", b"cost.log", b"ez_trace", b"EZTRACE", b"ez_contract", b"diagnostic_marker",
           b"trace write failed", b"TRACE_FILE", b"decreasing nonnegative measure")


def stripped(code):
    # Keep line numbers so that source diagnostics and comments are identical.
    return "\n".join("" if DIRECTIVES.match(line) else line for line in code.split("\n"))


def main(job):
    cases = {"prefix": (b"3 -2 3 -4", b"3"), "buggy": (b"3 -2 3 -4", b"3"),
             "binary_search": (b"4 0 0 1 1", b"2"), "monoid": (b"3 0 1 2", b"2")}
    marker = """fn combine(a: int, b: int) -> int:
    return max(a, b)
a: int[1] = 0
monoid finite_only, combine, 0, a
contract diagnostic_marker, false
observe diagnostic_marker, 1 / 0, 1 / 0
track storage, 0, a[99]
print 7
"""
    cases["marker"] = (b"", b"7")
    for name, (data, expected) in cases.items():
        src = job.file("marker.ez", marker) if name == "marker" else ROOT / ("examples/m6/" + name + ".ez")
        plain = job.file("clean.ez", stripped(src.read_text(encoding="utf8")))

        def emit(path, *flags):
            return subprocess.check_output([job.ezc, "emit", path, *flags], timeout=15)

        for opts in ([], ["--opt"]):
            actual = emit(src, "--release", *opts)
            assert actual == emit(plain, "--release", *opts), name
            assert all(token not in actual for token in MARKERS)
            assert actual == subprocess.check_output(
                [job.ezc, "export", src, "--target", "cpp", *opts], timeout=15)
        if name == "marker":
            assert b"combine" not in actual
            assert b"ez_contract" in emit(src, "--debug") and b"ez_trace" not in emit(src, "--debug")
            assert b"ez_trace" in emit(src, "--trace")
        cpp = job.file(name + ".cpp", actual)
        exe = job.path / (name + ".exe")
        subprocess.run([job.cxx, "-std=c++20", "-O2", cpp, "-o", exe], check=True, timeout=150)
        assert all(token not in exe.read_bytes() for token in MARKERS)
        log = job.path / (name + ".log")
        assert subprocess.check_output([exe, log, "100"], input=data, timeout=10).strip() == expected
        assert not log.exists(), name
    print("PASS: 10 identical Release translations with and without directives, 5 independent native submissions")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
