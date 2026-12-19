"""Native checks of the offline test and benchmark commands, including failed runs."""
from statistics import median
import subprocess

from test_jobs import Job


def main(job):
    call = job.invoke
    src = job.file("array sum.ez", """problem:
    n: int in 0..=3
    a: int[1..=n]
    each(a) in -2..=2
    time = 2s
    memory = 512MiB
print sum(a)
""")
    inp = job.file("example in", b"3 1 2 -1\n")
    reference = job.file("example out", b"  2\t")
    original = {p: p.read_bytes() for p in job.path.iterdir()}

    # No implicitly discovered files. Missing values must not swallow flags.
    for args in [
        ("test", src), ("test", "--input", inp), ("test", "--expected", reference),
        ("test", "--debug", "--release"), ("test", "--repeat", "1"),
        ("test", "--cxx"), ("test", "--json"), ("benchmark",),
        ("benchmark", src, "--debug"), ("benchmark", src, "--exact"),
        ("benchmark", src, "--input", "--repeat", "1"),
        ("benchmark", src, "--repeat", "2", "--repeat", "2"),
        ("benchmark", src, "--repeat", "0"), ("benchmark", src, "--repeat", "1001"),
        ("benchmark", src, "--warmup", "-1"), ("benchmark", src, "--warmup", "101"),
        ("benchmark", src, "--time-ms", "0"), ("test", "--memory-mib", "0"),
        ("benchmark", src, "--output-bytes", "0"),
        ("benchmark", src, "--input", job.path), ("test", src, "--expected", "missing"),
        ("benchmark", src, "-o", src), ("test", src, "--export-cpp", reference),
        ("benchmark", src, "--out", inp), ("benchmark", job.ezc),
        ("benchmark", "retired.al"), ("test", "--cxx", "no-ezc-cxx-here"),
    ]:
        r = call("TOOL_ERROR", *args)
        assert r["builds"] == r["cases"] == 0 and r["stderr"], args
    assert original == {p: p.read_bytes() for p in job.path.iterdir()}

    r = call("AC", "test")
    assert r["builds"] == 1 and r["cases"] == 3 and r["compiler"]
    assert r["test"]["mode"] == "self" and r["test"]["passed"] == r["test"]["planned"] == 3
    assert r["stdout"].strip() == "5" and r["profile"] == "release"
    r = call("AC", "test", src, "--input", inp, "--expected", reference, "--debug")
    assert r["profile"] == "debug" and r["test"]["passed"] == 1 and r["test"]["mode"] == "sample"
    assert r["time_ms"] == 2000 and r["memory_bytes"] == 512 << 20
    r = call("WA", "test", src, "--expected", reference, "--exact", data=inp.read_bytes())
    assert r["test"]["passed"] == 0 and r["stdout"].strip() == "2"
    empty = job.file("empty", b"")
    call("AC", "test", job.file("silent.ez", "a = 1\n"), "--expected", empty, "--exact")
    call("CE", "benchmark", job.file("error.ez", "print undefined_value\n"))

    for count in (3, 4):
        args = ["benchmark", src, "--repeat", str(count), "--warmup", "2", "--opt",
                "--time-ms", "7000", "--memory-mib", "256", "--output-bytes", "64"]
        checked = count == 4
        if checked:
            args.extend(["--input", inp, "--expected", reference])
        r = call("AC" if checked else "OK", *args, data=b"0\n" if checked else inp.read_bytes())
        assert r["builds"] == 1 and r["cases"] == count + 2 and r["build_us"] > 0
        assert r["stdout"].strip() == "2" and r["time_ms"] == 7000
        assert r["memory_bytes"] == 256 << 20 and r["output_bytes"] == 64
        b = r["benchmark"]
        assert b["checked"] == checked and b["complete"] and b["warmup"] == 2
        assert len(b["samples"]) == b["repeat"] == count
        times = [s["wall_us"] for s in b["samples"]]
        assert median(times) == b["median_us"] and median(times) > 0
        assert median(abs(x - median(times)) for x in times) == b["mad_us"]
        assert b["peak_bytes"] == max(s["peak_bytes"] for s in b["samples"])
        assert r["max_child_bytes"] >= b["peak_bytes"]
        assert (times[-1], b["samples"][-1]["peak_bytes"]) == (r["wall_us"], r["peak_bytes"])

    for verdict, program, args in [
        ("WA", src, ["--expected", empty]),  # A warmup must be checked too.
        ("OLE", src, ["--warmup", "0", "--output-bytes", "1"]),
        ("RE", job.file("runtime.ez", "read x: int\nprint 1/(x-3)\n"), []),
    ]:
        r = call(verdict, "benchmark", program, "--input", inp, *args)
        b = r["benchmark"]
        assert r["cases"] == r["builds"] == 1 and not b["complete"] and not b["samples"]
        assert b["median_us"] is b["mad_us"] is b["peak_bytes"] is None
    cmd = [job.ezc, "benchmark", src, "--input", inp, "--cxx", job.cxx]
    text = subprocess.check_output(cmd, cwd=job.path, timeout=155)
    assert b"OK" in text and b"median" in text and b"MAD" in text
    assert all(p.read_bytes() == original[p] for p in original)
    print("PASS offline test, explicit samples, single-build benchmark, medians, limits and failures")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
