#pragma once
#include "analysis.hpp"
#include <array>
#include <filesystem>
#include <fstream>
#include <optional>
#include <sstream>

namespace cost {
using std::string;
using std::to_string;
using U = std::uint64_t;
using Bound = std::optional<U>;
using Range = std::optional<problem::Bounds>;
enum Metric {
    Arithmetic, Comparisons, Iterations, Accesses, Arrays, Cells, Structures, Points, Queries,
    Find, Unite, Same, Size, Add, Prefix, FenwickQuery, Set, TreeQuery, CollectionUpdate, CollectionQuery, Count
};
inline constexpr const char *names[Count] = {
    "integer_ops", "comparisons", "iterations", "array_accesses", "array_allocations",
    "array_cells", "structure_allocations", "structure_points", "queries", "dsu_find",
    "dsu_unite", "dsu_same", "dsu_size", "fenwick_add", "fenwick_prefix", "fenwick_query",
    "segtree_set", "segtree_query", "collection_update", "collection_query"
};
inline Metric operation(const ir::Expr &x) {
    using O = ir::Op;
    const auto &n = x.text;
    if (x.op == O::Index) return Accesses;
    if (x.op == O::Unary && (n == "-" || n == "+")) return Arithmetic;
    if (x.op == O::Binary && n != "&&" && n != "||")
        return x.type == Type::Bool ? Comparisons : Arithmetic;
    if (x.op != O::Builtin) return Count;
    if (n.starts_with("wrapping_") || n.starts_with("bit_") || n == "popcount" || n == "lowbit" ||
        n == "countl_zero" || n == "countr_zero" || n == "shl" || n == "shr") return Arithmetic;
    if ((n == "min" || n == "max") && x.args.size() == 2) return Comparisons;
    if (x.args.empty() || !isStructure(x.args.front().type)) return Count;
    if (x.args.front().type==Type::Collection) return x.type==Type::Void ? CollectionUpdate : CollectionQuery;
    if (n == "find") return Find;
    if (n == "unite") return Unite;
    if (n == "same") return Same;
    if (n == "size") return Size;
    if (n == "prefix") return Prefix;
    if (n == "add") return Add;
    if (n == "set") return Set;
    return x.args.front().type == Type::Fenwick ? FenwickQuery : TreeQuery;
}
inline bool scan(const ir::Expr &x) {
    return x.op == ir::Op::Builtin && x.args.size() == 1 &&
           (x.text == "sum" || x.text == "min" || x.text == "max");
}
inline Metric statement(const ir::Stmt &s) {
    using K = ir::Kind;
    if (s.kind == K::Print && s.op.starts_with("query ")) return Queries;
    if (s.kind == K::Store && s.op != "=")
        return s.op == "maximize" || s.op == "minimize" ? Comparisons : Arithmetic;
    return Count;
}
inline Bound plus(Bound a, Bound b) {
    if (!a || !b || *b > UINT64_MAX - *a) return {};
    return *a + *b;
}
inline Bound times(Bound a, Bound b) {
    if (a == 0 || b == 0) return 0;
    if (!a || !b || *b > UINT64_MAX / *a) return {};
    return *a * *b;
}
struct Totals {
    std::array<Bound, Count> data;
    explicit Totals(Bound n = 0) { data.fill(n); }
    void add(Metric m, Bound n = 1) {
        if (m != Count) data[m] = plus(data[m], n);
    }
    void include(const Totals &rhs, Bound n = 1) {
        for (int i = 0; i < Count; ++i)
            data[i] = plus(data[i], times(rhs.data[i], n));
    }
    void join(const Totals &rhs) {
        for (int i = 0; i < Count; ++i)
            if (!data[i] || !rhs.data[i]) data[i].reset();
            else data[i] = std::max(*data[i], *rhs.data[i]);
    }
};

// Successful executions only. Never narrow a mutable scalar across a back edge.
struct Facts {
    analysis::Ranges scalars, lo, end;
    std::map<int, Bound> cells;
    std::set<int> modified;
    void writes(const ir::Block &b) {
        for (const auto &s : b) {
            if ((s.kind == ir::Kind::Store || s.kind == ir::Kind::Scope) && s.args[0].op == ir::Op::Var)
                modified.insert(s.args[0].id);
            writes(s.body);
            writes(s.other);
        }
    }
    static Range interval(__int128 a, __int128 b) {
        if (a < INT64_MIN || b > INT64_MAX || b < a) return {};
        return problem::Bounds{std::int64_t(a), std::int64_t(b)};
    }
    Range value(const ir::Expr &x) const {
        using O = ir::Op;
        if (x.op == O::Var || x.op == O::Int) return analysis::bounds(x, scalars);
        if (x.args.empty()) return {};
        auto id = x.args[0].id;
        if (x.op == O::Builtin) {
            if ((x.text == "min" || x.text == "max") && x.args.size() == 2) {
                auto a = value(x.args[0]), b = value(x.args[1]);
                if (!a || !b) return {};
                if (x.text == "min")
                    return interval(std::min(a->lo, b->lo), std::min(a->hi, b->hi));
                return interval(std::max(a->lo, b->lo), std::max(a->hi, b->hi));
            }
            if (x.text == "lo" && lo.contains(id)) return lo.at(id);
            if (x.text == "end" && end.contains(id)) return end.at(id);
            if (x.text == "len" && cells.contains(id) && cells.at(id))
                return interval(0, *cells.at(id));
        }
        auto a = value(x.args[0]);
        if (!a) return {};
        const __int128 l = a->lo, h = a->hi;
        if (x.op == O::Unary && x.text == "-") return interval(-h, -l);
        if (x.op == O::Builtin && x.text == "closed_end") return interval(l + 1, h + 1);
        if (x.op != O::Binary) return {};
        auto b = value(x.args[1]);
        if (!b) return {};
        if (x.text == "+") return interval(l + b->lo, h + b->hi);
        if (x.text == "-") return interval(l - b->hi, h - b->lo);
        if (x.text == "*") {
            const auto [low, high] = std::minmax({l*b->lo, l*b->hi, h*b->lo, h*b->hi});
            return interval(low, high);
        }
        return {};
    }
    Bound width(const ir::Stmt &s, size_t i = 0) const {
        auto a = value(s.args[i]), b = value(s.args[i+1]);
        if (!a || !b) return {};
        return b->hi <= a->lo ? 0 : U(b->hi) - U(a->lo);
    }
};

struct Analysis {
    const ir::Program &program;
    std::map<int, Totals> memo;
    std::set<string> assumptions{"Release IR, successful execution, logical units (not CPU instructions)"};
    explicit Analysis(const ir::Program &p) : program(p) {}
    void note(const Span &s, const string &message) {
        assumptions.insert("line " + to_string(s.line) + ": " + message);
    }
    Totals function(int id) {
        if (memo.contains(id)) return memo.at(id);
        // An edge to an active call reads unknown. No simulated recursion.
        memo.emplace(id, Totals(std::nullopt));
        for (const auto &f : program.functions)
            if (f.id == id && !f.external) {
                Facts env;
                env.writes(f.body);
                memo[id] = block(f.body, env);
                break;
            }
        return memo.at(id);
    }
    void expression(const ir::Expr &x, const Facts &env, Totals &t) {
        if (x.op == ir::Op::Builtin && x.text.starts_with("fold:")) {
            expression(x.args[0], env, t);
            expression(x.args[1], env, t);
            auto l = env.value(x.args[0]), h = env.value(x.args[1]);
            Bound n;
            if (l && h) n = h->hi <= l->lo ? 0 : U(h->hi) - U(l->lo);
            t.add(Iterations,n);
            Totals one;
            expression(x.args[2],env,one);
            expression(x.args[3],env,one);
            if (x.args.size() == 5) one.add(Accesses);
            if (x.text == "fold:sum" || x.text == "fold:product" || x.text == "fold:count")
                one.add(Arithmetic);
            t.include(one,n);
            return;
        }
        if (x.op == ir::Op::Builtin && x.text.starts_with("chain "))
            t.add(Comparisons,x.args.size()-1);
        t.add(operation(x));
        if (scan(x)) {
            const auto it = env.cells.find(x.args[0].id);
            t.add(Accesses, it == env.cells.end() ? Bound{} : it->second);
        }
        if (x.op==ir::Op::Builtin && x.text=="c:invoke") {
            note(x.span,"dynamic closure target");
            t.include(Totals(Bound{}));
        }
        if (x.op == ir::Op::Call) {
            auto call = function(x.id);
            if (call.data[Arithmetic] == std::nullopt)
                note(x.span, "unresolved call cost (recursion, foreign code or unknown body)");
            t.include(call);
        }
        for (const auto &a : x.args) expression(a, env, t);
    }
    Totals block(const ir::Block &body, Facts env) {
        using K = ir::Kind;
        Totals t;
        for (const auto &s : body) {
            auto id = s.id;
            Totals args;
            for (const auto &a : s.args) expression(a, env, args);
            t.include(args);
            t.add(statement(s));
            if (s.kind == K::Scope) {
                t.include(block(s.body,env));
                if (s.op=="custom_rollback") t.include(function(s.merge));
            } else if (s.kind == K::If) {
                auto a = block(s.body, env);
                a.join(block(s.other, env));
                t.include(a);
            } else if (s.kind == K::While || s.kind == K::For) {
                const bool counted = s.kind == K::For;
                Bound n = counted ? env.width(s) : Bound{};
                auto inner = env;
                if (counted) {
                    auto l = env.value(s.args[0]), h = env.value(s.args[1]);
                    if (l && h && l->lo < h->hi)
                        inner.scalars[id] = {l->lo, h->hi - 1};
                } else {
                    if (s.args[0].op == ir::Op::Bool && s.args[0].text == "false") n = 0;
                    t.include(args, n); // the initial test was counted above
                }
                note(s.span, n ? "loop entries <= " + to_string(*n) : "unknown loop bound");
                t.add(Iterations, n);
                t.include(block(s.body, inner), n);
            } else if (s.kind == K::Let && s.op=="collection") {
                t.add(Structures);
                t.add(Points, env.cells[s.args[0].id]);
            } else if (s.kind == K::Let && !env.modified.contains(id)) {
                if (auto v = env.value(s.args[0])) env.scalars[id] = *v;
            } else if (s.kind == K::Read && s.valueRule >= 0 && !env.modified.contains(id)) {
                auto l = env.value(s.args[0]), h = env.value(s.args[1]);
                if (l && h && (s.closed || h->hi > INT64_MIN)) {
                    const auto max = h->hi - !s.closed;
                    if (l->lo <= max) {
                        env.scalars[id] = {l->lo, max};
                        note(s.span, "ProblemSpec [" + to_string(l->lo) + ", " + to_string(max) + "]");
                    }
                }
            } else if (s.kind == K::Domain || s.kind == K::Array || s.kind == K::ReadArray) {
                if (auto a = env.value(s.args[0])) env.lo[id] = *a;
                if (auto b = env.value(s.args[1])) env.end[id] = *b;
                if (s.kind == K::Domain) continue;
                Bound n = 1;
                for (size_t i = 0; i < s.axes.size(); ++i)
                    n = times(n, env.width(s, 2*i));
                env.cells[id] = n;
                note(s.span, n ? "cells per array <= " + to_string(*n) : "unknown array size");
                t.add(Arrays);
                t.add(Cells, n);
            } else if (s.kind == K::Structure) {
                t.add(Structures);
                t.add(Points, env.width(s));
                if (s.merge >= 0) {
                    note(s.span, "unknown custom merge count");
                    t.include(function(s.merge), std::nullopt);
                }
            } else if (s.kind == K::Break || s.kind == K::Continue || s.kind == K::Return)
                break;
        }
        return t;
    }
    Totals run() {
        Facts env;
        env.writes(program.main);
        return block(program.main, env);
    }
};

inline string prelude() {
    return "#include <cstdlib>\n#include <fstream>\nnamespace ez_cost {\n"
           "using U = unsigned long long;\nU counts[" + to_string(Count) + "]{};\n"
           "inline void hit(int i, U n = 1) { if (n > ~U(0) - counts[i]) std::abort(); counts[i] += n; }\n"
           "inline void save() { std::ofstream log(\"cost.log\"); log << \"EZCOST 2\";"
           " for (auto n : counts) log << ' ' << n; log << \" END\\n\"; }\n}\n";
}
inline Totals read(const std::filesystem::path &path) {
    Totals result;
    std::ifstream in(path);
    string magic, end;
    int version;
    if (!(in >> magic >> version) || magic != "EZCOST" || (version != 1 && version != 2))
        throw std::runtime_error("missing cost record");
    for (int i=0; i<(version==1?CollectionUpdate:Count); ++i) {
        auto &entry=result.data[i];
        U value;
        in >> std::ws;
        if (in.peek() < '0' || in.peek() > '9' || !(in >> value))
            throw std::runtime_error("incomplete cost record");
        entry = value;
    }
    if (!(in >> end) || end != "END" || (in >> magic)) throw std::runtime_error("invalid cost record");
    return result;
}
} // namespace cost
