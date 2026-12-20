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


def variant_hashes(row, field):
    if "builds" in row:
        return {name:row["builds"][Path(name).stem+"-release"][field] for name in row["variants"]}
    return {v["file"]:v[field] for v in row["variants"]}


def sources(row):
    return variant_hashes(row, "source_sha256")


def paired_reports(tag):
    reports = {}
    for cc in ("gcc","clang"):
        path = RESULTS/f"ps-{tag}-{cc}.json"
        rows = reports[cc] = {}
        for row in read(path)["problems"]:
            pid = row["id"]
            if pid in rows or row["accepted_boj"]:
                raise ValueError(f"{path.name}: duplicate ID or unverifiable online verdict {pid}")
            rows[pid] = row
    if reports["gcc"].keys() != reports["clang"].keys():
        raise ValueError(f"ps-{tag}: toolchains ran different problems")
    return reports


def paired_evidence():
    original = paired_reports("all")
    latest = {cc:rows.copy() for cc,rows in original.items()}
    rebuilt = set()
    for tag in ("optimized","loop"):
        reruns = paired_reports(tag)
        ids = reruns["gcc"].keys()
        if not ids <= original["gcc"].keys() or (tag == "loop" and 12865 not in ids):
            raise ValueError(f"ps-{tag}: wrong rerun IDs")
        for cc in latest:
            latest[cc].update(reruns[cc])
        rebuilt.update(ids)
    return latest, original, rebuilt


def evidence(compiler):
    # Also used by boj_exports.py to check every current Release export.
    latest, _, _ = paired_evidence()
    return latest[compiler]


def measured_results(tag, cc, records):
    path = RESULTS/f"ps-{tag}-bench-{cc}.json"
    data = read(path)
    pid, maximum = {
        "interval": (10999, dict(n=1000000, changes=10000, queries=10000)),
        "dp": (12865, dict(n=100, capacity=100000)),
    }[tag]
    case = data["cases"][-1]
    if (data["id"] != pid or data["quick"] is not False or not data["correct"] or
            not case["correct"] or any(case[k] != v for k,v in maximum.items())):
        raise ValueError(f"{path.name}: expected a full, correct maximum-size benchmark")
    hashes = variant_hashes(records[pid], "cpp_sha256")
    for stem in ("manual","library"):
        generated = data["builds"][stem+"-release"]["generated"]["sha256"]
        if generated != hashes[stem+".ez"]:
            raise ValueError(f"{path.name}: stale Release benchmark for {stem}.ez")
    return pid, case["results"]


def generate():
    data = read(CORPUS/"manifest.json")
    select_boj.validate(data)
    latest,original,rebuilt = paired_evidence()
    a,b = latest["gcc"],latest["clang"]
    serial = paired_reports("serial")
    if set(a) != {x["id"] for x in data["problems"]} or not serial["gcc"].keys() <= a.keys():
        raise ValueError("wrong set of problem numbers")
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
            current = r if pid in rebuilt else serial[cc].get(pid,r)
            if current is not r and (actual!=sources(current) or current["status"]!="VERIFIED_LOCAL"
                                     or variant_hashes(current,"cpp_sha256")!=variant_hashes(r,"cpp_sha256")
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
            pid,results = measured_results(tag, cc, latest[cc])
            for variant in ("manual-release","library-release"):
                row = results[variant]
                scores.append(dict(id=pid,compiler=cc,variant=variant,time_ratio=row["time_ratio"],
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
    gcc,clang=read(RESULTS/"m18-regression.json")
    win=read(RESULTS/"boj-windows.json")
    for key in ("revision","sources","verified_local","cases","samples","comparison_sha256","checks_sha256"):
        if gcc[key]!=clang[key]:
            raise ValueError(f"M18 reports differ on {key}")
    if not (win["checked"] and not win["accepted_boj"] and win["problems"]==gcc["verified_local"]==len(ps)
            and win["variants"]==gcc["sources"] and win["cases"]["sample"]==gcc["samples"]
            and win["judge_sha256"]==gcc["checks_sha256"]
            and win["total_executions"]==sum(win["executions"].values())):
        raise ValueError("inconsistent cross-platform evidence")
    tree=gcc["revision"].removeprefix("compiler-tree-")
    out=["# BOJ 실전 검증 320", "",
         "## 합성형 풀이와 원본의 구분", "",
         "[대표 25문제](COMPOSITION_CASES.md)는 기존 목록에 속한 19문제와 추가 6문제를 다룬다. "
         "[탐색](TRAVERSAL.md)·[집계](AGGREGATION.md)·[DP](SCHEDULES.md)의 추가 변형과 "
         "[배낭](KNAPSACK_COMPOSED.md)은 solutions/extra에 둔다. 원본 목록의 문제 수와 검사 수를 바꾸지 않는다. "
         "[최신 검사 절차](TEST_REPORT.md)와 아래 초기 기준 기록을 구분한다.", "",
         "## M18 재검사", "",
         f"컴파일러 트리 {tree}에서 [Linux 보고서](../benchmarks/results/m18-regression.json)는 "
         f"GCC와 Clang 각각 {gcc['verified_local']}문제·{gcc['sources']}변형·{gcc['cases']:,}개 입력"
         f"(보관 예제 {gcc['samples']}개 포함)의 로컬 통과를 기록한다. 기준선과 소스, 생성 C++20, 사례 종류별 개수, "
         "입력 지문을 문제별로 대조했다. 빌드와 실행 절차는 [짝 검증기](../tools/m15_regression.py)를 따른다.", "",
         f"[Windows 실행 기록](../benchmarks/results/boj-windows.json)은 동일한 {win['variants']}개 제출본에서 "
         f"별도 PE를 만들고 Windows {win['platform_release']}에서 {sum(win['cases'].values()):,}개 입력, "
         f"변형 포함 {win['total_executions']:,}회 실행했음을 나타낸다. 컴파일은 WSL의 MinGW GCC에서 수행했다. "
         "Windows용 ezc가 내보낸 코드도 줄바꿈을 정규화한 후 동일했다. "
         "[재현 절차](PS_STRATEGIES.md)에서 OS별 표본 범위와 도구 체인을 구별한다. 온라인 제출은 0건이다.", "",
         "## 추가 전략의 집계 기준", "",
         "기존 320문제와 334개 변형을 고정한다. [8개 대표 문제](PS_STRATEGIES.md), [구간 덧셈](RANGE_BENCH.md), "
         "[배낭과 선형 점화식](DP_STRATEGIES.md), [접두 집계](BOJ_35159.md)는 총 12개 대표 문제의 추가 근거다. "
         "새 변형의 입력과 실행 수는 기존 2,507건에 더하지 않는다. 원문과 개인 보관 예제 입력, 자동 제출 없이 로컬 결과만 공개한다.", "",
         "`python tools/boj_progress.py --write`로 갱신한다. 동일 번호의 변형은 한 번만 센다.",
         "[M15 재빌드 대조](../benchmarks/results/m15-regression.json)에서 양쪽 도구별로 334개 풀이와 2,507사례를 검사했다. [35159·10799의 추가 풀이](BOJ_35159.md)는 고정 320문제 수에 합산하지 않는다.",
         "난이도는 2026-04-12 [solved.ac 아카이브](https://github.com/Hiyabye/solvedac/tree/4c67dbc6dcec323dd3af0c03d639077aabb66389/data) 기준이다. 조사일은 2026-12-19이다.",
         "번호별 태그·제약·입출력 요약은 [고정 목록](../solutions/manifest.json)에 있다.",
         "`VERIFIED_LOCAL`은 두 도구 모음에서 문제 예제, 독립 정답과의 대조 및 한계 입력의 출력이 일치했다는 뜻이다.",
         "실행 시간과 RSS는 로컬 관측값이다. 아래 경고는 병렬 실행 중 원문 수치를 한 번이라도 넘은 문제다. 공식 채점 결과는 없다.","",
         f"로컬 검증 {cov['verified_local']}/320 · 공식 AC 0 · 직접 {cov['manual']} · 라이브러리 {cov['library']} · 두 방식 {cov['dual']}",
         "", "한도 경고 번호  "+(", ".join(map(str,cov['resource_warnings'])) or "없음"),"",
         "단독 재검사 및 변경본에서 남은 경고  "+(", ".join(map(str,cov["remaining_warnings"])) or "없음"),"",
         "최초 전수 결과에 [최적화 후 GCC](../benchmarks/results/ps-optimized-gcc.json)와 [Clang](../benchmarks/results/ps-optimized-clang.json), [반복문 변경 후 GCC](../benchmarks/results/ps-loop-gcc.json)와 [Clang](../benchmarks/results/ps-loop-clang.json)을 차례로 반영한다. 같은 번호는 마지막 검증 결과를 사용한다.",
         "[단독 GCC](../benchmarks/results/ps-serial-gcc.json)와 [단독 Clang](../benchmarks/results/ps-serial-clang.json) 기록은 이후에 다시 빌드하지 않은 풀이의 한도 경고를 확인하는 데 사용한다.","",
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
