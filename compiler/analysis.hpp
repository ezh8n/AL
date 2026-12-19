#pragma once
#include "ir.hpp"
#include <algorithm>
#include <cstdint>
#include <limits>
#include <map>
#include <set>

namespace analysis {
// Preserve the operator span and the original operation on overflow. Neither
// division nor expressions that can observe a call, load or error are guessed.
inline void fold(ir::Expr &x) {
    for (auto &arg : x.args)
        fold(arg);
    if (x.op != ir::Op::Binary || x.args[0].op != ir::Op::Int || x.args[1].op != ir::Op::Int)
        return;
    const __int128 a = std::stoll(x.args[0].text), b = std::stoll(x.args[1].text);
    __int128 value;
    if (x.text == "+")
        value = a + b;
    else if (x.text == "-")
        value = a - b;
    else if (x.text == "*")
        value = a * b;
    else
        return;
    using I = std::int64_t;
    if (value < std::numeric_limits<I>::min() || value > std::numeric_limits<I>::max())
        return;
    x = {ir::Op::Int, Type::Int, x.span, std::to_string(static_cast<I>(value))};
}

using Domains = std::map<int, int>; // read-only induction variable -> array
inline void inspect(ir::Expr &expr, std::vector<int> &todo, const Domains &domains) {
    if (expr.op == ir::Op::Call)
        todo.push_back(expr.id);
    if (expr.op == ir::Op::Index && expr.args.size() == 2 && expr.args[1].op == ir::Op::Var) {
        auto found = domains.find(expr.args[1].id);
        if (found != domains.end() && found->second == expr.args[0].id)
            expr.domainIndex = found->first;
    }
    for (auto &arg : expr.args)
        inspect(arg, todo, domains);
}
inline void visit(ir::Block &block, std::vector<int> &todo, bool optimize, Domains &domains) {
    for (auto &s : block) {
        if (s.merge >= 0)
            todo.push_back(s.merge);
        for (auto &arg : s.args) {
            if (optimize)
                fold(arg);
            inspect(arg, todo, domains);
        }
        if (s.kind == ir::Kind::For) {
            const auto &lo = s.args[0], &hi = s.args[1];
            if (lo.op == ir::Op::Builtin && hi.op == ir::Op::Builtin && lo.text == "lo" &&
                hi.text == "end" && lo.args[0].id == hi.args[0].id)
                domains.emplace(s.id, lo.args[0].id);
        }
        visit(s.body, todo, optimize, domains);
        if (s.kind == ir::Kind::For)
            domains.erase(s.id);
        visit(s.other, todo, optimize, domains);
    }
}

// Function IDs are dense in declaration order before this pass. IDs remain
// stable for diagnostics and recursion even when some declarations disappear.
inline void run(ir::Program &p, bool optimize) {
    std::vector<int> todo;
    std::set<int> reachable;
    Domains domains;
    visit(p.main, todo, optimize, domains);
    while (!todo.empty()) {
        const int id = todo.back();
        todo.pop_back();
        if (reachable.insert(id).second)
            visit(p.functions.at(id).body, todo, optimize, domains);
    }
    std::erase_if(p.functions,
                  [&](const ir::Function &f) { return !f.external && !reachable.contains(f.id); });
}
} // namespace analysis
