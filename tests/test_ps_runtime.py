"""Compile the actual emitted C++20 fragments, independent of AL parsing and lowering."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


EMITTER = r'''
#include "ps_runtime.hpp"
#include <cassert>
#include <iostream>
int main() {
    using backend::psRuntime;
    assert(psRuntime({"Arr"}).empty());
    for (std::string name : {"DSU", "Fenwick", "SegTree"}) {
        auto src = psRuntime({name});
        for (std::string type : {"DSU", "Fenwick", "SegTree"})
            assert((src.find("struct " + type) != std::string::npos) == (name == type));
    }
    std::cout << psRuntime({"DSU","Fenwick","SegTree"});
}
'''

START = r'''
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <exception>
#include <limits>
#include <utility>
#include <vector>
namespace al {
using I = std::int64_t;
struct Failure { int line; const char *message; };
[[noreturn]] void die(int l, const char *s) { throw Failure{l,s}; }
unsigned additions = 0;
I add(I a, I b, int l) {
    ++additions;
    I r;
    if (__builtin_add_overflow(a,b,&r)) die(l,"integer overflow");
    return r;
}
I sub(I a, I b, int l) {
    I r;
    if (__builtin_sub_overflow(a,b,&r)) die(l,"integer overflow");
    return r;
}
'''

TESTS = r'''
} // namespace al
#include <cassert>
#include <random>
#include <string_view>
#include <type_traits>
using namespace al;
using Sum = SegTree<al::add,0>;
static_assert(!std::is_copy_constructible_v<Fenwick> &&
              !std::is_copy_constructible_v<DSU> &&
              !std::is_copy_constructible_v<Sum>);
constexpr I low = std::numeric_limits<I>::min(), high = std::numeric_limits<I>::max();

template<class F> void fails(std::string_view msg, F test) {
    try { test(); }
    catch (Failure e) { assert(e.line == 17 && e.message == msg); return; }
    assert(false);
}

// Affine maps modulo 11. The pair (a,b) representing ax+b is encoded as 11a+b.
I compose(I x, I y, int) {
    return (x/11 * (y/11) % 11)*11 + ((x%11)*(y/11) + y%11)%11;
}
using Ordered = SegTree<compose,11>;

void exercise(I start, int n, std::mt19937 &rng) {
    const I end = start+n;
    std::vector<I> labels(n), vals(n), maps(n);
    for (int i=0; i<n; ++i) {
        labels[i] = start+i;
        vals[i] = I(rng()%101)-50;
        maps[i] = rng()%121;
    }
    DSU d(start,end,1);
    Fenwick f(start,end,1,vals);
    Sum t(start,end,1,vals);
    Ordered ordered(start,end,1,maps);
    for (int step=0; ; ++step) {
        for (int i=0; i<=n; ++i) {
            I sum = 0, affine = 11;
            for (int j=i; j<=n; ++j) {
                assert(f.query(start+i,start+j,2) == sum);
                assert(t.query(start+i,start+j,2) == sum);
                assert(ordered.query(start+i,start+j,2) == affine);
                if (!i) assert(f.prefix(start+j,2) == sum);
                if (j<n) { sum += vals[j]; affine = compose(affine,maps[j],2); }
            }
            if (i<n) {
                assert(d.find(start+i,2) == labels[i]);
                assert(d.size(start+i,2) == std::count(labels.begin(),labels.end(),labels[i]));
                for (int j=0; j<n; ++j)
                    assert(d.same(start+i,start+j,2) == (labels[i]==labels[j]));
            }
        }
        if (!n || step==50) break;
        int i = rng()%n, j = rng()%n;
        I a = labels[i], b = labels[j];
        assert(d.unite(start+i,start+j,3) == (a!=b));
        if (std::count(labels.begin(),labels.end(),a) < std::count(labels.begin(),labels.end(),b))
            std::swap(a,b);
        std::replace(labels.begin(),labels.end(),b,a);
        I delta = I(rng()%101)-50;
        f.add(start+i,delta,3);
        t.set(start+i,vals[i]+=delta,3);
        ordered.set(start+j,maps[j]=rng()%121,3);
    }
}

int main() {
    std::mt19937 rng(20261219);
    for (int n : {0,1,2,3,7,8,9,16,17,31,32,33}) {
        exercise(-9,n,rng);
        exercise(low,n,rng);
        exercise(high-n,n,rng);
    }
    DSU d(-1,-1,1);
    Fenwick f(-2,2,1);
    Ordered t(-2,2,1);
    assert(f.query(-2,2,1)==0 && t.query(-2,2,1)==11);
    fails("invalid index",[&]{d.find(-1,17);});
    fails("invalid index",[&]{f.add(2,0,17);});
    fails("invalid index",[&]{t.set(low,0,17);});
    fails("invalid range",[&]{f.query(1,0,17);});
    fails("invalid range",[&]{t.query(high,high,17);});
    fails("invalid range",[&]{f.prefix(-3,17);});
    fails("reversed domain",[]{DSU(1,0,17);});
    fails("initial length mismatch",[]{Fenwick(0,1,17,{});});
    fails("initial length mismatch",[]{Sum(0,0,17,{1});});
    fails("data structure too large",[]{DSU(low,high,17);});
    fails("data structure too large",[]{Fenwick(0,std::vector<I>{}.max_size(),17);});
    fails("data structure too large",[]{Sum(0,std::vector<I>{}.max_size(),17);});
    fails("integer overflow",[]{Fenwick(0,2,17,{high,1});});
    fails("integer overflow",[]{Sum(0,2,17,{low,-1});});
    fails("integer overflow",[]{Fenwick(0,2,1,{high,0}).add(1,1,17);});
    fails("integer overflow",[]{Fenwick(0,2,1,{-1,high}).add(1,1,17);});
    fails("integer overflow",[]{Fenwick(0,4,1,{1,0,0,low}).add(3,-1,17);});
    fails("integer overflow",[]{Sum(0,2,1,{low,0}).set(1,-1,17);});
    fails("integer overflow",[]{Fenwick(0,3,1,{high,0,1}).prefix(3,17);});
    fails("integer overflow",[]{Fenwick(0,3,1,{low,high,1}).query(1,3,17);});
    fails("integer overflow",[]{Sum(0,4,1,{-1,high,1,-1}).query(1,3,17);});
    assert(Fenwick(0,3,1,{high,0,1}).query(3,3,17)==0);
    // Count arithmetic instead of timing a tiny fixture.
    std::vector<I> a(1024,1);
    additions = 0;
    Fenwick b(0,1024,1,a);
    assert(additions<=2048);
    additions = 0;
    Sum s(0,1024,1,a);
    assert(additions<=1024);
    additions = 0;
    b.add(0,7,1);
    s.set(0,8,1);
    assert(b.query(1,1023,1)==1022 && s.query(1,1023,1)==1022 && additions<=64);
}
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    parser.add_argument("--ubsan", action="store_true")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    include = here if (here/"ps_runtime.hpp").exists() else here.parent/"compiler"
    flags = [args.cxx, "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror", "-I", include]
    if args.ubsan:
        flags += ["-fsanitize=undefined", "-fno-sanitize-recover=all"]
    with tempfile.TemporaryDirectory() as temp:
        def compile_and_run(name, code):
            src = Path(temp)/(name+".cpp")
            exe = src.with_suffix(".exe" if os.name=="nt" else "")
            src.write_text(code, encoding="utf-8")
            subprocess.run([*flags, src, "-o", exe], check=True, timeout=120)
            return subprocess.check_output([exe], text=True, timeout=30)
        fragment = compile_and_run("emit", EMITTER)
        compile_and_run("test", START + fragment + TESTS)
    print("PASS: DSU, Fenwick, SegTree, ordered composition, extreme domains, checked sums")


if __name__ == "__main__":
    main()
