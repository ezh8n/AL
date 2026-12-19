"""Version identity, branches, provenance, invalidation and automatic references."""
import argparse
import json
import random
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
history = (root / "examples/algorithm/history.ez").read_text()
search = (root / "examples/algorithm/search.ez").read_text()


def branches():
    source = [history.split("origin =")[0], "s0 = snapshot(data)"]
    versions = [[2, 2, 2]]
    answers = []
    rng = random.Random(10201)
    for i in range(1, 51):
        base = rng.randrange(i)
        pos = rng.randrange(3)
        value = rng.randrange(-200, 201)
        state = versions[base].copy()
        state[pos] = value
        versions.append(state)
        past = rng.randrange(i+1)
        source += [f"restore(data, s{base})", f"set(data, {pos-1}, {value})",
                   f"s{i} = snapshot(data)", f"print sum_at(data, s{past}, -1, 2), sum(data, -1, 2)"]
        answers += [sum(versions[past]), sum(state)]
    return "\n".join(source) + "\n", answers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ezc", required=True, type=Path)
    ap.add_argument("--cxx", required=True)
    opt = ap.parse_args()
    ezc = opt.ezc.resolve()
    with tempfile.TemporaryDirectory() as name:
        d = Path(name)
        file = d / "model.ez"

        def cli(source, *args, data="", fail=False):
            file.write_text(source)
            r = subprocess.run([ezc, args[0], file, *args[1:]], text=True, capture_output=True,
                               input=data, timeout=90, cwd=d)
            assert (r.returncode != 0) == fail, (source[:240], r.stdout[:400], r.stderr)
            return r.stderr if fail else r.stdout

        def run(source, *args, data="", fail=False):
            return cli(source, "run", *args, "--cxx", opt.cxx, data=data, fail=fail)

        generated, want = branches()
        ref = d / "ref.exe"
        subprocess.run([opt.cxx, "-std=c++20", root/"tests/reference.cpp", "-o", ref], check=True)
        for mode in ("--release", "--debug"):
            out = run(generated, mode)
            assert list(map(int, out.split())) == want
            assert subprocess.check_output([ref, file, mode], text=True) == out
            assert run(generated.replace("using auto", "using Direct"), mode) == out
            assert run(search, mode, data="4 -1 1 1 2 3 -1 1 8").split() == ["1", "1", "0"]
            assert "expected sorted input" in run(search, mode, data="2 4 1 0", fail=True)
        assert "PersistentTree" in cli(history, "emit")
        for code in [history + "restore(data,0)", history + "print origin",
                     history + "other = origin", history.replace("    versions\n", ""),
                     history+"collection second = Ledger(a) using auto\nrestore(second, origin)"]:
            assert "ez:" in cli(code, "check", fail=True)
        facts = json.loads(cli(search, "plan", "--json"))["diagnostics"]
        assert facts[0]["validation_line"] == 3 and facts[0]["evidence"] == "CHECKED_CONSTRUCTION"
        for change in ["", "require_sorted(a)\na[0] = 4", "require_sorted(a)\nif n>0:\n    a[0] = 42",
                       "require_sorted(a)\ndummy = change(a)"]:
            src = "fn change(a: mut int[]) -> int:\n    a[0] = 3\n    return 0\n"
            src += search.replace("require_sorted(a)", change)
            assert "missing sorted evidence" in cli(src, "check", fail=True)
        assert "missing sorted evidence" in cli(search+"    a[0] = x\n", "check", fail=True)
        report = json.loads(cli(history, "verify", "--cxx", opt.cxx, "--json"))
        assert report["builds"] == 2 and report["verdict"] == "AC"
        print("PASS 50 version branches, both profiles and IR, automatic reference and sorted validation")


if __name__ == "__main__":
    main()
