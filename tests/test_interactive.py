"""Protocol errors, deadlines and explicit strategies over real subprocess pipes."""
import os
from test_jobs import Job, ROOT

EX = ROOT / "examples/m7"


def main(job):
    def run(status, program, protocol, *options):
        if isinstance(program, str):
            program = job.file("solution.ez", program)
        report = job.invoke(status, "interact", program, "--protocol", protocol, *map(str, options))
        w = report["interaction"]
        assert w["version"] == 1 and w["protocol"] == protocol and w["queries"] <= w["limit"]
        assert w["reason"] and report["cases"] == 1
        return w

    cf, ic = "cf1167b", "sphinx"
    lost = EX / "lost.ez"
    sphinx = EX / "sphinx.cpp"
    for name, src, hidden in ((cf, lost, "42,4,15,16,23,8"), (ic, sphinx, "0,42,2024")):
        opts = ["--hidden", hidden, "--delay-ms", 15, "--time-ms", 10000, "--idle-ms", 4000]
        if name == ic:
            opts += ["--lie-at", 3, "--lie-value", 100000]
        w = run("AC", src, name, *opts)
        assert w["queries"] == w["limit"] and w["hidden"] == list(map(int, hidden.split(",")))
        assert w["solution"]["exit"] == w["judge"]["exit"] == 0
        messages = w["messages"]
        assert len(messages) == 2 * w["limit"] + 1
        for i, m in enumerate(messages):
            assert m["turn"] == 1 + i // 2 and m["from"] == ("judge" if i % 2 else "solution")
            assert m["delivered"] and m["bytes"] == len(m["text"].encode()) and m["delivery_us"] >= 0
            if i % 2:
                assert m["at_us"] - messages[i - 1]["at_us"] >= 12000
        # Reuse one native build within the sweep and restart both peers per case.
        # On Windows process creation dominates a full sweep. The release
        # benchmark exercises every state, here we also test early failure.
        if os.name == "posix":
            report = job.invoke("AC", "interact", src, "--protocol", name, "--sweep")
            assert report["builds"] == 1 and report["cases"] == (720 if name == cf else 384)
        report = job.invoke("PROTOCOL_ERROR", "interact", job.file("empty.ez", "print 999"),
                            "--protocol", name, "--sweep")
        assert report["cases"] == 1 and report["builds"] == 1
        if os.name == "posix":
            # The reply cannot arrive less than 60 ms after forwarding this query.
            run("IDLE", src, name, "--delay-ms", 60, "--idle-ms", 60)
        run("IDLE", src, name, "--delay-ms", 1500, "--idle-ms", 250, "--time-ms", 10000)
    w = run("PROTOCOL_ERROR", """repeat 5:
    query cf1167b 1, 1
    read x: int
    if x == 0:
        break
""", cf, "--hidden", "4,8,15,16,23,42")
    assert w["queries"] == 4 and "limit" in w["reason"]
    assert [m["text"] for m in w["messages"][1::2]] == ["16\n"] * 4 + ["0\n"]
    w = run("PROTOCOL_ERROR", """query cf1167b 7, 1
read x: int
print x""", cf)
    assert w["queries"] == 0 and "after" in w["reason"]
    run("WA", "answer cf1167b 1, 2, 3, 4, 5, 6", cf)
    run("PROTOCOL_ERROR", "query sphinx 11, 0, 1", ic)
    run("PROTOCOL_ERROR", "query sphinx 0, 0, 0\nread r: int", ic)
    burst = "repeat 5:\n    query sphinx 0, 0, 0\nanswer sphinx 0, 0, 0"
    run("PROTOCOL_ERROR", burst, ic, "--hidden", "0,0,0", "--delay-ms", 15)
    base = "repeat 5:\n    query sphinx 0, 0, 0\n    read r: int\nanswer sphinx 0, 0, 0"
    run("WA", base, ic, "--hidden", "0,1,0")
    run("PROTOCOL_ERROR", base + "\nprint 99", ic, "--hidden", "0,0,0")
    run("JUDGE_ERROR", base, ic, "--lie-at", 1, "--lie-value", 0)
    for opts in ([], ["--protocol", "bad"], ["--protocol", cf, "--hidden", "1,2,3"],
                 ["--protocol", ic, "--lie-at", 1], ["--protocol", ic, "--idle-ms", 0],
                 ["--protocol", ic, "--sweep", "--hidden", "0,0,0"]):
        job.invoke("TOOL_ERROR", "interact", lost, *map(str, opts))
    print("PASS: interactive duplex, two protocols, quotas, zero, order, early/extra output, lies and delays")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
