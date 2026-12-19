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
                worst=r["worst"], extra_space=r["extra_space"], plan_sha256=sha(data))
        assert len(rows)==334
    return dict(ezc_sha256=sha(cli.read_bytes()),exports=generated,cost_models=costs,
                worst=dict(Counter(r["worst"] for r in rows.values())),
                extra_space=dict(Counter(r["extra_space"] for r in rows.values())),programs=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ezc",required=True,type=Path)
    parser.add_argument("--corpus",action="store_true")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=verify(args.ezc.resolve(strict=True),args.corpus)
    if args.out:
        args.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print("PASS",len(result["exports"]),"native exports,",len(result["cost_models"]),
          "cost models,",len(result["programs"]),"corpus plans",result["worst"])
