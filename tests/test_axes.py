"""Independent size variables, projections, rejected bounds and counted executions."""
from test_jobs import Job, ROOT
import json
import subprocess


def test(job):
    def plan(text, *flags):
        file = job.file("case.ez", text+"\n") if isinstance(text, str) else text
        return json.loads(subprocess.check_output([job.ezc, "plan", file, "--json", *flags], timeout=30))

    def time(src, shape):
        p = plan("read n,m: int\n" + src)
        assert p["time"] == shape, (src,p)
        assert [r["input"] for r in p["resources"]["axes"]] == ["n","m"]
        return p

    time("repeat n:\n    print 1\nrepeat m:\n    print 2", "O(N + M)")
    time("repeat n:\n    repeat m:\n        print 1", "O(N*M)")
    time("repeat n:\n    repeat n:\n        print 1\nrepeat m:\n    print 1", "O(N^2 + M)")
    time("if n>0:\n    repeat n:\n        print 0\nelse:\n    repeat m:\n        print 0", "O(N + M)")
    time("repeat n:\n    x = m\n    while x>0:\n        x /= 2", "O(N log M)")
    time("x = n*m\nwhile x>0:\n    x /= 2", "O(log N + log M)")
    time("m += 1\nrepeat m:\n    print n", "UNKNOWN")
    time("repeat n:\n    read x: int\n    repeat x:\n        print m", "UNKNOWN")
    # No implicit assumption that the second argument is bounded by the first.
    p = time("repeat n:\n    repeat m:\n        print 2", "O(N*M)")
    assert p["resources"]["iterations"]["upper"] is None
    p = plan("read n,m,k: int\nx = n+m\nrepeat x:\n    repeat k:\n        print x")
    assert p["time"] == "O(N*K + M*K)",p
    p = plan("read n,m: int\na: int[n,m] = 0\nprint 0")
    assert p["time"] == p["extra_space"] == "O(N*M)"
    p = plan("read n,m: int\nrepeat n:\n    a: int[m] = 0\n    print 0")
    assert p["extra_space"] == "O(M)" and p["resources"]["array_cells"]["growth"] == "O(N*M)"
    # 17th dimension and excessive expansion cannot collapse to a constant.
    names = ",".join(f"x{i}" for i in range(17))
    p = plan(f"read {names}: int\nrepeat x16:\n    print 0")
    assert p["time"]=="UNKNOWN" and any("axis limit" in t for t in p["resources"]["notes"])
    product = "*".join(f"(x{i}+x{i+1})" for i in range(0,12,2))
    assert plan(f"read {names}: int\nrepeat {product}:\n    print 1")["time"]=="UNKNOWN"
    p = plan(ROOT/"examples/algorithm/membership.ez")
    assert (p["time"],p["costs"][0]["status"]) == ("O(N*M)","UNKNOWN")
    src = ROOT/"examples/cost/axes.ez"
    for options in ((), ("--opt",)):
        p = plan(src,*options)
        model = p["resources"]
        assert p["time"]=="O(N*M)" and p["extra_space"]=="O(M)"
        assert model["first_axis"] == {"worst":"UNKNOWN","extra_space":"UNKNOWN"}
        assert model["auxiliary_payload_bytes"] == {"upper":32768,"growth":"O(M)"}
        assert model["iterations"]["upper"] == 4096*4097
        assert model["array_cells"]["upper"] == 4096**2
        assert all(goal["status"]=="UNKNOWN" for goal in p["costs"])
        assert p["composition"]["calls"][0]["per_invocation"]["worst"] == "O(M)"
    for profile in ("--debug","--release"):
        exe=job.path/("axes"+profile+".exe")
        job.invoke("OK","build",src,profile,"--opt","-o",exe)
        for n,m in [(n,m) for n in range(9) for m in range(8)]+[(1,4096),(4096,1),(4096,4096)]:
            data=f"{n} {m}\n".encode()
            actual=subprocess.check_output([exe],input=data,timeout=15)
            assert int(actual)==n*(n+1)//2*m
    for n,m in [(0,4096),(57,0),(3,101),(101,3),(4096,4096)]:
        p=job.invoke("OK","profile",src,data=f"{n} {m}\n".encode())
        counts={r["name"]:r["actual"] for r in p["profile"]["metrics"]}
        for key,want in dict(iterations=n+n*m,array_cells=n*m,array_allocations=n).items():
            assert counts[key]==want<=model[key]["upper"], (n,m,key,counts[key])
    print("PASS independent sizes, projections, budgets, 75 shapes x 2 profiles, 5 counter checks")


if __name__=="__main__":
    j=Job()
    try:
        test(j)
    finally:
        j.temp.cleanup()
