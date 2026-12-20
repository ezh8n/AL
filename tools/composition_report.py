#!/usr/bin/env python3
"""Build an offline Korean benchmark dashboard from committed per-process samples."""
from __future__ import annotations

import argparse
import json
import math
import os
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from statistics import median
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
GOAL = 1.20
# dataset -> document, topic, comparison denominator, default ez implementation
GROUPS = {
    "composition": ("COMPOSITION_BENCHMARKS", "함수·타입·생성기", "cpp", "ez"),
    "knapsack-composed": ("KNAPSACK_COMPOSED", "배낭 DP", None, "composed"),
    "aggregation": ("AGGREGATION", "구간 갱신과 합", "cpp_direct", "ez_composed"),
    "adapters": ("ADAPTER_COST", "합성 함수 전개", "cpp", "default"),
    "restore-composed": ("RESTORE_COST", "탐색 경로 복원", "cpp_direct", "ez_scoped"),
}
TASKS = {"composition": "함수 합성", "traits": "트레이트", "commands": "열거형 분기", "generator": "생성기"}
PACK = {"manual": "cpp_down", "library": "cpp_down", "auto": "cpp_down", "reference": "cpp_table",
        "composed": "cpp_prefix", "unsorted": "cpp_unsorted", "cpp_generic": "cpp_prefix"}
LABEL = {
    "ez": "합성", "ez_direct": "직접 구현", "manual": "한 행 직접 구현", "auto": "한 행 자동",
    "library": "한 행 라이브러리", "reference": "전체 표 참조", "composed": "정렬 후 범위 축소",
    "unsorted": "원래 순서로 범위 축소", "ez_composed": "일반 지연 트리", "ez_library": "기존 라이브러리",
    "ez_auto": "자동 전략", "default": "기본 Release", "opt": "함수 전개 · --opt",
    "ez_explicit": "명시적 복원 호출", "ez_scoped": "블록 복원", "ez_opt": "블록 복원 · --opt",
    "cpp_checked": "C++ 산술 검사", "cpp_generic": "C++ 제네릭", "cpp_template": "C++ 템플릿",
    "cpp_scoped": "C++ 블록 복원",
}
NOTES = {
    "composition": "네 계산마다 직접 쓴 수기 C++을 기준으로 삼았다. 직접 작성한 ez와 검사·제네릭을 더한 C++도 별도로 측정했다.",
    "knapsack-composed": "용량 W와 처리 순서를 맞췄다. 한 행 역순은 cpp_down, 전체 표는 cpp_table, 범위 축소는 정렬 여부에 따라 cpp_prefix와 cpp_unsorted를 쓴다.",
    "aggregation": "10999의 구간 덧셈·합을 비교한다. 수기 구현과 일반 지연 트리는 배열 배치와 저장량이 달라서 시간 차이 전부를 추상화의 효과로 볼 수 없다.",
    "adapters": "2i+1을 0까지 2로 나누는 횟수를 더한다. 기본 Release와 ez의 --opt를 구별한다. 두 결과 모두 C++ 컴파일 단계에서 -O2를 적용했다.",
    "restore-composed": "인접 정점을 함께 고르지 않는 재귀 탐색이다. 수기 C++은 원소 두 개를 직접 지운다. 블록 복원 두 모드의 생성 코드는 같아 이 둘의 시간차만으로 최적화 효과를 판단하기 어렵다.",
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def raw_stats(record, warm, trials, use_max):
    """Reconstruct all plotted values, checking medians and peaks in the input."""
    data = record["samples"]
    require(len(data) == warm + trials and trials > 0, "반복 횟수 불일치")
    require(all(len(r) == 4 and all(type(v) is int and v >= 0 for v in r)
                and r[0] and r[3] for r in data), "잘못된 측정 행")
    times, peaks = ([r[i] for r in data[warm:]] for i in (0, 3))
    for field, values in (("wall_ns", times), ("peak_bytes", peaks)):
        mid = median(values)
        mad = median(abs(x - mid) for x in values)
        require(mid == record[field]["median"] and mad == record[field]["mad"],
                f"{field} 중앙값 또는 MAD 불일치")
    require(max(peaks) == record["max_peak_bytes"], "최대 RSS 불일치")
    return median(times), record["wall_ns"]["mad"], max(peaks) if use_max else median(peaks)


def describe(group, case):
    size = f'n={case["n"]:,}'
    if group == "knapsack-composed":
        return size + f' · W={case["capacity"]:,}'
    if group == "restore-composed":
        return size + f' · {case["inputs"]:,}회'
    if group == "aggregation":
        return size + f' · 연산 {case["updates"] + case["queries"]:,}회'
    return size


def decode(group, tool, report):
    _, subject, base, main = GROUPS[group]
    require(report["version"] == 1 and report["quick"] is False and report["correct"] is True,
            "전체 검증을 통과한 v1 자료가 필요합니다")
    require(report["run_columns"] == ["wall_ns", "user_us", "system_us", "peak_bytes"], "지원하지 않는 열")
    require(("clang" if tool == "clang" else "g++") in report["compiler"].lower(), "도구 이름 불일치")
    max_rss = group not in ("composition", "knapsack-composed")
    warm, trials = report["warmups"], report["trials"]
    require((warm, trials) == (2, 12 if max_rss else 10), "예열 또는 반복 횟수 불일치")
    parts = report["workloads"] if group == "composition" else {group: report}
    if group == "composition":
        require(set(parts) == set(TASKS) and not report.get("only"), "일부 작업만 기록됨")
    rows = []
    for task, info in parts.items():
        cases = info["cases"]
        require(len(cases) == 2 and len({describe(group, c) for c in cases}) == 2, "입력 규모 불일치")
        for c in cases:
            require(c["correct"] is True, "정답 대조 실패")
            results = c["results"]
            require(main in results and set(results) == set(info["builds"]), "측정한 빌드 누락")
            require(len(c["schedule"]) == warm + trials and all(sorted(round_) == sorted(results)
                    for round_ in c["schedule"]), "실행 순서 또는 횟수 불일치")
            stats = {k: raw_stats(v, warm, trials, max_rss) for k, v in results.items()}
            denominators = {base} if base else set(PACK.values())
            require(denominators <= stats.keys(), "수기 기준 누락")
            for mode, v in results.items():
                if mode in denominators:
                    continue
                ref = base or PACK[mode]
                require(v.get("baseline", ref) == ref, "기준 구현 불일치")
                t, mad, rss = stats[mode]
                rt, rmad, rrss = stats[ref]
                tr, mr = t / rt, rss / rrss
                for ratio, keys, flags in (
                    (tr, ("time_ratio", "wall_ratio"), ("time_goal_1_2", "time_pass", "wall_pass")),
                    (mr, ("memory_ratio", "max_rss_ratio"), ("memory_goal_1_2", "space_pass", "rss_pass")),
                ):
                    require(any(k in v for k in keys) and any(k in v for k in flags), "비율 또는 목표 판정 누락")
                    require(all(math.isclose(v[k], ratio, rel_tol=1e-12) for k in keys if k in v)
                            and all(v[k] is (ratio <= GOAL) for k in flags if k in v), "비율 또는 목표 판정 불일치")
                rows.append(dict(group=group, task=TASKS.get(task, subject) if group == "composition" else subject,
                                 size=describe(group, c), tool=tool, mode=mode, ref=ref, use_max=max_rss,
                                 role="primary" if main == mode else "cpp" if mode.startswith("cpp_") else "extra",
                                 time=tr, rss=mr, actual=(t, mad, rss), base=(rt, rmad, rrss),
                                 sample=(c.get("input_sha256", c.get("stdin_sha256")),
                                         c.get("output_sha256", c.get("stdout_sha256")))))
    return rows


def read_all():
    rows, sources, errors = [], {}, []
    for group in GROUPS:
        for tool in ("gcc", "clang"):
            path = ROOT / "benchmarks/results" / f"{group}-{tool}.json"
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                parsed = decode(group, tool, data)
                require(all(all(isinstance(d, str) and len(d) == 64 for d in r["sample"]) for r in parsed),
                        "입출력 식별값 누락")
                sources[group, tool] = path, data
                rows.extend(parsed)
            except (OSError, KeyError, TypeError, ValueError, IndexError) as exc:
                reason = "원자료를 읽을 수 없음" if isinstance(exc, OSError) else str(exc)
                errors.append(f"{path.name} · {reason}")
    identities = {}
    for r in rows:
        key = r["group"], r["task"], r["size"], r["mode"]
        require(identities.setdefault(key, r["sample"]) == r["sample"], "두 도구의 입출력 식별값 불일치")
    require(rows, "표시할 원자료가 없습니다")
    return rows, sources, errors


CSS = """
:root{--ink:#122a39;--muted:#4c6270;--line:#d8e2e6;--sea:#006a61;--rust:#ad391f;--paper:#fff;--wash:#edf4f5}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:#f6f8fa;font:16px/1.58 system-ui,'Malgun Gothic',sans-serif;word-break:keep-all}
main{max-width:1230px;margin:auto;padding:32px clamp(14px,3vw,42px) 60px}
h1,h2,h3,p{margin:0 0 .55em}h1{font-size:clamp(29px,4.5vw,48px);line-height:1.2;letter-spacing:-.04em}
h2{font-size:24px;letter-spacing:-.025em}h3{font-size:17px}section{margin-top:32px}
header{background:var(--ink);color:white;border-radius:18px;padding:clamp(20px,3vw,38px)}
header p{max-width:55em;color:#d4e8e9}header small{color:#8fe4cd;letter-spacing:.08em;font-weight:700}
header a{color:#c4f5ea;margin-right:20px}a{color:var(--sea);text-underline-offset:3px}
.cards,.notes{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:15px}
.cards article,.panel,details{padding:18px;border:1px solid var(--line);border-radius:13px;background:var(--paper)}
.cards article strong{display:block;font-size:30px;line-height:1.4;font-variant-numeric:tabular-nums}
small,.muted,.cards span{font-size:14px;color:var(--muted)}.warn{color:var(--rust)}.good{color:var(--sea)}
.notes{grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));margin:0}
.notes p{font-size:15px}.notes a{font-weight:650}
summary{cursor:pointer;font-weight:700}details{margin:12px 0}details[open] summary{margin-bottom:12px}
fieldset{border:0;margin:0;padding:0;display:flex;gap:12px;flex-wrap:wrap;align-items:end}
label{display:grid;gap:4px;color:var(--muted);font-size:14px;flex:1 1 140px}
select,button{min-height:42px;font:inherit;font-size:15px;color:var(--ink);border:1px solid #abbfc5;border-radius:8px;background:white;padding:7px}
button{cursor:pointer;background:var(--ink);color:white;padding-inline:16px;border:0}
:focus-visible{outline:3px solid #e7a43a;outline-offset:2px}
.scroll{overflow:auto;max-height:73vh;border:1px solid var(--line);border-radius:10px;background:white}
table{width:100%;border-collapse:separate;border-spacing:0;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:middle;white-space:nowrap}
thead th{position:sticky;top:0;z-index:1;background:#e6eef1;font-weight:700}
tbody tr:last-child>*{border:0}tbody tr:hover{background:#f3f9f8}
td small,th small{font-weight:400;display:block;color:var(--muted);font-size:12px}
.num{text-align:right}.ratio{min-width:156px;text-align:right;font-weight:700}
.track{position:relative;display:block;height:7px;border-radius:2px;background:#e6eef1;margin-top:5px}
.track i{display:block;height:100%;background:currentColor;border-radius:2px}
.track:after{content:"";position:absolute;top:-2px;bottom:-2px;width:2px;background:var(--ink);left:var(--target)}
#counter{margin:14px 0 10px;font-variant-numeric:tabular-nums}.label{font-size:12px;display:inline-block;border:1px solid var(--line);border-radius:5px;padding:1px 6px;color:var(--muted)}
[hidden],.time .rssCol,.rss .timeCol{display:none!important}
code{font-size:.94em;overflow-wrap:anywhere}footer{color:var(--muted);font-size:14px;margin-top:20px}
@media(max-width:820px){.cards{grid-template-columns:1fr 1fr}.cards article{padding:12px}.cards article strong{font-size:23px}body{font-size:15px}}
@media print{main{padding:0}header{background:white;color:var(--ink);padding:0}header p,header small{color:inherit}nav,fieldset{display:none}.scroll{overflow:visible;max-height:none;border:0}thead th{position:static}th,td{font-size:9px;padding:4px}td small,th small{font-size:8px}.ratio{min-width:74px}.track{display:none}tr,.panel{break-inside:avoid}.notes{display:block}}
"""

JS = """
const el=id=>document.getElementById(id);
const body=el('results'), rows=Array.from(body.rows);
const modes=['tool','metric','group','scope','goal'];
function render(){
  const [tool,metric,group,scope,goal]=modes.map(id=>el(id).value);
  el('table').className=metric;
  let shown=0, misses=0;
  const value=r=>metric==='both'?Math.max(+r.dataset.time,+r.dataset.rss):+r.dataset[metric];
  const sorted=rows.slice().sort((a,b)=>value(b)-value(a));
  for(const row of sorted){
    const d=row.dataset, over=value(row)>1.2;
    const inScope=scope==='all'||(scope==='ez'?d.role!=='cpp':scope===d.role);
    const show=inScope&&(tool==='all'||d.tool===tool)&&(group==='all'||d.group===group)
        &&(goal==='all'||(goal==='miss'&&over)||(goal==='pass'&&!over));
    row.hidden=!show; body.appendChild(row);
    if(show){shown++;if(over)misses++;}
  }
  el('counter').textContent=shown?'표시 '+shown+'건 · 목표 이내 '+(shown-misses)+'건 · 초과 '+misses+'건':'선택한 조건에 해당하는 비교가 없습니다.';
  el('table').hidden=!shown;
}
for(const id of modes)el(id).addEventListener('change',render);
el('clear').addEventListener('click',()=>{for(const id of modes)el(id).selectedIndex=0;render();});
el('filters').hidden=false;
render();
"""


def row_html(r, scale):
    def cells(metric, field, unit, stats):
        ratio = r[metric]
        value, base = r["actual"], r["base"]
        status = "초과" if ratio > GOAL else "이내"
        color = "warn" if ratio > GOAL else "good"
        col = metric + "Col"
        result = []
        for s in (value, base):
            note = f"MAD {s[1]/unit:.3f}" if metric == "time" else stats
            result.append(f'<td class="num {col}">{s[field]/unit:,.3f}<small>{note}</small></td>')
        result.append(f'<td class="ratio {col} {color}">{ratio:.3f}× · {status}'
                      f'<span class="track" aria-hidden="true"><i style="width:{100*ratio/scale:.3f}%"></i></span></td>')
        return "".join(result)

    title = {"primary": "대표 ez", "extra": "추가 ez", "cpp": "C++ 대조"}[r["role"]]
    tag = "GCC" if r["tool"] == "gcc" else "Clang"
    data = " ".join(f'data-{key}="{r[key]}"' for key in ("tool", "group", "role", "time", "rss"))
    return (f'<tr {data}><th scope="row">{r["task"]}<small>{r["size"]} · {tag}</small></th>'
            f'<td>{LABEL[r["mode"]]} <span class="label">{title}</span>'
            f'<small>{escape(r["mode"])} / {escape(r["ref"])}</small></td>'
            + cells("time", 0, 1e6, "") + cells("rss", 2, 2**20, "최댓값" if r["use_max"] else "중앙값")
            + '</tr>')


def selector(key, text, choices):
    opts = "".join(f'<option value="{v}">{escape(label)}</option>' for v, label in choices)
    return f'<label>{text}<select id="{key}">{opts}</select></label>'


def render(out, rows, sources, errors):
    def link(path, label):
        if not path.is_file():
            return f'{escape(label)} (파일 없음)'
        try:
            relative = Path(os.path.relpath(path, out.parent)).as_posix()
        except ValueError:  # different Windows drives
            return f'<code>{escape(path.relative_to(ROOT).as_posix())}</code>'
        return f'<a href="{quote(relative)}">{escape(label)}</a>'

    def ez_pass(items):
        return sum(max(r["time"], r["rss"]) <= GOAL for r in items)

    def card(label, result, note):
        return f'<article><span>{label}</span><strong>{result}</strong><small>{note}</small></article>'

    def bullets(items):
        if not items:
            return "<p>목표를 넘긴 비교가 없습니다.</p>"
        def description(r):
            tool = "GCC" if r["tool"] == "gcc" else "Clang"
            miss = " · ".join(f'{label} {r[key]:.3f}×' for key, label in (("time", "시간"), ("rss", "RSS"))
                              if r[key] > GOAL)
            return (f'<li><b>{r["task"]}</b> · {tool} · {r["size"]} · {LABEL[r["mode"]]} '
                    f'<span class="warn">{miss}</span> <small>({r["mode"]} / {r["ref"]})</small></li>')
        return '<ul>' + ''.join(map(description, items)) + '</ul>'

    primary = [r for r in rows if r["role"] == "primary"]
    ez = [r for r in rows if r["role"] != "cpp"]
    controls = [r for r in rows if r["role"] == "cpp"]
    over = [r for r in rows if max(r["time"], r["rss"]) > GOAL]
    scale = max(1.5, math.ceil(2 * max(max(r["time"], r["rss"]) for r in rows)) / 2)
    failures = {}
    for role, label in (("primary", "대표 ez"), ("extra", "추가 ez"), ("cpp", "C++ 대조군")):
        miss = [r for r in over if r["role"] == role]
        opened = " open" if role == "primary" else ""
        failures[role] = (f'<details{opened}><summary>{label} · 목표 초과 {len(miss)}건</summary>'
                          f'{bullets(miss)}</details>')

    summaries = [
        card("대표 ez · 두 목표 충족", f'{ez_pass(primary)} / {len(primary)}', '작업별 기본 합성 구현'),
        card("전체 ez · 두 목표 충족", f'{ez_pass(ez)} / {len(ez)}', '대표 구현과 추가 변형 포함'),
        card("전체 ez · 시간 초과", f'{sum(r["time"] > GOAL for r in ez)}건', '수기 C++ 시간의 1.20배 초과'),
        card("전체 ez · RSS 초과", f'{sum(r["rss"] > GOAL for r in ez)}건', '수기 C++ RSS의 1.20배 초과'),
    ]
    filters = [
        selector("tool", "컴파일러", (("all", "두 도구"), ("gcc", "GCC"), ("clang", "Clang"))),
        selector("metric", "측정 지표", (("both", "시간과 RSS"), ("time", "실행 시간"), ("rss", "최대 RSS"))),
        selector("group", "실험", [("all", "전체 실험")] + [(g, desc[1]) for g, desc in GROUPS.items()]),
        selector("scope", "구현 범위", (("ez", "전체 ez"), ("primary", "대표 ez"), ("extra", "추가 ez"),
                                      ("cpp", "C++ 대조군"), ("all", "모든 구현"))),
        selector("goal", "판정", (("all", "모든 판정"), ("miss", "목표 초과만"), ("pass", "목표 이내만"))),
    ]
    notes = []
    for g, (doc, topic, _, mode) in GROUPS.items():
        links = []
        for tool in ("gcc", "clang"):
            if (g, tool) in sources:
                path, data = sources[g, tool]
                name = "GCC" if tool == "gcc" else "Clang"
                links.append(link(path, name + " JSON"))
        subset = [r for r in primary if r["group"] == g]
        hashes = sorted({sources[g, t][1]["ezc_sha256"][:12] for t in ("gcc", "clang") if (g, t) in sources})
        notes.append(f'<article class="panel"><h3>{link(ROOT / "docs" / (doc + ".md"), topic)}</h3>'
                     f'<p>{NOTES[g]}</p><p class="muted">대표 구현 <code>{mode}</code> · '
                     f'두 목표 충족 {ez_pass(subset)} / {len(subset)}</p>'
                     f'<small>ezc SHA-256 앞 12자리 <code>{escape(", ".join(hashes))}</code></small>'
                     f'<div>{" · ".join(links)}</div></article>')

    warning = ""
    if errors:
        warning = ('<section class="panel warn"><h2>부분 집계</h2><p>다음 파일은 비교에서 제외했습니다.</p><ul>'
                   + "".join(f'<li>{escape(e)}</li>' for e in errors) + '</ul></section>')
    compiler_names = sorted({escape(x["compiler"]) for _, x in sources.values()})
    cpus = sorted({escape(x["cpu"]) for _, x in sources.values()})
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>ez 알고리즘 합성 성능 보고서</title><style>{CSS}</style></head>
<body><main style="--target:{100*GOAL/scale:.6f}%">
<header><small>ez &nbsp; / &nbsp; C++20 &nbsp; · &nbsp; 성능 측정</small>
<h1>알고리즘 합성의 실행 비용</h1>
<p>같은 입력을 처리한 수기 C++20 구현과 ez 프로그램을 비교했다. 실행 시간과 최대 RSS가 각각 수기 구현의
<strong>1.20배 이내</strong>이면 두 목표를 충족한다. 한 건은 한 도구·입력 규모·구현의 반복 측정 결과다.</p>
<nav><a href="#exceptions">목표 초과</a><a href="#comparisons">측정값 탐색</a><a href="#methods">측정 기준</a><a href="#records">문서와 원자료</a></nav>
</header>{warning}
<div class="cards">{''.join(summaries)}</div>
<section id="exceptions"><h2>어떤 경우에 목표를 넘겼나</h2>
<p>대표 구현은 기본 설정에서 각 실험이 다루는 조합을 사용한 ez 코드다. 같은 작업의 직접 구현과 최적화 변형도 모두 포함한 집계를 따로 표시한다.
수기 기준을 제외한 C++ 대조군 {len(controls)}건은 ez 통계에서 제외했다. 아래 목록과 위 요약은 필터를 바꿔도 유지된다.</p>
{''.join(failures.values())}</section>
<section id="comparisons"><h2>측정값 탐색</h2>
<p>비율은 <b>대상 ÷ 수기 C++</b>이다. 낮을수록 작다. 막대는 0부터 {scale:.2f}배까지 같은 눈금을 쓰고 세로선은 1.20배다.
두 지표를 함께 선택하면 더 높은 비율 순으로 정렬하며, 하나만 초과해도 초과로 표시한다.</p>
<fieldset id="filters" hidden>{''.join(filters)}<button id="clear" type="button">초기화</button></fieldset>
<noscript>필터는 자바스크립트를 사용한다. 아래 표는 C++ 대조군을 포함한 모든 결과다.</noscript>
<div id="counter" aria-live="polite">비교 {len(rows)}건</div>
<div class="scroll" tabindex="0" role="region" aria-label="도구별 비교 표, 좌우로 이동 가능">
<table id="table" aria-label="실행 시간과 최대 RSS"><thead><tr>
<th scope="col">작업 · 입력 · 도구</th><th scope="col">대상 / 기준 구현</th>
<th class="num timeCol" scope="col">대상 ms</th><th class="num timeCol" scope="col">수기 ms</th>
<th class="num timeCol" scope="col">시간 비율</th><th class="num rssCol" scope="col">대상 MiB</th>
<th class="num rssCol" scope="col">수기 MiB</th><th class="num rssCol" scope="col">RSS 비율</th>
</tr></thead><tbody id="results">
{''.join(row_html(r, scale) for r in sorted(rows, key=lambda r: -max(r["time"], r["rss"])))}
</tbody></table></div></section>
<section id="methods"><h2>수치를 읽는 방법</h2>
<div class="notes"><article class="panel"><h3>실행 시간</h3>
<p>프로세스 시작·입출력·종료를 포함한 벽시계 시간의 중앙값이다. 빌드는 제외했다. MAD는 각 실행 시간이 중앙값에서 떨어진 절댓값의 중앙값이다. 단위는 모두 ms다.</p>
<p>같은 도구와 입력에서 구현별 중앙값을 먼저 구한 뒤 나눈다. 판정에는 반올림하기 전 수치를 쓴다.</p></article>
<article class="panel"><h3>최대 RSS</h3>
<p>실행마다 측정한 자식 프로세스의 최대 상주 메모리다. 1 MiB는 1,048,576바이트다.
함수·타입·생성기와 배낭 DP는 예열 2회 뒤 10회 중앙값을 쓴다. 나머지 세 실험은 예열 2회 뒤 12회 중 최댓값을 쓴다.</p>
<p>반복을 요약하는 방식이 다르므로 같은 실험 안에서 비교한다. RSS에는 실행 환경이 쓰는 메모리도 포함된다.</p></article>
<article class="panel"><h3>환경과 한계</h3>
<p>WSL2 Linux · {", ".join(cpus)} · C++20 <code>-O2</code>. 실험마다 ezc 개발 빌드와 실행 시점이 다르다. 짧은 실행은 프로세스 시작과 동시 부하에 민감하다.</p>
<p>한두 번의 시간차로 일반적인 성능을 추론하기 어렵다. 목표를 넘긴 행도 출력 검증을 통과했다. 온라인 채점이나 문제의 시간 제한을 판정한 결과는 아니다.</p></article></div>
<p class="muted">{" · ".join(compiler_names)}</p></section>
<section id="records"><h2>실험별 문서와 원자료</h2>
<p>JSON {len(sources)}개에서 예열을 제외하고 실행별 기록으로 통계와 판정을 다시 계산했다. 각 제목은 방법과 분석을, 도구 이름은 원자료를 연다.</p>
<div class="notes">{''.join(notes)}</div></section>
<footer>표와 필터는 이 파일 하나로 오프라인에서 동작한다. 문서와 JSON은 저장소를 기준으로 만든 상대 링크이므로 이 파일만 옮기면 열리지 않을 수 있다.
재생성 도구 &nbsp; <code>python3 tools/composition_report.py --out ../ez-composition/composition.html</code></footer>
</main><script>{JS}</script></body></html>
"""


class CheckHTML(HTMLParser):
    """Check local navigation, row completeness and that there are no external assets."""
    def __init__(self):
        super().__init__()
        self.ids, self.refs, self.rows = set(), [], []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        require("src" not in attr and tag not in ("link", "iframe", "object"), "외부 리소스")
        if "id" in attr:
            require(attr["id"] not in self.ids, "중복 ID")
            self.ids.add(attr["id"])
        if tag == "a":
            href = attr["href"]
            require(":" not in href and not href.startswith("/"), "외부 경로")
            if href.startswith("#"):
                self.refs.append(href[1:])
        if tag == "tr" and "data-role" in attr:
            self.rows.append((attr["data-role"], float(attr["data-time"]), float(attr["data-rss"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, metavar="HTML")
    out = parser.parse_args().out.resolve()
    require(out.suffix.lower() in (".html", ".htm"), "--out은 HTML 파일이어야 합니다")
    rows, sources, errors = read_all()
    page = render(out, rows, sources, errors)
    check = CheckHTML()
    check.feed(page)
    check.close()
    expected = sorted((r["role"], r["time"], r["rss"]) for r in rows)
    require(sorted(check.rows) == expected and set(check.refs) <= check.ids, "생성한 표 또는 내부 링크 오류")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8", newline="\n")
    print(f"{len(sources)} source files, {len(rows)} comparisons, {len(errors)} excluded")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
