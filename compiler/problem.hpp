#pragma once
#include "source.hpp"
#include <cstdint>
#include <limits>
#include <optional>

// Resolved schema. References are field ordinals, never generated C++ names.
namespace problem {
using I = std::int64_t;
using std::vector;
struct Expr {
    Span span;
    std::string op;
    I value = 0;
    int field = -1;
    vector<Expr> args{};
};
struct Range {
    Expr lo, hi;
    bool closed;
    Span span;
    int rule = -1;
};
struct Field {
    Token name;
    int id;
    int symbol;
    vector<Range> axes{};
    std::optional<Range> values{};
};
struct ProblemSpec {
    static constexpr int version = 1;
    vector<Field> fields;
    I timeNs = 0, memoryBytes = 0;
    Span timeSpan{}, memorySpan{};
};
struct Bounds {
    I lo, hi;
};
inline I fit(__int128 n, Span at) {
    if (n < std::numeric_limits<I>::min() || n > std::numeric_limits<I>::max())
        fail(at, "integer overflow in problem constraint");
    return static_cast<I>(n);
}
inline I eval(const Expr &e, const vector<I> &scalars) {
    if (e.op == "int")
        return e.value;
    if (e.op == "field")
        return scalars.at(e.field);
    const __int128 a = eval(e.args.at(0), scalars);
    const I b = eval(e.args.at(1), scalars);
    if (e.op == "+")
        return fit(a + b, e.span);
    if (e.op == "-")
        return fit(a - b, e.span);
    if (e.op == "*")
        return fit(a * b, e.span);
    throw std::logic_error("unexpected constraint operator");
}
inline Bounds limits(const Range &r, const vector<I> &scalars) {
    const I lo = eval(r.lo, scalars), hi = eval(r.hi, scalars);
    if (lo > hi || (!r.closed && lo == hi))
        fail(r.span, "empty value range");
    return {lo, r.closed ? hi : hi - 1};
}
inline I extent(const Range &r, const vector<I> &scalars) {
    const I lo = eval(r.lo, scalars);
    const I end = fit(static_cast<__int128>(eval(r.hi, scalars)) + int(r.closed), r.hi.span);
    if (end < lo)
        fail(r.span, "reversed array domain");
    return fit(static_cast<__int128>(end) - lo, r.span);
}
inline I count(const Field &f, const vector<I> &scalars) {
    vector<I> lengths;
    bool empty = false;
    for (const auto &axis : f.axes) {
        lengths.push_back(extent(axis, scalars));
        empty |= lengths.back() == 0;
    }
    if (empty)
        return 0;
    I n = 1;
    for (I length : lengths)
        n = fit(static_cast<__int128>(n) * length, f.name.span);
    if (static_cast<std::uint64_t>(n) > vector<I>{}.max_size())
        fail(f.name.span, "array byte size exceeds storage limit");
    return n;
}
} // namespace problem
