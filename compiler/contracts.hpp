#pragma once
#include "ir.hpp"
#include <sstream>

// Metadata is collected before reachability pruning, so an unused function
// still has a not_run row. No metadata survives lowering to Release.
namespace backend {
inline std::string contractPrelude(const ir::Program &p) {
    if (p.contracts.empty())
        return p.trace ? "namespace ez_contract { inline void summary(std::ostream&) {} }\n" : "";
    std::ostringstream out;
    out << R"ez(
#include <cstdint>
#include <cstdlib>
#include <initializer_list>
namespace ez_contract {
using I = std::int64_t;
struct Record {
    const char *id, *kind;
    int line, column;
    const char *proof, *evidence;
    std::uint64_t checks = 0;
    bool failed = false;
    I values[8]{};
    unsigned size = 0;
    [[noreturn]] void reject(const char *reason, std::initializer_list<I> witness) {
        failed = true;
        std::cerr << "ez:" << line << ':' << column << ": contract " << id
                  << " (" << kind << ") failed: " << reason;
        for (I v : witness) {
            values[size++] = v;
            std::cerr << ' ' << v;
        }
        std::cerr << '\n';
        std::exit(2);
    }
    bool check(bool ok) { ++checks; if (!ok) failed = true; return ok; }
    void require(bool ok, const char *reason, std::initializer_list<I> witness) {
        if (!check(ok)) reject(reason, witness);
    }
};
inline Record records[] = {
)ez";
    bool arrays = false, topo = false, monoid = false;
    for (const auto &c : p.contracts) {
        arrays |= c.kind == "sorted" || c.kind == "monotone" || c.kind == "nonnegative";
        topo |= c.kind == "topological";
        monoid |= c.kind == "monoid";
        out << "    {\"" << c.id << "\", \"" << c.kind << "\", " << c.span.line << ", "
            << c.span.column << ", \"" << (c.proven ? "proven" : "unknown") << "\", \""
            << (c.kind == "monoid" ? "finite" : "runtime") << "\"},\n";
    }
    out << "};\n";
    if (p.trace)
        out << R"ez(inline void summary(std::ostream& out) {
    for (const auto& c : records) {
        out << "C " << c.id << ' ' << c.kind << ' ' << c.line << ' ' << c.column << ' '
            << c.proof << ' ' << c.evidence << ' '
            << (c.failed ? "failed" : c.checks ? "passed" : "not_run") << ' ' << c.checks;
        for (unsigned j=0; j<c.size; ++j) out << ' ' << c.values[j];
        out << '\n';
    }
}
)ez";
    if (arrays)
        out << R"ez(inline void scan(Record& c, const auto& a, int mode) {
    ++c.checks;
    I prev = 0;
    for (I i=a.lo; i<a.hi; ++i) {
        const I v = a.v[i-a.lo];
        if (mode==1 && v<0) c.reject("negative weight", {i,v});
        if (mode==2 && v!=0 && v!=1) c.reject("expected binary predicate", {i,v});
        if (mode!=1 && i!=a.lo && prev>v) c.reject("descending pair", {i,prev,v});
        prev=v;
    }
}
)ez";
    if (topo)
        out << R"ez(inline void topological(Record& c, const auto& a, const auto& b, const auto& rank) {
    ++c.checks;
    if (a.lo!=b.lo || a.hi!=b.hi) c.reject("edge domains differ", {a.lo,a.hi,b.lo,b.hi});
    for (I i=a.lo; i<a.hi; ++i) {
        const I u=a.v[i-a.lo], v=b.v[i-b.lo];
        if (u<rank.lo || u>=rank.hi || v<rank.lo || v>=rank.hi)
            c.reject("vertex outside rank domain", {i,u,v});
        if (rank.v[u-rank.lo]>=rank.v[v-rank.lo])
            c.reject("edge violates topological rank", {i,u,v,rank.v[u-rank.lo],rank.v[v-rank.lo]});
    }
}
)ez";
    if (monoid)
        out << R"ez(inline void monoid(Record& c, auto merge, I unit, const auto& carrier) {
    const auto& xs=carrier.v;
    auto member=[&](I v) { for (I x:xs) if (v==x) return true; return false; };
    c.require(!xs.empty() && xs.size()<=32,"carrier length must be 1..32",{I(xs.size())});
    c.require(member(unit),"identity outside carrier",{unit});
    for (I x:xs) {
        const I l=merge(unit,x);
        c.require(l==x,"left identity",{unit,x,l});
        const I r=merge(x,unit);
        c.require(r==x,"right identity",{x,unit,r});
    }
    for (I x:xs) for (I y:xs) {
        const I xy=merge(x,y);
        c.require(member(xy),"closure",{x,y,xy});
    }
    for (I x:xs) for (I y:xs) for (I z:xs) {
        const I l=merge(merge(x,y),z);
        const I r=merge(x,merge(y,z));
        c.require(l==r,"associativity",{x,y,z,l,r});
    }
}
)ez";
    return out.str() + "} // namespace ez_contract\n";
}
} // namespace backend
