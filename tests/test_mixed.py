"""Move only one submission to an empty directory. Verify all three routes."""
import json
from pathlib import Path
import subprocess
from test_jobs import Job

HEADER = """#pragma once
#include <cstdint>
// Original team fixture
inline std::int64_t square(std::int64_t x){return x*x;}
"""
MIXED = '''import cpp "team/all.hpp"
import cpp "team/one.hpp"
cpp {
#include "team/one.hpp"
std::int64_t calc(std::int64_t a,std::int64_t b){return square(a)+square(b);}
}
extern cpp fn calc(a: int, b: int) -> int
problem:
    x: int in -10..=10
    y: int in -10..=10
print calc(x,y)
'''
NATIVE = '''#include "team/all.hpp"
#include <iostream>
int main() {
    std::int64_t x,y;
    std::cin >> x >> y;
    std::cout << square(x)+square(y) << '\\n';
}
'''


def main(j):
    def export(source, path, ok=True):
        r=subprocess.run([j.alc,"export",source,"--target","cpp","--cxx",j.cxx,"-o",path],
                         cwd=j.path,capture_output=True,timeout=155)
        assert r.returncode==(0 if ok else 1), (r,source)
        if not ok:
            assert r.stderr
        return path.read_bytes()

    for root in ("local project","moved"):
        (j.path/root/"team").mkdir(parents=True)
        j.file(root+"/team/one.hpp",HEADER)
        j.file(root+"/team/all.hpp",'#ifndef TEAM_ALL\n#define TEAM_ALL\n#include "team/one.hpp"\n#endif\n')
        j.file(root+"/mixed.al",MIXED)
    base=j.path/"local project"
    al=base/"mixed.al"
    pure=j.file("pure.al","read x, y: int\nprint x*x+y*y")
    cpp=j.file("local project/plain.cpp",NATIVE)
    for src in (al,cpp):
        isolated=j.path/("isolated "+src.stem)
        isolated.mkdir()
        path=isolated/"only.cpp"
        code=export(src,path)
        assert code.count(b"Original team fixture")==1 and b'#include "' not in code
        assert bytes(str(j.path),"utf8") not in code and b"#pragma once" not in code
        assert list(isolated.iterdir())==[path]
        exe=isolated/"single.exe"
        subprocess.run([j.cxx,"-std=c++20","-O2",path.name,"-o",exe.name],cwd=isolated,
                       check=True,timeout=155)
        for x,y in ((0,0),(3,4),(-9,10)):
            assert int(subprocess.check_output([exe],input=f"{x} {y}".encode()))==x*x+y*y
        if src==al:
            assert code==export(j.path/"moved/mixed.al",path)
        header=base/"team/one.hpp"
        assert export(src,header,False)==HEADER.encode()
    crlf=j.file("windows.cpp",b"#define X 1\\\r\n+2\r\nint main() { return X-3; }\r\n")
    assert export(crlf, j.path/"windows-out.cpp")==crlf.read_bytes()
    j.file("guard.hpp","#ifndef INT64_MAX\n#define INT64_MAX 1\n#endif\n")
    collision=j.file("collision.cpp",'#include <cstdint>\n#include "guard.hpp"\nint main(){}\n')
    export(collision,j.path/"windows-out.cpp",False)
    for other in (pure,cpp):
        r=j.invoke("AC","stress",al,"--against",other,"--trials","7","--seed","32")
        assert r["builds"]==2 and r["cases"]==7
        assert len(r["shared_headers"])==(2 if other==cpp else 0)
    export(j.file("bad.al","cpp {int bad = ;}\nprint 2"),path,False)
    assert path.read_bytes()==code
    a=j.file("local project/another.al",MIXED.replace("print calc(x,y)","print 0"))
    r=j.invoke("WA","verify",a,"--against",al,data=b"3 4")
    assert len(r["shared_headers"])==2
    saved=j.path/r["directory"]
    meta=json.loads((saved/"meta.json").read_bytes())
    for item in meta["programs"]:
        assert len(item["headers"])==2
        assert (saved/item["submission"]).read_bytes().count(b"Original team fixture")==1
    # Replaying uses the saved AL input declaration, not the previous import paths.
    (base/"team/one.hpp").unlink()
    j.invoke("AC","replay",pure,"--case",saved,"--against",pure)
    print("PASS: nested headers, single-file rebuilds, AL/mixed/C++ comparisons and snapshots")


if __name__=="__main__":
    j=Job()
    try:
        main(j)
    finally:
        j.temp.cleanup()
