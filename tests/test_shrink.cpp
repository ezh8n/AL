#include "../compiler/schema.hpp"
#include "../compiler/shrink.hpp"
#include <iostream>
#include <numeric>

using problem::I;
using problem::ProblemSpec;
using std::string;
using Row = std::vector<I>;

static ProblemSpec schemaFor(const string &fields) {
    std::istringstream in("problem:\n    " + fields + "\n");
    const auto lines = lex(in);
    return schema::resolve(*ast::Parser(lines).parse().problem);
}
static Row decode(const string &raw) {
    std::istringstream in(raw);
    Row row;
    for (I x; in >> x;)
        row.push_back(x);
    return row;
}
static void check(bool condition, const string &message) {
    if (!condition)
        throw std::runtime_error(message);
}

static int invalid = 0, reductions = 0;

static void reject(const ProblemSpec &s, const string &kind, const string &raw) {
    try {
        shrink::reduce(s, kind, raw, 10, [](const string &) -> bool {
            throw std::runtime_error("invalid original was sent to the solver");
        });
    } catch (const Error &) {
        ++invalid;
        return;
    }
    throw std::runtime_error("accepted malformed " + kind + ": " + raw);
}

// The callback models the particular failure to retain. Check every proposal,
// repeat the whole process, and compare accepted changes and callback order.
template <class Failure>
static void exercise(const ProblemSpec &s, const string &kind, const string &raw, const string &expected,
                     Failure fails) {
    check(fails(decode(raw)), "fixture should fail");
    auto run = [&](std::vector<string> &order) {
        return shrink::reduce(s, kind, raw, 100, [&](const string &candidate) {
            check(candidate != raw, "redundant original callback");
            shrink::validate(s, kind, candidate);
            order.push_back(candidate);
            return fails(decode(candidate));
        });
    };
    std::vector<string> first, second;
    auto a = run(first);
    auto b = run(second);
    check(a.input == expected && fails(decode(a.input)), kind + " unexpected result: " + a.input);
    check(!a.history.empty() && a.calls == first.size() && a.calls <= 100, "bad call accounting");
    check(a.input == b.input && a.history == b.history && first == second, "unstable replay");
    ++reductions;
}

static bool connected(const Row &r, bool tree) {
    const I n = r[0], m = tree ? n - 1 : r[1];
    check(n > 0 && I(r.size()) == (tree ? 1 : 2) + 2 * m, "wrong graph shape");
    // Independent union by relabeling, deliberately different from the reducer's traversal.
    Row colors(n + 1);
    std::iota(colors.begin(), colors.end(), 0);
    for (I i = tree ? 1 : 2; i < I(r.size()); i += 2) {
        I u = r[i], v = r[i + 1];
        check(1 <= u && u <= n && 1 <= v && v <= n && u != v, "bad edge");
        I from = colors[u], to = colors[v];
        if (tree)
            check(from != to, "cycle in tree candidate");
        std::replace(colors.begin(), colors.end(), from, to);
    }
    return std::count(colors.begin(), colors.end(), colors[1]) == n;
}

int main() {
    auto yes = [](const Row &) { return true; };
    auto array = schemaFor("n: int in 1..=8\n    a: int[1..=n]");
    exercise(array, "array", "3 -7 -11 -1", "1 -1\n",
             [](const Row &r) { return *std::max_element(r.begin() + 1, r.end()) < 0; });
    exercise(array, "array", "1 -9223372036854775808", "1 -1\n", [](const Row &r) { return r[1] < 0; });
    auto bounded = schemaFor("n: int in 2..=6\n    a: int[n]\n    each(a) in 1..=n");
    exercise(bounded, "array", "3 3 3 3", "2 1 1\n", [](const Row &r) {
        check(r[0] >= 2 && *std::max_element(r.begin() + 1, r.end()) <= r[0], "broken dependent bounds");
        return true;
    });
    for (const auto *bad : {"1 1", "2 2", "2 1 2 3", "2 1 3", "2 1 2x", "2 1 9223372036854775808"})
        reject(bounded, "array", bad);
    reject(schemaFor("n: int in 2..=3\n    a: int[2]"), "array", "3 4 5");
    reject(array, "unsupported", "1 2");

    auto permutation = schemaFor("n: int in 1..=6\n    a: int[n]\n    each(a) in 1..=n");
    exercise(permutation, "permutation", "4 4 1 3 2", "2 2 1\n", [](const Row &r) {
        auto sorted = r;
        std::sort(sorted.begin() + 1, sorted.end());
        for (I i = 1; i <= r[0]; ++i)
            check(sorted[i] == i, "permutation rank lost");
        return r[0] >= 2 && r[1] > r[2];
    });
    exercise(schemaFor("n: int in 3..=3\n    p: int[n]"), "permutation", "3 3 1 2", "3 1 2 3\n", yes);
    reject(permutation, "permutation", "3 1 1 3");
    reject(array, "permutation", "2 0 1");
    shrink::validate(schemaFor("n: int in 0..=4\n    a: int[n]"), "permutation", "0");

    auto graph = schemaFor("n: int in 1..=8\n    m: int in 0..=12\n    edges: int[m,2]");
    exercise(graph, "graph", "4 4 1 2 2 3 1 3 3 4", "3 2 1 2 2 3\n", [](const Row &r) {
        check(connected(r, false), "connected input became disconnected");
        return r[0] >= 3;
    });
    exercise(schemaFor("n: int in 1..=9223372036854775807\n    m: int in 0..=2\n    e: int[m,2]"), "graph",
             "9223372036854775807 0", "1 0\n", yes);
    for (const auto *bad : {"3 1 1 4", "3 1 1 1", "3 2 1 2 2 1", "3 1 0 2"})
        reject(graph, "graph", bad);
    auto tree = schemaFor("n: int in 1..=8\n    edges: int[n-1,2]");
    exercise(tree, "tree", "4 1 3 3 2 3 4", "3 1 2 2 3\n", [](const Row &r) {
        check(connected(r, true), "disconnected tree candidate");
        return r[0] >= 3 && (r[0] == 4 || r[2] == 2);
    });
    exercise(tree, "tree", "5 1 2 1 3 1 4 1 5", "1\n", yes);
    exercise(tree, "tree", "5 1 2 2 3 3 4 4 5", "1\n", yes);
    reject(tree, "tree", "4 1 2 2 3 3 1");
    reject(tree, "tree", "3 1 2 2 1");
    reject(tree, "tree", "3 1 2");

    exercise(array, "string", "3 65 128512 66", "1 128512\n",
             [](const Row &r) { return std::find(r.begin() + 1, r.end(), 128512) != r.end(); });
    exercise(schemaFor("n: int in 1..=4\n    text: int[n]\n    each(text) in 97..=122"), "string",
             "2 98 122", "1 97\n", yes);
    for (const auto *bad : {"1 -1", "1 55296", "1 57343", "1 1114112"})
        reject(array, "string", bad);
    auto grid = schemaFor("h: int in 0..=4\n    w: int in 0..=4\n    cells: int[h,w]");
    exercise(grid, "grid", "2 3 1 2 3 4 5 9", "1 1 9\n", [](const Row &r) {
        check(I(r.size()) == 2 + r[0] * r[1], "broken rectangle");
        return r.back() == 9;
    });
    reject(grid, "grid", "2 2 0 1 2");
    reject(grid, "grid", "0 2");
    reject(schemaFor("h: int in 1..=4\n    w: int in 1..=4\n    cells: int[w,h]"), "grid", "1 2 3 4");
    reject(graph, "grid", "2 1 1 2");

    auto queries = schemaFor("q: int in 1..=6\n    ops: int[q,2]");
    exercise(queries, "queries", "4 1 9 3 7 2 9 3 4", "1 3 7\n", [](const Row &r) {
        for (std::size_t i = 1; i < r.size(); i += 2)
            if (r[i] == 3 && r[i + 1] == 7)
                return true;
        return false;
    });
    exercise(schemaFor("q: int in 3..=3\n    ops: int[q,2]"), "queries", "3 1 8 3 8 2 8", "3 1 0 3 0 2 0\n",
             yes);
    for (const auto *bad : {"1 2 7", "2 1 7 1 7", "1 4 9", "3 1 1 2 1 2 1"})
        reject(queries, "queries", bad);

    const string raw = "  +3\n-7 -11 -1\t";
    for (std::size_t limit : {0, 1, 2}) {
        std::size_t seen = 0;
        auto r = shrink::reduce(array, "array", raw, limit, [&](const string &) {
            ++seen;
            return false;
        });
        check(seen == limit && r.calls == limit && r.input == raw && r.history.empty(), "budget overrun");
    }
    auto single = shrink::reduce(array, "array", raw, 1, [](const string &) { return true; });
    check(single.calls == 1 && single.history.size() == 1 && single.input == "1 -1\n", "last accepted");
    bool propagated = false;
    try {
        shrink::reduce(array, "array", raw, 1,
                       [](const string &) -> bool { throw Error("oracle stopped"); });
    } catch (const Error &e) {
        propagated = string(e.what()) == "oracle stopped";
    }
    check(propagated, "callback error swallowed");
    std::cout << "PASS: 7 structures, " << reductions << " deterministic reductions, " << invalid
              << " malformed cases, budgets and callback errors\n";
}
