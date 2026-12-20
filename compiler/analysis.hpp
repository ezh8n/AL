#pragma once
#include "ir.hpp"
#include "scalar_adapters.hpp"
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

// Use only the ranges of input scalars which are never overwritten. A
// possible store in any branch or nested loop invalidates that symbol for the
// entire analysis. Contracts are checked independently of this proof.
using Ranges = std::map<int, problem::Bounds>;
inline void discardWrites(const ir::Block &block, Ranges &ranges) {
    for (const auto &s : block) {
        if ((s.kind == ir::Kind::Store || s.kind == ir::Kind::Scope) && s.args[0].op == ir::Op::Var)
            ranges.erase(s.args[0].id);
        discardWrites(s.body, ranges);
        discardWrites(s.other, ranges);
    }
}
inline std::optional<problem::Bounds> bounds(const ir::Expr &x, const Ranges &ranges) {
    if (x.op == ir::Op::Int) {
        const auto n = std::stoll(x.text);
        return problem::Bounds{n, n};
    }
    if (x.op == ir::Op::Var && ranges.contains(x.id))
        return ranges.at(x.id);
    return {};
}
inline bool proven(const ir::Expr &x, const Ranges &ranges) {
    using O = ir::Op;
    if (x.op == O::Bool)
        return x.text == "true";
    if (x.op != O::Binary)
        return false;
    const auto &op = x.text;
    const auto &a = x.args.at(0), &b = x.args.at(1);
    if (op == "&&")
        return proven(a, ranges) && proven(b, ranges);
    if (op == "||")
        return proven(a, ranges);
    if (a.op == O::Var && b.op == O::Var && a.id == b.id)
        return op == "==" || op == "<=" || op == ">=";
    const auto left = bounds(a, ranges), right = bounds(b, ranges);
    if (!left || !right)
        return false;
    const bool le = left->hi <= right->lo, ge = left->lo >= right->hi;
    const bool lt = left->hi < right->lo, gt = left->lo > right->hi;
    return (op == "==" && le && ge) || (op == "!=" && (lt || gt)) ||
           (op == "<" && lt) || (op == ">" && gt) ||
           (op == "<=" && le) || (op == ">=" && ge);
}
inline Ranges inputs(const ir::Program &p) {
    Ranges ranges;
    if (p.spec) {
        for (const auto &field : p.spec->fields) {
            if (!field.axes.empty() || !field.values)
                continue;
            const auto &r = *field.values;
            if (r.lo.op == "int" && r.hi.op == "int" &&
                (r.lo.value < r.hi.value || (r.lo.value == r.hi.value && r.closed)))
                ranges.emplace(field.symbol, problem::limits(r, {}));
        }
        discardWrites(p.main, ranges);
    }
    return ranges;
}
inline void selectStorage(ir::Program &p) {
    for (auto [id,r] : inputs(p)) {
        for (auto t : {Type::I8,Type::U8,Type::I16,Type::U16,Type::I32,Type::U32}) {
            int bits=t==Type::I8 || t==Type::U8 ? 8 : t==Type::I16 || t==Type::U16 ? 16 : 32;
            const bool sign=t<Type::U8;
            std::int64_t cap=std::int64_t(1)<<(bits-sign);
            if (r.lo>=(sign?-cap:0) && r.hi<cap) {
                p.storage.emplace(id,t);
                break;
            }
        }
    }
}
inline void contracts(ir::Program &p) {
    const auto ranges=inputs(p);
    auto visitBlock = [&](const auto &self, const ir::Block &block) -> void {
        for (const auto &s : block) {
            if (s.kind == ir::Kind::Contract) {
                const bool boolean = s.op == "contract" || s.op == "invariant" || s.op == "ensures";
                auto predicate = s.args[0];
                fold(predicate);
                p.contracts.push_back({s.label, s.op, s.span, boolean && proven(predicate, ranges)});
                if (int(p.contracts.size()) != s.id + 1)
                    throw std::logic_error("invalid contract order");
            }
            self(self, s.body);
            self(self, s.other);
        }
    };
    for (const auto &f : p.functions)
        visitBlock(visitBlock, f.body);
    visitBlock(visitBlock, p.main);
}

// Conditional proof for straight-line descending loops. With a nonnegative
// invariant lower bound k and zero-based arrays covering the initial i,
// every executed iteration has 0 <= i-k <= i < end. Its last i-1 is >= -1.
// The caller must retain the original loop whenever the entry test fails.
struct DescendingRange {
    int counter, lower;
    std::set<int> arrays;

    static bool scalar(const ir::Expr &e) {
        return e.op == ir::Op::Var && e.type == Type::Int;
    }
    bool access(const ir::Expr &e) {
        using O = ir::Op;
        if (e.op != O::Index || e.type != Type::Int || e.text != "[]" || e.args.size() != 2)
            return false;
        const auto &a = e.args[0], &i = e.args[1];
        if (a.op != O::Var || a.type != Type::Array)
            return false;
        const bool direct = scalar(i) && i.id == counter;
        const bool offset = i.op == O::Binary && i.text == "-" &&
            scalar(i.args[0]) && i.args[0].id == counter &&
            scalar(i.args[1]) && i.args[1].id == lower;
        if (!direct && !offset)
            return false;
        arrays.insert(a.id);
        return true;
    }
    bool value(const ir::Expr &e) {
        if (e.op == ir::Op::Binary ||
            (e.op == ir::Op::Builtin && e.text == "wrapping_add" && e.args.size() == 2))
            return value(e.args[0]) && value(e.args[1]);
        return scalar(e) || e.op == ir::Op::Int || access(e);
    }
};

inline std::optional<DescendingRange> descending(const ir::Stmt &s) {
    using O = ir::Op;
    using K = ir::Kind;
    if (s.kind != K::While || s.body.size() < 2)
        return {};
    const auto &test = s.args[0];
    if (test.op != O::Binary || test.text != ">=" ||
        !DescendingRange::scalar(test.args[0]) || !DescendingRange::scalar(test.args[1]))
        return {};
    DescendingRange proof{test.args[0].id, test.args[1].id, {}};
    const auto &step = s.body.back();
    if (proof.counter == proof.lower || step.kind != K::Store || step.op != "-=" ||
        !DescendingRange::scalar(step.args[0]) || step.args[0].id != proof.counter ||
        step.args[1].op != O::Int || step.args[1].text != "1")
        return {};
    // No other scalar writes, calls, resizing, control transfers or observations.
    for (std::size_t i = 0; i + 1 < s.body.size(); ++i) {
        const auto &st = s.body[i];
        if (st.kind != K::Store || !proof.access(st.args[0]) || !proof.value(st.args[1]))
            return {};
    }
    return proof;
}

using Domains = std::map<int, int>; // read-only induction variable -> array
inline void inspect(ir::Expr &expr, std::vector<int> &todo, const Domains &domains) {
    if (expr.op == ir::Op::Call || (expr.op==ir::Op::Builtin && expr.text=="c:closure"))
        todo.push_back(expr.id);
    if (expr.op == ir::Op::Index && expr.text != "vector_index" && expr.args.size() == 2 && expr.args[1].op == ir::Op::Var) {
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
inline void run(ir::Program &p, bool optimize, bool specializeAdapters=false) {
    ScalarAdapters adapters(p);
    std::vector<int> todo;
    std::set<int> reachable;
    Domains domains;
    if (specializeAdapters) adapters.rewrite(p.main);
    visit(p.main, todo, optimize, domains);
    while (!todo.empty()) {
        const int id = todo.back();
        todo.pop_back();
        if (reachable.insert(id).second) {
            if (specializeAdapters) adapters.rewrite(p.functions.at(id).body);
            visit(p.functions.at(id).body, todo, optimize, domains);
        }
    }
    std::erase_if(p.functions,
                  [&](const ir::Function &f) { return !f.external && !reachable.contains(f.id); });
}
} // namespace analysis
