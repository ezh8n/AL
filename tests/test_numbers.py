"""Read exactly one signed decimal token per value in both native profiles."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def run(cmd, data=b"", expected=0):
    proc = subprocess.run(cmd, input=data, capture_output=True, timeout=90)
    if proc.returncode != expected:
        raise AssertionError((cmd, data, proc.returncode, proc.stdout, proc.stderr))
    return proc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--alc", required=True, type=Path)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = parser.parse_args()
    alc = args.alc.resolve()
    low, high = -(2**63), 2**63 - 1
    valid = [
        (b"0 1", (0, 1)),
        (b"\t-0007\r\n+0012 \n", (-7, 12)),
        (f"{low} {high}".encode(), (low, high)),
        (b"0000019\v-0\fextra", (19, 0)),
        (b"3 4 5", (3, 4)),
    ]
    bad = [(1, x) for x in (b"", b"12x 9", b"1-2", b"2+3", b"- 3", b"0x1 2",
                              f"{low-1} 2".encode(), f"{high+1} 2".encode())]
    bad += [(2, x) for x in (b"1", b"1 2.0", b"1 ++4", b"1 0z", b"1 2\x00")]
    cases = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source, cpp = root / "read.al", root / "read.cpp"
        exe = root / ("read.exe" if os.name == "nt" else "read")
        for token in ("09223372036854775808", "-09223372036854775809", "-(9223372036854775808)"):
            source.write_text(f"print {token}\n", encoding="ascii")
            error = run([alc, "check", source], expected=1)
            assert b"outside int64 range" in error.stderr
            cases += 1
        source.write_text("read x: int\nread a: int[1]\n"
                          "print x, a[0], -009223372036854775808, 00019\n", encoding="ascii")
        for profile in ("--debug", "--release"):
            run([alc, "emit", source, profile, "-o", cpp])
            run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe])
            for data, (x, y) in valid:
                got = run([exe], data).stdout.split()
                assert got == f"{x} {y} {low} 19".encode().split(), (data, got)
                cases += 1
            for line, data in bad:
                result = run([exe], data, expected=2)
                assert f"line {line}: expected integer input".encode() in result.stderr, data
                cases += 1
    print(f"PASS: {cases} integer literal and token checks")


if __name__ == "__main__":
    main()
