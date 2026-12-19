#pragma once

// Included by dp.hpp after Expansion. Emit ordinary HIR instructions so that
// release, trace, the reference interpreter and profiling see the same guards.
struct Schedule : Expansion {
    using Expansion::Expansion;
    Stmt check(Expr test, const string &message) const {
        return {K::Effect, at, -1, "dp_check:" + message, ast::Shape::None, {test}};
    }
    Stmt combine(Expr slot, Expr value) const {
        auto s = set(slot, value);
        s.op = source.label == "sum" ? "+=" : source.label + "imize";
        return s;
    }
    Stmt repeatWhile(Expr cond, Block steps) const {
        return {K::While, at, -1, {}, ast::Shape::None, {cond}, std::move(steps)};
    }

    Block graph(bool indexed) {
        const bool tree = source.op == "tree";
        const int src = a[1].id, dst = a[2].id;
        const int n = ++last, m = ++last, degree = ++last, queue = ++last;
        const int head = ++last, tail = ++last, parent = ++last;
        const int in = ++last, out = ++last, prevIn = ++last, prevOut = ++last;
        const auto z = num(0), one = num(1), N = var(n), M = var(m);
        auto meta = [&](int id, const string &name) -> Expr {
            return {Op::Builtin, Type::Int, at, name, -1, false, {var(id, Type::Array)}};
        };
        auto vectorOf = [&](int id, Expr size) { return array(id, {z, size}); };
        auto inc = [&](Expr p) { return set(p, op("+", p, one)); };
        auto valid = [&](Expr i) { return op("and", op("<=", z, i), op("<", i, N)); };
        Block b{let(n, a[0]), let(m, meta(src, "len")),
                check(op(">=", N, z), "negative DP vertex count"),
                check(op("and", op("==", meta(src, "lo"), z), op("==", meta(dst, "lo"), z)),
                      "DP edges must be zero based"),
                check(op("==", meta(dst, "len"), M), "DP edge array lengths differ")};
        if (tree) {
            b.push_back(check(op("==", M, op("-", N, one)), "tree requires n-1 edges"));
            b.push_back(vectorOf(parent, N));
        }
        b.push_back(vectorOf(degree, N));
        b.push_back(vectorOf(queue, N));

        const int edge = ++last;
        auto u = cell(src, {var(edge)}), v = cell(dst, {var(edge)});
        Block read{check(op("and", valid(u), valid(v)), "DP edge endpoint out of bounds")};
        if (tree) {
            read.push_back(check(op("==", cell(parent, {u}), z), "tree vertex has multiple parents"));
            read.push_back(set(cell(parent, {u}), one));
        }
        read.push_back(inc(cell(degree, {v})));
        b.push_back(loop(edge, z, M, std::move(read)));

        // Lists encode e+1, with a zero terminator. Reverse insertion gives
        // exactly the order of the two full scans, including parallel edges.
        if (indexed) {
            b.push_back(vectorOf(in, N));
            b.push_back(vectorOf(out, N));
            b.push_back(vectorOf(prevIn, M));
            b.push_back(vectorOf(prevOut, M));
            int reverse = ++last, idx = ++last;
            auto i = var(idx), from = cell(src, {i}), to = cell(dst, {i});
            b.push_back(loop(reverse, z, M, {
                let(idx, op("-", op("-", M, one), var(reverse))),
                set(cell(prevIn, {i}), cell(in, {to})),
                set(cell(in, {to}), op("+", i, one)),
                set(cell(prevOut, {i}), cell(out, {from})),
                set(cell(out, {from}), op("+", i, one))}));
        }

        auto edges = [&](bool incoming, Expr vertex, int index, Block body) -> Block {
            auto e = var(index);
            if (!indexed)
                return {loop(index, z, M, {branch(op("==", cell(incoming ? dst : src, {e}), vertex),
                                               std::move(body))})};
            int cursor = ++last;
            body.insert(body.begin(), let(index, op("-", var(cursor), one)));
            body.push_back(set(var(cursor), cell(incoming ? prevIn : prevOut, {e})));
            return {let(cursor, cell(incoming ? in : out, {vertex})),
                    repeatWhile(op("!=", var(cursor), z), std::move(body))};
        };
        auto enqueue = [&](Expr vertex) {
            return branch(op("==", cell(degree, {vertex}), z),
                          {set(cell(queue, {var(tail)}), vertex), inc(var(tail))});
        };
        int first = ++last, current = ++last, outgoing = ++last;
        b.push_back(let(head, z));
        b.push_back(let(tail, z));
        b.push_back(loop(first, z, N, {enqueue(var(first))}));
        auto to = cell(dst, {var(outgoing)}), remaining = cell(degree, {to});
        Block visit = edges(false, var(current), outgoing,
                            {set(remaining, op("-", remaining, one)), enqueue(to)});
        visit.insert(visit.begin(), let(current, cell(queue, {var(head)})));
        visit.push_back(inc(var(head)));
        b.push_back(repeatWhile(op("<", var(head), var(tail)), std::move(visit)));
        b.push_back(check(op("==", var(tail), N), "cyclic DP dependency"));

        // No user expression is evaluated until the full order is validated.
        int order = ++last;
        auto slot = cell(target, {var(d.row)});
        Block reduce = edges(true, var(d.row), d.choice,
                             {let(d.column, cell(src, {var(d.choice)})), combine(slot, a[4])});
        reduce.insert(reduce.begin(), set(slot, a[3]));
        reduce.insert(reduce.begin(), let(d.row, cell(queue, {var(order)})));
        b.push_back(vectorOf(target, N));
        b.push_back(loop(order, z, N, std::move(reduce)));
        return b;
    }

    Expr triangle(const Expr &r) const {
        return op("/", op("*", r, op("+", r, num(1))), num(2));
    }
    Expr packedCell(Expr l, Expr r) const {
        return cell(target, {op("+", triangle(r), l)});
    }
    void rewriteTerm(Expr &e) const {
        if (e.op == Op::Index && variable(e.args[0], target)) {
            e = packedCell(e.args[1], e.args[2]);
            return;
        }
        for (auto &arg : e.args) rewriteTerm(arg);
    }
    // Outside the recurrence permit only the full closed interval. An
    // arbitrary access could read zero-initialized lower-triangular cells
    // or turn an out-of-bounds error into a valid alias in the packed table.
    bool safeUse(Expr &e, bool rewrite) const {
        if (e.op == Op::Index && variable(e.args[0], target)) {
            if (!literal(e.args[1], 0) || !finalRow(e.args[2])) return false;
            if (rewrite) e = packedCell(e.args[1], e.args[2]);
            return true;
        }
        if (variable(e, target)) return false;
        for (auto &arg : e.args)
            if (!safeUse(arg, rewrite)) return false;
        return true;
    }
    bool safeUses(Block &body, size_t begin, bool rewrite) const {
        for (size_t i = begin; i < body.size(); ++i) {
            auto &s = body[i];
            for (auto &e : s.args)
                if (!safeUse(e, rewrite)) return false;
            if (!safeUses(s.body, 0, rewrite) || !safeUses(s.other, 0, rewrite)) return false;
        }
        return true;
    }
    string packingProof(Block &body, size_t begin, const Bounds &maxima,
                        const problem::ProblemSpec *spec) const {
        auto high = extent(a[0], maxima);
        bool positive = (a[0].op == Op::Int || successor(a[0])) && high > 0;
        if (a[0].op == Op::Var && maxima.contains(a[0].id) && spec) {
            for (const auto &field : spec->fields)
                if (field.symbol == a[0].id && field.values && field.values->lo.value > 0)
                    positive = true;
        }
        if (!positive || high <= 0 || static_cast<__int128>(high) * high > INT64_MAX / 8)
            return "requires an immutable positive extent and bounded square table";
        if (!safeUses(body, begin, false))
            return "a later use may read outside the final closed interval or expose storage";
        return {};
    }
    Block interval(bool packed) {
        int length = ++last, gap = ++last, value = ++last;
        auto n = var(length), l = var(d.row), r = var(d.column), k = var(d.choice);
        auto table = packed ? array(target, {num(0), triangle(n)}) :
                              array(target, {num(0), n, num(0), n});
        auto slot = packed ? packedCell(l, r) : cell(target, {l, r});
        Expr term = a[2];
        if (packed) rewriteTerm(term);
        // A non-diagonal interval has at least one split. Initialize from
        // that first result instead of inventing an identity for min/max.
        auto candidates = loop(d.choice, l, r, {let(value, term),
            branch(op("==", k, l), {set(slot, var(value))}, {combine(slot, var(value))})});
        auto cells = loop(d.row, num(0), op("-", n, var(gap)),
                          {let(d.column, op("+", l, var(gap))), std::move(candidates)});
        // Do not reuse the row/column symbols for the diagonal's bindings:
        // both appear in the original base expression.
        auto base = a[1];
        int diagonal = ++last;
        replaceCoordinate(base, diagonal, true);
        auto i = var(diagonal);
        auto diag = packed ? packedCell(i, i) : cell(target, {i, i});
        return {let(length, a[0]), check(op(">=", n, num(0)), "negative DP interval size"),
                std::move(table), loop(diagonal, num(0), n, {set(diag, base)}),
                loop(gap, num(1), n, {std::move(cells)})};
    }
    void replaceCoordinate(Expr &e, int diagonal, bool both) const {
        if (variable(e, d.row) || (both && variable(e, d.column))) e = var(diagonal);
        for (auto &arg : e.args) replaceCoordinate(arg, diagonal, both);
    }

    Expr builtin(const string &name, vector<Expr> args) const {
        return {Op::Builtin, Type::Int, at, name, -1, false, std::move(args)};
    }
    Block subsets(bool sparse) {
        int width = ++last, limit = ++last, empty = ++last, left = ++last, value = ++last;
        auto n = var(width), mask = var(d.row), k = var(d.column), slot = cell(target, {mask});
        auto z = num(0), one = num(1), rest = var(left), first = var(left, Type::Bool);
        Block step{let(value, a[2]), branch(sparse ? op("==", mask, rest) : first, {set(slot, var(value))},
                                          {combine(slot, var(value))}),
                   sparse ? set(rest, builtin("bit_and", {rest, op("-", rest, one)})) : set(first, flag(false))};
        Stmt loopBits{K::While, at};
        if (sparse) {
            // bit_and(x,x-1) clears exactly the least significant set bit.
            step.insert(step.begin(), let(d.column, builtin("countr_zero", {rest})));
            loopBits = repeatWhile(op("!=", rest, z), std::move(step));
        } else {
            auto bit = builtin("shl", {one, k});
            auto present = op("!=", builtin("bit_and", {mask, bit}), z);
            loopBits = loop(d.column, z, n, {branch(present, std::move(step))});
        }
        // Materialize the empty subset first. Its sole coordinate is zero.
        auto base = a[1];
        replaceCoordinate(base, empty, false);
        return {let(width, a[0]), check(op("and", op("<=", z, n), op("<=", n, num(59))),
                                       "subset width must be in 0..59"),
                let(limit, builtin("shl", {one, n})), array(target, {z, var(limit)}),
                let(empty, z), set(cell(target, {z}), base),
                loop(d.row, one, var(limit), {let(left, sparse ? mask : flag(true)), std::move(loopBits)})};
    }
    Block expand(Block &body, size_t begin, const Bounds &maxima, const problem::ProblemSpec *spec,
                 bool forced, vector<ir::Decision> &decisions) {
        const bool intervals = source.op == "interval", subset = source.op == "subsets";
        const string strategy = intervals ? "packed" : subset ? "set_bits" : "topological";
        string reason, selected = "reference";
        if (forced || d.strategy == "reference") {
            reason = forced ? "forced reference expansion" :
                     subset ? "scan all bit positions in increasing order" :
                     intervals ? "full square table in increasing gap order" :
                                 "stable validated topological order, scan all edges per vertex";
        } else if (d.strategy != "auto" && d.strategy != strategy) {
            reason = "strategy does not match recurrence";
        } else if (subset) {
            selected = strategy;
            reason = "strict one-bit removal, enumerate set bits in increasing order, checked table size";
        } else if (!intervals) {
            selected = strategy;
            reason = (source.op == "tree" ? "single parent and n-1 edges, " : "") +
                     string("validated acyclic dependencies, stable incoming and outgoing lists, O(V+E)");
        } else {
            reason = packingProof(body, begin, maxima, spec);
            if (reason.empty()) {
                if (!safeUses(body, begin, true)) throw std::logic_error("invalid interval lifetime proof");
                selected = strategy;
                reason = "strict subintervals, bounded triangle offsets, only full interval observed";
            }
        }
        decisions.push_back({d.name, d.strategy, selected, reason, at});
        if (subset) return subsets(selected == "set_bits");
        return intervals ? interval(selected == "packed") : graph(selected == "topological");
    }
};
