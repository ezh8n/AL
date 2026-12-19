"""Exercise both example checkers through the real verify process boundary."""
from test_jobs import Job, ROOT


def main(job, examples=ROOT / "examples/checkers"):
    # A single trusted candidate replays each hand-written answer. Keep its
    # output file independent of the checker input and the reference file.
    reply = job.file("reply.txt", b"")
    source = job.file("candidate.cpp", f"""
#include <fstream>
#include <iostream>
int main() {{
    std::ifstream f(R"ez({reply.as_posix()})ez", std::ios::binary);
    if (!f) return 2;
    std::cout << f.rdbuf();
}}
""")

    def build(src):
        exe = job.path / (src.stem + ".exe")
        report = job.invoke("OK", "build", src, "-o", exe)
        assert report["builds"] == 1, report
        return exe

    candidate = build(source)
    matching = build(examples / "matching.cpp")
    tolerance = build(examples / "tolerance.cpp")

    def check(checker, data, text, reason="", reference=None):
        reply.write_bytes(text.encode("ascii"))
        args = ["verify", candidate, "--checker", checker]
        if reference is not None:
            args.extend(["--expected", job.file("reference.txt", reference)])
        verdict = "TOOL_ERROR" if reason == "checker" else "WA" if reason else "AC"
        r = job.invoke(verdict, *args, data=data.encode("ascii"))
        assert r["builds"] == 0, r
        if verdict == "TOOL_ERROR":
            assert r["role"] == "checker", r
        elif reason:
            assert r["property"] == reason, r

    square = "2 2\n..\n..\n"
    grids = [
        (square, "2\n><\n><", ""),
        (square, "2\nvv\n^^", ""),
        ("2 3\n..#\n...\n", "2\n><#\n.><", ""),
        ("1 1\n#\n", "0\n#", ""),
        # The first black cell must give up its right neighbor and match
        # below so the rightmost free cell can also be matched.
        ("2 3\n...\n.##\n", "2\nv><\n^##", ""),
        (square, "1\n><\n..", "suboptimal"),
        (square, "1\n><\n><", "wrong-count"),
        (square, "0\n<.\n..", "outside-grid"),
        (square, "1\n>.\n..", "unpaired-arrow"),
        ("1 3\n...\n", "1\n><<", "unpaired-arrow"),
        ("1 2\n.#\n", "0\n..", "obstacle-changed"),
        (square, "0\n#.\n..", "obstacle-changed"),
        (square, "0\n.x\n..", "invalid-symbol"),
        (square, "0\n..\n.", "invalid-shape"),
        (square, "0\n..", "invalid-shape"),
        (square, "2x\n><\n><", "invalid-count"),
        (square, "2\n><\n><\nextra", "extra-output"),
        ("2 2\n..\nX.\n", "0\n..\n..", "checker"),
    ]
    for data, text, reason in grids:
        check(matching, data, text, reason)

    numbers = [
        ("1 -2", "1 -2", ""),
        ("1 -2", "1.000001 -2.000001", ""),
        ("0 0", "-1e-6 +0.000001", ""),
        ("0 0", "1e-50 -1e-40", ""),
        ("5e-7 -5e-7", "-5e-7 +5e-7", ""),
        ("1 -2", "1.00000100000000001 -2", "absolute-error-1"),
        ("1 -2", "1 -2.000002", "absolute-error-2"),
        ("1000000000000000 1", "1000000000000000.000002 1", "absolute-error-1"),
        ("0 0", "nan 0", "invalid-pair"),
        ("0 0", "0 -inf", "invalid-pair"),
        ("0 0", "1e99999 0", "invalid-pair"),
        ("0 0", "0", "invalid-pair"),
        ("0 0", "0 0 extra", "invalid-pair"),
        ("0 0", "0 0x", "invalid-pair"),
        ("0 nan", "0 0", "checker"),
        (None, "0 0", "checker"),
    ]
    for reference, text, reason in numbers:
        check(tolerance, "1\n", text, reason, reference)
    print(f"PASS: {len(grids)} matching and {len(numbers)} absolute-tolerance checker cases")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
