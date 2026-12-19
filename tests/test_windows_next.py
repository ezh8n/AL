"""Run the follow-up examples with only the portable Windows compiler on PATH."""
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def verify(ezc):
    if os.name != "nt" or not __debug__:
        raise RuntimeError("Run on Windows with Python assertions enabled.")
    cli = ezc.resolve(strict=True)
    assert (cli.parent/"toolchain.version").is_file()
    root = Path(os.environ["SYSTEMROOT"])
    env = dict(os.environ, PATH=os.pathsep.join(map(str, [root/"System32", root])))
    env.pop("CXX", None)
    # Inputs are synthetic. The expected results are independent of ezc.
    cases = [
        ("functions/nodes", "", "10 20", None),
        ("functions/captures", "", "7 10 18 9 8", None),
        ("bodies/range", "3 1 1\n1 2 3\n1 1 2 7\n2 1 3\n", "20", "TwoFenwick"),
        ("bodies/energy", "1 2 3\n", "26", None),
        ("cost/blocked", "128\n", str(128*sum(range(128))), None),
        ("cost/recursive", "1024\n", str(sum(range(1024))) + " 11", None),
        ("m15/critical_path", None, "12 21 13 3 7", "topological"),
        ("m15/subtrees", None, "1 3 1 2 1 6", "topological"),
        ("m15/adjacent_merge", None, "300", "packed"),
        ("m15/assignment", None, "9", "set_bits"),
    ]
    rows = []
    with tempfile.TemporaryDirectory(prefix="ez 검증 ") as tmp:
        for name, data, expected, strategy in cases:
            source = ROOT/"examples"/(name+".ez")
            if data is None:
                data = source.with_suffix(".in").read_text(encoding="utf8")
            cmd = "compare" if strategy else "run"
            p = subprocess.run([cli, cmd, source, "--json", "--release", "--time-ms", "12000"],
                               cwd=tmp, env=env, input=data.encode(), capture_output=True,
                               timeout=280, creationflags=subprocess.CREATE_NO_WINDOW)
            assert p.returncode == 0, (name,p.stdout[:420],p.stderr[:220])
            report = json.loads(p.stdout)
            assert report["verdict"] == ("AC" if strategy else "OK"), name
            assert report["stdout"].split() == expected.split(), (name,report["stdout"],expected)
            row = dict(example=name, expected=expected, builds=report["builds"],
                       source_sha256=sha256(source.read_bytes()).hexdigest(),
                       wall_us=report["wall_us"], peak_bytes=report["peak_bytes"])
            if strategy:
                assert report["builds"] == 2
                chosen, ref = report["selected"], report["reference"]
                assert ref["stdout"] == chosen["stdout"]
                assert chosen["strategy"] == strategy and ref["strategy"] != strategy
                row.update(reference=ref["strategy"], selected=strategy)
            else:
                row["compiler"] = report["compiler"]
            rows.append(row)
            print("PASS",name,expected,flush=True)
    return dict(ezc_sha256=sha256(cli.read_bytes()).hexdigest(), path_restricted=True,
                clean_vm=False, network_blocked=False, native=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    payload = verify(args.ezc)
    with args.out.open("x",encoding="utf8",newline="\n") as f:
        json.dump(payload,f,indent=2)
        f.write("\n")
