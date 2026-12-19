"""Native trace runs and independent checks of the child-to-driver protocol."""
import json
import subprocess

from test_jobs import Job, ROOT


def read_reports(job):
    """Feed the driver torn records and malformed fields without a solver or loader."""
    src = job.file("reader.cpp", r'''
#include "trace.hpp"
#include <iostream>
int main(int argc, char** argv) {
    for (int i=1; i<argc; ++i) {
        tracing::Log log(2);
        const bool ok = log.read(argv[i]);
        std::cout << log.json("\"test\"", ok) << '\n';
    }
}
''')
    reader = job.path / "reader.exe"
    subprocess.run([job.cxx, "-std=c++20", "-I", ROOT / "compiler", src, "-o", reader],
                   check=True, timeout=150)
    head = b"EZTRACE 1\nT v 1 2 -3 4\n"
    contract = b"C id contract 2 3 unknown runtime passed 1\n"
    unused = b"C unseen contract 2 3 unknown runtime not_run 0\n"
    bad = [
        b"", b"F", b"X\n", b"F\njunk\n", b"\x00\nF\n", b"L\nF\n",
        b"O a 1 1 1 2", b"T x 0 1 0 3\nF\n", b"O v 1 0 0 1\nF\n",
        b"T a 4294967296 1 1 2\nF\n", b"T a 1 1 0 9223372036854775808\nF\n",
        b"O a 1 1 -9223372036854775809 1\nF\n", b'T bad","x 1 1 2 3\nF\n',
        b"O " + b"a"*65 + b" 1 1 1 1\nF\n", b"Z"*5000 + b"\nF\n",
        contract.replace(b"1\n", b"-1\n") + b"F\n",
        contract.replace(b"passed", b"bad") + b"F\n",
        contract.replace(b"passed", b"not_run") + b"F\n",
        contract.replace(b"passed 1", b"passed 0") + b"F\n",
        contract.replace(b"passed 1", b"failed 0") + b"F\n",
        unused.replace(b"0\n", b"0 5\n") + b"F\n",
        contract.replace(b"1\n", b"1 1 2 3 4 5 6 7 8 9\n") + b"F\n",
        contract + contract + b"F\n", contract + b"T a 1 1 2 3\nF\n",
        b'O v 1 1 0 1,"a":3\nF\n',
    ]
    extra = [b"F\n", contract + unused + b"F\n", b"T v 1 1 -3 8\nL\nF\n",
             b"T v 1 1 -3 8\nT v 1 1 1 1\nF\n"]
    paths = [job.file(f"trace{i}", head + tail) for i, tail in enumerate(bad + extra)]
    output = subprocess.check_output([reader, *paths], timeout=15).splitlines()
    assert len(output) == len(paths)
    traces = [json.loads(row) for row in output]
    for trace in traces[:len(bad)]:
        assert not trace["complete"] and len(trace["events"]) == 1, trace
    ok, summary, truncated, over = traces[-4:]
    assert ok["complete"] and summary["complete"]
    assert [(c["status"], c["checks"]) for c in summary["contracts"]] == [("passed", 1), ("not_run", 0)]
    assert truncated["truncated"] and not truncated["complete"]
    assert not over["complete"] and len(over["events"]) == 2


def main(job):
    source = job.file("values.ez", """read x: int
track tape, -2, x
observe tape, -2, true
track tape, 3, -9223372036854775808
observe tape, 3, false
for i in 0..<2:
    track tape, -2, x+i+1
observe other, 3, 9223372036854775807
print x
""")
    for options in (["--release"], ["--debug"], ["--export-cpp", "x.cpp"], ["--exact"],
                    ["--expected", "x"], ["-o", "x"], ["--trace-limit", "100001"],
                    ["--trace-limit", "1.5"], ["--trace-limit", "-1"],
                    ["--trace-limit", "2", "--trace-limit", "1"]):
        assert job.invoke("TOOL_ERROR", "trace", source, *options)["builds"] == 0
    for src in (job.file("other.cpp", "int main(){}"), job.file("old.al", "print 1")):
        assert job.invoke("TOOL_ERROR", "trace", src)["builds"] == 0
    # Both success and failure use JSON even without --json.
    p = subprocess.run([job.ezc, "trace", source, "--trace-limit", "oops"], capture_output=True, timeout=10)
    assert p.returncode == 2 and json.loads(p.stdout)["verdict"] == "TOOL_ERROR"
    for text in ("track x, true, 0", "observe x, 2", "a: int[1] = 1\ntrack x, 0, a",
                 "observe " + "x"*65 + ", 0, true"):
        r = job.invoke("CE", "trace", job.file("bad.ez", text))
        assert r["builds"] == 0 and not r["trace"]["complete"] and not r["trace"]["events"]

    data = job.file("input.txt", "7\n")
    r = json.loads(subprocess.check_output(
        [job.ezc, "trace", source, "--opt", "--cxx", job.cxx, "--trace-limit", "7",
         "--input", data, "--time-ms", "3000"], timeout=155))
    assert r["verdict"] == "OK" and r["stdout"].split() == ["7"] and not r["stderr"]
    assert r["builds"] == 1 and "-O2" in r["command"] and r["time_ms"] == 3000
    t = r["trace"]
    assert t["version"] == 1 and t["run_id"] and t["limit"] == 7 and not t["contracts"]
    assert t["complete"] and not t["truncated"]
    expected = [
        ("track", 2, 1, "tape", -2, None, 7), ("observe", 3, 1, "tape", -2, None, 1),
        ("track", 4, 1, "tape", 3, None, -2**63), ("observe", 5, 1, "tape", 3, 1, 0),
        ("track", 7, 5, "tape", -2, 7, 8), ("track", 7, 5, "tape", -2, 8, 9),
        ("observe", 8, 1, "other", 3, None, 2**63-1),
    ]
    assert t["events"] == [
        dict(seq=i, kind=kind, line=line, column=col, object=obj, key=key, before=before, after=after)
        for i, (kind, line, col, obj, key, before, after) in enumerate(expected)
    ], t

    # Neither key nor value may be evaluated once the cap is exhausted.
    capped = job.file("cap.ez", """read x: int
observe seen, 0, x
track later, 1/x, 2/x
contract zero, x == 0
print x
""")
    run_ids = {t["run_id"]}
    for cap in (0, 1):
        r = job.invoke("OK", "trace", capped, "--trace-limit", str(cap), data=b"0")
        t = r["trace"]
        assert r["stdout"].split() == ["0"] and len(t["events"]) == t["limit"] == cap
        assert t["truncated"] and not t["complete"] and t["contracts"][0]["status"] == "passed"
        run_ids.add(t["run_id"])
    assert len(run_ids) == 3
    no_events = job.file("empty.ez", "print 3")
    t = job.invoke("OK", "trace", no_events, "--trace-limit", "0")["trace"]
    assert t["complete"] and not t["events"] and not t["truncated"]
    failed = job.file("failure.ez", """read x: int
track value, 1, x
contract positive, x > 0, x
observe unreachable, 3, 9
contract later, x < 10
""")
    r = job.invoke("RE", "trace", failed, data=b"-4")
    t = r["trace"]
    assert t["limit"] == 10000 and not t["complete"] and not t["truncated"]
    assert len(t["events"]) == 1 and t["events"][0]["after"] == -4
    assert t["contracts"] == [
        dict(id="positive", kind="contract", line=3, column=1, static_status="unknown",
             evidence="runtime", status="failed", checks=1, values=[-4]),
        dict(id="later", kind="contract", line=5, column=1, static_status="unknown",
             evidence="runtime", status="not_run", checks=0, values=[]),
    ]
    assert "contract positive" in r["stderr"]
    # Forced termination does not run atexit. Previously flushed events survive.
    noisy = job.file("noisy.ez", "track kept, 0, 5\nwhile true:\n    print 12345\n")
    r = job.invoke("OLE", "trace", noisy, "--output-bytes", "32", "--trace-limit", "100000")
    assert not r["trace"]["complete"] and r["trace"]["events"][0]["after"] == 5
    for profile in ("--release", "--debug"):
        cpp = subprocess.check_output([job.ezc, "emit", capped, profile], timeout=20)
        assert b"ez_trace" not in cpp and b"EZTRACE" not in cpp and b"later" not in cpp
    diagnostic = subprocess.check_output([job.ezc, "emit", capped, "--trace"], timeout=20)
    assert b"ez_trace::start" in diagnostic and b"ez_trace::finish" in diagnostic
    for cmd, options in [("emit", ["--release"]), ("export", ["--target", "cpp"])]:
        p = subprocess.run([job.ezc, cmd, capped, "--trace", *options], capture_output=True, timeout=20)
        assert p.returncode == 1 and p.stderr and not p.stdout
    read_reports(job)
    print("PASS: trace metadata, previous values, cap, partial runs, contracts and record validation")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
