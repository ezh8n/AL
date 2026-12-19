"""Assert exact byte columns, including a binary source and CRLF offsets."""
import argparse
import subprocess
import tempfile
from pathlib import Path

CASES = [
    (b"\v\tprint 7", 1, 1, "only spaces"),
    (b"  \fprint 7", 1, 3, "only spaces"),
    (b"\r\tprint 7", 1, 1, "only spaces"),
    (b"print 0\r\n  \tprint 1\r\n", 2, 3, "spaces"),
    ("# 첫 줄\r\nprint 한\n".encode(), 2, 7, "0xED"),
    (b"print (5+2", 1, 11, "expected ')'"),
    (b"print (5 # end", 1, 10, "expected ')'"),
    (b"if true:\n    print missing\n", 2, 11, "unknown variable"),
    (b"print 9223372036854775808\n", 1, 7, "int64"),
    (b"read first, first: int", 1, 13, "duplicate"),
    (b"print 1\n  print 2\n", 2, 3, "indentation"),
    (b"# \x1a comment\nprint who\n", 2, 7, "unknown variable"),
    (b"print 1 2\n", 1, 9, "unexpected token"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--alc", required=True)
    alc = Path(parser.parse_args().alc).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "span.al"
        for raw, line, column, msg in CASES:
            src.write_bytes(raw)
            r = subprocess.run([alc, "check", src], capture_output=True, timeout=20)
            text = r.stderr.decode("utf-8")
            assert r.returncode == 1 and text.startswith(f"AL:{line}:{column}: ") and msg in text, (raw, text)
    print(f"PASS: {len(CASES)} source diagnostics")


if __name__ == "__main__":
    main()
