#pragma once
#include "parser.hpp"
#include "problem.hpp"
#include <map>

namespace schema {
using namespace problem;
class Resolver {
    ProblemSpec spec;
    std::map<std::string, int> ids;
    int rule = 0;
    static I integer(const Token &t, bool negative = false) {
        try {
            return std::stoll((negative ? "-" : "") + t.text);
        } catch (const std::out_of_range &) {
            fail(t.span, "integer literal outside int64 range");
        }
    }
    Expr resolveExpr(const ast::Expr &x) {
        using F = ast::Form;
        const auto &t = x.token;
        const auto &op = t.text;
        if (x.form == F::Number)
            return {t.span, "int", integer(t)};
        if (x.form == F::Name) {
            auto it = ids.find(op);
            if (it == ids.end())
                fail(t.span, "unknown, forward or cyclic field reference '" + op + "'");
            if (!spec.fields.at(it->second).axes.empty())
                fail(t.span, "constraint requires a scalar field");
            return {t.span, "field", 0, it->second};
        }
        if (x.form == F::Group)
            return resolveExpr(x.args[0]);
        if (x.form == F::Unary && op == "-" && x.args[0].form == F::Number)
            return {t.span, "int", integer(x.args[0].token, true)};
        if (x.form == F::Unary && op == "+")
            return resolveExpr(x.args[0]);
        Expr e{t.span, op};
        if (x.form == F::Unary && op == "-")
            e.args.push_back({t.span, "int", 0});
        else if (x.form != F::Binary || (op != "+" && op != "-" && op != "*"))
            fail(t.span, "unsupported problem constraint expression");
        for (const auto &a : x.args)
            e.args.push_back(resolveExpr(a));
        if (e.args[0].op == "int" && e.args[1].op == "int")
            return {t.span, "int", eval(e, {})};
        return e;
    }
    Range range(const ast::Axis &axis) {
        return {resolveExpr(axis.lo), resolveExpr(axis.hi), axis.closed, axis.span, rule++};
    }
    static bool constant(const Range &r) {
        return r.lo.op == "int" && r.hi.op == "int";
    }
    void budget(const ast::Problem::Budget &b) {
        const bool time = b.name.text == "time";
        auto &value = time ? spec.timeNs : spec.memoryBytes;
        if (value)
            fail(b.name.span, "duplicate budget '" + b.name.text + "'");
        const auto &unit = b.unit.text;
        I scale = 0;
        if (time)
            scale = unit == "s"    ? 1000000000
                    : unit == "ms" ? 1000000
                    : unit == "us" ? 1000
                    : unit == "ns" ? 1
                                   : 0;
        else
            scale = unit == "GiB"   ? 1073741824
                    : unit == "MiB" ? 1048576
                    : unit == "KiB" ? 1024
                    : unit == "B"   ? 1
                                    : 0;
        if (!scale)
            fail(b.unit.span, "invalid " + b.name.text + " unit");
        value = fit(static_cast<__int128>(integer(b.value)) * scale, b.value.span);
        if (!value)
            fail(b.value.span, "budget must be positive");
        (time ? spec.timeSpan : spec.memorySpan) = b.name.span;
    }

  public:
    ProblemSpec resolve(const ast::Problem &p) {
        for (const auto &b : p.budgets)
            budget(b);
        for (const auto &input : p.fields) {
            if (ids.contains(input.name.text))
                fail(input.name.span, "duplicate problem field '" + input.name.text + "'");
            Field f{input.name, static_cast<int>(spec.fields.size()), -1};
            bool fixed = true;
            for (const auto &a : input.axes) {
                auto axis = range(a);
                if (constant(axis))
                    extent(axis, {});
                else
                    fixed = false;
                f.axes.push_back(std::move(axis));
            }
            if (fixed)
                count(f, {});
            if (input.values) {
                f.values = range(*input.values);
                if (constant(*f.values))
                    limits(*f.values, {});
            }
            // Insert only after all rules for this field have been resolved.
            ids.emplace(f.name.text, f.id);
            spec.fields.push_back(std::move(f));
        }
        return std::move(spec);
    }
};
inline ProblemSpec resolve(const ast::Problem &p) {
    return Resolver{}.resolve(p);
}
} // namespace schema
