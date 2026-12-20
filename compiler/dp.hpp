#pragma once
#include "ir.hpp"
#include "sema.hpp"

namespace dp {
using namespace hir;
using K = Kind;
using Bounds = std::map<int, std::int64_t>;
using Fields = std::map<int, const problem::Field *>;

// Expand after name resolution, before profile-specific erasure. All temporary
// symbols are fresh in the original HIR ID space, including in nested blocks.
struct Expansion {
    int &last;
    const Stmt &source;
    const Recurrence &d;
    Span at;
    int target;
    const vector<Expr> &a;
    std::int64_t period = 2;
    int periodId = -1;
    std::optional<Expr> runtimePeriod;

    Expansion(int &uid, const Stmt &s)
        : last(uid), source(s), d(*s.dp), at(s.span), target(s.id), a(s.args) {}

    Expr num(std::int64_t x) const { return {Op::Int, Type::Int, at, std::to_string(x)}; }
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
    static bool binary(const Expr &x, const string &name) {
        return x.op == Op::Binary && x.text == name;
    }
    static bool successor(const Expr &x) {
        return binary(x, "+") && literal(x.args[1], 1) && x.args[0].op == Op::Var;
    }
    static std::int64_t extent(const Expr &e, const Bounds &maxima) {
        if (e.op == Op::Int) return std::stoll(e.text);
        if (e.op == Op::Var && maxima.contains(e.id)) return maxima.at(e.id);
        if (successor(e) && maxima.contains(e.args[0].id) && maxima.at(e.args[0].id) < INT64_MAX)
            return maxima.at(e.args[0].id) + 1;
        return -1;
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
        if (successor(a[0]) && variable(x, a[0].args[0].id)) return true;
        if (x.op == Op::Int && a[0].op == Op::Int)
            return std::stoll(x.text) == std::stoll(a[0].text) - 1;
        return x.op == Op::Binary && x.text == "-" && sameHeight(x.args[0], a[0]) &&
               literal(x.args[1], 1);
    }
    Expr ringSize() const { return periodId < 0 ? num(period) : var(periodId); }
    struct RowSlots {
        Block prefix;
        std::map<std::pair<int,std::int64_t>, int> ids;
    };
    // The row number and all distances are immutable for the entire row.
    // i-k cannot overflow for i>=0 and 1<=k<=INT64_MAX. Only precompute this
    // arithmetic, never the loads, column expressions or branch predicates.
    Expr slot(const Expr &index, RowSlots &slots) const {
        const auto &k = index.args[1];
        auto key = std::make_pair(k.id, k.op == Op::Int ? std::stoll(k.text) : 0);
        auto [it, fresh] = slots.ids.try_emplace(key, -1);
        if (fresh) {
            it->second = ++last;
            slots.prefix.push_back(let(it->second, op("%", index, ringSize())));
        }
        return var(it->second);
    }
    // Use symbol identity even when a later nested block shadows the names.
    // Inspect every path, including assertions, unused branches and trace-only reads.
    bool uses(Expr &e, bool rewrite, bool step = false, bool compact = false, bool single = false,
              RowSlots *slots = nullptr) const {
        if (e.op == Op::Index && variable(e.args[0], target)) {
            if (!step && !finalRow(e.args[1])) return false;
            if (source.op == "series") {
                if (rewrite) e = var(target);
                return true;
            }
            // Grid and Arr diagnostics differ in Debug. Only convert a
            // final column access when its bound is proven at this use.
            if (compact && !literal(e.args[2], 0) && !sameHeight(e.args[2], a[1].args[0]))
                return false;
            if (!uses(e.args[2], rewrite, step, compact, single, slots)) return false;
            if (rewrite) {
                if (compact) e.args.erase(e.args.begin() + 1);
                else if (slots) e.args[1] = slot(e.args[1], *slots);
                else e.args[1] = single ? num(0) : op("%", e.args[1], ringSize());
            }
            return true;
        }
        if (variable(e, target)) return false;
        for (auto &arg : e.args)
            if (!uses(arg, rewrite, step, compact, single, slots)) return false;
        return true;
    }
    bool suffix(Block &b, size_t pos, bool rewrite, bool compact = false, bool single = false) const {
        for (; pos < b.size(); ++pos) {
            auto &s = b[pos];
            for (auto &e : s.args)
                if (!uses(e, rewrite, false, compact, single)) return false;
            if (!suffix(s.body, 0, rewrite, compact, single) || !suffix(s.other, 0, rewrite, compact, single)) return false;
        }
        return true;
    }
    string rollingProof(Block &block, size_t next, const Bounds &maxima) const {
        auto h = extent(a[0], maxima), w = extent(a[1], maxima);
        if (h < 0 || w < 0 || static_cast<__int128>(h) * w > INT64_MAX / 8)
            return "unproven nonnegative extents or full-table size";
        if (!suffix(block, next, false))
            return "a later use may read history or the full table";
        return {};
    }
    bool lag(const Expr &e, int distance) const {
        return binary(e, "-") && variable(e.args[0], d.row) && literal(e.args[1], distance);
    }

    // The only loads allowed in a reordered row are from checked, unmodified
    // ProblemSpec arrays. Both one field per attribute and fixed columns work.
    std::int64_t attribute(const Expr &e, int rowCount, const Fields &inputs,
                           const problem::ProblemSpec &spec) const {
        if (e.op != Op::Index || e.text!="[]" || e.args[0].op!=Op::Var ||
            e.args[0].type!=Type::Array || !inputs.contains(e.args[0].id) || !lag(e.args[1], 1)) return -1;
        const auto &f = *inputs.at(e.args[0].id);
        if (!f.values || f.axes.empty() || f.axes.size() > 2 || e.args.size()!=f.axes.size()+1)
            return -1;
        const auto &axis = f.axes[0];
        if (axis.closed || axis.lo.op != "int" || axis.lo.value != 0 || axis.hi.op != "field" ||
            spec.fields.at(axis.hi.field).symbol != rowCount) return -1;
        if (f.axes.size() == 2) {
            const auto &col = f.axes[1];
            if (col.lo.op != "int" || col.hi.op != "int" || e.args[2].op != Op::Int) return -1;
            auto j = std::stoll(e.args[2].text);
            if (j < col.lo.value || j > col.hi.value || (j == col.hi.value && !col.closed)) return -1;
        }
        const auto &r = *f.values;
        if (r.lo.op != "int" || r.hi.op != "int" || r.lo.value < 0) return -1;
        if (r.hi.value < 0) return -1;
        return r.hi.value - !r.closed;
    }
    struct Item { Expr weight, value; };
    string descendingProof(const Bounds &maxima, const Fields &inputs,
                           const problem::ProblemSpec *spec, Item &item) const {
        // 0 then when(j >= W, max(D[i-1,j], D[i-1,j-W] + V), D[i-1,j])
        const auto &step = a[3];
        if (!successor(a[0]) || !successor(a[1]) || !literal(a[2], 0) ||
            step.op != Op::Builtin || step.text != "when" || step.args.size() != 3)
            return "requires zero base, successor extents and a guarded choice";
        auto previous = [&](const Expr &x) {
            return x.op == Op::Index && variable(x.args[0], target) && lag(x.args[1], 1);
        };
        auto skip = [&](const Expr &x) { return previous(x) && variable(x.args[2], d.column); };
        const auto &cond = step.args[0], &best = step.args[1];
        if (!binary(cond, ">=") || !variable(cond.args[0], d.column) ||
            best.op != Op::Builtin || best.text != "max" || best.args.size() != 2 ||
            !skip(best.args[0]) || !skip(step.args[2]) || !binary(best.args[1], "+"))
            return "requires a maximum over skip and take with a capacity test";
        const auto &take = best.args[1].args[0];
        if (!previous(take) || !binary(take.args[2], "-") ||
            !variable(take.args[2].args[0], d.column) ||
            !hir::Analyzer::same(cond.args[1], take.args[2].args[1]))
            return "capacity test and previous-row offset must match exactly";
        const int n = a[0].args[0].id;
        const auto &w = cond.args[1], &v = best.args[1].args[1];
        if (!spec) return "requires checked input bounds";
        auto upper = attribute(v, n, inputs, *spec);
        if (upper < 0 || attribute(w, n, inputs, *spec) < 0)
            return "requires immutable, in-bounds nonnegative item attributes";
        if (static_cast<__int128>(maxima.at(n)) * upper > INT64_MAX)
            return "item value sum might overflow i64";
        item = {w, v};
        return {};
    }
    Block descending(const Item &item) {
        const int w = ++last, v = ++last, j = d.column;
        const auto room = var(j), lower = var(w);
        // Each row takes at most one extra value, so i*upper bounds the
        // candidate before max. descendingProof established n*upper fits.
        Expr candidate{Op::Builtin, Type::Int, at, "wrapping_add", -1, false,
                       {cell(target, {op("-", room, lower)}), var(v)}};
        auto best = set(cell(target, {room}), candidate);
        best.op = "maximize";
        auto dec = set(room, num(1));
        dec.op = "-=";
        Stmt walk{K::While, at};
        walk.args = {op(">=", room, lower)};
        walk.body = {std::move(best), std::move(dec)};
        return {array(target, {num(0), a[1]}),
                loop(d.row, num(1), a[0], {let(w, item.weight), let(v, item.value),
                                           let(j, a[1].args[0]), std::move(walk)})};
    }

    // A series with only the final cell live needs two previous scalars.
    // Keep seed evaluation lazy, and evaluate transition expressions in order.
    Block series(bool rolling) {
        const auto h = ++last;
        const auto i = var(d.row);
        auto dest = rolling ? var(target) : cell(target, {i});
        Block result{let(h, a[0])}, body;
        Expr step = a[3];
        if (rolling) {
            const auto old = ++last, recent = ++last;
            auto replace = [&](auto &self, Expr &e) -> void {
                if (e.op == Op::Index && variable(e.args[0], target)) {
                    e = var(lag(e.args[1], 1) ? recent : old);
                    return;
                }
                for (auto &arg : e.args) self(self, arg);
            };
            replace(replace, step);
            result.push_back(let(old, num(0)));
            result.push_back(let(recent, num(0)));
            result.push_back(let(target, num(0)));
            body = {set(var(old), var(recent)), set(var(recent), dest)};
        } else result.push_back(array(target, {num(0), var(h)}));
        auto next = branch(op("==", i, num(1)), {set(dest, a[2])}, {set(dest, step)});
        body.insert(body.begin(), branch(op("==", i, num(0)), {set(dest, a[1])}, {std::move(next)}));
        result.push_back(loop(d.row, num(0), var(h), std::move(body)));
        return result;
    }
    struct Matrix { Expr left, right, modulus; };
    string matrixProof(Matrix &m) const {
        const auto &step = a[3];
        if (!binary(step, "%") || !binary(step.args[0], "+") || step.args[1].op != Op::Int)
            return "requires a modular sum of two constant-coefficient terms";
        const auto mod = std::stoll(step.args[1].text);
        auto residue = [&](const Expr &x) {
            return x.op == Op::Int && std::stoll(x.text) >= 0 && std::stoll(x.text) < mod;
        };
        if (mod < 2 || mod > INT32_MAX || !residue(a[1]) || !residue(a[2]))
            return "requires canonical constant seeds and modulus 2..2147483647";
        auto term = [&](const Expr &x, int k, Expr &factor) {
            const auto &state = binary(x, "*") ? x.args[1] : x;
            factor = binary(x, "*") ? x.args[0] : num(1);
            return residue(factor) && state.op == Op::Index && variable(state.args[0], target) &&
                   lag(state.args[1], k);
        };
        if (!term(step.args[0].args[0], 1, m.left) || !term(step.args[0].args[1], 2, m.right))
            return "requires lag one then lag two with canonical constant coefficients";
        m.modulus = step.args[1];
        return {};
    }
    Block power(const Matrix &m) {
        // [f(n+1), f(n)]^T = A^n [f(1), f(0)]^T. All dot products fit i64.
        const int exp = ++last, x = ++last, y = ++last, z = ++last, w = ++last, top = ++last;
        const int newTop = ++last, xx = ++last, yy = ++last, zz = ++last;
        auto dot = [&](int a, int b, int c, int d) {
            return op("%", op("+", op("*", var(a), var(c)), op("*", var(b), var(d))), m.modulus);
        };
        auto apply = branch(op("==", op("%", var(exp), num(2)), num(1)),
                            {let(newTop, dot(x,y,top,target)), set(var(target), dot(z,w,top,target)),
                             set(var(top), var(newTop))});
        Stmt square{K::While, at};
        square.args = {op(">", var(exp), num(0))};
        square.body = {std::move(apply), let(xx, dot(x,y,x,z)), let(yy, dot(x,y,y,w)),
                       let(zz, dot(z,w,x,z)), set(var(w), dot(z,w,y,w)),
                       set(var(x), var(xx)), set(var(y), var(yy)), set(var(z), var(zz)),
                       set(var(exp), op("/", var(exp), num(2)))};
        return {let(exp, op("-", a[0], num(1))), let(x, m.left), let(y, m.right),
                let(z, num(1)), let(w, num(0)), let(top, a[2]), let(target, a[1]), std::move(square)};
    }

    // With the same proof as descending, a two-row schedule can hoist
    // both attributes. Keep ascending column order, splitting the range
    // where the take branch first becomes legal. No history is exposed.
    Block orderedItems(const Item &item) {
        int width = ++last, weight = ++last, value = ++last, curr = ++last, prev = ++last;
        int k = ++last;
        auto access = [&](int row, Expr col) {
            auto e = cell(target, {var(row), col});
            e.text = "bounded_row";
            return e;
        };
        auto w = var(weight), j = var(d.column);
        Expr limit{Op::Builtin, Type::Int, at, "min", -1, false, {w, var(width)}};
        auto copy = loop(k, num(0), limit, {set(access(curr, var(k)), access(prev, var(k)))});
        Expr take{Op::Builtin, Type::Int, at, "wrapping_add", -1, false,
                  {access(prev, op("-", j, w)), var(value)}};
        Expr best{Op::Builtin, Type::Int, at, "max", -1, false, {access(prev, j), take}};
        auto update = loop(d.column, w, var(width), {set(access(curr, j), best)});
        Expr count{Op::Builtin, Type::Int, at, "min", -1, false, {a[0], num(2)}};
        return {let(width, a[1]), array(target, {num(0), count, num(0), var(width)}),
                loop(d.row, num(1), a[0], {let(weight, item.weight), let(value, item.value),
                     let(curr, op("%", var(d.row), num(2))), let(prev, op("-", num(1), var(curr))),
                     std::move(copy), std::move(update)})};
    }
    // Before storing column j, a reused row still has its old suffix [j,w).
    // A younger row has its own slot so its columns need no restriction.
    bool forwardColumn(const Expr &col) const {
        auto shift = [&](const Expr &index, const Expr &offset) {
            return variable(index, d.column) && offset.op == Op::Int && std::stoll(offset.text) >= 0;
        };
        return variable(col, d.column) || (binary(col, "+") &&
            (shift(col.args[0], col.args[1]) || shift(col.args[1], col.args[0])));
    }
    struct Window {
        std::int64_t oldest = 0;
        bool forward = true;
        struct Input { string name; bool forward = true; };
        std::map<int, Input> inputs;
    };
    void dependencies(const Expr &e, Window &live, const Bounds &lags) const {
        if (e.op == Op::Index && variable(e.args[0], target)) {
            const auto *k = rowLag(e.args[1], d.row);
            if (e.args.size() != 3 || !k) fail(e.span, "cyclic or unproven DP dependency");
            if (k->op == Op::Var) {
                if (!lags.contains(k->id))
                    fail(k->span, "cyclic or unproven DP dependency: expected a positive immutable problem input");
                auto &input = live.inputs[k->id];
                input.name = k->text;
                input.forward &= forwardColumn(e.args[2]);
            } else {
                const auto distance = std::stoll(k->text);
                if (distance > live.oldest) {
                    live.oldest = distance;
                    live.forward = true;
                }
                if (distance == live.oldest && !forwardColumn(e.args[2])) live.forward = false;
            }
            // The column can itself read even older rows.
            dependencies(e.args[2], live, lags);
            return;
        }
        if (variable(e, target)) fail(e.span, "unproven DP row dependence");
        for (const auto &arg : e.args) dependencies(arg, live, lags);
    }
    // A lag k can share the destination iff k==R and all its reads are
    // forward. Enforce R>=k for such terms and R>=k+1 otherwise. Taking
    // their maximum also handles ties and changes in the oldest lag.
    string dynamicRing(const Window &live, const Bounds &lags, bool separate, string &reason) {
        vector<Expr> terms;
        string formula;
        std::int64_t upper = 0;
        auto add = [&](Expr distance, string name, std::int64_t limit, bool forward) {
            if (separate || !forward) {
                if (limit == INT64_MAX) return false;
                distance = op("+", distance, num(1));
                ++limit;
                name += "+1";
            }
            upper = std::max(upper, limit);
            if (!formula.empty()) formula += ",";
            formula += name;
            terms.push_back(std::move(distance));
            return true;
        };
        const string overflow = "runtime ring period may exceed i64";
        if (live.oldest && !add(num(live.oldest), std::to_string(live.oldest), live.oldest, live.forward))
            return overflow;
        for (const auto &[id, input] : live.inputs)
            if (!add(var(id), input.name, lags.at(id), input.forward)) return overflow;
        if (terms.size() > 1) formula = "max(" + formula + ")";
        while (terms.size() > 1) {
            vector<Expr> next;
            for (std::size_t k = 0; k < terms.size(); k += 2) {
                if (k + 1 == terms.size()) next.push_back(std::move(terms[k]));
                else next.push_back({Op::Builtin, Type::Int, at, "max", -1, false, {terms[k],terms[k+1]}});
            }
            terms = std::move(next);
        }
        periodId = ++last;
        runtimePeriod = std::move(terms.front());
        reason = "immutable positive lags, bounded shape, final row only, ring_rows=" +
                 formula + ", ring_rows_upper=" + std::to_string(upper);
        return {};
    }
    // The transition runs only for i >= 1. For every load i-k, 1-k > -period.
    // Signed remainder thus leaves any invalid negative coordinate unchanged.
    // Use the proven period even when the actual height is smaller.
    Block rows(bool rolling, bool single=false) {
        int height = ++last, width = ++last;
        auto h = var(height), w = var(width), i = var(d.row), j = var(d.column);
        Block setup{let(height, a[0]), let(width, a[1])};
        RowSlots slots;
        Expr extent = h, transition = a[3], dest = i;
        if (rolling) {
            if (runtimePeriod) setup.push_back(let(periodId, std::move(*runtimePeriod)));
            extent = {Op::Builtin, Type::Int, at, "min", -1, false, {h, single ? num(1) : ringSize()}};
            if (!uses(transition, true, true, false, single, runtimePeriod ? &slots : nullptr))
                throw std::logic_error("invalid row proof");
            dest = single ? num(0) : op("%", i, ringSize());
            if (runtimePeriod) {
                auto id = ++last;
                slots.prefix.push_back(let(id, std::move(dest)));
                dest = var(id);
            }
        }
        auto dst = cell(target, {dest, j});
        auto step = branch(op("==", i, num(0)), {set(dst, a[2])}, {set(dst, transition)});
        slots.prefix.push_back(loop(d.column, num(0), w, {std::move(step)}));
        setup.push_back(array(target, {num(0), extent, num(0), w}));
        setup.push_back(loop(d.row, num(0), h, std::move(slots.prefix)));
        return setup;
    }
};

#include "dp_schedules.hpp"

struct Planner {
    int last;
    std::vector<ir::Decision> &decisions;
    Bounds maxima, lags;
    Fields inputs;
    const problem::ProblemSpec *spec;
    bool forceReference;
    // A direct scalar read cannot leak an array. Any whole-array use or
    // write, even in a nested block, discards its element range proof.
    void discardEscape(const Expr &e) {
        if (e.op == Op::Var) inputs.erase(e.id);
        size_t start = e.op == Op::Index && e.args[0].op == Op::Var ? 1 : 0;
        for (size_t k = start; k < e.args.size(); ++k) discardEscape(e.args[k]);
    }
    void discardWrites(const Block &body) {
        for (const auto &s : body) {
            if (s.kind == K::Store || s.kind == K::Scope) {
                const auto &lhs = s.args[0];
                if (lhs.op == Op::Var) {
                    maxima.erase(lhs.id);
                    lags.erase(lhs.id);
                }
                if (lhs.op == Op::Index) inputs.erase(lhs.args[0].id);
            }
            for (const auto &e : s.args) discardEscape(e);
            discardWrites(s.body);
            discardWrites(s.other);
        }
    }
    Planner(const hir::Program &program, std::vector<ir::Decision> &out, bool force = false)
        : last(program.lastSymbol), decisions(out), spec(program.spec ? &*program.spec : nullptr),
          forceReference(force) {
        if (program.spec) {
            for (const auto &f : program.spec->fields) {
                if (!f.axes.empty()) inputs.emplace(f.symbol, &f);
                if (!f.axes.empty() || !f.values) continue;
                const auto &r = *f.values;
                if (r.lo.op == "int" && r.hi.op == "int" && r.lo.value >= 0 &&
                    (r.lo.value < r.hi.value || (r.closed && r.lo.value == r.hi.value)))
                    maxima[f.symbol] = r.hi.value - !r.closed;
                if (r.lo.op == "int" && r.lo.value > 0) {
                    // A validated lower bound proves positivity independently
                    // of the form of the upper bound. Narrow the latter only
                    // for constants or references to previously checked fields.
                    std::int64_t hi = INT64_MAX;
                    if (r.hi.op == "int") hi = r.hi.value;
                    if (r.hi.op == "field") {
                        int limit = spec->fields.at(r.hi.field).symbol;
                        if (maxima.contains(limit)) hi = maxima.at(limit);
                    }
                    if (hi > 0) lags[f.symbol] = hi - !r.closed;
                }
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
            if (s.op == "dag" || s.op == "tree" || s.op == "interval" || s.op == "subsets") {
                auto steps = Schedule(last, s).expand(block, pos + 1, maxima, spec, forceReference, decisions);
                result.insert(result.end(), std::make_move_iterator(steps.begin()), std::make_move_iterator(steps.end()));
                continue;
            }
            Expansion x(last, s);
            const auto &requested = x.d.strategy;
            const bool rows = s.op == "rows", series = s.op == "series";
            Expansion::Window live;
            // The dependency check is part of the language, even if a
            // caller requests the full table or the table can escape.
            if (rows) x.dependencies(x.a[3], live, lags);
            Expansion::Item item{};
            Expansion::Matrix matrix{};
            string selected = "reference", reason = "ordered reference expansion";
            if (forceReference) reason = "forced reference expansion";
            else if (series && (requested == "rolling" || requested == "auto" || requested == "matrix_power")) {
                auto h = x.extent(x.a[0], maxima);
                if (h < 1 || h > INT64_MAX / 8 || !(x.successor(x.a[0]) || x.a[0].op == Op::Int))
                    reason = "requires a proven nonempty, bounded series";
                else if (!x.suffix(block, pos + 1, false))
                    reason = "a later use may read history or the full series";
                else {
                    if (requested != "rolling") reason = x.matrixProof(matrix);
                    if (reason.empty()) {
                        selected = "matrix_power";
                        reason = "constant modular order-two recurrence, final state only, all products and sums fit i64";
                    } else if (requested != "matrix_power") {
                        selected = "rolling";
                        reason = (requested == "auto" ? "matrix_power: " + reason + "; " : "") +
                                 string("two prior cells suffice, ordered evaluation, final state only");
                    }
                    if (selected != "reference" && !x.suffix(block, pos + 1, true))
                        throw std::logic_error("invalid series lifetime proof");
                }
            } else if ((requested == "tails" || requested == "auto") && !rows && !series) {
                reason = x.tailsProof();
                if (reason.empty()) {
                    selected = "tails";
                    reason = "strict LIS over the same domain, no witness, lengths bounded by input size";
                }
            } else if ((requested == "rolling" || requested == "auto" || requested == "descending" || requested == "in_place") && rows) {
                reason = x.rollingProof(block, pos + 1, maxima);
                if (reason.empty() && !live.inputs.empty()) {
                    if (requested != "auto" && requested != "rolling")
                        reason = "a single row is unproven for input-dependent distances";
                    else {
                        string explanation;
                        reason = x.dynamicRing(live, lags, requested == "rolling", explanation);
                        if (reason.empty()) {
                            selected = "ring";
                            reason = std::move(explanation);
                            if (!x.suffix(block, pos + 1, true))
                                throw std::logic_error("invalid dynamic row lifetime proof");
                        }
                    }
                } else if (reason.empty() && live.oldest > 1) {
                    const bool reuse = requested == "auto" && live.forward;
                    if (requested != "auto" && requested != "rolling")
                        reason = "a single row cannot retain multiple predecessor rows";
                    else if (live.oldest >= x.extent(x.a[0], maxima))
                        reason = "row window already covers the bounded height";
                    else {
                        // oldest < height <= INT64_MAX proves the addition is safe.
                        x.period = live.oldest + !reuse;
                        selected = "ring";
                        reason = "bounded shape, final row only, max_lag=" + std::to_string(live.oldest) +
                                 ", ring_rows=" + std::to_string(x.period) +
                                 (reuse ? ", oldest reads at j or later before overwrite" :
                                  requested == "rolling" ? ", separate destination requested" :
                                  ", oldest row may read an overwritten column");
                        if (!x.suffix(block, pos + 1, true))
                            throw std::logic_error("invalid row-window lifetime proof");
                    }
                } else if (reason.empty() && (requested=="auto" || requested=="in_place") && live.forward) {
                    selected="in_place";
                    reason="bounded shape, final row only; all previous-row reads at j or later, one live row in ascending order";
                    if (!x.suffix(block,pos+1,true,false,true))
                        throw std::logic_error("invalid single-row lifetime proof");
                } else if (reason.empty() && requested=="in_place") {
                    reason="a previous-row read may use a column already overwritten";
                } else if (reason.empty()) {
                    if (requested != "rolling") reason = x.descendingProof(maxima, inputs, spec, item);
                    if (requested != "rolling" && reason.empty() && !x.suffix(block, pos + 1, false, true))
                        reason = "unproven final-column access";
                    if (requested != "rolling" && reason.empty()) {
                        selected = "descending";
                        reason = "immutable bounded items, nonnegative offsets, safe i64 sums, previous row only, final row live";
                    } else if (requested != "descending") {
                        selected = "rolling";
                        reason = (requested == "auto" ? "descending: " + reason + "; " : "") +
                                 string("bounded shape, previous row only, final row only after the recurrence");
                    }
                    if (selected != "reference" && !x.suffix(block, pos + 1, true, selected == "descending"))
                        throw std::logic_error("invalid DP lifetime proof");
                }
            } else if (requested != "reference")
                reason = "strategy does not match recurrence";
            const bool boundedRows = rows && selected == "rolling" &&
                                     x.descendingProof(maxima, inputs, spec, item).empty();
            if (boundedRows) reason += ", bounded item columns in ascending order";
            const int rowArray = rows && selected != "descending" && !boundedRows ? x.target : -1;
            decisions.push_back({x.d.name, requested, selected, reason, s.span, rowArray});
            Block steps;
            if (selected == "tails") steps = x.tails();
            else if (selected == "descending") steps = x.descending(item);
            else if (selected == "matrix_power") steps = x.power(matrix);
            else if (series) steps = x.series(selected == "rolling");
            else if (selected == "in_place") steps = x.rows(true,true);
            else if (boundedRows) steps = x.orderedItems(item);
            else if (rows) {
                steps = x.rows(selected == "rolling" || selected == "ring");
                const auto h = x.extent(x.a[0], maxima), w = x.extent(x.a[1], maxima);
                // Keep reference storage, history and order. Only the native
                // backend can consume this witness for eliding checked accesses.
                if (!forceReference && requested == "reference" && h > 0 && w > 0 &&
                    static_cast<__int128>(h) * w <= INT64_MAX / 8 &&
                    x.descendingProof(maxima, inputs, spec, item).empty())
                    steps.back().op = "verified_full_rows";
            }
            else steps = x.reduction();
            result.insert(result.end(), std::make_move_iterator(steps.begin()), std::make_move_iterator(steps.end()));
        }
        block = std::move(result);
    }
};
} // namespace dp
