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
    static bool variable(const Expr &x, int id) {
        return x.op == Op::Var && x.id == id;
    }
    static bool load(const Expr &x, int id, int index) {
        return x.op == Op::Index && x.args.size() == 2 &&
               variable(x.args[0], id) && variable(x.args[1], index);
    }
    static bool literal(const Expr &x, int n) {
        return x.op == Op::Int && x.text == std::to_string(n);
    }
    string tailsProof() const {
        if (d.choice >= 0) return "predecessor witnesses require ordered reduction";
        if (source.op != "max" || a[0].op != Op::Builtin || a[0].text != "lo" ||
            a[1].op != Op::Builtin || a[1].text != "end" ||
            !variable(a[1].args[0], a[0].args[0].id))
            return "requires max over exactly the source array domain";
        const auto &pred = a[2], &value = a[3];
        const int id = a[0].args[0].id;
        if (pred.op != Op::Binary || pred.text != "<" || !load(pred.args[0], id, d.column) ||
            !load(pred.args[1], id, d.row) || value.op != Op::Binary || value.text != "+" ||
            !load(value.args[0], target, d.column) || !literal(value.args[1], 1) || !literal(a[4], 1))
            return "requires pure strict LIS, unit step and empty value one";
        return {};
    }
    // smallest tail per length. Equal keys replace an existing tail, so
    // this computes every endpoint length without extending across ties.
    Block tails() {
        const auto i = var(d.row);
        const auto t = ++last, used = ++last, key = ++last, low = ++last, high = ++last, mid = ++last;
        auto zero = num(0), one = num(1), l = var(low), h = var(high), m = var(mid);
        auto len = a[0];
        len.text = "len";
        Stmt search{K::While, at};
        search.args = {op("<", l, h)};
        search.body = {let(mid, op("+", l, op("/", op("-", h, l), num(2)))),
                       branch(op("<", cell(t, {m}), var(key)),
                              {set(l, op("+", m, one))}, {set(h, m)})};
        Block body{let(key, a[2].args[1]), let(low, zero), let(high, var(used)), std::move(search),
                   set(cell(t, {l}), var(key)), set(cell(target, {i}), op("+", l, one)),
                   branch(op("==", l, var(used)), {set(var(used), op("+", l, one))})};
        return {array(target, {a[0], a[1]}), array(t, {zero, len}), let(used, zero),
                loop(d.row, a[0], a[1], std::move(body))};
    }

    static bool sameHeight(const Expr &x, const Expr &h) {
        return (h.op == Op::Var && variable(x, h.id)) ||
               (h.op == Op::Int && x.op == Op::Int && x.text == h.text);
    }
    bool finalRow(const Expr &x) const {
        if (x.op == Op::Int && a[0].op == Op::Int)
            return std::stoll(x.text) == std::stoll(a[0].text) - 1;
        return x.op == Op::Binary && x.text == "-" && sameHeight(x.args[0], a[0]) &&
               literal(x.args[1], 1);
    }
    // Use symbol identity even when a later nested block shadows the names.
    // Inspect every path, including assertions, unused branches and trace-only reads.
    bool uses(Expr &e, bool rewrite, bool step = false) const {
        if (e.op == Op::Index && variable(e.args[0], target)) {
            if ((!step && !finalRow(e.args[1])) || !uses(e.args[2], rewrite, step)) return false;
            if (rewrite) e.args[1] = op("%", e.args[1], num(2));
            return true;
        }
        if (variable(e, target)) return false;
        for (auto &arg : e.args)
            if (!uses(arg, rewrite, step)) return false;
        return true;
    }
    bool suffix(Block &b, size_t pos, bool rewrite) const {
        for (; pos < b.size(); ++pos) {
            auto &s = b[pos];
            for (auto &e : s.args)
                if (!uses(e, rewrite)) return false;
            if (!suffix(s.body, 0, rewrite) || !suffix(s.other, 0, rewrite)) return false;
        }
        return true;
    }
    string rollingProof(Block &block, size_t next, const std::map<int, std::int64_t> &maxima) const {
        auto extent = [&](const Expr &e) -> std::int64_t {
            if (e.op == Op::Int) return std::stoll(e.text);
            if (e.op == Op::Var && maxima.contains(e.id)) return maxima.at(e.id);
            return -1;
        };
        auto h = extent(a[0]), w = extent(a[1]);
        if (h < 0 || w < 0 || static_cast<__int128>(h) * w > INT64_MAX / 8)
            return "unproven nonnegative extents or full-table size";
        if (!suffix(block, next, false))
            return "a later use may read history or the full table";
        return {};
    }
    Block rows(bool rolling) {

        int height = ++last, width = ++last;
        auto h = var(height), w = var(width), i = var(d.row), j = var(d.column);
        Expr extent = h, transition = a[3];
        if (rolling) {
            extent = {Op::Builtin, Type::Int, at, "min", -1, false, {h, num(2)}};
            if (!uses(transition, true, true)) throw std::logic_error("invalid row proof");
        }
        auto dst = cell(target, {rolling ? op("%", i, num(2)) : i, j});
        auto step = branch(op("==", i, num(0)), {set(dst, a[2])}, {set(dst, transition)});
        return {let(height, a[0]), let(width, a[1]), array(target, {num(0), extent, num(0), w}),
                loop(d.row, num(0), h, {loop(d.column, num(0), w, {std::move(step)})})};
    }
};

struct Planner {
    int last;
    std::vector<ir::Decision> &decisions;
    std::map<int, std::int64_t> maxima;
    void discardWrites(const Block &body) {
        for (const auto &s : body) {
            if ((s.kind == K::Store || s.kind == K::Scope) && s.args[0].op == Op::Var) maxima.erase(s.args[0].id);
            discardWrites(s.body);
            discardWrites(s.other);
        }
    }
    Planner(const hir::Program &program, std::vector<ir::Decision> &out)
        : last(program.lastSymbol), decisions(out) {
        if (program.spec) {
            for (const auto &f : program.spec->fields) {
                if (!f.axes.empty() || !f.values) continue;
                const auto &r = *f.values;
                if (r.lo.op == "int" && r.hi.op == "int" && r.lo.value >= 0 &&
                    (r.lo.value < r.hi.value || (r.closed && r.lo.value == r.hi.value)))
                    maxima[f.symbol] = r.hi.value - !r.closed;
            }
            discardWrites(program.main);
        }
    }
    void run(Block &block) {
        Block result;
        for (size_t pos = 0; pos < block.size(); ++pos) {
            auto &s = block[pos];
            if (!s.dp) {
                run(s.body);
                run(s.other);
                result.push_back(std::move(s));
                continue;
            }
            Expansion x(last, s);
            const auto &requested = x.d.strategy;
            const bool rows = s.op == "rows";
            string selected = "reference", reason = "ordered reference expansion";
            if ((requested == "tails" || requested == "auto") && !rows) {
                reason = x.tailsProof();
                if (reason.empty()) {
                    selected = "tails";
                    reason = "strict LIS over the same domain, no witness, lengths bounded by input size";
                }
            } else if ((requested == "rolling" || requested == "auto") && rows) {
                reason = x.rollingProof(block, pos + 1, maxima);
                if (reason.empty()) {
                    selected = "rolling";
                    reason = "bounded shape, previous row only, final row only after the recurrence";
                    if (!x.suffix(block, pos + 1, true)) throw std::logic_error("invalid DP lifetime proof");
                }
            } else if (requested != "reference")
                reason = "strategy does not match recurrence";
            decisions.push_back({x.d.name, requested, selected, reason, s.span});
            Block steps = selected == "tails" ? x.tails() : rows ? x.rows(selected == "rolling") : x.reduction();
            result.insert(result.end(), std::make_move_iterator(steps.begin()), std::make_move_iterator(steps.end()));
        }
        block = std::move(result);
    }
};
} // namespace dp
