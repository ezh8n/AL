"""Typed ez/C++ boundary, raw source handling and checked borrows."""
import subprocess
from test_jobs import Job, ROOT


def check(j, text, expected):
    src = j.file("wrap.ez", text)
    result = subprocess.run([j.ezc, "check", src, "--cxx", j.cxx],
                            capture_output=True, timeout=160)
    assert result.returncode == 1 and expected.lower() in result.stderr.decode(errors="replace").lower(), (
        expected, result, text)


def main(j):
    src = ROOT / "examples/m4/mixed.ez"
    for profile in ("--release", "--debug"):
        exe = j.path / "lookup.exe"
        j.invoke("OK", "build", src, "-o", exe, profile)
        for text, expected in [("5 3 8 3 -1 2 3", "3"), ("0 1", "0"), ("3 -5 2 3 -5", "1"),
                               ("3 8 -5 -1 2", "0")]:
            assert j.invoke("OK","run",exe,data=text.encode())["stdout"].strip()==expected
    partial=j.file("one.ez",
        'import cpp "search.hpp"\nextern cpp fn contains(a: int[], key: int) -> bool\na: int[0]=0\nprint contains(a,4)')
    j.file("search.hpp", (src.parent/"team/search.hpp").read_bytes())
    assert j.invoke("OK","run",partial)["stdout"].strip()=="0"
    # Unused overloads, nested braces, comments and raw literals.
    block = r'''cpp {
    #include <cstdint>
    #include <algorithm>
    std::int64_t bound(ez::IntView a, bool high) {
        auto raw = R"tag(} raw { )tag";
        (void)raw; // }
        /* { } */
        if (high) { return a.lo + static_cast<std::int64_t>(a.values.size()); }
        return a.lo;
    }
    bool eq(bool a, bool b) { return a==b; }
    std::int64_t eq(std::int64_t a, std::int64_t b) { return a==b; }
    void reverse_view(ez::MutIntView a) { std::reverse(a.values.begin(), a.values.end()); }
}
extern cpp fn bound(a: int[], high: bool) -> int
extern cpp fn eq(a: bool, b: bool) -> bool
extern cpp fn reverse_view(a: mut int[]) -> void
read x: int[-2..=1]
reverse_view(x)
print x[-2], x[1], bound(x, false), bound(x,true), eq(true,false)
'''
    r=j.invoke("OK","run",j.file("bounds.ez",block),data=b"1 2 3 4")
    assert r["stdout"].split()==["4","1","-2","2","0"]
    check(j,"extern cpp fn f(x: int) -> int\nprint f(true)", "expected int")
    check(j,"extern cpp fn f(x: int) -> int\nprint f()", "expects 1")
    check(j,"extern cpp fn f(a: mut int[]) -> int", "require a void")
    check(j,"extern cpp fn f(a: int[], b: mut int[]) -> void\nx: int[3]=0\nf(x,x)","overlapping")
    check(j,"extern cpp fn f(a: mut int[], b: int[]) -> void\nx: int[3]=0\nf(x,x)","overlapping")
    check(j,"extern cpp fn f(a: int[]) -> int\nx: int[2,3]=0\nprint f(x)","one-dimensional")
    check(j,"extern cpp fn f() -> void\nprint f()", "own statement")
    check(j,"extern cpp fn f(a: bool[]) -> int", "only int views")
    check(j,"extern cpp fn f() -> int\nfn f()->int:\n    return 2", "duplicate function")
    check(j,"cpp { int f(int x) { return x; } }\nextern cpp fn f(x: int) -> int\nprint f(1)","ez:2")
    check(j,"cpp { bool f() {return true;} }\nextern cpp fn f() -> int", "ez:2")
    check(j,"cpp { int other; }\nextern cpp fn missing() -> bool","missing")
    check(j,"cpp { void old(al::IntView a) {} }\nextern cpp fn old(a: int[]) -> void", "al")
    check(j,"cpp {\n    int x;\n}\nprint bad","ez:4:7")
    check(j,'import cpp "missing.hpp"\nprint 1',"missing.hpp")
    j.invoke("CE","build",j.file("bad.ez","cpp { int broken = ; }\nprint 3"))
    print("PASS: typed int/bool calls, overloads, mutable and const views, STL and 16 rejections")


if __name__=="__main__":
    j=Job()
    try:
        main(j)
    finally:
        j.temp.cleanup()
