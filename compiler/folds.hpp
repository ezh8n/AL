#pragma once
#include "ir.hpp"
#include <map>

namespace folds {
using namespace ir;
using O = Op;
using K = Kind;
using std::string;

inline bool var(const Expr &x, int id) { return x.op == O::Var && x.id == id; }
inline bool literal(const Expr &x, const char *n) { return x.op == O::Int && x.text == n; }
inline Expr integer(Span at, int x) { return {O::Int,Type::Int,at,std::to_string(x)}; }
inline Expr local(Span at, int id) { return {O::Var,Type::Int,at,"",id}; }
inline bool operation(const Expr &x, const char *name) {
    return x.op == O::Builtin && x.text == name;
}
inline bool readsByte(const Expr &x, int source, int i) {
    return operation(x,"byte") && var(x.args[0],source) && var(x.args[1],i);
}
inline bool call(const Expr &x) {
    if (x.op == O::Call) return true;
    for (const auto &a : x.args)
        if (call(a)) return true;
    return false;
}
// No user calls, resizes, aliased writes, loop-control changes or instrumentation.
// A new or unknown statement is a barrier unless explicitly accounted for.
inline bool stable(const Block &b, int source) {
    for (auto &s : b) {
        if (s.kind == K::Store) {
            if (s.args[0].op != O::Var || s.args[0].id == source) return false;
        } else if (s.kind != K::Let && s.kind != K::Print && s.kind != K::If && s.kind != K::Assert)
            return false;
        for (auto &x : s.args) if (call(x)) return false;
        if (!stable(s.body,source) || !stable(s.other,source)) return false;
    }
    return true;
}
inline void reuse(Expr &x, int source, int i, int temp) {
    if (readsByte(x,source,i)) x = local(x.span,temp);
    else for (auto &a : x.args) reuse(a,source,i,temp);
}

struct Planner {
    Program &p;
    int &uid;
    bool reference;
    void plan(Stmt &loop, Block &before) {
        const auto &lo = loop.args[0], &hi = loop.args[1];
        string request = reference ? "reference" : loop.op.empty() ? "auto" : loop.op;
        const bool bytes = literal(lo,"0") && operation(hi,"bytes") && hi.args[0].op == O::Var;
        const bool array = operation(lo,"lo") && operation(hi,"end") &&
                           lo.args[0].op == O::Var && var(hi.args[0],lo.args[0].id);
        const int source = bytes || array ? hi.args[0].id : -1;
        int cached = -1;
        std::map<string,int> counts;
        Block body, tail;
        bool relevant = false;
        const bool safe = source >= 0 && !p.trace && stable(loop.body,source);
        for (auto &s : loop.body) {
            if (s.kind == K::Let && s.args.size()==1 && s.args[0].op == O::Builtin &&
                s.args[0].text.starts_with("fold:") && var(s.args[0].args[1],loop.id)) {
                relevant = true;
                auto &f = s.args[0];
                auto &a = f.args;
                const auto at = f.span;
                const auto &pred = a[2];
                const bool count = bytes && operation(f,"fold:count") && a.size()==4 && literal(a[0],"0") &&
                    pred.op == O::Binary && pred.text=="==" && readsByte(pred.args[0],source,f.id) &&
                    pred.args[1].op==O::Int;
                const bool sum = array && operation(f,"fold:sum") && a.size()==4 &&
                    operation(a[0],"lo") && var(a[0].args[0],source) &&
                    pred.op==O::Bool && pred.text=="true" &&
                    a[3].op==O::Index && a[3].args.size()==2 && a[3].text=="[]" &&
                    var(a[3].args[0],source) && var(a[3].args[1],f.id);
                const bool prefix = request!="reference" && safe && (count || sum);
                const string reason = request=="reference" ? "requested reference traversal" :
                    p.trace ? "trace preserves reference traversal" :
                    !(count || sum) ? "range, predicate or projection not proven" :
                    !safe ? "possible mutation, effect or control transfer" :
                    count ? "stable bytes, increasing half-open prefix, pure literal comparison" :
                    "fixed axis, stable reads, same checked left-to-right additions";
                p.aggregates.push_back({f.text.substr(5),request,prefix?"prefix":"reference",reason,
                    prefix?"O(N)":(count||sum)?"O(N^2)":"UNKNOWN",
                    (count||sum)?"O(1)":"UNKNOWN",at});
                if (prefix && count) {
                    if (cached<0) cached=++uid;
                    const auto &key = pred.args[1].text;
                    if (!counts.contains(key)) {
                        int acc = counts[key] = ++uid;
                        before.push_back({K::Let,at,acc,"",{integer(at,0)}});
                        auto test = pred;
                        test.args[0] = local(at,cached);
                        Stmt inc{K::Store,at,-1,"+=",{local(at,acc),integer(at,1)}};
                        inc.label = "bounded-count";
                        tail.push_back({K::If,at,-1,"",{test},{inc}});
                    }
                    f = local(at,counts.at(key));
                } else if (prefix) {
                    // Update just before the original demand. In particular we never add
                    // the last element or evaluate a later failing addition eagerly.
                    int acc = ++uid;
                    before.push_back({K::Let,at,acc,"",{integer(at,0)}});
                    auto load = a[3];
                    load.args[1] = {O::Binary,Type::Int,at,"-",-1,{local(at,loop.id),integer(at,1)}};
                    Expr test{O::Binary,Type::Bool,at,">",-1,{local(at,loop.id),lo}};
                    Stmt inc{K::Store,at,-1,"+=",{local(at,acc),load}};
                    body.push_back({K::If,at,-1,"",{test},{inc}});
                    f = local(at,acc);
                }
            }
            body.push_back(std::move(s));
        }
        if (!relevant && request=="prefix")
            p.aggregates.push_back({"loop",request,"reference","no unconditional prefix binding","UNKNOWN","UNKNOWN",loop.span});
        if (cached>=0) {
            auto rewrite = [&](auto &self, Block &b) -> void {
                for (auto &s : b) {
                    for (auto &x : s.args) reuse(x,source,loop.id,cached);
                    self(self,s.body);
                    self(self,s.other);
                }
            };
            rewrite(rewrite,body);
            Expr read{O::Builtin, Type::Int,loop.span,"byte",-1,{hi.args[0],local(loop.span,loop.id)}};
            read.domainIndex = loop.id;
            body.insert(body.begin(),{K::Let,loop.span,cached,"",{read}});
            body.insert(body.end(),tail.begin(),tail.end());
        }
        loop.body = std::move(body);
    }
    // Adjacent full counts of fixed bytes on one string cannot fail or alias.
    // Their counters never exceed the representable, nonnegative string length.
    static int full(const Stmt &s) {
        if (s.kind!=K::Let || s.args.size()!=1) return -1;
        const auto &f=s.args[0];
        if (!operation(f,"fold:count") || f.args.size()!=4 || !literal(f.args[0],"0") ||
            !operation(f.args[1],"bytes") || f.args[1].args[0].op != O::Var) return -1;
        const auto &pred=f.args[2];
        int id=f.args[1].args[0].id;
        return pred.op==O::Binary && pred.text=="==" && pred.args[1].op==O::Int &&
               readsByte(pred.args[0],id,f.id) ? id : -1;
    }
    void fuse(Block &b) {
        if (p.trace || reference) return;
        Block out;
        for (size_t i=0; i<b.size();) {
            int source=full(b[i]);
            size_t j=i+1;
            if (source>=0) while (j<b.size() && full(b[j])==source) ++j;
            if (j==i+1) { out.push_back(std::move(b[i++])); continue; }
            const auto &f=b[i].args[0];
            const int index=++uid, cached=++uid;
            Stmt loop{K::For,f.span,index,"",{f.args[0],f.args[1]}};
            Expr load{O::Builtin,Type::Int,f.span,"byte",-1,{f.args[1].args[0],local(f.span,index)}};
            load.domainIndex = index;
            loop.body.push_back({K::Let,f.span,cached,"",{load}});
            for (; i<j; ++i) {
                auto &s=b[i];
                auto pred=s.args[0].args[2];
                pred.args[0]=local(s.span,cached);
                Stmt inc{K::Store,s.span,-1,"+=",{local(s.span,s.id),integer(s.span,1)}};
                inc.label="bounded-count";
                loop.body.push_back({K::If,s.span,-1,"",{pred},{inc}});
                s.args[0]=integer(s.span,0);
                out.push_back(std::move(s));
            }
            p.fusions.push_back(loop.span);
            out.push_back(std::move(loop));
        }
        b=std::move(out);
    }
    void run(Block &b) {
        fuse(b);
        Block out;
        for (auto &s : b) {
            run(s.body);
            run(s.other);
            if (s.kind==K::For && s.args.size()==2 && !s.op.empty()) plan(s,out);
            out.push_back(std::move(s));
        }
        b = std::move(out);
    }
};
} // namespace folds
