"""Verify BOJ selection offline. Rebuild tier fields from a pinned solved.ac snapshot."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "solutions" / "manifest.json"
REV = "4c67dbc6dcec323dd3af0c03d639077aabb66389"
ZIP_SHA256 = "2979ef63a760aad5057ce00c475dab922d1f788bb1cd23b674241b75d36b517b"
TARGETS = {"Bronze": 50, "Silver": 100, "Gold": 100, "Platinum": 50, "Diamond": 20}
# The roster is locked separately from mutable testing and progress data.
GROUPS = {
    "입출력·구현·시뮬레이션": (30,
        "2557 2739 2438 10871 10818 2562 2753 1330 9498 2741 11021 11022 10807 25304 "
        "2884 2480 2525 10250 10950 10951 10952 15552 2439 2738 2566 5597 10813 10810 "
        "10811 25083"),
    "정렬·탐색·누적합·투 포인터": (25,
        "2752 2750 10817 11659 11650 2751 10814 1181 10816 11651 18870 11660 2559 3273 "
        "1940 2003 1806 2470 2467 10986 1253 7453 2143 1644 1920"),
    "그리디·이분 탐색": (20,
        "11047 11399 1931 2805 1654 2839 1026 2217 13305 1789 1541 2110 2343 2512 1300 "
        "1202 1715 1744 11000 1700"),
    "완전탐색·백트래킹": (20,
        "2798 2231 2309 15649 15650 6603 14888 14889 1182 1018 7568 1436 9663 1759 "
        "2580 15686 14502 1987 1208 1065"),
    "기본 자료구조": (20,
        "3052 1927 11279 10828 10845 1874 1655 10866 10773 2164 9012 4949 11286 2493 "
        "17298 7662 1717 5430 1918 11723"),
    "고급 자료구조·구간 질의": (35,
        "10999 1395 13925 16975 12844 2042 2357 11505 1275 2268 12837 14438 14427 14428 "
        "18436 2243 12899 3653 1517 7578 6549 11003 13537 13547 13548 13546 13538 11658 "
        "16903 14245 16978 17408 17474 17476 17410"),
    "그래프": (35,
        "1753 1197 2252 1260 11404 2606 1012 2178 2667 11724 1697 7562 1926 1389 7569 "
        "7576 2206 13549 10026 1916 1504 1238 11657 1865 11403 11779 1766 1976 1647 "
        "1707 2150 11266 11400 1005 2468"),
    "트리": (25,
        "11725 1991 1068 9934 9372 1967 1167 5639 2263 15681 2533 1949 2213 11437 11438 "
        "1761 13511 14267 13510 13514 13517 13518 17429 5820 14675"),
    "동적 계획법 및 최적화": (35,
        "11053 1149 1003 1463 11726 9095 11727 2579 2156 1932 1912 9461 11052 11054 "
        "10844 2193 12865 9251 9252 2293 2294 1520 1937 2098 11049 11066 12015 14003 "
        "2629 13263 4008 10067 1311 14501 1699"),
    "수학·정수론·조합론": (25,
        "1000 1001 1008 10998 10869 10039 10430 8393 1546 1978 11444 1629 1929 1676 "
        "1010 11401 11689 6064 10830 13977 4149 13926 8464 14854 2588"),
    "문자열": (20,
        "1316 2941 17413 14425 11478 1764 1213 1302 1543 9935 5052 14725 1786 1305 "
        "9250 9248 13275 1701 11656 1120"),
    "계산기하": (15,
        "14681 1085 1002 1004 2477 11758 2166 17386 17387 20149 2162 1708 7420 10254 "
        "2261"),
    "고급 알고리즘 및 복합 문제": (15,
        "2188 11375 6086 17412 11408 1067 17104 11385 10531 11281 13306 16911 1396 "
        "8217 13554"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def roster():
    entries = {}
    for category, (count, numbers) in GROUPS.items():
        ids = list(map(int, numbers.split()))
        require(len(ids) == count, category)
        for number in ids:
            require(number not in entries, f"duplicate {number}")
            entries[number] = category
    require(len(entries) == sum(TARGETS.values()) == 320, "selection count")
    return entries


def rank(level):
    require(type(level) is int and 1 <= level <= 25, f"level {level}")
    i, r = divmod(level - 1, 5)
    group = list(TARGETS)[i]
    return group, group + " " + ["V", "IV", "III", "II", "I"][r]


def regenerate(data, snapshot):
    require(hashlib.sha256(snapshot.read_bytes()).hexdigest() == ZIP_SHA256, "snapshot hash")
    groups = roster()
    with ZipFile(snapshot) as archive:
        for p in data["problems"]:
            n = p["id"]
            record = json.loads(archive.read(f"solvedac-{REV}/data/{n // 1000:02}xxx/{n}.json"))
            require(record["problemId"] == n, f"snapshot ID {n}")
            difficulty, tier = rank(record["level"])
            p.update(title=record["titleKo"], level=record["level"],
                     difficulty=difficulty, tier=tier, category=groups[n],
                     tags=[item["key"] for item in record["tags"]])


def validate(data):
    groups = roster()
    require(data["version"] == 1, "schema")
    require(data["sources"][0]["revision"] == REV, "snapshot revision")
    rows = data["problems"]
    require([p["id"] for p in rows] == sorted(groups), "missing, duplicated or reordered IDs")
    require(Counter(p["difficulty"] for p in rows) == TARGETS, "difficulty totals")
    for p in rows:
        n = p["id"]
        require(groups[n] == p["category"], f"category {n}")
        require(rank(p["level"]) == (p["difficulty"], p["tier"]), f"tier {n}")
        require(p["title"] and p["tags"] and all(p["tags"]), f"title or tags {n}")
        require(p["url"] == f"https://acmicpc.net/problem/{n}", f"URL {n}")
        require(p["time_ms"] > 0 and p["memory_mb"] > 0, f"limits {n}")
        for key in ("input", "output", "constraints"):
            require(p[key] is None or (isinstance(p[key], str) and p[key].strip()), f"{key} {n}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="local pinned solvedac ZIP")
    parser.add_argument("--output", type=Path, help="write rebuilt manifest to a new file")
    args = parser.parse_args()
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.snapshot:
        regenerate(data, args.snapshot)
    elif args.output:
        parser.error("--output requires --snapshot")
    validate(data)
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(data, out, indent=2, ensure_ascii=False)
            out.write("\n")
    elif args.snapshot:
        require(data == json.loads(MANIFEST.read_text(encoding="utf-8")), "snapshot mismatch")
    print("320 unique IDs, 13 categories.", TARGETS)


if __name__ == "__main__":
    main()
