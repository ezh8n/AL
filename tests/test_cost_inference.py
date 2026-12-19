"""Independent bounds, rejected proofs and measured profile counters for M14."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/cost"
NAMES = ("iterations", "array_allocations", "array_cells")
WITHIN = "PROVEN_WITHIN_BOUND"
LOOSE = "UPPER_BOUND_TOO_LOOSE"


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def oracle(name, n):
    # Literal order matches the three profile v1 counters above.
    if name == "blocked":
        return [n * sum(range(n))], (n * n + n, n, n * n)
    if name == "recursive":
        return [sum(range(n)), n.bit_length()], (n, 0, 0)
    if name == "chain":
        return [sum(range(n + 1))], (0, n, n)
    assert name == "while"
    return [n.bit_length()], (n.bit_length(), 0, 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ezc", type=Path, required=True)
    ap.add_argument("--cxx", default="g++")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    ezc = args.ezc.resolve()
    with tempfile.TemporaryDirectory(prefix="ez costs ") as tmp:
        path = Path(tmp) / "case.ez"
        static_count = 0

        def invoke(*cmd, data=b""):
            r = subprocess.run([ezc, *cmd], input=data, capture_output=True, cwd=tmp, timeout=150)
            assert not r.returncode, (r.returncode, cmd, r.stdout[:900], r.stderr[:900])
            return r.stdout

        def plan(source, *options):
            nonlocal static_count
            static_count += 1
            if isinstance(source, str):
                path.write_bytes((source.strip() + "\n").encode())
                source = path
            q = json.loads(invoke("plan", source, *options, "--json"))
            assert q["version"] == 1
            if q["resources"] is not None:
                model = q["resources"]
                assert model["version"] == 1 and model["scope"] == q["scope"]
                assert model["worst"] == q["time"] and model["extra_space"] == q["extra_space"]
            return q

        def resources(src, time, space=None):
            q = plan(src)
            assert q["time"] == time, (src, q)
            if space:
                assert q["extra_space"] == space, (src, q)
            return q["resources"]

        containers = plan(EX / "containers.ez")
        assert containers["costs"][0]["status"] == "UNKNOWN"
        ops = {r["operation"]: r for r in containers["resources"]["operations"]}
        for k in ("HashSet.insert", "HashSet.contains"):
            assert ops[k]["worst"] == "O(K)" and ops[k]["expected"] == "O(1)" and ops[k]["assumption"]
        assert ops["Vector.push_back"]["worst"] == "O(K)"
        assert ops["Vector.push_back"]["amortized"] == "O(1)"
        assert ops["Vector.push_back"]["expected"] == "UNKNOWN"
        assert plan("read s: string\nprint len(s)")["resources"] is None
        assert plan(ROOT/"examples/algorithm/membership.ez")["costs"][0]["status"] == "UNKNOWN"
        resources(ROOT/"examples/algorithm/range.ez", "UNKNOWN", "UNKNOWN")

        spec = "problem:\n    n: int in 0..=13\n"
        q = resources(spec + """readback = n + 1
if n < 10:
    a: int[n, n] = 0
    print sum(a)
else:
    b: int[readback] = 0
    print sum(b)
""", "O(N^2)", "O(N^2)")
        assert q["array_cells"]["upper"] == q["auxiliary_cells"]["upper"] == 169
        assert q["array_allocations"]["upper"] == 1

        q = resources(spec + """a: int[n] = 0
print sum(x for x in a)
""", "O(N)", "O(N)")
        assert q["iterations"]["upper"] == 13
        q = resources(spec + """fn f(x: int) -> int:
    return x + 1
fn g(n: int) -> int:
    count = 0
    repeat n:
        count += f(n)
    return count
print g(n)
""", "O(N)", "O(1)")
        assert q["calls"]["upper"] == 14 and q["stack_frames"]["upper"] == 2
        q = resources("""read n: int
repeat n:
    print n""", "O(N)", "O(1)")
        assert q["iterations"]["upper"] is None
        q = resources(spec + """i = 1
while i <= n:
    i = i * 2
""", "O(log N)", "O(1)")
        assert q["iterations"]["upper"] == 4
        q = resources(spec + """i = 0
while i < n:
    i += 1
""", "O(N)")
        assert q["iterations"]["upper"] == 13

        for invalid in (
            "i = 0\nwhile i < n:\n    i += 0",
            "i = 1\nwhile i <= n:\n    i = i * 1",
            "i = 0\nwhile i < n:\n    i = i * 2",
            "i = 0\nwhile i < n:\n    if i == 1:\n        continue\n    i += 1",
            "i = 0\nwhile i < n:\n    if i == 2:\n        i = 0\n    i += 1",
            "i = n\nwhile i > 0:\n    i = i / 1",
            "n += 1\nrepeat n:\n    print 1",
        ):
            assert resources(spec + invalid, "UNKNOWN")["iterations"]["upper"] is None
        for edge in ("f(x)+1", "f(x-1)+f(x-1)", "f(x-2)", "f(x/1)", "f(x+1)",
                     "sum(f(x-1) for i in 0..<2)"):
            q = resources(spec + f"""fn f(x: int) -> int:
    if x == 0:
        return 1
    return {edge}
print f(n)
""", "UNKNOWN")
            assert q["stack_frames"]["upper"] is None, edge

        # A positive step may cross zero. Check the negative argument seen
        # by base-case code before using an absolute-value upper bound.
        overshoot = """problem:
    n: int in 0..=1
fn g(y: int) -> int:
    a: int[y] = y
    return sum(a)
fn f(x: int) -> int:
    if x <= 0:
        return g(-x)
    return f(x-100)
print f(n)
"""
        q = resources(overshoot, "O(N^2)")
        assert q["array_cells"]["upper"] >= 99
        assert q["array_payload_bytes"]["upper"] == q["array_cells"]["upper"] * 8
        q = resources("a: int[3000000000000000000] = 0\nprint 1", "O(1)")
        assert q["array_cells"]["upper"] == 3000000000000000000
        assert q["array_payload_bytes"]["upper"] is None
        q = resources("""repeat 5000000000:
    repeat 5000000000:
        print 1""", "O(1)")
        assert q["iterations"]["upper"] is None
        q = resources("""repeat 0:
    while true:
        print 1""", "O(1)")
        assert q["iterations"]["upper"] == 0
        q = plan("cost time quadratic\n" + spec + "repeat n:\n    repeat n:\n        repeat n:\n            print n")
        assert q["time"] == "O(N^3)" and q["costs"][0]["status"] == LOOSE

        rows = []
        for name, maximum, time, extra, peak in [
            ("blocked", 128, "O(N^2)", "O(N)", 128),
            ("chain", 256, "O(N)", "O(N)", 257),
            ("recursive", 1024, "O(N)", "O(log N)", 0),
            ("while", 1048576, "O(log N)", "O(1)", 0),
        ]:
            source = EX / (name + ".ez")
            q = plan(source)
            model = q["resources"]
            assert q == json.loads(invoke("analyze", source, "--json"))
            assert q == json.loads(invoke("explain", source, "--json"))
            assert (q["time"], q["extra_space"]) == (time, extra), (name, q)
            assert [c["status"] for c in q["costs"]] == [LOOSE if name == "blocked" else WITHIN, WITHIN]
            assert model["auxiliary_cells"]["upper"] == peak, (name, model)
            assert model["auxiliary_payload_bytes"]["upper"] == peak * 8
            assert model["stack_frames"]["upper"] == {"chain": 257, "blocked": 1,
                                                      "recursive": 12, "while": 0}[name]
            assert model["calls"]["upper"] == {"chain": 257, "blocked": 128, "recursive": 13, "while": 0}[name]
            ceiling = {k: model[k]["upper"] for k in NAMES}
            row = dict(example=name, source_sha256=sha(source), resources=model, observations=[])
            for n in (0, 1, maximum // 3, maximum):
                data = f"{n}\n".encode()
                result = json.loads(invoke("profile", source, "--json", "--cxx", args.cxx, data=data))
                assert result["verdict"] == "OK" and result["builds"] == 1
                assert result["profile"]["version"] == 1
                wanted, counts = oracle(name, n)
                assert list(map(int, result["stdout"].split())) == wanted
                actual = {m["name"]: m["actual"] for m in result["profile"]["metrics"] if m["name"] in NAMES}
                assert actual == dict(zip(NAMES, counts)), (name, n, actual)
                assert all(actual[k] <= ceiling[k] for k in NAMES), (name, n, actual, ceiling)
                if name == "chain":
                    # A non-base frame owns one cell and makes exactly one call.
                    assert actual["array_allocations"] + 1 == n + 1 <= model["stack_frames"]["upper"]
                row["observations"].append(dict(n=n, actual=actual, wall_us=result["wall_us"],
                                                peak_bytes=result["peak_bytes"]))
            rows.append(row)
        report = dict(version=1, correct=True, compiler=result["compiler"], script_sha256=sha(Path(__file__)),
                      static_cases=static_count, profile_runs=sum(len(r["observations"]) for r in rows),
                      results=rows)
        if args.out:
            args.out.write_bytes((json.dumps(report, indent=2) + "\n").encode())
        print(f"PASS {static_count} static plans and {report['profile_runs']} independently checked profiles")


if __name__ == "__main__":
    main()
