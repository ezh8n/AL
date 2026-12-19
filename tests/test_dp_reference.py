"""Independent subsequence enumeration, witness selection and literal table oracles."""
from itertools import product
import subprocess
from test_jobs import Job, ROOT

LENGTH = "max(d[j] + 1 where j in lo(a)..<i and a[j] < a[i] default 1)"
LIS = "dp d[i: indices(a)] = " + LENGTH


def oracle(xs):
    # Enumerate all nonempty subsets in source order. No DP or binary search.
    length = [0] * len(xs)
    parent = list(range(len(xs)))
    for mask in range(1, 1 << len(xs)):
        seq = [j for j in range(len(xs)) if mask >> j & 1]
        if all(xs[a] < xs[b] for a, b in zip(seq, seq[1:])):
            i = seq[-1]
            prev = seq[-2] if len(seq) > 1 else i
            if len(seq) > length[i] or len(seq) == length[i] and prev < parent[i]:
                length[i], parent[i] = len(seq), prev
    return list(zip(length, parent))


def inputs():
    arrays = [x for n in range(8) for x in product((-1, 0, 1), repeat=n)]
    arrays += [(2, 2), (-(1 << 63), 0, (1 << 63)-1), (1, 3, 1, 3, 5)]
    data = [str(len(arrays))]
    expected = []
    for a in arrays:
        data.append(str(len(a)) + " " + " ".join(map(str, a)))
        expected.extend(f"{d} {j-2}" for d, j in oracle(a))
        expected.append("-99")
    return ("\n".join(data) + "\n").encode(), expected, len(arrays)


def source(method):
    return f"""read t: int
repeat t:
    read n: int
    read a: int[-2..<n-2]
    {LIS} choice pred using {method}
    for i in indices(a):
        print d[i], pred[i]
    print -99
"""


def main(job):
    data, expected, count = inputs()
    src = job.file("reference.ez", source("reference"))
    ref = job.path / "ir.exe"
    subprocess.run([job.cxx, "-std=c++20", "-O1", ROOT/"tests/reference.cpp", "-o", ref], check=True)
    for mode in ("--debug", "--release"):
        native = job.invoke("OK", "run", src, mode, "--time-ms", "20000", data=data)
        assert native["stdout"].splitlines() == expected
        ir = subprocess.check_output([ref, src, mode], input=data, timeout=90)
        assert ir.decode().splitlines() == expected

    def run(code, values=b""):
        return job.invoke("OK", "run", job.file("test.ez", code), data=values)["stdout"].splitlines()

    assert run("""read a: int[1..=4]
dp[i: 1..=4] = min(dp[j]-1 where j in 1..<i and a[j] <= a[i] default 10) choice prev
for i in indices(a):
    print dp[i], prev[i]
""", b"3 2 3 3") == ["10 1", "10 2", "9 1", "8 3"]
    assert run("""dp d[i: 0..<4] = max(d[j]-1 where j in 0..<i and true default 10/(i-1))
print d[0], d[1], d[2], d[3]""") == ["-10 -11 -11 -11"]
    assert run("""dp d[i: 0..<4] = min(1/0 where j in 0..<i and false default 17)
print sum(d)""") == ["68"]
    cases = [(r, c) for r in range(7) for c in range(8)]
    expected = [str(j + 3 * i) for r, c in cases for i in range(r) for j in range(c)]
    assert run("""read t: int
repeat t:
    read r,c: int
    dp d[i: r, j: c] = j then d[i-1,j]+3
    for i in 0..<r:
        for j in 0..<c:
            print d[i,j]""", (str(len(cases))+" "+" ".join(f"{r} {c}" for r,c in cases)).encode()) == expected
    invalid = [
        LIS.replace("d[j]", "d[i]"), LIS.replace("d[j]", "d[j+1]"),
        LIS.replace("d[j]", "sum(d)"), LIS.replace("..<i", "..<i+1"),
        LIS.replace("lo(a)", "1"), LIS.replace("default 1", "default d[i]"),
        LIS + "\nd[0] = 5", LIS + " choice d", LIS + " using unsafe",
        LIS.replace("a[j] < a[i]", "1"), LIS.replace("default 1", "default true"),
        "dp d[i: 3,j: 2] = d[0,0] then 0", "dp d[i: 3,j: 2] = 0 then d[i,j]",
        "dp d[i: 3,j: 2] = 0 then d[i-1,d[i,j]]", "dp d[i: 3,i: 3] = 0 then 1",
    ]
    for stmt in invalid:
        r = job.invoke("CE", "profile", job.file("bad.ez", "read a: int[4]\n" + stmt), "--static")
        assert "ez:" in r["stderr"], (stmt, r)
    for expr in ("9223372036854775807+1", "1/0"):
        r = job.invoke("RE", "run", job.file("fail.ez", "\ndp d[i: 0..<2] = min(" + expr +
                       " where j in 0..<i and true default 0)"), "--debug")
        assert "line 2" in r["stderr"], r
    print(f"PASS: {count} arrays and earliest witnesses x 2 modes x IR/native, 56 tables, {len(invalid)} rejections")


if __name__ == "__main__":
    j = Job()
    try:
        main(j)
    finally:
        j.temp.cleanup()
