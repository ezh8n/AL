"""M10–M12 native paired benchmark with independent answers and plain controls."""
import argparse
from difflib import SequenceMatcher
from functools import lru_cache
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter_ns

sys.dont_write_bytecode = True
from intervals import HERE, WARMUPS, digest, run, sizes, summary

EX = HERE.parent / "examples/functions"
SEED = 1031112
TRIALS = 10
FLAGS = ["-std=c++20", "-O2"]
LARGE = dict(composition=4000000, traits=1000000, commands=1000000, generator=4000000)
MODES = ("cpp", "cpp_generic", "cpp_checked", "ez_direct", "ez")
READ = "read n, bias: int\n"


def prefix(name, marker):
    sample = (EX/(name+".ez")).read_text(encoding="utf8")
    assert sample.count(marker) == 1
    return sample.split(marker)[0]


def ez_source(name, direct):
    if name == "composition":
        if direct:
            return READ + """total = 0
for i in 0..<n:
    y = (i%4093 + bias)*2
    total += y*y
print total
"""
        start = prefix(name, "print score(")
        assert start.count("bias = 3\n") == 1
        return start.replace("bias = 3\n", READ) + """total = 0
for i in 0..<n:
    total += score(i%4093)
print total
"""
    if name == "traits":
        start = "" if direct else prefix(name, "items: Vector<int>")
        source = start + READ + """items = Vector[int](n,0)
for i in 0..<n:
    items[i] = i%4093 + bias
"""
        return source + ("""total = 0
for i in 0..<len(items):
    total += items[i]
print total
""" if direct else "print items.reduce_values()\n")
    if name == "commands":
        source = prefix(name, "ops: Vector<Command<int>>") + READ + """ops: Vector<Command<int>>
reserve(ops,n)
for i in 0..<n:
    tag = i%16
    x = i%4093 + bias
    if tag == 0:
        ops.push_back(Put(bias,x))
    else:
        if tag == 8:
            ops.push_back(Reset[int]())
        else:
            ops.push_back(Add(x))
state = 0
total = 0
for j in 0..<len(ops):
"""
        # Keep the same enum storage in both ez programs. Only move the
        # exhaustive dispatch into the loop for the source-level control.
        source += """    match ops[j]:
        Put(key, x):
            state = key+x
        Add(x):
            state += x
        Reset:
            state = 0
""" if direct else "    state = step(ops[j],state)\n"
        return source + "    total += state\nprint total\n"
    assert name == "generator"
    if direct:
        return READ + """total = 0
for i in 0..<n:
    if i%3 != 0:
        total += i%4093 + bias
print total
"""
    return prefix("streams", "n = 10") + READ + """total = 0
for x in filtered(n,bias):
    total += x
print total
"""


HEADER = """#include <cstdint>
#include <iostream>
using I=std::int64_t;
"""
MAIN = """int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n, bias;
    if (!(std::cin >> n >> bias)) return 1;
    I total = 0;
"""
END = r"""    std::cout << total << '\n';
}
"""


def cpp_source(name, mode):
    generic = mode == "cpp_generic"
    checked = mode == "cpp_checked"
    head = HEADER
    if name in ("traits","commands"):
        head += "#include <vector>\n"
    if checked:
        head += """#include <cstdlib>
inline I add(I a,I b) {
    I r;
    if (__builtin_add_overflow(a,b,&r)) std::abort();
    return r;
}
"""
        if name == "composition":
            head += """inline I mul(I a,I b) {
    I r;
    if (__builtin_mul_overflow(a,b,&r)) std::abort();
    return r;
}
"""
    if name == "composition":
        if generic:
            head += """template<class F,class G> auto compose(F f,G g) {
    return [=](I x){return g(f(x));};
}
"""
            body = """    auto plus = [bias](I x){return x+bias;};
    auto score = compose(compose(plus,[](I x){return 2*x;}),[](I x){return x*x;});
    for(I i=0;i<n;++i) total += score(i%4093);
"""
        elif checked:
            body = """    for(I i=0;i<n;++i) {
        const I y=mul(2,add(i%4093,bias));
        total=add(total,mul(y,y));
    }
"""
        else:
            body = """    for(I i=0;i<n;++i) {
        const I y=2*(i%4093+bias);
        total += y*y;
    }
"""
    elif name == "traits":
        body = """    std::vector<I> v(n);
    for(I i=0;i<n;++i) v[i]=i%4093+bias;
"""
        if generic:
            head += """template<class T,class Combine>
T reduce(const std::vector<T>& v,T zero,Combine op) {
    for (T x:v) zero=op(zero,x);
    return zero;
}
"""
            body += "    total=reduce(v,I(0),[](I a,I b){return a+b;});\n"
        elif checked:
            body = body.replace("i%4093+bias","add(i%4093,bias)") + "    for(I x:v) total=add(total,x);\n"
        else:
            body += "    for(I x:v) total+=x;\n"
    elif name == "commands":
        if generic:
            head += """#include <variant>
#include <type_traits>
struct Put { I key, value; };
struct Add { I value; };
struct Reset {};
using Command=std::variant<Put,Add,Reset>;
"""
            body = """    std::vector<Command> ops;
    ops.reserve(n);
    for(I i=0;i<n;++i) {
        const I x=i%4093+bias;
        if(i%16==0) ops.emplace_back(Put{bias,x});
        else if(i%16==8) ops.emplace_back(Reset{});
        else ops.emplace_back(Add{x});
    }
    I state=0;
    for(const auto& op:ops) {
        state=std::visit([state](auto v)->I {
            if constexpr(std::is_same_v<decltype(v),Put>) return v.key+v.value;
            if constexpr(std::is_same_v<decltype(v),Add>) return state+v.value;
            return 0;
        },op);
        total+=state;
    }
"""
        else:
            head += """struct Command { I tag,key,value; };
"""
            body = """    std::vector<Command> ops;
    ops.reserve(n);
    for(I i=0;i<n;++i) {
        const I x=i%4093+bias;
        if(i%16==0) ops.push_back({0,bias,x});
        else if(i%16==8) ops.push_back({2,0,0});
        else ops.push_back({1,0,x});
    }
    I state=0;
    for(const auto& op:ops) {
        if(op.tag==0) state=op.key+op.value;
        else if(op.tag==1) state+=op.value;
        else state=0;
        total+=state;
    }
"""
            if checked:
                body = (body.replace("i%4093+bias","add(i%4093,bias)")
                        .replace("op.key+op.value","add(op.key,op.value)")
                        .replace("state+=op.value","state=add(state,op.value)")
                        .replace("total+=state","total=add(total,state)"))
    else:
        assert name == "generator"
        if generic:
            head += "#include <ranges>\n"
            body = """    auto seq=std::views::iota(I(0),n)
        | std::views::filter([](I i){return i%3!=0;})
        | std::views::transform([bias](I i){return i%4093+bias;});
    for (auto x:seq) total+=x;
"""
        elif checked:
            body = "    for(I i=0;i<n;++i) if(i%3) total=add(total,add(i%4093,bias));\n"
        else:
            body = "    for(I i=0;i<n;++i) if(i%3) total+=i%4093+bias;\n"
    return head + MAIN + body + END


@lru_cache(maxsize=None)
def expected(name, n, bias):
    values = (i%4093 + bias for i in range(n))
    if name == "composition":
        result = 4*sum(v*v for v in values)
    elif name == "traits":
        result = sum(values)
    elif name == "generator":
        result = sum(x for i,x in enumerate(values) if i%3)
    else:
        result = 0
        for i,x in enumerate(values):
            if not i%8:
                state = 0 if i%16 else bias+x
            else:
                state += x
            result += state
    assert abs(result) < 2**63
    return f"{result}\n".encode()


def audit(code, exe):
    flags = (b"std::function<", b"std::any", b"virtual ", b"ez_cost", b"ez_trace", b"ez_contract",
             b"co_yield", b"<coroutine>")
    assert all(f not in code for f in flags)
    wrappers = sorted(set(re.findall(rb"\bez_fn\d+\w*\(", code)))
    calls = None
    if shutil.which("objdump"):
        asm = subprocess.check_output(["objdump", "-d", "-C", exe], timeout=60)
        main = re.search(rb"(?m)^[0-9a-f]+ <main>:\n(.*?)(?:\n\n|\Z)", asm, re.S)
        if main:
            calls = len(re.findall(rb"(?m)\b(?:callq?|bl|jal)\s[^\n]*<ez_fn\d+", main[1]))
    return dict(main_direct_ez_calls=calls, emitted_helpers=len(wrappers),
                vector_in_source=b"std::vector<" in code, variant_in_source=b"std::variant<" in code,
                forbidden_markers=False)


def build(args, wd, name, mode):
    ez = mode.startswith("ez")
    source = (ez_source(name, mode == "ez_direct") if ez else cpp_source(name, mode)).encode()
    ezfile = wd/(mode+".ez")
    cpp = wd/(mode+".cpp")
    exe = wd/mode
    (ezfile if ez else cpp).write_bytes(source)
    t0 = perf_counter_ns()
    if ez:
        subprocess.run([args.ezc,"export",ezfile,"--target","cpp","--release","-o",cpp],
                       check=True, timeout=90)
    t1 = perf_counter_ns() if ez else t0
    subprocess.run([args.cxx, *FLAGS, cpp, "-o", exe], check=True, timeout=180)
    t2 = perf_counter_ns()
    code = cpp.read_bytes()
    meta = dict(source=sizes(source, not ez), cpp=sizes(code,True), binary_bytes=exe.stat().st_size,
                binary_sha256=digest(exe.read_bytes()), export_ns=t1-t0, native_ns=t2-t1, build_ns=t2-t0)
    if ez:
        checks = meta["release"] = audit(code, exe)
        assert checks["vector_in_source"] == (name in ("traits", "commands")), (name, checks)
        assert checks["variant_in_source"] == (name == "commands"), (name, checks)
    return meta


def validate(wd, name):
    cases = [(0,19),(1,0),(2,-7),(3,41),(8,5),(9,5),(16,-3),(17,-3),(4092,0),(4093,9),(4094,12)]
    rng = random.Random(SEED)
    cases += [(rng.randrange(1,20000),rng.randint(-97,97)) for _ in range(16)]
    evidence = bytearray()
    for n,bias in cases:
        raw, goal = f"{n} {bias}\n".encode(), expected(name,n,bias)
        for mode in MODES:
            got = subprocess.check_output([wd/mode], input=raw, timeout=30)
            assert got==goal, (name,mode,n,bias,goal,got)
        evidence.extend(raw+goal)
    return dict(cases_per_mode=len(cases), inputs_and_answers_sha256=digest(bytes(evidence)))


def measure(wd, name, n, args):
    bias = 31
    raw = f"{n} {bias}\n".encode()
    answer = expected(name,n,bias)
    (wd/"stdin").write_bytes(raw)
    trials = 2 if args.quick else TRIALS
    order = list(MODES)
    random.Random(SEED+n+list(LARGE).index(name)).shuffle(order)
    samples = {mode:[] for mode in MODES}
    schedule = []
    before = os.getloadavg()
    # Each complete block of ten measurements puts every variant in
    # every launch position twice. The two adjacent orders are reversed.
    for i in range(-WARMUPS, trials):
        start = (i//2)%len(order)
        cycle = order[start:]+order[:start]
        if i%2:
            cycle.reverse()
        schedule.append(cycle)
        for mode in cycle:
            samples[mode].append(run(wd, mode, answer))
    after = os.getloadavg()
    results = {}
    for mode, rows in samples.items():
        used = rows[WARMUPS:]
        results[mode] = dict(samples=rows, wall_ns=summary([r[0] for r in used]),
                             peak_bytes=summary([r[3] for r in used]),
                             cpu_us=summary([r[1]+r[2] for r in used]),
                             max_peak_bytes=max(r[3] for r in used))
    ref = results["cpp"]
    for mode, row in results.items():
        t = row["wall_ns"]["median"]/ref["wall_ns"]["median"]
        m = row["peak_bytes"]["median"]/ref["peak_bytes"]["median"]
        row.update(time_ratio=t, memory_ratio=m, time_goal_1_2=t<=1.2, memory_goal_1_2=m<=1.2)
    relative = {mode:results["ez"]["wall_ns"]["median"]/row["wall_ns"]["median"]
                for mode,row in results.items()}
    print(name, n, "ez / cpp", round(relative["cpp"],3), "ez / direct ez", round(relative["ez_direct"],3),
          "RSS", round(results["ez"]["memory_ratio"],3), flush=True)
    return dict(n=n, bias=bias, answer=int(answer), correct=True, input_sha256=digest(raw),
                output_sha256=digest(answer), before_loadavg=before, after_loadavg=after, schedule=schedule,
                results=results, ez_relative_wall=relative)


def fragments(name):
    def clean(text):
        return [s.strip() for s in text.splitlines() if s.strip() and not s.lstrip().startswith("#")]
    entry = "streams" if name == "generator" else name
    example = EX/(entry+".ez")
    original = clean(example.read_text(encoding="utf8"))
    composed, control = (clean(ez_source(name, direct)) for direct in (False, True))
    def same(left, right):
        matching = SequenceMatcher(a=left,b=right,autojunk=False)
        return sum(k.size for k in matching.get_matching_blocks())
    return dict(example=example.name, example_sha256=digest(example.read_bytes().replace(b"\r\n",b"\n")),
                from_example=same(original,composed), lines=len(composed), direct_lines=len(control),
                unchanged_from_direct=same(control,composed))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ezc", type=Path, required=True)
    p.add_argument("--cxx", default="g++")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--quick", action="store_true")
    p.add_argument("--cpu", type=int, help="pin this process and its children to one allowed CPU")
    p.add_argument("--only", choices=list(LARGE), help="run a single workload")
    args = p.parse_args()
    if not __debug__ or sys.platform != "linux" or args.out.exists():
        p.error("Linux with assertions and a fresh output file are required")
    if args.cpu is not None:
        if args.cpu not in os.sched_getaffinity(0):
            p.error("CPU is not available to this process")
        os.sched_setaffinity(0,{args.cpu})
    args.ezc = args.ezc.resolve(strict=True)
    binary_sha = digest(args.ezc.read_bytes())
    workloads = [args.only] if args.only else list(LARGE)
    reports = {}
    with tempfile.TemporaryDirectory(prefix="ez-composition-") as tmp:
        wd = Path(tmp)
        subprocess.run([args.cxx,*FLAGS,HERE/"measure.cpp","-o",wd/"measure"], check=True, timeout=120)
        for name in workloads:
            names = list(MODES)
            random.Random(SEED+list(LARGE).index(name)).shuffle(names)
            builds = {mode:build(args,wd,name,mode) for mode in names}
            checked = validate(wd, name)
            origin = EX/(name+".ez")
            inputs = (65536,) if args.quick else (65536, LARGE[name])
            reports[name] = dict(builds=builds, build_order=names, validation=checked,
                                 fragments=fragments(name),
                                 cases=[measure(wd,name,n,args) for n in inputs])
    assert binary_sha == digest(args.ezc.read_bytes())
    cpu = next((s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    report = dict(version=1, seed=SEED, correct=True, quick=args.quick, only=args.only, cpu=cpu,
                  affinity=sorted(os.sched_getaffinity(0)), platform=platform.platform(),
                  compiler=subprocess.check_output([args.cxx,"--version"],text=True).splitlines()[0], flags=FLAGS,
                  python=platform.python_version(), ezc_sha256=binary_sha,
                  files_sha256={p.name:digest(p.read_bytes()) for p in (Path(__file__),HERE/"measure.cpp",HERE/"intervals.py")},
                  warmups=WARMUPS, trials=2 if args.quick else TRIALS,
                  run_columns=["wall_ns","user_us","system_us","peak_bytes"], workloads=reports)
    with args.out.open("x",encoding="utf8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
