"""The second subscript on the same line must be distinguishable."""
from test_jobs import Job
import subprocess

if __name__=="__main__":
    j=Job()
    try:
        for shape,access in (("3","a[0], a[3]"),("2,3","a[0,0], a[0,3]")):
            line = "print "+access
            source = j.file("at.ez","a: int["+shape+"] = 0\n"+line+"\n")
            col = line.rindex("[")+1
            info = j.invoke("RE","run",source,"--debug")
            assert f"ez:2:{col}: " in info["stderr"],info
            assert "switch(l)" not in subprocess.check_output([j.ezc,"emit",source,"--release"],text=True)
        print("PASS Debug access sites on the same line and absent Release location tables")
    finally:
        j.temp.cleanup()
