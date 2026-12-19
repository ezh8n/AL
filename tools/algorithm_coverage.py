"""Validate source and local-run evidence, then render three Korean reference tables."""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from functools import lru_cache
from graphlib import TopologicalSorter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "stdlib/catalog.json"
# First page for each heading. Only the identifiers, never the PDF, are needed in CI.
HEADINGS = """
template 0.1 0.2 0.3 0.4 0.5 1.0 1.1 1.2 1.2.1 1.2.2 1.2.3
1.2.4 1.2.5 1.3 1.3.1 1.3.2 1.3.3 1.4 1.4.1 1.5 1.5.1 1.5.2 1.6 1.7
1.7.1 1.7.2 1.8 1.8.1 2A.1 2A.2 2A.3 2A.4 2A.5
2A.6 2A.6.1 2A.7 2A.7.1 2A.8 2B.1 2B.2 2B.3 2B.4 2B.5 2B.6 2B.7 2B.8
2B.9 3.1 3.1.1 3.2 3.3 3.3.1
3.4 3.4.1 3.4.2 3.4.3
3.4.4 3.4.5 3.5
3.5.1 3.5.2
3.6 3.7 3.7.1 3.8 3.9 4.1
4.2 4.2.1 4.3 4.3.1 4.3.2 4.4 4.5 4.5.1 4.6
4.6.1 4.7 4.8 4.8.1 4.9 4.9.1
4.9.2 4.9.3 4.9.4 5.1 5.1.1 5.1.2 5.1.3 5.2 5.3 5.4
5.5 5.6 5.6.1 5.7 6.1 6.2 6.3 6.4 6.5
6.6 6.7 6.8 7.1 7.2 7.2.1 7.2.2 7.3 7.4 7.5
7.6 7.6.1 7.6.2 7.7
""".strip().splitlines()
FIRST = {s: p for p, line in enumerate(HEADINGS, 1) for s in line.split()}
CONTINUES = set("1.2.3 1.7 2A.5 2B.8 3.3.1 3.4.3 3.5 3.5.2 4.1 4.6 4.9.1 5.4 6.5 7.5".split())
KINDS = {"ez": "ez 모듈", "intrinsic": "내장", "strategy": "DP 전략"}
STAGES = ("NOT_STARTED", "DESIGNED", "PARTIAL", "IMPLEMENTED", "TESTED", "VERIFIED")
M14 = ("benchmarks/results/m14-gcc.json", "benchmarks/results/m14-clang.json")
APPLICATIONS = ("benchmarks/results/m14-applications-gcc.json", "benchmarks/results/m14-applications-clang.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, f"duplicate key: {key}")
        result[key] = value
    return result


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def valid_hashes(*hashes):
    return all(isinstance(h, str) and re.fullmatch("[a-f0-9]{64}", h) for h in hashes)


def check_header(data, compiler, filename):
    label = data["compiler"].lower()
    require(data["version"] == 1 and type(data["seed"]) is int
            and ("clang" in label if compiler == "clang" else
                 "clang" not in label and ("g++" in label or "gcc" in label))
            and data["launcher_sha256"] == digest("benchmarks/measure.cpp")
            and valid_hashes(data["ezc_sha256"]), f"{filename}: wrong build metadata")


def imports(source):
    modules = {}

    def walk(text):
        for name in re.findall(r"(?m)^(?:from|import) ez\.([a-z]+)", text):
            if name not in modules:
                path = f"stdlib/{name}.ez"
                evidence(name, path, pure=True)
                modules[name] = digest(path)
                walk((ROOT / path).read_text(encoding="utf8"))
    walk(source)
    return modules


def calls(source, module, names):
    text = re.sub(r"(?m)#.*$", "", source)
    return (re.search(rf"(?m)^(?:from|import) {re.escape(module)}\b", text)
            and any(re.search(rf"\b{f}(?:\[\w+\])?\(", text) for f in names))


@lru_cache(maxsize=None)
def native_batch(group):
    """Validate the input, both profiles and all local source dependencies."""
    require(re.fullmatch("[a-z]+", group), group)
    example = f"examples/m14/{group}.ez"
    oracle = f"tests/m14/{group}.py"
    evidence(group, example, pure=True)
    evidence(group, oracle)
    source = (ROOT / example).read_text(encoding="utf8")
    modules = imports(source)
    paired = []
    for compiler,path in zip(("gcc", "clang"), M14):
        data = json.loads((ROOT / path).read_text(encoding="utf8"), object_pairs_hook=pairs)
        check_header(data, compiler, path)
        require(data["harness_sha256"] == digest("tests/test_m14.py"), path)
        row = data["groups"][group]
        require(row["modules"] == modules and row["oracle_sha256"] == digest(oracle)
                and row["example_sha256"] == digest(example), f"{path}: stale {group} inputs")
        counts = row["cases"]
        require(set(counts) == {"random","boundary","exhaustive"}
                and all(type(n) is int and n >= 0 for n in counts.values())
                and min(counts["random"], counts["boundary"]) > 0, f"{path}: tests {group}")
        profiles = row["profiles"]
        require(set(profiles) == {"debug", "release"} and
                all(p["wall_ns"] > 0 and p["peak_bytes"] > 0 and p["build_ns"] > 0
                    and valid_hashes(row["input_sha256"],p["cpp_sha256"],p["stdout_sha256"])
                    for p in profiles.values()) and
                profiles["debug"]["stdout_sha256"] == profiles["release"]["stdout_sha256"],
                f"{path}: profiles {group}")
        paired.append((data["ezc_sha256"], data["seed"], counts, row["input_sha256"], profiles["release"]["stdout_sha256"],
                       profiles["release"]["cpp_sha256"], profiles["debug"]["cpp_sha256"]))
    require(paired[0] == paired[1], f"{group}: inconsistent GCC and Clang batches")
    return source


def measured_problem(entry):
    """Count only an application of this library, never a manual solution."""
    example = entry["library"]["example"]
    if not example or not example.startswith("solutions/boj/"):
        return False
    pid = int(example.split("/")[2])
    paired = []
    for path in entry["runs"][example]:
        row = report(path)[pid]
        if not all(row["cases"].get(kind) for kind in ("sample","random","limit")):
            return False
        if not any(r["kind"] == "limit" and r["wall_ns"] > 0 and r["peak_bytes"] > 0
                   for r in row.get("resources", {}).get(Path(example).name, [])):
            return False
        variant = next(v for v in row["variants"] if v["file"] == Path(example).name)
        paired.append((row["cases"],row["corpus_sha256"],variant["cpp_sha256"]))
    require(paired[0] == paired[1], f"{example}: paired evidence mismatch")
    return True


def application(entry, advertised):
    """Additional applications stay outside the fixed set of 320 problems."""
    item = entry["application"]
    pid = item["id"]
    path = f"solutions/extra/{pid}/library.ez"
    require(type(pid) is int and pid > 0 and item["source"] == path, path)
    evidence(entry["id"], path, pure=True)
    code = (ROOT/path).read_text(encoding="utf8")
    require(calls(code, entry["module"], advertised), f"{path}: missing public call")
    modules = imports(code)
    paired = []
    for cc, filename in zip(("gcc","clang"),APPLICATIONS):
        data = json.loads((ROOT/filename).read_bytes(), object_pairs_hook=pairs)
        check_header(data, cc, filename)
        require(data["correct"] is True and data["accepted_boj"] is False
                and data["script_sha256"] == digest("tests/test_m14_applications.py")
                and data["helpers_sha256"] == digest("tests/test_m14.py"), filename)
        row = pairs((r["id"],r) for r in data["results"])[pid]
        require(row["source"] == path and row["source_url"] == f"https://acmicpc.net/problem/{pid}"
                and row["source_sha256"] == digest(path) and row["modules"] == modules
                and valid_hashes(row["corpus_sha256"]), f"stale {path}")
        require(set(row["cases"]) == {"sample","boundary","random","limit"}
                and all(type(n) is int and n > 0 for n in row["cases"].values()), path)
        hashes = []
        for name in ("debug","release"):
            profile = row["profiles"][name]
            limits = profile["limit"]
            repeats = 3 if name == "release" else 1
            require(profile["correct"] is True and len(limits) == repeats*row["cases"]["limit"]
                    and profile["flags"] == ["-std=c++20", "-O2" if name == "release" else "-O0"]
                    and valid_hashes(profile["cpp_sha256"],profile["binary_sha256"])
                    and profile["build_ns"] > 0
                    and all(t["wall_ns"] > 0 and t["peak_bytes"] > 0
                            and valid_hashes(t["stdin_sha256"],t["stdout_sha256"]) for t in limits)
                    and profile["median_wall_ns"] == median(t["wall_ns"] for t in limits)
                    and profile["peak_bytes"] == max(t["peak_bytes"] for t in limits), path)
            samples = [(t["stdin_sha256"],t["stdout_sha256"]) for t in limits]
            require(all(samples[i::repeats] == samples[::repeats] for i in range(repeats)),
                    f"{path}: repetitions ran different limits")
            hashes.append((profile["cpp_sha256"],samples[::repeats]))
        require(hashes[0][1] == hashes[1][1], f"{path}: profiles ran different limits")
        paired.append((data["ezc_sha256"],data["seed"],row["cases"],row["corpus_sha256"],hashes))
    require(paired[0] == paired[1], f"{path}: application runs disagree")


def scope_stage(entry):
    key = entry["id"]
    lib = entry["library"]
    if entry.get("reference_only"):
        require(not (lib or entry["manual"] or entry.get("batch")), f"{key}: reference only")
        return "NOT_STARTED"
    if not lib or lib["kind"] != "ez" or (lib["partial"] and not entry.get("batch")):
        require("batch" not in entry, f"{key}: incomplete implementation")
        return "PARTIAL" if lib or entry["manual"] else "DESIGNED"
    source = (ROOT / lib["source"]).read_text(encoding="utf8")
    names = set(re.findall(r"(?m)^fn ([a-z][a-z0-9_]*)[<(]", source))
    advertised = names.intersection(re.findall(r"[A-Za-z_0-9]+", lib["api"]))
    require(advertised, f"{key}: missing public implementation")
    if not entry.get("batch"):
        return "IMPLEMENTED"
    group = entry["batch"]
    usage = native_batch(group)
    require(entry["module"] == "ez." + Path(lib["source"]).stem and calls(usage,entry["module"],advertised),
            f"{key}: no call in {group}")
    if entry.get("application"):
        application(entry, advertised)
        return "VERIFIED"
    if measured_problem(entry):
        app = (ROOT / lib["example"]).read_text(encoding="utf8")
        require(calls(app,entry["module"],advertised),
                f"{key}: not used by {lib['example']}")
        return "VERIFIED"
    return "TESTED"


def stage(entry):
    result = scope_stage(entry)
    if entry.get("batch") and entry["library"]["partial"]:
        require(entry.get("remaining") and entry.get("scope_status") == result,
                f"{entry['id']}: missing partial scope or expected {result}")
        return "PARTIAL"
    require("scope_status" not in entry and "remaining" not in entry, f"{entry['id']}: unexpected partial scope")
    return result


def evidence(name, source, pure=False):
    require(isinstance(source, str) and re.fullmatch(r"[A-Za-z0-9_./-]+", source), name)
    path = (ROOT / source).resolve()
    require(path.is_relative_to(ROOT) and path.is_file() and path.stat().st_size
            and path.relative_to(ROOT).as_posix() == source, f"{name}: invalid evidence {source}")
    if pure:
        text = path.read_text(encoding="utf8")
        require(path.suffix == ".ez" and not re.search(
            r"(?m)^\s*(?:(?:extern\s+)?cpp\b|(?:from|import)\s+(?!ez\.[a-z]+\b))", text),
                f"{name}: expected pure ez example")


@lru_cache(maxsize=None)
def report(path):
    evidence("local report", path)
    rows = json.loads((ROOT / path).read_text(encoding="utf8"), object_pairs_hook=pairs)["problems"]
    return pairs((row["id"], row) for row in rows)


def check_run(name, source, paths):
    """Accept both ordinary solution reports and the separate interval harness."""
    pid, file = source.split("/")[-2:]
    require(isinstance(paths, list) and len(paths) == 2, f"{name}: expected GCC and Clang")
    raw = (ROOT / source).read_bytes()
    hashes = {hashlib.sha256(b).hexdigest() for b in (raw, raw.replace(b"\r\n", b"\n"))}
    for compiler, path in zip(("gcc", "clang"), paths):
        require(path.endswith("-" + compiler + ".json"), f"{name}: wrong report {path}")
        row = report(path)[int(pid)]
        require(row["status"] == "VERIFIED_LOCAL" and not row["accepted_boj"]
                and sum(row["cases"].values()) > 0, f"{name}: local results missing {path}")
        variants = row["variants"]
        if file in variants:
            # The six interval tasks keep per-profile hashes outside variants.
            release = Path(file).stem + "-release"
            require(row["correct"] and row["executions"][release] > 0, f"{name}: {release}")
            digest = row["builds"][release]["source_sha256"]
        else:
            digest = next((v["source_sha256"] for v in variants
                           if isinstance(v, dict) and v["file"] == file), None)
        require(digest in hashes, f"{name}: missing or stale {source} in {path}")


def load_catalog(path=DEFAULT):
    native_batch.cache_clear()
    report.cache_clear()
    data = json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=pairs)
    require(data["version"] == 2 and data["pages"] == len(HEADINGS), "catalog version or page count")
    modules = {"ez." + path.stem for path in (ROOT/"stdlib").glob("*.ez")}
    require(set(data["modules"]) == set(data["roadmap"]) == modules, "uncatalogued module")
    groups = {p.stem for p in (ROOT/"tests/m14").glob("*.py")}
    applications = {a["application"]["id"] for a in data["algorithms"] if a.get("application")}
    for filename in APPLICATIONS:
        results = json.loads((ROOT/filename).read_bytes(), object_pairs_hook=pairs)["results"]
        require(set(pairs((r["id"],r) for r in results)) == applications, f"{filename}: stale applications")
    for p in M14:
        measured = json.loads((ROOT/p).read_bytes(), object_pairs_hook=pairs)["groups"]
        require(set(measured) == groups, f"{p}: stale test groups")
    for name in groups:
        native_batch(name)
    manifest = json.loads((ROOT / "solutions/manifest.json").read_text(encoding="utf8"))
    selected = {p["id"] for p in manifest["problems"]}
    graph, pages = {}, set()
    for a in data["algorithms"]:
        key, section, pp = a["id"], a["teamnote"], a["pages"]
        require(re.fullmatch("[a-z][a-z_0-9]*", key) and key not in graph, f"invalid or duplicate {key}")
        require(a["module"] in data["modules"], f"{key}: module")
        for field in ("name", "time", "space", "principle", "conditions"):
            require(isinstance(a[field], str) and a[field].strip(), f"{key}: {field}")
        for field in ("requires", "dependencies", "pages", "boj"):
            seq = a[field]
            require(isinstance(seq, list) and len(seq) == len(set(seq)), f"{key}: {field}")
        require(a["requires"] and all(isinstance(r, str) and r for r in a["requires"]), key)
        require(all(type(i) is int and i > 0 for i in a["boj"] + pp), key)
        require((section in FIRST and pp) or (section is None and not pp), f"{key}: section")
        pages.update((section, p) for p in pp)
        graph[key] = a["dependencies"]
        if a["manual"] is not None:
            evidence(key, a["manual"], pure=True)
        lib = a["library"]
        examples = {a["manual"]} - {None}
        for implementation in (lib, a.get("previous_api")):
            if implementation is None:
                continue
            require(implementation["kind"] in KINDS and implementation["api"]
                    and type(implementation["partial"]) is bool, key)
            evidence(key, implementation["source"], implementation["kind"] == "ez")
            if implementation["example"] is not None:
                evidence(key, implementation["example"], pure=True)
                examples.add(implementation["example"])
        runs = a.get("runs", {})
        for source in examples:
            if source.startswith("solutions/boj/"):
                pid = int(source.split("/")[2])
                require(pid in selected and pid in a["boj"], f"{key}: unrelated BOJ id {pid}")
                require(source in runs, f"{key}: missing example run for {source}")
        for source, paths in runs.items():
            require(source in examples and source.startswith("solutions/boj/"),
                    f"{key}: unexpected report for {source}")
            check_run(key, source, paths)
        for field in ("verification", "benchmark"):
            proof = a[field]
            if proof is not None:
                require((a["manual"] or lib) and proof["result"], f"{key}: {field}")
                evidence(key, proof["source"])
        require(not a["benchmark"] or a["verification"] or runs, f"{key}: benchmark without check")
        expected_stage = stage(a)
        require(a["status"] == expected_stage, f"{key}: expected {expected_stage}")
    require(sum(a["teamnote"] is not None for a in data["algorithms"]) == 139, "team note count")
    expected = set(FIRST.items()) | {(s, FIRST[s] + 1) for s in CONTINUES}
    require(pages == expected, f"wrong section pages: {pages ^ expected}")
    for key, dependencies in graph.items():
        require(not set(dependencies).difference(graph), f"{key}: unknown dependency")
    list(TopologicalSorter(graph).static_order())  # raises CycleError with the offending path
    goals = [key for group in data["manual_targets"] for key in group.split("/")]
    require(len(set(goals)) == len(goals) and set(goals) <= graph.keys(), "manual targets")
    for entry in data["algorithms"]:
        if entry["id"] in goals and entry["manual"]:
            require(entry.get("variant") and (entry.get("runs") or entry["verification"]),
                    f"{entry['id']}: missing variant or evidence")
    return data


def totals(items):
    libraries = [a["library"] for a in items if a["library"]]
    return dict(total=len(items),
                manual=sum(bool(a["manual"]) for a in items),
                library=sum(not lib["partial"] and lib["kind"] == "ez" for lib in libraries),
                partial=sum(lib["partial"] for lib in libraries),
                strategy=sum(lib["kind"] == "strategy" for lib in libraries),
                tested=sum(a.get("status") in ("TESTED","VERIFIED") for a in items),
                verified=sum(a.get("status") == "VERIFIED" for a in items),
                measured=sum(bool(a["benchmark"] or a.get("batch")) for a in items))


def stages(items):
    counts = Counter(a["status"] for a in items)
    return {status:counts[status] for status in STAGES}


def summary(data):
    all_rows = data["algorithms"]
    note = [a for a in all_rows if a["teamnote"]]
    manual = {a["id"] for a in all_rows if a["manual"]}
    goals = data["manual_targets"]
    return dict(version=data["version"], pages=data["pages"], headings=len(FIRST)-1, total=len(all_rows),
                teamnote=totals(note), all=totals(all_rows),
                stages=dict(teamnote=stages(note), all=stages(all_rows)),
                manual_targets=dict(total=len(goals), completed=sum(
                    bool(manual.intersection(goal.split("/"))) for goal in goals)),
                modules={mod: totals([a for a in all_rows if a["module"] == mod])
                         for mod in data["modules"]})


def table(out, header, rows):
    out.append("| " + " | ".join(header) + " |")
    out.append("|" + "---|" * len(header))
    for row in rows:
        out.append("| " + " | ".join(str(v).replace("|", "∣") for v in row) + " |")
    out.append("")


def link(path, title):
    return f"[{title}](../{path})"


def section(a):
    s = a["teamnote"]
    if not s:
        return "별도"
    return ("기본" if s == "template" else s) + " · " + "–".join(map(str, a["pages"]))


def problem_links(a):
    items = [f"[{n}](https://www.acmicpc.net/problem/{n})" for n in a["boj"]]
    if a.get("application"):
        item = a["application"]
        items.append(link(item["source"], str(item["id"]) + " 추가 풀이"))
    return " ".join(items) or "미정"


def checks(a, manual=False):
    items = []
    for source, pair in a.get("runs", {}).items():
        if manual and source != a["manual"]:
            continue
        label = "/".join(source.split("/")[-2:])
        items.append(label + " " + " · ".join(link(p, c) for p, c in zip(pair, ("GCC", "Clang"))))
    proof = a["verification"]
    if proof and (not manual or not items):
        items.append(link(proof["source"], proof["result"]))
    if a.get("batch") and not manual:
        items.append(link("tests/m14/" + a["batch"] + ".py", "독립 대조"))
    if a.get("application") and not manual:
        item = a["application"]
        items.append(link(item["source"], str(item["id"])) + " " +
                     " · ".join(link(p,c) for p,c in zip(APPLICATIONS,("GCC","Clang"))))
    return "<br>".join(items) or "—"


def coverage(a):
    lib = a["library"]
    manual = link(a["manual"], "직접") if a["manual"] else "—"
    implementation = "—"
    if lib:
        label = ("일부 " if lib["partial"] else "") + KINDS[lib["kind"]]
        implementation = link(lib["source"], label)
        if lib["example"]:
            implementation += " " + link(lib["example"], "예제")
    checked = next(iter(a.get("runs", {}).values()), [])
    proof = a["verification"]
    status = " · ".join(link(p, c) for p, c in zip(checked, ("GCC", "Clang")))
    if not status and proof:
        status = link(proof["source"], "검사")
    if a.get("batch"):
        status = link("tests/m14/" + a["batch"] + ".py", "독립 대조")
    return [manual, implementation, status or "—",
            link(a["benchmark"]["source"], "측정") if a["benchmark"] else
            "[묶음](M14_LIBRARY.md#measurements)" if a.get("batch") else "—"]


def stats(out, series):
    header = ["범위", "항목", "직접", "순수 API", "일부", "전략", "대조", "실전 검증", "측정"]
    table(out, header, ([name] + list(t.values()) for name, t in series))


def heading(title):
    return [f"# {title}", "",
            "[목록 데이터](../stdlib/catalog.json)를 고친 뒤 "
            "`python tools/algorithm_coverage.py --write`로 세 문서를 갱신한다. "
            "`--check`는 문서와 데이터의 차이, 등록한 문제 번호와 로컬 보고서의 소스 해시를 검사한다.", ""]


def render_note(data):
    note = [a for a in data["algorithms"] if a["teamnote"]]
    n = totals(note)
    out = heading("팀 노트 15쪽 대조표")
    out += ["15쪽의 세 단을 순서대로 읽고 굵은 글꼴의 번호 절 115개를 다시 추출해 "
            "시작 쪽과 대조했다. 번호 없는 기본 템플릿은 `template`으로 관리한다. "
            "한 절에 여러 정리나 별도 구현이 있으면 행을 나눴다. 다음 쪽까지 이어지는 항목도 "
            "구현률에서는 한 번만 센다. 페이지별 절 수에는 이어지는 절을 포함한다.", "",
            "참조 자료에는 코드별 저작권자와 재배포를 허가하는 통일된 라이선스를 확인할 근거가 "
            "없었다. 원문·코드·개인 식별 정보는 싣지 않았다. 1.5와 1.5.1은 서지 목록으로만 "
            "남기고 전체 분모에 포함한다. [기능별 원리와 의존성](ALGORITHM_CATALOG.md)과 "
            "[직접 구현 목표](MANUAL_IMPLEMENTATION.md)는 별도 표에서 볼 수 있다.", ""]
    stats(out, [("팀 노트", n)])
    out += ["## 6단계 판정", "",
            "각 행에는 가장 높은 한 단계만 부여한다. 아래 표의 합은 139다. "
            "직접 풀이와 기존 내장 기능은 별도 근거로 보존한다. "
            "지역 실행 결과로 공식 AC나 모든 입력의 정확성을 추정하지 않는다.", ""]
    definitions = (
        "서지 정보만 남겼으며 구현 작업을 시작하지 않았다.",
        "원리와 적용 조건을 정리했지만 실행 가능한 구현이 등록되지 않았다.",
        "문제별 직접 풀이, 내장 기능, 전략 또는 제한된 부분 API까지 있다.",
        "명시한 범위의 순수 ez 공개 함수와 사용 예제가 있다. 새 두 컴파일러 대조는 미등록이다.",
        "공개 함수를 쓰는 경계·난수 입력에 독립 정답이나 증명서를 대조했다. GCC와 Clang에서 Debug·Release가 일치했다.",
        "TESTED 조건과 함께 이 API를 쓴 문제 풀이의 예제·난수·한계 검사가 양쪽에서 성공했다. 한계 실행 시간과 최대 RSS도 기록했다.",
    )
    table(out, ["상태", "항목 수", "기준"], ([s, stages(note)[s], d] for s,d in zip(STAGES,definitions)))
    out += ["순수 API는 IMPLEMENTED 이상, 대조는 TESTED 이상이다. 실전 검증은 VERIFIED다. "
            "측정에는 [여러 함수를 함께 실행한 배치](M14_LIBRARY.md#measurements)가 포함된다. "
            "일부는 API 범위가 제한된 행을 가리킨다. 개별 성능 목표 충족률과 구별한다.", ""]
    out += [f"직접 작성한 예제의 비율은 {n['manual']}/{n['total']} "
            f"({100*n['manual']/n['total']:.1f}%), 범위를 갖춘 순수 ez 라이브러리 항목은 "
            f"{n['library']}/{n['total']} ({100*n['library']/n['total']:.1f}%)다. "
            "기본 연산과 확장 연산을 따로 센다. 조회·점 갱신이 있다고 순위 검색까지 인정하지 않는다.", "",
            "## 페이지별 범위", ""]
    counts = Counter(p for a in note for p in a["pages"])
    overview = []
    for p in range(1, data["pages"] + 1):
        sections = [s for s, page in FIRST.items() if page == p or (s in CONTINUES and page+1 == p)]
        overview.append([p, f"{sections[0]} – {sections[-1]}", len(sections), counts[p]])
    table(out, ["쪽", "포함 절 범위", "절 수", "해당 쪽에 있는 항목 수"], overview)
    out += ["## 구현별 대조", "",
            "직접과 제공 기능은 실제 소스에 연결한다. 일부는 지원 범위가 제한적이다. "
            "전략은 컴파일러가 조건을 검사하는 변환이다. —는 증거를 등록하지 않았다는 뜻이다. "
            "검사 칸은 대표 예제의 로컬 보고서 또는 API 시험을 가리킨다. "
            "직접 구현의 세부 범위와 예제별 근거는 카탈로그에서 확인한다. "
            "BOJ 번호는 응용 후보다. 추가 풀이 링크에는 실제 적용 소스가 있다. "
            "기존 320개 선택 목록과 온라인 정답 판정에 가산하지 않는다.", ""]
    chapters = {"template": "기본 템플릿", "0": "유틸리티", "1": "수학", "2A": "정수 기하",
                "2B": "실수 기하", "3": "자료구조", "4": "그래프와 유량", "5": "트리",
                "6": "동적 계획법과 게임", "7": "문자열"}
    for chapter, name in chapters.items():
        out.extend([f"### {chapter} {name}", ""])
        rows = [a for a in note if a["teamnote"].split(".")[0] == chapter]
        table(out, ["절 · 쪽", "항목", "상태", "모듈", "직접", "제공 기능", "검사", "측정", "BOJ"],
              ([section(a), f"[{a['name']}](ALGORITHM_CATALOG.md#{a['id']})", a["status"], a["module"],
                *coverage(a), problem_links(a)] for a in rows))
    out += ["## 원문을 옮기기 전에 확인할 경계", "",
            "아래는 독립적으로 계산한 작은 사례다. 원문 C++의 실행 결과를 보고한 것은 아니다.", "",
            "- **0.4 입력** · 입력이 공백뿐이면 숫자 변환 전에 EOF에 도달한다. "
            "부호만 있는 마지막 토큰도 숫자 0과 구분해야 한다. 원문에서 공백 탐색이 "
            "실제 길이를 넘지 않는지와 음수 최솟값을 양수로 바꾸는 경로를 확인해야 한다.",
            "- **1.0 정규화** · m=2⁶³−1, a=1이면 답은 1이다. 양의 나머지에 m을 먼저 더하면 "
            "부호 있는 64비트 중간값은 2⁶³이 된다. 음수일 때만 보정한다.",
            "- **2A.1 기하** · 가로와 세로 길이가 각각 2⁶⁴−1이면 외적은 (2⁶⁴−1)²이다. "
            "좌표가 i64라고 해서 모든 외적이 부호 있는 i128에 들어가지는 않는다.",
            "- **2B.1·2B.5 실수** · 0, 0.75ε, 1.5ε를 ε 이내면 같다고 정의하면 앞의 두 쌍만 같다. "
            "이 관계는 추이적이지 않아 정렬된 인접 중복 제거의 동등성 조건을 깨뜨린다.",
            "- **3.4.1 합성** · [2,5)에 +3을 하면 전체 합은 9 증가한다. 대입 4 뒤 +3은 7이고 "
            "반대 순서는 4다. 가산 전용 검사는 대입·아핀 합성을 보장하지 않는다.",
            "- **4.7 무방향 그래프** · 두 정점을 평행 간선 둘로 이으면 어느 한 간선을 지워도 연결된다. "
            "부모로 가는 모든 간선을 무시하면 단절선 오판이 가능하다.",
            "- **6.3 LIS** · [2,2]는 엄격 증가 길이 1, 비감소 길이 2다. "
            "전략의 길이 일치만으로 수열 복원이나 동률 선택을 검증할 수 없다.", ""]
    return "\n".join(out)


def render_catalog(data):
    rows = data["algorithms"]
    result = summary(data)
    out = heading("ez 알고리즘 카탈로그")
    out += ["[팀 노트 15쪽 대조표](TEAMNOTE_COVERAGE.md) · [실제 언어 명세](SPEC.md) · "
            "[직접 구현](MANUAL_IMPLEMENTATION.md) · [자료구조](STDLIB.md) · [그래프](GRAPH_LIBRARY.md) · "
            "[점화식과 전략](DP.md) · [검사 기록](TEST_REPORT.md)", "",
            "## 지원 범위를 읽는 법", "",
            "모듈은 책임을 나눈 설계 단위다. ‘ez 모듈’로 표시된 API에만 해당 import를 사용한다. "
            "‘내장’은 컴파일러가 제공한다. ‘전략’은 명세에 맞는 점화식에서만 선택한다. "
            "순수 API는 공개 ez 모듈에서 구현한 기능을 센다. [6단계 판정](TEAMNOTE_COVERAGE.md#6단계-판정)을 참고한다. "
            "ez.ds의 [사용자 정의 지연 전파](../examples/library/ds/lazy_action.ez)는 병합·적용·합성을 "
            "함수로 받는다. 특정 태그의 법칙을 각 호출자가 검증해야 한다.", "",
            "직접은 알고리즘 본체를 작성한 순수 ez 파일이다. 미등록은 작성 불가를 뜻하지 않는다. "
            "검사는 해당 행의 근거가 있는 경우만, 측정은 기록된 특정 부하만 센다. "
            "같은 항목에 직접·라이브러리·검사·측정이 겹칠 수 있다. 개별 검사나 측정 기록은 모든 "
            "변형의 검증, 성능 목표 달성, 온라인 AC를 보장하지 않는다. "
            "BOJ는 [문제 메타데이터](https://github.com/Hiyabye/solvedac/tree/"
            "4c67dbc6dcec323dd3af0c03d639077aabb66389/data)와 대조한 응용 후보이며 해법은 여러 가지일 수 있다.", ""]
    stats(out, [("전체", result["all"]), ("팀 노트", result["teamnote"]), *result["modules"].items()])
    out += ["## 모듈별 경계와 보완 과제", "",
            "목록은 개별 계약을 정리한 항목을 센다. 아래 추가 API 과제는 계약과 사례를 등록할 때 개별 분모에 넣는다.", ""]
    table(out, ["모듈", "책임", "기존 기능과 후속 점검"],
          ([f"[{k}](#{k.replace('.', '-')})" if result["modules"][k]["total"] else k,
            description, data["roadmap"][k]] for k, description in data["modules"].items()))
    goals = result["manual_targets"]
    out += ["## 직접 구현 우선 항목", "",
            f"순수 ez 예제가 등록된 목표는 {goals['completed']}/{goals['total']}개다. "
            "FFT와 NTT 중 하나를 선택하는 목표는 한 번만 센다. 개별 항목 표에는 둘을 별개로 둔다. "
            "[구현별 범위와 재현법](MANUAL_IMPLEMENTATION.md)도 참조한다.", ""]
    by = {a["id"]: a for a in rows}
    for goal in data["manual_targets"]:
        group = goal.split("/")
        mark = "x" if any(by[k]["manual"] for k in group) else " "
        out.append(f"- [{mark}] " + " 또는 ".join(f"[{by[k]['name']}](#{k})" for k in group))
    out += ["", "## 의존 관계와 비용", "",
            "항목 이름 아래의 선행 링크는 설계에서 재사용할 기법을 가리킨다. "
            "실제 모듈 import나 다른 구현을 강제하지 않는다. 예를 들어 M8 LIS는 lower_bound와 같은 "
            "검색 원리를 쓰지만 해당 ez 모듈을 호출하지 않는다. 순환과 미등록 ID는 생성 전에 거부한다.", "",
            "`python tools/algorithm_coverage.py --dot`은 선행 항목에서 응용으로 향하는 그래프를 표준 출력에 쓴다. "
            "`python tools/algorithm_coverage.py`는 개발용 JSON 통계만 출력하며 빌드나 채점을 실행하지 않는다.", "",
            "시간과 공간은 별도 표시가 없으면 단위 연산 모델의 O 상계다. n,m은 입력 크기 또는 정점·간선 수, "
            "q는 질의·갱신 수, U는 값 범위의 크기, B는 블록 크기, w는 비트 폭, σ는 문자 수, N은 노드·상태 수다. "
            "로그는 최소 한 단위로 읽는다. 큰 정수의 비트 비용, 입력 저장과 출력 자체는 별도다. "
            "‘필요 기능’은 설계 요구다. 예제 없는 문법의 지원을 의미하지 않는다.", "",
            "## 구현과 근거", "",
            "실행 시간 배율은 [측정 조건](BENCHMARKS.md)의 특정 부하에만 해당한다. "
            "M4는 같은 부하에서의 수기 C++과 비교했다. M8은 각각 참조 전개와 선택 전략을 비교했다. "
            "10999는 직접 지연 전파, 라이브러리, 두 Fenwick 응용과 수기 C++을 비교했다.", "",
            "GCC와 Clang 링크는 파일 이름·문제 번호·원본 SHA-256을 대조한 로컬 검사다. "
            "대조는 두 도구의 경계·무작위 검사가 모두 확인된 행을 센다. 예제의 적용 범위와 "
            "표준 모듈의 지원 범위는 다를 수 있다. 등록한 보고서의 컴파일러와 입력에만 적용된다.", ""]
    table(out, ["항목", "직접", "구현·사용 예제", "제공 API", "검사 근거", "측정 근거"],
          ([f"[{a['name']}](#{a['id']})", *coverage(a)[:2], a["library"]["api"] if a["library"] else "—",
            checks(a), link(a["benchmark"]["source"], a["benchmark"]["result"]) if a["benchmark"] else coverage(a)[3]]
           for a in rows if a["library"] or a["manual"]))
    out += ["## 항목별 계약", "",
            "각 행의 입력·출력과 경계가 기본 시험 조건이다. "
            "위 근거 표에 없는 기능은 예제·API·검사·벤치마크를 등록하지 않았다. "
            "‘별도’는 원문 밖에서 추가한 항목이다.", ""]
    for module in data["modules"]:
        members = [a for a in rows if a["module"] == module]
        if not members:
            continue
        out += [f'<a id="{module.replace(".", "-")}"></a>', "", f"### {module}", ""]
        for a in members:
            deps = ", ".join(f"[{by[k]['name']}](#{k})" for k in a["dependencies"]) or "없음"
            out += [f'<a id="{a["id"]}"></a>', "",
                    f"#### {a['name']} · {section(a)}", "",
                    f"{a['principle']} {a['conditions']}", "",
                    f"- 상태 {a['status']}",
                    *([f"- 확인한 범위 {a['scope_status']} · {a['remaining']}"] if a.get("remaining") else []),
                    *([f"- 이전 API {link(a['previous_api']['source'], a['previous_api']['api'])} "
                       f"· {link(a['previous_api']['example'], '예제')}"] if a.get("previous_api") else []),
                    *([f"- 대조 예제 {link('examples/m14/'+a['batch']+'.ez', a['batch'])} "
                       f"· {link('tests/m14/'+a['batch']+'.py', '독립 정답기')}"] if a.get("batch") else []),
                    *([f"직접 구현 범위 · {a['variant']}", ""] if a.get("variant") else []),
                    f"- 시간 {a['time']} · 공간 {a['space']}",
                    f"- 선행 {deps} · 필요 기능 {', '.join(a['requires'])}",
                    f"- BOJ {problem_links(a)} · " + " · ".join(
                        f"{label} {value}" for label, value in
                        zip(("직접 구현", "제공 기능", "검사", "측정"), coverage(a))), ""]
    return "\n".join(out)


def render_manual(data):
    by = {a["id"]: a for a in data["algorithms"]}
    goals = summary(data)["manual_targets"]
    out = heading("순수 ez로 직접 구현하기")
    out += [f"우선 목표 {goals['total']}개 중 {goals['completed']}개에서 핵심 절차를 직접 작성했다. "
            "목표는 FFT와 NTT 중 하나를 허용한다. 이번 예제는 유한체 NTT를 사용한다. "
            "전체 목록의 구현률은 [팀 노트 대조표](TEAMNOTE_COVERAGE.md)에서 별도로 계산한다.", "",
            "행마다 첫 링크는 원리·비용·선행 기능, 두 번째 링크는 실행 가능한 소스다. "
            "저장소의 파일명은 풀이 전체에 적용된다. 1197의 `library.ez`는 정렬만 빌리고 "
            "서로소 집합과 크루스칼을 직접 구현한다. 10999의 `fenwick.ez`는 두 트리의 "
            "결합 공식을 작성한 예제다. 단일 Fenwick의 내부 연산은 16975에서 확인할 수 있다.", "",
            "## 목표별 예제와 검사", "",
            "입출력은 각 문제 형식을 따른다. 문제 번호를 누르면 원문으로 이동한다. "
            "검사는 해당 구현의 로컬 실행 결과다. 온라인 제출과 공식 판정은 수행하지 않았다.", ""]
    rows = []
    for goal in data["manual_targets"]:
        choices = [by[k] for k in goal.split("/")]
        a = next((item for item in choices if item["manual"]), choices[0])
        title = f"[{a['name']}](ALGORITHM_CATALOG.md#{a['id']})"
        source = a["manual"]
        if not source:
            rows.append([title, "—", "—", "—", "—"])
            continue
        pid = int(source.split("/")[2]) if source.startswith("solutions/boj/") else a["boj"][0]
        rows.append([title, link(source, Path(source).name), f"[{pid}](https://www.acmicpc.net/problem/{pid})",
                     a["variant"], checks(a, manual=True)])
    table(out, ["기법", "직접 구현", "문제", "입출력과 적용 조건", "검사 근거"], rows)
    out += ["## 같은 문제에서 표준 API와 비교하기", "",
            "각 행의 두 풀이에는 같은 입력을 넣을 수 있다. "
            "관련 API의 자료 배치와 오류 조건은 [그래프 문서](GRAPH_LIBRARY.md)와 "
            "[카탈로그](ALGORITHM_CATALOG.md)에 정리했다.", ""]
    pairs = []
    for a in data["algorithms"]:
        src, lib = a["manual"], a["library"]
        if not src or not lib or not lib["example"] or not src.startswith("solutions/boj/"):
            continue
        if Path(src).parent == Path(lib["example"]).parent and src != lib["example"]:
            pairs.append([Path(src).parent.name, link(src, a["name"]), link(lib["example"], lib["api"])])
    table(out, ["문제", "직접 구현", "표준 기능을 쓴 풀이"], pairs)
    out += ["다익스트라 예제에서 1→2의 비용은 8이지만 3을 경유하면 3이 된다. "
            "4번 정점으로 가는 길은 없다. 두 실행 모두 `0`, `3`, `2`, `INF`를 한 줄씩 출력한다.", "",
            "```sh", "ezc build solutions/boj/1753/manual.ez --release -o manual",
            "ezc build solutions/boj/1753/library.ez --release -o library",
            "for exe in ./manual ./library; do", "    \"$exe\" <<'INPUT'", "4 3", "1",
            "1 2 8", "1 3 2", "3 2 1", "INPUT", "done", "```", "",
            "## 타잔 SCC 재현", "",
            "2150의 [일반 풀이](../solutions/boj/2150/manual.ez)는 코사라주다. "
            "팀 노트의 타잔 항목은 별도 예제로 검사했다. 두 스택 중 하나는 DFS 경로를, 다른 하나는 "
            "성분이 확정되지 않은 정점을 보관한다. 닫힌 성분에 닿은 간선은 무시한다.", "",
            "Linux에서 GCC와 Clang으로 각각 공식 예제 1건, 경계 1건, 최대 1건, 무작위 64건을 대조했다. "
            "아래 명령은 저장소의 독립 생성기에서 예제를 제외한 66건을 재현한다. "
            "다른 컴파일러로 바꿀 때는 `--cxx` 인수를 변경한다.", "",
            "```sh", "ezc build examples/manual/tarjan.ez --release --cxx g++ -o tarjan",
            "PYTHONPATH=tests/boj python3 -B - <<'PY'", "import random, subprocess",
            "from platinum_a import cases", "for seed in range(64):",
            "    for kind, raw, answer in cases(2150, random.Random(seed)):",
            "        if seed and kind != 'random':", "            continue",
            "        out = subprocess.check_output(['./tarjan'], input=raw, text=True)",
            "        assert out.split() == answer.split(), (seed, kind)", "PY", "```", ""]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate the Markdown reports")
    mode.add_argument("--check", action="store_true", help="fail if a report is stale")
    mode.add_argument("--dot", action="store_true", help="print a Graphviz dependency graph")
    args = parser.parse_args()
    data = load_catalog()
    if args.dot:
        print("digraph ez {")
        for a in data["algorithms"]:
            print(f'  "{a["id"]}";')
            for dep in a["dependencies"]:
                print(f'  "{dep}" -> "{a["id"]}";')
        print("}")
        return
    if args.check or args.write:
        for name, render in [("TEAMNOTE_COVERAGE", render_note), ("ALGORITHM_CATALOG", render_catalog),
                             ("MANUAL_IMPLEMENTATION", render_manual)]:
            path = ROOT / "docs" / (name + ".md")
            output = render(data)
            if args.write:
                path.write_text(output, encoding="utf8", newline="\n")
            else:
                require(path.read_text(encoding="utf8") == output, f"stale {path.name}, run --write")
    print(json.dumps(summary(data), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError) as exc:
        sys.exit(f"algorithm_coverage: {exc}")
