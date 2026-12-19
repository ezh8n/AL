"""Check cost diagnostics and measure a deliberately incorrect collection update."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import time

root = Path(__file__).resolve().parents[1]
examples = root / "examples/algorithm"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ezc", type=Path, required=True)
    ap.add_argument("--cxx", default="g++")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    ezc = args.ezc.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)

        def invoke(verdict, *cmd, data=b""):
            r = subprocess.run([ezc, *cmd, "--json", "--cxx", args.cxx], input=data,
                               cwd=tmp, capture_output=True, timeout=120)
            j = json.loads(r.stdout)
            assert j["verdict"] == verdict and r.returncode == int(verdict == "WA"), (cmd,j,r.stderr)
            return j

        src = examples / "membership.ez"
        plan = json.loads(subprocess.check_output([ezc, "analyze", src, "--json"]))
        assert plan["costs"][0]["status"] == "UNKNOWN"
        assert plan["diagnostics"][0]["line"] == 7 and "HashSet" in plan["diagnostics"][0]["reason"]
        assert invoke("OK", "run", src, data=b"3 2 1 2 2 2 3")["stdout"].strip() == "2"
        goal = work / "bound.ez"
        goal.write_text("cost time linear\ncost space constant\nread s: string\nprint len(s)\n")
        verdicts = json.loads(subprocess.check_output([ezc,"plan",goal,"--json"]))["costs"]
        assert [x["status"] for x in verdicts] == ["PROVEN_WITHIN_BOUND"] * 2

        model = examples / "check.ez"
        bad = work / "off-by-one.ez"
        bad.write_text(model.read_text().replace("a[i])", "a[i]+1)"))
        sample = b"9 7 -5 8 12 0 1 2 4 9\n"
        folder = work / "witness"
        start = time.perf_counter_ns()
        result = invoke("WA", "shrink", bad, "--against", model, "--budget", "45",
                        "--out", folder, data=sample)
        elapsed = time.perf_counter_ns()-start
        reduced = (folder/"reduced.in").read_bytes()
        assert len(reduced.split()) < len(sample.split())
        assert 0 < result["shrink_calls"] <= 45
        assert invoke("WA","replay",bad,"--case",folder,"--against",model)["cases"] == 2
        assert invoke("AC","replay",model,"--case",folder,"--against",model)["cases"] == 2
        comparison = invoke("AC","verify",model,data=reduced)
        assert comparison["builds"] == 2
        report = dict(mutation="delta + 1", original_tokens=len(sample.split()),
                      reduced_tokens=len(reduced.split()), shrink_calls=result["shrink_calls"],
                      compiler=result["compiler"], builds=result["builds"],
                      verify_and_shrink_ns_including_builds=elapsed, input_saved=False,
                      ezc_sha256=sha256(ezc.read_bytes()).hexdigest(), replay_before="WA",
                      replay_after="AC", reference_after="AC")
        if args.out:
            with args.out.open("x", encoding="utf8", newline="\n") as dest:
                json.dump(report,dest,indent=2)
                dest.write("\n")
        print("PASS",report)


if __name__ == "__main__":
    main()
