"""Check reachability, order, folding boundaries and first failure in AL2CPP."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--alc", type=Path, required=True)
    p.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = p.parse_args()
    alc = args.alc.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "test.al"
        cpp = src.with_suffix(".cpp")
        exe = src.with_suffix(".exe" if os.name == "nt" else "")

        def emit(source, *flags):
            src.write_text(source, encoding="ascii")
            return subprocess.check_output([alc, "emit", src, *flags], timeout=20)

        program = """fn unused() -> int:
    return unused()
fn debug_only() -> bool:
    return gcd(2, 3) == 1
fn live() -> int:
    return 2 + 3 * 4
assert debug_only()
print live()
"""
        plain = emit(program)
        fast = emit(program, "--opt")
        debug = emit(program, "--debug", "--opt")
        assert b"unused" not in plain + fast + debug
        assert b"debug_only" in debug and b"<numeric>" in debug
        assert b"debug_only" not in plain + fast and b"<numeric>" not in plain + fast
        assert b"inline I mul" in plain and b"inline I mul" not in fast and b"14LL" in fast
        assert fast == subprocess.check_output([alc, "export", src, "--target", "cpp", "--opt"])
        assert plain == subprocess.check_output([alc, "export", src])
        loop = "a: int[-4..=2] = 0\nfor i in indices(a):\n    a[i] = i\n"
        assert b"I& at(" not in emit(loop)
        assert b"I& at(" in emit(loop, "--debug")
        assert b"I& at(" in emit(loop.replace("a[i]", "a[i+1]"))
        assert b"I& at(" in emit("b: int[1] = 0\n" + loop.replace("a[i]", "b[i]"))
        assert b"I& at(" in emit(loop.replace("    a[i]", "    if true:\n        i: int = 10\n        a[i]"))
        assert b"I& at(" in emit(loop + "i = 100\nprint a[i]\n")
        bad = subprocess.run([alc, "export", src, "--target", "llvm"], capture_output=True)
        assert bad.returncode == 1 and not bad.stdout and b"unsupported target" in bad.stderr

        fixture = """read m: int
if m == 0:
    print 2 + 3 * 4, false and (1 / 0 == 1)
if m == 1:
    print 9223372036854775807 + 1
if m == 2:
    print -9223372036854775808 / -1
if m == 3:
    print 9223372036854775807 * 2
if m == 4:
    a: int[0] = 0
    a[m] = 1 / 0
if m == 5:
    print -(-9223372036854775808)
if m == 6:
    print -9223372036854775808 - 1
"""
        count = 0
        for profile in ("--release", "--debug"):
            for flags in ([], ["--opt"]):
                data = emit(fixture, profile, *flags)
                assert b"inline I add" in data  # Overflow must not be folded away.
                cpp.write_bytes(data)
                subprocess.run([args.cxx, "-std=c++20", "-O2", cpp, "-o", exe], check=True, timeout=90)
                for mode in range(7):
                    r = subprocess.run([exe], input=str(mode), capture_output=True, text=True, timeout=10)
                    expect = (0, "14 0\n") if mode == 0 else (2, "")
                    assert (r.returncode, r.stdout) == expect, (profile, flags, mode, r)
                    if mode == 4:
                        assert "index" in r.stderr, r.stderr
                    count += 1
        print(f"PASS: export target, reachability, folding and {count} ordered executions")


if __name__ == "__main__":
    main()
