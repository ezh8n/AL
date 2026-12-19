"""Audit a fresh full-corpus pair against frozen sources, exports, cases and inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import boj_progress as baseline


def audit(path, compiler):
    raw=path.read_bytes()
    report=json.loads(raw)
    rows=report["problems"]
    ref=baseline.evidence(compiler)
    if not __debug__:
        raise RuntimeError("This verifier requires Python assertions")
    assert len(rows)==320 and {p["id"] for p in rows}==set(ref)
    assert compiler in report["compiler"].lower() or (compiler=="gcc" and "g++" in report["compiler"])
    digest=hashlib.sha256()
    solutions=cases=samples=0
    for row in sorted(rows,key=lambda x:x["id"]):
        old=ref[row["id"]]
        assert row["status"]==old["status"]=="VERIFIED_LOCAL" and not row["accepted_boj"]
        assert row["cases"]==old["cases"] and row.get("corpus_sha256")==old.get("corpus_sha256"),row["id"]
        record=[row["id"],row["cases"],row.get("corpus_sha256")]
        for field in ("source_sha256","cpp_sha256"):
            got=baseline.variant_hashes(row,field)
            assert got==baseline.variant_hashes(old,field),row["id"]
            record.append(got)
        digest.update(json.dumps(record,sort_keys=True).encode())
        solutions+=len(baseline.sources(row))
        cases+=sum(row["cases"].values())
        samples+=row["cases"]["sample"]
    assert (solutions,cases,samples)==(334,2507,502)
    return {k:report[k] for k in ("compiler","revision","platform","ezc_sha256","checks_sha256","seed")} | {
        "verified_local":len(rows),"sources":solutions,"cases":cases,"samples":samples,
        "report_sha256":hashlib.sha256(raw).hexdigest(),"comparison_sha256":digest.hexdigest()}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--gcc",type=Path,required=True)
    parser.add_argument("--clang",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    checks=[audit(getattr(args,k),k) for k in ("gcc","clang")]
    for field in ("comparison_sha256","checks_sha256","seed","revision","ezc_sha256"):
        assert checks[0][field]==checks[1][field],field
    args.out.write_bytes((json.dumps(checks,indent=2)+"\n").encode())
    print("PASS paired local builds with identical solution, export and input evidence",checks[0]["comparison_sha256"])
