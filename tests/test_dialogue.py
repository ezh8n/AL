"""Replay the exact byte stream only while current requests still agree."""
from test_jobs import Job, ROOT

EX = ROOT / "examples/m7"


def main(j):
    for name, src, changed in (
        ("cf1167b", EX / "lost.ez",
         "query cf1167b 1, 2\nread x: int\nquery cf1167b 3, 3\nread y: int"),
        ("sphinx", EX / "sphinx.cpp",
         "query sphinx 1, 0, 0\nread x: int\nquery sphinx 0, 0, 0\nread y: int"),
    ):
        record = j.path / f"{name}.record"
        binary = j.path / f"{name}.exe"
        j.invoke("OK", "build", src, "-o", binary)
        opts = ["--protocol", name, "--seed", "42", "--delay-ms", "10"]
        if name == "sphinx":
            opts.extend(["--lie-at", "1", "--lie-value", "100000"])
        def run(status, program, *flags):
            return j.invoke(status, "interact", program, *flags, "--idle-ms", "3000", "--time-ms", "8000")

        a = run("AC", binary, *opts, "--record", record)["interaction"]
        content = record.read_bytes()
        assert content.startswith(b"EZDIALOG 1 ") and content.endswith(b"END\n")
        for m in a["messages"]:
            assert m["text"].encode() in content
        b = run("AC", binary, "--replay", record)["interaction"]
        assert a["hidden"] == b["hidden"] and a["lie_at"] == b["lie_at"]
        assert [x["text"] for x in a["messages"]] == [x["text"] for x in b["messages"]]
        assert b["messages"][1]["at_us"] - b["messages"][0]["at_us"] >= 8000
        c = run("MISMATCH", j.file("changed.ez", changed), "--replay", record)["interaction"]
        assert c["turn"] == 2 and c["expected"] == a["messages"][2]["text"]
        assert c["actual"] == c["messages"][2]["text"] != c["expected"]
        assert len(c["messages"]) == 3  # no reply after the divergence
        missing = run("MISMATCH", j.file("short.ez", changed.splitlines()[0] + "\nread x: int"),
                      "--replay", record)["interaction"]
        assert missing["turn"] == 2 and not missing["actual"]
        # A crash after an agreed prefix is not a missing-turn mismatch.
        first = a["messages"][0]["text"].strip()
        crash = j.file("crash.cpp", '#include <iostream>\nint main(){std::cout<<"' + first +
                       '"<<std::endl; int n; std::cin>>n; std::cout<<"partial"; return 7;}')
        crashed = run("RE", crash, "--replay", record)["interaction"]
        assert crashed["turn"] == 0 and crashed["solution"]["exit"] == 7
        run("TOOL_ERROR", binary, *opts, "--record", record)
        run("TOOL_ERROR", binary, "--replay", record, "--seed", "9")
        assert record.read_bytes() == content
        # Refuse broken frames and inconsistent judge traffic before building the current solution.
        payload = a["messages"][1]["text"].encode()
        pos = content.index(b"\n" + payload + b"\n") + 1
        corrupt = content[:pos] + (b"8" if content[pos] != 56 else b"9") + content[pos + 1:]
        rows = content.split(b"\n")
        def edit(index, column, value):
            changed = rows.copy()
            tokens = changed[index].split()
            tokens[column] = value
            changed[index] = b" ".join(tokens)
            return b"\n".join(changed)

        for raw, status in ((edit(1, -4, b"7"), "TOOL_ERROR"), (edit(2, 4, b"0"), "TOOL_ERROR"),
                            (content[:-3], "INCOMPLETE"), (content + b"x\nEND\n", "TOOL_ERROR"),
                            (content.replace(b"DIALOG 1", b"DIALOG 9"), "TOOL_ERROR"),
                            (corrupt, "TOOL_ERROR")):
            r = run(status, src, "--replay", j.file("invalid", raw))
            assert r["builds"] == 0

    # Replaying a bad strategy retains the violation. Only a different wire line diverges.
    fixture = j.file("wrong.ez", "query cf1167b 0, 0\nread x: int")
    record = j.path / "wrong.record"
    run("PROTOCOL_ERROR", fixture, "--protocol", "cf1167b", "--record", record)
    run("PROTOCOL_ERROR", fixture, "--replay", record)
    extra = j.file("spaces.cpp", '#include <iostream>\nint main(){std::cout<<"? 0  0"<<std::endl;}')
    assert run("MISMATCH", extra, "--replay", record)["interaction"]["turn"] == 1
    print("PASS: two byte-exact replays, changed and missing turns, invalid queries, truncation and forgery")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
