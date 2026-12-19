"""C++20 stays in the M3 build cache, including headers relative to the source."""
import subprocess
from test_jobs import Job


def main(j):
    root = j.path
    (root/"team note").mkdir()
    h = j.file("team note/base.hpp", "#pragma once\nconstexpr int k=42;\n")
    code = """#include "base.hpp"
#include <iostream>
#include <concepts>
#include <array>
#include <span>
template<std::integral T> T first(std::span<const T> v){return v.front();}
int main() {std::array a{k,0}; std::cout<<first<int>(a)<<'\\n';}
"""
    def check(p, ok=True):
        r=subprocess.run([j.ezc,"check",p,"--cxx",j.cxx],capture_output=True,cwd=root,timeout=150)
        assert not r.stdout and (r.returncode==0)==ok, r
        if not ok:
            assert r.stderr
    for ext in (".cpp",".cxx",".cc"):
        src=j.file("team note/solve"+ext,code)
        check(src)
        r=j.invoke("OK","run",src,"--debug" if ext==".cc" else "--release")
        assert r["stdout"].strip()=="42" and r["builds"]==1
    h.write_text("constexpr int k=101;\n")
    r=j.invoke("AC","verify",src,"--against",src)
    assert r["stdout"].strip()=="101" and r["builds"]==1
    bad=j.file("bad.cpp","#error bad-cxx\n")
    out=j.file("preserve.cpp","previous")
    check(bad,False)
    j.invoke("CE","run",bad,"--export-cpp",out)
    assert out.read_text()=="previous"
    j.invoke("TOOL_ERROR","build",src,"-o",h)
    assert h.read_text()=="constexpr int k=101;\n"
    profile=j.file("profile.cpp","#ifdef __OPTIMIZE__\n#error optimize\n#endif\nint main(){}\n")
    check(profile,False)
    subprocess.run([j.ezc,"check",profile,"--debug","--cxx",j.cxx],check=True)
    h.unlink()
    check(src,False)
    j.invoke("CE","run",src)
    j.invoke("CE","run",src,"--export-cpp",out)
    assert out.read_text()=="previous"
    print("PASS: native C++20, three extensions, source-local headers, edits, cache and failed outputs")


if __name__=="__main__":
    j=Job()
    try:
        main(j)
    finally:
        j.temp.cleanup()
