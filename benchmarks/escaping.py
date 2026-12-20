"""Measure returned, stored, dynamically selected callbacks against C++20."""
from pathlib import Path
from hashlib import sha256
from statistics import median
import argparse
import json
import os
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
FLAGS=["-O2","-std=c++20"]
CPP="""#include <iostream>
#include <functional>
#include <vector>
using I = long long;
std::function<I(I)> affine(I base, bool twice) {
    if (twice) return [base](I x){return base+x+x;};
    return [base](I x){return base+x;};
}
int main() {
    I n;
    if (!(std::cin >> n) || n < 0 || n > 8000000) return 1;
    std::vector<std::function<I(I)>> fs;
    for (I j=0;j<256;++j) fs.push_back(affine(j,j%2==0));
    I answer=0;
    for (I i=0;i<n;++i) answer+=fs[i%256](i%1024);
    std::cout << answer << '\\n';
}
"""

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc",type=Path,required=True)
    p.add_argument("--cxx",default="g++")
    p.add_argument("--cpu",type=int)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=dict(compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
                flags=FLAGS, cpu=args.cpu, source={}, trials=[], warmups=2, unit=["ns","user_us","sys_us","rss_bytes"])
    with tempfile.TemporaryDirectory() as tmp:
        wd=Path(tmp)
        ez=HERE/"escaping.ez"
        generated=subprocess.check_output([args.ezc,"emit",ez,"--release","--opt"])
        source={"cpp":CPP.encode(),"ez":generated}
        result["ez_sha256"]=sha256(ez.read_bytes()).hexdigest()
        for name,body in source.items():
            path=wd/(name+".cpp")
            path.write_bytes(body)
            subprocess.run([args.cxx,*FLAGS,path,"-o",wd/name],check=True)
            result["source"][name]=dict(cpp_sha256=sha256(body).hexdigest(),bytes=len(body),
                                          binary_bytes=(wd/name).stat().st_size)
        subprocess.run([args.cxx,*FLAGS,HERE/"measure.cpp","-o",wd/"measure"],check=True)
        if args.cpu is not None:
            os.sched_setaffinity(0,{args.cpu})
        n=4096000
        # Every block of 1024 calls visits each base exactly four times.
        expected=(4*sum(range(256))+sum(range(1024))+sum(range(0,1024,2)))*(n//1024)
        result.update(n=n,expected=expected)
        for t in range(14):
            record={}
            for name in (("ez","cpp") if t%2==0 else ("cpp","ez")):
                run=subprocess.run([wd/"measure",wd/name],check=True,input=f"{n}\n".encode(),capture_output=True,timeout=90)
                if run.stdout.strip()!=str(expected).encode():
                    raise ValueError((name,run.stdout,expected))
                record[name]=list(map(int,run.stderr.split()))
            result["trials"].append(record)
        result["median"]={k:[median(values) for values in zip(*(r[k] for r in result["trials"][2:]))] for k in source}
        base=result["median"]["cpp"]
        result.update(time_ratio=result["median"]["ez"][0]/base[0],rss_ratio=result["median"]["ez"][3]/base[3])
        print(result["median"],result["time_ratio"],result["rss_ratio"])
    with args.out.open("x",encoding="utf8") as dest:
        json.dump(result,dest,indent=2)
        dest.write("\n")

if __name__=="__main__":
    main()
