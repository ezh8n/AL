"""Rebuild local progress from the frozen manifest, tested hashes and paired evidence."""
from pathlib import Path
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import algorithm_coverage
import select_boj
from boj_test import pure

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "benchmarks/results"
CORPUS = ROOT / "solutions"
STATUSES = ("SELECTED","ANALYZED","BLOCKED","IMPLEMENTED","COMPILED","SAMPLE_PASSED",
            "DIFFERENTIAL_PASSED","LIMIT_TESTED","VERIFIED_LOCAL","ACCEPTED_BOJ")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources(row):
    if "builds" in row:
        return {name:row["builds"][Path(name).stem+"-release"]["source_sha256"] for name in row["variants"]}
    return {v["file"]:v["source_sha256"] for v in row["variants"]}


def evidence(compiler):
    report = read(RESULTS / f"ps-all-{compiler}.json")
    out = {}
    for r in report["problems"]:
        if r["id"] in out or r["accepted_boj"]:
            raise ValueError("duplicate ID or unverifiable online verdict")
        out[r["id"]] = r
    # Supersede only the programs rebuilt after the timed replay and library change.
    for row in read(RESULTS/f"ps-optimized-{compiler}.json")["problems"]:
        if row["id"] not in out or row["accepted_boj"]:
            raise ValueError("bad rerun ID or verdict")
        out[row["id"]] = row
    return out


def generate():
    data = read(CORPUS/"manifest.json")
    select_boj.validate(data)
    a,b = evidence("gcc"),evidence("clang")
    if set(a) != set(b) or set(a) != {x["id"] for x in data["problems"]}:
        raise ValueError("wrong set of problem numbers")
    serial = {cc:{x["id"]:x for x in read(RESULTS/f"ps-serial-{cc}.json")["problems"]}
              for cc in ("gcc","clang")}
    original = {cc:{x["id"]:x for x in read(RESULTS/f"ps-all-{cc}.json")["problems"]}
                for cc in serial}
    progress = []
    for p in data["problems"]:
        pid = p["id"]
        paths = sorted((CORPUS/"boj"/str(pid)).glob("*.ez"))
        actual = {path.name:sha(path) for path in paths}
        for path in paths:
            pure(path.read_text(encoding="utf8"))
        left,right = a[pid],b[pid]
        state,reason = "ANALYZED",""
        if actual:
            state = "IMPLEMENTED"
            if actual != sources(left) or actual != sources(right):
                reason = "source changed since measurement"
            elif left.get("corpus_sha256") != right.get("corpus_sha256"):
                reason = "toolchains ran different cases"
            else:
                state = min((r["status"] for r in (left,right)),key=STATUSES.index)
                for r in (left,right):
                    c = Counter(r.get("cases",{}))
                    if state == "VERIFIED_LOCAL" and not (c["sample"] and c["limit"] and
                            (c["random"] or c["exhaustive"] or c["oracle"])):
                        raise ValueError(f"incomplete evidence {pid}")
                    if r.get("reason"):
                        reason = r["reason"]
        warnings, remaining = [], []
        for cc,r in (("gcc",left),("clang",right)):
            for variant,runs in original[cc][pid].get("resources",{}).items():
                for field in ("time","memory"):
                    if any(not v["within_"+field] for v in runs):
                        warnings.append(f"{cc}/{variant}/{field}")
            current = serial[cc].get(pid,r) if pid not in (4149,17104,10531,11385) else r
            if current is not r and (actual!=sources(current) or current["status"]!="VERIFIED_LOCAL"
                                     or current["corpus_sha256"]!=r["corpus_sha256"]):
                raise ValueError(f"stale replay {pid}")
            for variant,runs in current.get("resources",{}).items():
                for field in ("time","memory"):
                    if any(not v["within_"+field] for v in runs):
                        remaining.append(f"{cc}/{variant}/{field}")
        progress.append(dict(id=pid,difficulty=p["difficulty"],category=p["category"],
            status=state,accepted_boj=False,reason=reason,files=sorted(actual),
            manual="manual.ez" in actual,library="library.ez" in actual,
            seed=left.get("seed",1099901),cases=left.get("cases",{}),resource_warnings=warnings,remaining_warnings=remaining))
    by = {}
    for group in ("difficulty","category"):
        table = defaultdict(Counter)
        for p in progress:
            x = table[p[group]]
            x["total"]+=1
            x["manual"]+=p["manual"]
            x["library"]+=p["library"]
            x["verified_local"]+=p["status"]=="VERIFIED_LOCAL"
            x["accepted_boj"]+=0
        by[group]=table
    passed=sum(p["status"]=="VERIFIED_LOCAL" for p in progress)
    scores = []
    for cc in ("gcc","clang"):
        for tag in ("interval","dp"):
            measurements = read(RESULTS/f"ps-{tag}-bench-{cc}.json")
            for variant in ("manual-release","library-release"):
                row = measurements["cases"][-1]["results"][variant]
                scores.append(dict(id=measurements["id"],compiler=cc,variant=variant,time_ratio=row["time_ratio"],
                    memory_ratio=row["memory_ratio"],passed=max(row["time_ratio"],row["memory_ratio"])<=1.2))
    report = dict(version=1,total=len(progress),verified_local=passed,unresolved=len(progress)-passed,
        accepted_boj=0,manual=sum(p["manual"] for p in progress),library=sum(p["library"] for p in progress),
        dual=sum(p["manual"] and p["library"] for p in progress),
        cases_per_compiler=sum(sum(p["cases"].values()) for p in progress),
        regression=dict(passed=passed,total=len(progress)),
        resource_warnings=[p["id"] for p in progress if p["resource_warnings"]],
        remaining_warnings=[p["id"] for p in progress if p["remaining_warnings"]],
        language_blocked=[],library_blocked=[],states=Counter(p["status"] for p in progress),**by)
    alg=algorithm_coverage.summary(algorithm_coverage.load_catalog())
    return dict(version=1,states=STATUSES,problems=progress), dict(**report,algorithms=alg,
        representative_targets=dict(passed=sum(s["passed"] for s in scores),total=len(scores),results=scores))


def render(prog,cov):
    data=read(CORPUS/"manifest.json")
    ps={p["id"]:p for p in data["problems"]}
    out=["# BOJ 실전 검증 320", "",
         "`python tools/boj_progress.py --write`로 갱신한다. 동일 번호의 변형은 한 번만 센다.",
         "난이도는 2026-04-12 [solved.ac 아카이브](https://github.com/Hiyabye/solvedac/tree/4c67dbc6dcec323dd3af0c03d639077aabb66389/data) 기준이다. 조사일은 2026-12-19이다.",
         "번호별 태그·제약·입출력 요약은 [고정 목록](../solutions/manifest.json)에 있다.",
         "`VERIFIED_LOCAL`은 두 도구 모음에서 문제 예제, 독립 정답과의 대조 및 한계 입력의 출력이 일치했다는 뜻이다.",
         "실행 시간과 RSS는 로컬 관측값이다. 아래 경고는 병렬 실행 중 원문 수치를 한 번이라도 넘은 문제다. 공식 채점 결과는 없다.","",
         f"로컬 검증 {cov['verified_local']}/320 · 공식 AC 0 · 직접 {cov['manual']} · 라이브러리 {cov['library']} · 두 방식 {cov['dual']}",
         "", "한도 경고 번호  "+(", ".join(map(str,cov['resource_warnings'])) or "없음"),"",
         "단독 재검사 및 변경본에서 남은 경고  "+(", ".join(map(str,cov["remaining_warnings"])) or "없음"),"",
         "정답 보고서는 [GCC 후속](../benchmarks/results/ps-optimized-gcc.json)과 [Clang 후속](../benchmarks/results/ps-optimized-clang.json)의 4개 문제를 우선한다. [단독 GCC](../benchmarks/results/ps-serial-gcc.json)와 [단독 Clang](../benchmarks/results/ps-serial-clang.json) 기록은 최초 경고의 원인 구분에 사용한다.","",
         "| 난이도 또는 분야 | 전체 | 직접 | 라이브러리 | 로컬 검증 |","|---|---:|---:|---:|---:|"]
    for key in ("difficulty","category"):
        for name,x in cov[key].items():
            out.append(f"| {name} | {x['total']} | {x['manual']} | {x['library']} | {x['verified_local']} |")
    out+=["","## 10문제 단위 검증 기록","",
          "단계별 결과는 각 문제 폴더와 [상태 데이터](../solutions/progress.json), [GCC](../benchmarks/results/ps-all-gcc.json), [Clang](../benchmarks/results/ps-all-clang.json)으로 추적한다."]
    seq=sorted(prog["problems"],key=lambda x: (["Bronze","Silver","Gold","Platinum","Diamond"].index(x["difficulty"]),x["id"]))
    for i in range(0,len(seq),10):
        out+=["",f"### {i+1}–{i+10} · {seq[i]['difficulty']}","","| 문제 | 풀이 | 상태 | 입력 수 |","|---|---|---|---:|"]
        for r in seq[i:i+10]:
            n=r["id"]
            p=ps[n]
            links=" · ".join(f"[{name[:-3]}](../solutions/boj/{n}/{name})" for name in r["files"])
            out.append(f"| [{n} {p['title']}]({p['url']}) | {links} | {r['status']} | {sum(r['cases'].values())} |")
    return "\n".join(out)+"\n"


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    flags=ap.add_mutually_exclusive_group()
    flags.add_argument("--write",action="store_true")
    flags.add_argument("--check",action="store_true")
    args=ap.parse_args()
    prog,cov=generate()
    files={CORPUS/"progress.json":prog,CORPUS/"coverage.json":cov,ROOT/"docs/BOJ_320.md":render(prog,cov)}
    for path,obj in files.items():
        content=obj if isinstance(obj,str) else json.dumps(obj,indent=2,ensure_ascii=False)+"\n"
        if args.write:
            path.write_bytes(content.encode())
        elif args.check and path.read_text(encoding="utf8")!=content:
            raise SystemExit("stale "+path.name)
    print(json.dumps({k:v for k,v in cov.items() if k not in ("category","algorithms")},indent=2))


if __name__=="__main__":
    main()
