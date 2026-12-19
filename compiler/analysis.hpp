#pragma once
#include "ir.hpp"
#include <algorithm>
#include <cstdint>
#include <limits>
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

inline void calls(const ir::Expr &expr, std::vector<int> &todo) {
    if (expr.op == ir::Op::Call)
        todo.push_back(expr.id);
    for (const auto &arg : expr.args)
        calls(arg, todo);
}
inline void visit(ir::Block &block, std::vector<int> &todo, bool optimize) {
    for (auto &s : block) {
        for (auto &arg : s.args) {
            if (optimize)
                fold(arg);
            calls(arg, todo);
        }
        visit(s.body, todo, optimize);
        visit(s.other, todo, optimize);
    }
}

// Function IDs are dense in declaration order before this pass. IDs remain
// stable for diagnostics and recursion even when some declarations disappear.
inline void run(ir::Program &p, bool optimize) {
    std::vector<int> todo;
    std::set<int> reachable;
    visit(p.main, todo, optimize);
    while (!todo.empty()) {
        const int id = todo.back();
        todo.pop_back();
        if (reachable.insert(id).second)
            visit(p.functions.at(id).body, todo, optimize);
    }
    std::erase_if(p.functions, [&](const ir::Function &f) { return !reachable.contains(f.id); });
}
} // namespace analysis
