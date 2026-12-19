"""Linux native paired samples. Use --feature boxes or captures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BOX = """struct Node<T>:
    x: T
    next: Box<Node<T>>
read n: int
head = Box[Node[int]]()
for i in 1..=n:
    node = Box(Node(i,Box[Node[int]]()))
    swap_boxes(unbox(node).next, head)
    swap_boxes(head,node)
ans = 0
while not empty(head):
    ans += unbox(head).x
    first = Box[Node[int]]()
    swap_boxes(first,head)
    swap_boxes(unbox(first).next,head)
print ans
"""
MANUAL = """#include <cstdint>
#include <iostream>
#include <memory>
#include <utility>
using I = std::int64_t;
struct Node { I x; std::unique_ptr<Node> next; };
int main() {
    std::ios::sync_with_stdio(false);
    I n; std::cin>>n;
    std::unique_ptr<Node> head;
    for (I i=1; i<=n; ++i)
        head=std::make_unique<Node>(Node{i,std::move(head)});
    I ans=0;
    while(head) {
        ans+=head->x;
        auto first=std::move(head);
        head=std::move(first->next);
    }
    std::cout<<ans<<'\\n';
}
"""


CAPTURE = """fn visit(f: fn(int) -> int, steps: int) -> int:
    ans = 7
    repeat steps:
        ans = f(ans)
    return ans
read n, k: int
print visit(lambda[k: int](x: int) -> int: (x*k+11)%1000000007,n)
"""
STATIC = """#include <cstdint>
#include <iostream>
using I = std::int64_t;
template<class F> I visit(F f, I n) {
    I ans=7;
    for (I i=0;i<n;++i) ans=f(ans);
    return ans;
}
int main() {
    std::ios::sync_with_stdio(false);
    I n,k; std::cin>>n>>k;
    std::cout<<visit([k](I x){ return (x*k+11)%1000000007; },n)<<'\\n';
}
"""


def series(n):
    x = 7
    for _ in range(n):
        x=(x*48271+11)%1000000007
    return f"{n} 48271\n",x


def sha(b):
    return hashlib.sha256(b).hexdigest()


def measure(args, tmp, ez, cpp, inputs):
    src = tmp/"source.ez"
    src.write_text(ez)
    emitted = subprocess.check_output([args.ezc, "emit", src, "--release", "--opt"],timeout=30)
    flags = ["-std=c++20","-O2","-DNDEBUG"]
    def compile_cpp(path, exe):
        start = time.monotonic_ns()
        subprocess.run([args.cxx,*flags,path,"-o",exe],check=True,timeout=150)
        return time.monotonic_ns()-start
    compile_cpp(ROOT/"benchmarks/measure.cpp",tmp/"measure")
    artifact = {}
    for name, code in (("manual",cpp.encode()),("ez",emitted)):
        path = tmp/(name+".cpp")
        path.write_bytes(code)
        duration = compile_cpp(path,tmp/name)
        artifact[name] = dict(cpp_sha256=sha(code), cpp_bytes=len(code), compile_ns=duration,
                              binary_bytes=(tmp/name).stat().st_size)
    cases = []
    for data, answer in inputs:
        runs = {"manual":[],"ez":[]}
        for i in range(args.repetitions+1):
            for name in (("manual","ez") if i%2 else ("ez","manual")):
                r = subprocess.run([tmp/"measure",tmp/name],input=data.encode(),capture_output=True,
                                   check=True,timeout=60)
                assert r.stdout == f"{answer}\n".encode(), (name,r.stdout[:60],answer)
                ns, user, system, rss = map(int,r.stderr.split())
                if i:
                    runs[name].append([ns, rss])
        stats = {}
        for name, rows in runs.items():
            t = statistics.median(r[0] for r in rows)
            stats[name] = dict(wall_ns=t, mad_ns=statistics.median(abs(r[0]-t) for r in rows),
                               peak_bytes=statistics.median(r[1] for r in rows))
        ratios = {k:round(stats["ez"][k]/stats["manual"][k],4) for k in ("wall_ns","peak_bytes")}
        print(data.strip(), ratios, flush=True)
        cases.append(dict(input=data.strip(),answer=answer,stats=stats,ratios=ratios,wall_ns_rss=runs))
    cpu = next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    return dict(feature=args.feature,os=platform.platform(),cpu=cpu,cpus=len(os.sched_getaffinity(0)),
                flags=flags,compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0],
                ezc_sha256=sha(args.ezc.read_bytes()),source_sha256=sha(ez.encode()),builds=artifact,cases=cases)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ezc",type=Path,required=True)
    ap.add_argument("--cxx",default="g++")
    ap.add_argument("--repetitions",type=int,default=11)
    ap.add_argument("--feature",choices=["boxes","captures"],required=True)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    if args.repetitions<3 or not __debug__:
        ap.error("use at least three pairs and enable Python assertions")
    inputs=[(f"{n}\n",n*(n+1)//2) for n in (1000,300000)]
    with tempfile.TemporaryDirectory() as wd:
        if args.feature=="boxes":
            result=measure(args,Path(wd),BOX,MANUAL,inputs)
        else:
            result=measure(args,Path(wd),CAPTURE,STATIC,[series(1000),series(5000000)])
    args.out.write_bytes((json.dumps(result,indent=2)+"\n").encode())
