#pragma once
#include "ir.hpp"
#include "sema.hpp"

namespace dp {
using namespace hir;
using K = Kind;

// Expand after name resolution, before profile-specific erasure. All temporary
// symbols are fresh in the original HIR ID space, including in nested blocks.
struct Expansion {
    int &last;
    const Stmt &source;
    const Recurrence &d;
    Span at;
    int target;
    const vector<Expr> &a;

    Expansion(int &uid, const Stmt &s)
        : last(uid), source(s), d(*s.dp), at(s.span), target(s.id), a(s.args) {}

    Expr num(int x) const { return {Op::Int, Type::Int, at, std::to_string(x)}; }
    Expr flag(bool value) const { return {Op::Bool, Type::Bool, at, value ? "true" : "false"}; }
    Expr var(int id, Type t = Type::Int) const { return {Op::Var, t, at, "", id, true}; }
    Expr op(string text, Expr x, Expr y) const {
        return {Op::Binary, ast::prec(text) >= 5 ? Type::Int : Type::Bool, at, text, -1, false, {x,y}};
    }
    Expr cell(int id, vector<Expr> indices) const {
        indices.insert(indices.begin(), var(id, Type::Array));
        return {Op::Index, Type::Int, at, "[]", -1, true, std::move(indices)};
    }
    Stmt array(int id, vector<Expr> bounds) const {
        Stmt s{K::Let, at, id};
        s.shape = ast::Shape::HalfOpen;
        s.axes.assign(bounds.size() / 2, -1);
        s.args = std::move(bounds);
        s.args.push_back(num(0));
        return s;
    }
    Stmt let(int id, Expr value) const {
        return {K::Let, at, id, {}, ast::Shape::None, {value}};
    }
    Stmt set(Expr place, Expr value) const {
        return {K::Store, at, -1, "=", ast::Shape::None, {place, value}};
    }
    Stmt branch(Expr cond, Block yes, Block no = {}) const {
        return {K::If, at, -1, {}, ast::Shape::None, {cond}, std::move(yes), std::move(no)};
    }
    Stmt loop(int index, Expr lo, Expr hi, Block body) const {
        return {K::For, at, index, {}, ast::Shape::HalfOpen, {lo, hi}, std::move(body)};
    }
    Block reduction() {
        int first = ++last, limit = ++last, found = ++last, value = ++last;
        auto lo = var(first), end = var(limit), i = var(d.row), j = var(d.column);
        auto slot = cell(target, {i}), present = var(found, Type::Bool);
        Block result{let(first, a[0]), let(limit, a[1]), array(target, {lo, end})};
        Block update{set(slot, var(value)), set(present, flag(true))};
        Block empty{set(slot, a[4])};
        if (d.choice >= 0) {
            result.push_back(array(d.choice, {lo, end}));
            update.push_back(set(cell(d.choice, {i}), j));
            empty.push_back(set(cell(d.choice, {i}), i));
        }
        auto absent = op("==", present, flag(false));
        auto better = op(source.op == "max" ? ">" : "<", var(value), slot);
        auto accept = branch(op("or", absent, better), std::move(update));
        auto test = branch(a[2], {let(value, a[3]), std::move(accept)});
        result.push_back(loop(d.row, lo, end, {let(found, flag(false)),
            loop(d.column, lo, i, {std::move(test)}), branch(absent, std::move(empty))}));
        return result;
    }
    Block rows() {
        int height = ++last, width = ++last;
        auto h = var(height), w = var(width), i = var(d.row), j = var(d.column);
        auto dst = cell(target, {i, j});
        auto step = branch(op("==", i, num(0)), {set(dst, a[2])}, {set(dst, a[3])});
        return {let(height, a[0]), let(width, a[1]), array(target, {num(0), h, num(0), w}),
                loop(d.row, num(0), h, {loop(d.column, num(0), w, {std::move(step)})})};
    }
};

struct Planner {
    int last;
    std::vector<ir::Decision> &decisions;
    void run(Block &block) {
        Block result;
        for (auto &s : block) {
            if (!s.dp) {
                run(s.body);
                run(s.other);
                result.push_back(std::move(s));
                continue;
            }
            Expansion x(last, s);
            decisions.push_back({x.d.name, x.d.strategy, "reference", "ordered reference expansion", s.span});
            Block steps = s.op == "rows" ? x.rows() : x.reduction();
            result.insert(result.end(), std::make_move_iterator(steps.begin()), std::make_move_iterator(steps.end()));
        }
        block = std::move(result);
    }
};
} // namespace dp
