"""A one-row schedule must preserve demand, location, bounds and arithmetic."""
import json
import subprocess
from test_jobs import Job, ROOT


def test(j):
    source=(ROOT/"examples/functions/forward_dp.ez").read_text(encoding="utf8")
    def selected(text,choice,flags=()):
        file=j.file("next.ez",text)
        p=subprocess.check_output([j.ezc,"check",file,"--explain",*flags])
        d,=json.loads(p)["dp"]
        assert d["selected"]==choice and d["reason"],(text,d)
        return file

    selected(source,"reference",["--strategy","reference"])
    for suffix in ("print best[0,0]", "if false:\n    track old, 0, best[0,0]", "print len(best)"):
        selected(source+suffix+"\n","reference")
    for col in ("j-1","(j+1)%w","0","w-j-1"):
        bad=source.replace("best[i-1,j+1]",f"best[i-1,{col}]")
        selected(bad,"rolling")
        selected(bad.replace("using auto","using in_place"),"reference")
    selected(source.replace("j+1","1+j"),"in_place")
    selected(source.replace("dp best","h += 0\ndp best"),"reference")
    selected(source.replace("10000","9223372036854775807"),"reference")
    probe=source.replace("1..=","0..=").replace("print best[h-1,0]","if h>0:\n    for k in 0..<w:\n        print best[h-1,k]")
    for mode,plan in [("reference","reference"),("rolling","rolling"),("in_place","in_place"),("auto","in_place")]:
        file=selected(probe.replace("using auto","using "+mode),plan)
        for profile in ["--debug","--release"]:
            exe=j.path/(mode+".exe")
            code=subprocess.check_output([j.ezc,"emit",file,profile,"--opt"])
            subprocess.run([j.cxx,"-std=c++20","-O2",j.file("program.cpp",code),"-o",exe],check=True)
            for h in range(9):
                for w in range(9):
                    got=subprocess.check_output([exe],input=f"{h} {w}\n".encode(),timeout=20)
                    expected=[min(k+h-1,w-1)+h-1 for k in range(w) if h]
                    assert list(map(int,got.split()))==expected,(h,w,got,expected)
        report=j.invoke("OK","profile",file,data=b"60 50\n")["profile"]
        cells=next(m for m in report["metrics"] if m["name"]=="array_cells")
        rows={"reference":60,"rolling":2,"in_place":1}[plan]
        assert cells["actual"]==rows*50,(plan,cells)
    for step in ("g[i-1,j]+1","g[i-1,j+1]"):
        errors=[]
        for mode in ("auto","reference"):
            file=selected("dp g[i: 3, j: 1] = 9223372036854775807 then "+step+" using "+mode+
                          "\nprint g[2,0]\n","in_place" if mode=="auto" else mode)
            errors.append(j.invoke("RE","run",file,"--debug")["stderr"])
        assert errors[0]==errors[1] and "line 1" in errors[0],errors
    print("PASS forward reads, 4 strategies x 81 shapes x Debug/Release, cells, fallback and error order")


if __name__=="__main__":
    job=Job()
    try:
        test(job)
    finally:
        job.temp.cleanup()
