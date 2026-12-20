#pragma once
#include "ir.hpp"
#include <map>

namespace analysis {
// A total argument path means that the parameter is evaluated exactly once,
// even on trapping input. The literal sibling cannot move a second effect.
class ScalarAdapters {
    std::map<int,ir::Expr> patterns;
    ir::Program &program;
    static bool candidate(const ir::Function &f) {
        if (f.external || f.params.size()!=1 || f.types[0]!=Type::Int || f.result!=Type::Int ||
            f.body.size()!=1 || f.body[0].kind!=ir::Kind::Return || f.body[0].args.size()!=1)
            return false;
        const auto &v=f.body[0].args[0];
        if (v.op!=ir::Op::Binary || (v.text!="+" && v.text!="-" && v.text!="*") ||
            v.args.size()!=2 || v.args[1].op!=ir::Op::Int || v.args[1].type!=Type::Int)
            return false;
        return v.args[0].op==ir::Op::Var && v.args[0].id==f.params[0] && v.args[0].type==Type::Int;
    }
    void expression(ir::Expr &x) {
        for (auto &a:x.args) expression(a);
        if (x.op!=ir::Op::Call || x.args.size()!=1 || !patterns.contains(x.id)) return;
        auto copy=patterns.at(x.id);
        auto &f=program.functions.at(x.id);
        program.adapters.emplace_back(x.span,f.name);
        copy.args[0]=std::move(x.args[0]);
        x=std::move(copy);
    }
  public:
    explicit ScalarAdapters(ir::Program &p):program(p) {
        for (const auto &f:p.functions)
            if (candidate(f)) patterns.emplace(f.id,f.body[0].args[0]);
    }
    void rewrite(ir::Block &body) {
        if (patterns.empty()) return;
        for (auto &s:body) {
            for (auto &e:s.args) expression(e);
            rewrite(s.body);
            rewrite(s.other);
        }
    }
};
} // namespace analysis
