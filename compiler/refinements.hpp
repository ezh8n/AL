#pragma once
#include "sema.hpp"
#include "ir.hpp"

namespace refinement {
// A successful scan proves the order for this exact owned array on this
// path. Kill facts on an aliasing write or unknown call before moving them
// across control flow. Loop entries must also account for back edges.
using Facts = std::map<int,Span>;
using namespace hir;
inline void forget(const Expr &x,Facts &facts) {
    if (x.op==Op::Call) facts.clear();
    if (x.op==Op::Builtin && !x.args.empty() && x.args[0].type==Type::Array &&
        x.type==Type::Void && x.text!="require_sorted") facts.erase(x.args[0].id);
    for (const auto &a:x.args) forget(a,facts);
}
inline void writes(const Stmt &s,Facts &facts) {
    for (const auto &a:s.args) forget(a,facts);
    if ((s.kind==Kind::Store || s.kind==Kind::Scope) && !s.args.empty()) {
        const auto &dest=s.args[0];
        if (dest.op==Op::Index) facts.erase(dest.args[0].id);
    }
    for (auto &child:s.body) writes(child,facts);
    for (auto &child:s.other) writes(child,facts);
}
inline void check(const Expr &x,const Facts &facts,ir::Program &program) {
    if (x.op==Op::Builtin && x.text=="contains_sorted") {
        auto source=x.args[0].id;
        if (!facts.contains(source))
            fail(x.span,"missing sorted evidence: require_sorted after the last possible write");
        program.ordered.emplace_back(x.span,facts.at(source));
    }
    for (const auto &a:x.args) check(a,facts,program);
}
inline void block(const Block &body,ir::Program &program,Facts facts={}) {
    for (const auto &s:body) {
        if (s.kind==Kind::For || s.kind==Kind::Repeat || s.kind==Kind::While || s.kind==Kind::Scope)
            writes(s,facts);
        for (const auto &a:s.args) forget(a,facts);
        for (const auto &a:s.args) check(a,facts,program);
        if (!s.body.empty()) block(s.body,program,facts);
        if (!s.other.empty()) block(s.other,program,facts);
        writes(s,facts);
        if (s.kind==Kind::Effect && s.args[0].op==Op::Builtin && s.args[0].text=="require_sorted")
            facts[s.args[0].args[0].id]=s.span;
    }
}
} // namespace refinement
