"""Check the measured native programs against a new compiler, never substitute timings."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "benchmarks/results"
sys.path.insert(0, str(ROOT/"benchmarks"))
import ownership


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalize(data):
    return data.replace(b"\r\n", b"\n")


def check_sweeps(generated):
    from statistics import median

    inputs = {}
    for compiler in ("gcc", "clang"):
        sweep = json.loads((RESULTS / f"dp-sweep-{compiler}.json").read_bytes())
        assert sweep["correct"] and sweep["trials"] == 12 and sweep["warmups"] == 2
        for filename, digest in sweep["files"].items():
            assert sha(normalize((ROOT / "benchmarks" / filename).read_bytes())) == digest
        assert len(sweep["programs"]) == 4
        for name, data in sweep["programs"].items():
            assert len(data["cases"]) == len({c["n"] for c in data["cases"]}) == 7
            ref, selected = data["builds"]
            assert ref == "reference"
            for mode, build in data["builds"].items():
                assert generated[f"{name}/{mode}"] == build["generated"]["sha256"]
            for case in data["cases"]:
                key = name, case["n"]
                hashes = case["stdin_sha256"], case["stdout_sha256"]
                assert case["correct"] and inputs.setdefault(key, hashes) == hashes
                assert case["schedule"] == [[ref, selected], [selected, ref]] * 7
                a, b = (case["results"][mode] for mode in (ref, selected))
                for row in (a, b):
                    assert len(row["samples"]) == 14
                    for label, column in (("wall_ns", 0), ("peak_bytes", 3)):
                        assert row[label]["median"] == median(x[column] for x in row["samples"][2:])
                assert b["wall_ratio"] == b["wall_ns"]["median"] / a["wall_ns"]["median"]
                assert b["peak_ratio"] == b["peak_bytes"]["median"] / a["peak_bytes"]["median"]
    assert len(inputs) == 28


def check_evidence(report):
    """Match the six historical stages, current exports and actual Windows outputs."""
    check_sweeps(report["exports"])
    records = json.loads((RESULTS / "follow-regression.json").read_bytes())
    assert report["exports"] == records["exports"]
    for key in ("worst", "extra_space"):
        # The historical census only bound the first scalar. Re-run that
        # projection in the compiler, and compare current plans separately.
        assert report["first_axis"][key] == records[key], key
    current = RESULTS / "axes-plans.json"
    expected = json.loads(current.read_bytes())
    for key in ("worst", "extra_space", "programs"):
        assert report[key] == expected[key], key
    stages = records["stages"]
    assert [row["stage"] for row in stages] == ["rec", "closure", "body", "cost", "integrated", "checked"]
    digest = stages[0]["checks"][0]["comparison_sha256"]
    for row in stages:
        gcc, clang = row["checks"]
        assert "g++" in gcc["compiler"] and "clang" in clang["compiler"]
        for key in ("checks_sha256", "ezc_sha256", "seed"):
            assert gcc[key] == clang[key], (row["stage"], key)
        for record in (gcc, clang):
            assert record["revision"] == row["stage"]
            assert record["comparison_sha256"] == digest
            assert [record[k] for k in ("verified_local","sources","cases","samples")] == [320,334,2507,502]

    windows = json.loads((RESULTS / "follow-windows.json").read_bytes())
    prior = json.loads((RESULTS / "boj-windows.json").read_bytes())
    assert windows["checked"] and not windows["accepted_boj"] and not records["accepted_boj"]
    # Same PE files and cases, compared per variant including the output digests.
    for key in ("results", "ordered_sha256", "total_executions", "cases", "executions"):
        assert windows[key] == prior[key], key
    assert windows["judge_sha256"] == stages[-1]["checks"][0]["checks_sha256"]
    native = json.loads((RESULTS / "follow-native.json").read_bytes())
    assert native["ezc_sha256"] == windows["ezc_sha256"] and native["path_restricted"]
    assert len(native["native"]) == 10 and sum(r["builds"] for r in native["native"]) == 15
    for r in native["native"]:
        path = ROOT / "examples" / (r["example"] + ".ez")
        assert sha(normalize(path.read_bytes())) == r["source_sha256"], r["example"]


def verify(cli, corpus):
    if not __debug__:
        raise RuntimeError("requires Python assertions")
    generated = {}
    costs = {}
    rows = {}

    def invoke(*args):
        return normalize(subprocess.check_output([cli,*args],timeout=30,cwd=ROOT))

    def inspect(source, label, record, reference):
        path = ROOT / source
        assert path.resolve().is_relative_to(ROOT) and path.suffix==".ez"
        args = ["--strategy","reference"] if reference else []
        cpp = invoke("export",path,"--target","cpp","--release",*args)
        assert sha(normalize(path.read_bytes())) == record["source"]["sha256"], label
        assert sha(cpp) == record["generated"]["sha256"], label
        generated[label] = sha(cpp)

    for cc in ("gcc","clang"):
        def load(kind):
            return json.loads((RESULTS / f"{kind}-{cc}.json").read_bytes())

        for key, text in (("boxes",ownership.BOX),("captures",ownership.CAPTURE)):
            record = load(key)
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp)/"source.ez"
                source.write_bytes(text.encode())
                code = invoke("emit",source,"--release","--opt")
            assert sha(text.encode()) == record["source_sha256"]
            assert sha(code) == record["builds"]["ez"]["cpp_sha256"], key
            generated[key] = sha(code)
        operations = load("operation-bodies")
        assert operations["correct"] and operations["identical_cpp"]
        for mode in ("body","reference","auto"):
            build = operations["builds"][mode]
            inspect(build["path"],"operation/"+mode,build,mode=="reference")
        assert generated["operation/body"]==generated["operation/auto"]
        plans = load("dp-expansion")
        assert plans["correct"]
        for example, record in plans["programs"].items():
            for mode, build in record["builds"].items():
                inspect(f"examples/m15/{example}.ez",example+"/"+mode,build,mode=="reference")
        report = load("cost-inference")
        assert report["correct"]
        for case in report["results"]:
            source = ROOT / "examples/cost" / (case["example"]+".ez")
            assert sha(normalize(source.read_bytes())) == case["source_sha256"]
            resources = json.loads(invoke("plan",source,"--json"))["resources"]
            assert resources==case["resources"], case["example"]
            costs[case["example"]]=resources["worst"]
    assert len(generated)==13
    if corpus:
        for path in sorted((ROOT/"solutions/boj").glob("*/*.ez")):
            data=invoke("plan",path,"--json")
            r=json.loads(data)["resources"]
            rows[path.relative_to(ROOT).as_posix()] = dict(
                worst=r["worst"], extra_space=r["extra_space"], plan_sha256=sha(data),
                first_axis={k:r.get("first_axis",r)[k] for k in ("worst","extra_space")})
        assert len(rows)==334
    first = {k:dict(Counter(r["first_axis"][k] for r in rows.values())) for k in ("worst","extra_space")}
    return dict(ezc_sha256=sha(cli.read_bytes()),exports=generated,cost_models=costs,first_axis=first,
                worst=dict(Counter(r["worst"] for r in rows.values())),
                extra_space=dict(Counter(r["extra_space"] for r in rows.values())),programs=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc",required=True,type=Path)
    parser.add_argument("--corpus",action="store_true")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=verify(args.ezc.resolve(strict=True),args.corpus)
    if args.corpus:
        check_evidence(result)
    if args.out:
        args.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print("PASS",len(result["exports"]),"native exports,",len(result["cost_models"]),
          "cost models,",len(result["programs"]),"corpus plans",result["worst"])
