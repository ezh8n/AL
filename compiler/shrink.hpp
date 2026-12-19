#pragma once
#include "problem_io.hpp"
#include <algorithm>
#include <functional>
#include <map>
#include <set>
#include <sstream>
#include <utility>

namespace shrink {
struct Result {
    std::string input;
    std::size_t calls = 0;
    std::vector<std::string> history;
};

namespace detail {
using problem::I;
using problem::ProblemSpec;
using std::string;
using std::to_string;
using std::vector;

enum class Kind { Array, Graph, Tree, Permutation, String, Grid, Queries };

inline Kind kindOf(const string &kind) {
    static const std::map<string, Kind> kinds{{"array", Kind::Array},    {"graph", Kind::Graph},
                                              {"tree", Kind::Tree},      {"permutation", Kind::Permutation},
                                              {"string", Kind::String},  {"grid", Kind::Grid},
                                              {"queries", Kind::Queries}};
    auto it = kinds.find(kind);
    if (it == kinds.end())
        throw Error("unknown shrink kind: " + kind);
    return it->second;
}

inline void require(bool condition, const string &reason) {
    if (!condition)
        throw Error("invalid shrink input: " + reason);
}

struct Data {
    I n = 0, m = 0;
    vector<I> values;
    bool connected = false;
    problem::Bounds bounds{};
};

inline bool twoScalars(Kind kind) {
    return kind == Kind::Grid || kind == Kind::Graph;
}

// A sparse graph can declare many isolated vertices. Never allocate n slots
// on the strength of a header alone.
inline bool connected(const Data &d) {
    std::map<I, vector<I>> adj;
    std::set<std::pair<I, I>> edges;
    for (std::size_t i = 0; i < d.values.size(); i += 2) {
        I u = d.values[i], v = d.values[i + 1];
        require(u >= 1 && u <= d.n && v >= 1 && v <= d.n, "vertex outside 1..n");
        require(u != v, "self-loop");
        require(edges.insert(std::minmax(u, v)).second, "duplicate undirected edge");
        adj[u].push_back(v);
        adj[v].push_back(u);
    }
    std::set<I> reached{1};
    vector<I> todo{1};
    while (!todo.empty()) {
        I u = todo.back();
        todo.pop_back();
        for (I v : adj[u])
            if (reached.insert(v).second)
                todo.push_back(v);
    }
    return static_cast<I>(reached.size()) == d.n;
}

inline bool applyQuery(std::set<I> &active, I op, I key) {
    if (op == 1)
        return active.insert(key).second;
    if (op == 2)
        return active.erase(key) == 1;
    return op == 3;
}

inline Data inspect(const ProblemSpec &spec, Kind kind, const string &raw) {
    const std::size_t header = twoScalars(kind) ? 2 : 1;
    require(spec.fields.size() == header + 1, "expected size field(s) followed by one array");
    for (std::size_t j = 0; j < header; ++j)
        require(spec.fields[j].axes.empty(), "expected scalar size");
    const auto &payload = spec.fields.back();
    const bool pairs = kind == Kind::Graph || kind == Kind::Tree || kind == Kind::Queries;
    require(payload.axes.size() == (pairs || kind == Kind::Grid ? 2u : 1u), "wrong array rank");

    std::istringstream input(raw);
    std::ostringstream silent;
    problem::validate(spec, input, silent, 1, false);
    input.clear();
    input.seekg(0);
    Data d;
    d.n = problem::io_detail::integer(input);
    if (header == 2)
        d.m = problem::io_detail::integer(input);
    require(d.n >= 0 && d.m >= 0, "negative size");
    if (kind == Kind::Tree || kind == Kind::Graph)
        require(d.n >= 1, "missing vertex 1");
    if (kind == Kind::Grid)
        require(d.n >= 1 && d.m >= 1, "empty grid axis");

    vector<I> sizes{d.n, d.m};
    const auto rows = kind == Kind::Graph ? d.m : kind == Kind::Tree ? d.n - 1 : d.n;
    require(problem::extent(payload.axes[0], sizes) == rows, "first axis length mismatch");
    if (payload.axes.size() == 2)
        require(problem::extent(payload.axes[1], sizes) == (pairs ? 2 : d.m),
                "second axis length mismatch");
    auto shape = problem::io_detail::shape(payload, sizes);
    d.bounds = shape.values;
    d.values.resize(static_cast<std::size_t>(shape.size));
    for (I &value : d.values)
        value = problem::io_detail::integer(input);

    if (kind == Kind::Graph || kind == Kind::Tree) {
        d.connected = connected(d);
        // A simple connected graph with n-1 edges is a tree.
        require(kind != Kind::Tree || d.connected, "disconnected tree");
    } else if (kind == Kind::Permutation) {
        vector<bool> seen(d.values.size());
        for (I value : d.values) {
            require(1 <= value && value <= d.n, "permutation value outside 1..n");
            require(!seen[value - 1], "duplicate permutation value");
            seen[value - 1] = true;
        }
    } else if (kind == Kind::String) {
        for (I value : d.values)
            require(value >= 0 && value <= 0x10ffff && !(value >= 0xd800 && value <= 0xdfff),
                    "not a Unicode scalar value");
    } else if (kind == Kind::Queries) {
        std::set<I> active;
        for (std::size_t j = 0; j < d.values.size(); j += 2)
            require(applyQuery(active, d.values[j], d.values[j + 1]),
                    "invalid set operation or dependency");
    }
    return d;
}

inline string encode(Kind kind, const Data &d) {
    string raw = to_string(d.n);
    if (twoScalars(kind))
        raw += " " + to_string(d.m);
    for (I x : d.values)
        raw += " " + to_string(x);
    return raw + "\n";
}

inline std::uint64_t magnitude(I value) {
    const auto u = static_cast<std::uint64_t>(value);
    return value < 0 ? 0 - u : u;
}

class Reducer {
    const ProblemSpec &spec;
    Kind kind;
    const std::function<bool(const string &)> &same;
    const std::size_t budget;
    std::size_t remaining;
    Data data;
    Result result;

    bool available() const {
        return result.calls < budget && remaining != 0;
    }

    bool propose(const Data &candidate, const string &change) {
        if (!available())
            return false;
        --remaining;
        auto raw = encode(kind, candidate);
        Data verified;
        try {
            verified = inspect(spec, kind, raw);
        } catch (const Error &) {
            return false;
        }
        if (data.connected && !verified.connected)
            return false;
        ++result.calls;
        // Errors from the oracle must escape, not be mistaken for rejected data.
        if (!same(raw))
            return false;
        data = std::move(verified);
        result.input = std::move(raw);
        result.history.push_back("call " + to_string(result.calls) + ": " + change);
        return true;
    }

    // Find one successful contiguous deletion. All indices are zero-based
    // offsets in the current serialized input, independent of ez axis origins.
    template <class Make> bool chunks(const string &what, I count, I keep, Make make) {
        for (I size = count - keep; size > 0; size /= 2) {
            for (I start = 0; start <= count - size; start += size) {
                if (!available())
                    return false;
                auto candidate = make(start, size);
                if (propose(candidate,
                            "drop " + what + " offset=" + to_string(start) + " count=" + to_string(size)))
                    return true;
            }
        }
        return false;
    }

    Data sequence(I start, I size) const {
        Data c = data;
        c.n -= size;
        c.values.erase(c.values.begin() + start, c.values.begin() + (start + size));
        if (kind == Kind::Permutation) {
            auto sorted = c.values;
            std::sort(sorted.begin(), sorted.end());
            for (I &x : c.values)
                x = std::lower_bound(sorted.begin(), sorted.end(), x) - sorted.begin() + 1;
        }
        return c;
    }

    Data queries(I start, I size) const {
        Data c;
        std::set<I> active;
        for (I i = 0; i < data.n; ++i) {
            if (i >= start && i < start + size)
                continue;
            const I op = data.values[2 * i], key = data.values[2 * i + 1];
            // If a prerequisite was deleted, drop the dependent operation too.
            if (applyQuery(active, op, key)) {
                c.values.insert(c.values.end(), {op, key});
                ++c.n;
            }
        }
        return c;
    }

    Data grid(I start, I size, bool rows) const {
        Data c;
        c.n = data.n - (rows ? size : 0);
        c.m = data.m - (rows ? 0 : size);
        for (I i = 0; i < data.n; ++i)
            for (I j = 0; j < data.m; ++j) {
                const I coordinate = rows ? i : j;
                if (coordinate < start || coordinate >= start + size)
                    c.values.push_back(data.values[i * data.m + j]);
            }
        return c;
    }

    Data vertices(I first, I last) const {
        Data c;
        const I size = last - first + 1;
        c.n = data.n - size;
        auto removed = [&](I v) { return first <= v && v <= last; };
        for (std::size_t i = 0; i < data.values.size(); i += 2) {
            const I u = data.values[i], v = data.values[i + 1];
            if (removed(u) || removed(v))
                continue;
            c.values.insert(c.values.end(), {u > last ? u - size : u, v > last ? v - size : v});
            ++c.m;
        }
        return c;
    }

    I minimum(std::size_t field) const {
        const auto &rule = spec.fields[field].values;
        return rule ? std::max(I{0}, problem::limits(*rule, {data.n, data.m}).lo) : 0;
    }

    bool smaller() {
        const auto low = minimum(0);
        if (kind == Kind::Tree) {
            if (data.n <= low)
                return false;
            vector<I> degree(static_cast<std::size_t>(data.n) + 1);
            for (I v : data.values)
                ++degree[v];
            for (I leaf = data.n; leaf > 1 && available(); --leaf)
                if (degree[leaf] == 1 && propose(vertices(leaf, leaf), "drop leaf " + to_string(leaf)))
                    return true;
            return false;
        }
        if (kind == Kind::Graph) {
            const I keep = std::max(minimum(1), data.connected ? data.n - 1 : I{0});
            if (chunks("edges", data.m, keep, [&](I start, I size) {
                    Data c = data;
                    c.m -= size;
                    c.values.erase(c.values.begin() + 2 * start, c.values.begin() + 2 * (start + size));
                    return c;
                }))
                return true;
            // Offset zero is vertex 2. Vertex 1 never disappears.
            return chunks("non-root vertices", data.n - 1, std::max(I{1}, low) - 1,
                          [&](I start, I size) { return vertices(start + 2, start + size + 1); });
        }
        if (kind == Kind::Grid)
            return chunks("rows", data.n, std::max(I{1}, low),
                          [&](I start, I size) { return grid(start, size, true); }) ||
                   chunks("columns", data.m, std::max(I{1}, minimum(1)),
                          [&](I start, I size) { return grid(start, size, false); });
        if (kind == Kind::Queries)
            return chunks("queries", data.n, low, [&](I start, I size) { return queries(start, size); });
        return chunks("items", data.n, low, [&](I start, I size) { return sequence(start, size); });
    }

    bool simpler() {
        if (kind == Kind::Tree || kind == Kind::Graph)
            return false;
        if (kind == Kind::Permutation) {
            for (std::size_t i = 1; i < data.values.size() && available(); ++i) {
                if (data.values[i - 1] < data.values[i])
                    continue;
                Data c = data;
                std::swap(c.values[i - 1], c.values[i]);
                if (propose(c, "swap inversion offset=" + to_string(i - 1)))
                    return true;
            }
            return false;
        }
        const bool keys = kind == Kind::Queries;
        const auto [lo, hi] = data.bounds;
        I closest = std::clamp(I{0}, lo, hi);
        if (kind == Kind::String && closest >= 0xd800 && closest <= 0xdfff)
            closest = 0xe000;
        std::set<I> visited;
        for (std::size_t i = keys ? 1 : 0; i < data.values.size() && available(); i += keys ? 2 : 1) {
            const I x = data.values[i];
            if (keys && !visited.insert(x).second)
                continue;
            const I unit = x < 0 ? -1 : 1;
            const I choices[] = {closest, unit, x / 2};
            for (auto p = std::begin(choices); p != std::end(choices) && available(); ++p) {
                const I y = *p;
                if (y < lo || y > hi || magnitude(y) >= magnitude(x) ||
                    std::find(std::begin(choices), p, y) != p)
                    continue;
                Data c = data;
                if (keys) {
                    for (std::size_t j = 1; j < c.values.size(); j += 2)
                        if (c.values[j] == x)
                            c.values[j] = y;
                } else {
                    c.values[i] = y;
                }
                const auto target = keys ? "rename key " + to_string(x) : "item offset=" + to_string(i);
                if (propose(c, target + " -> " + to_string(y)))
                    return true;
            }
        }
        return false;
    }

  public:
    Reducer(const ProblemSpec &s, Kind k, const string &raw, std::size_t limit,
            const std::function<bool(const string &)> &callback)
        : spec(s), kind(k), same(callback), budget(limit),
          remaining(limit > (std::numeric_limits<std::size_t>::max() - 32) / 8
                        ? std::numeric_limits<std::size_t>::max()
                        : 8 * limit + 32),
          data(inspect(s, k, raw)), result{raw, 0, {}} {}

    Result run() {
        while (available() && (smaller() || simpler())) {
            // Restart with structural deletions after each accepted change.
        }
        return std::move(result);
    }
};
} // namespace detail

inline void validate(const problem::ProblemSpec &spec, const std::string &kind, const std::string &raw) {
    detail::inspect(spec, detail::kindOf(kind), raw);
}

inline Result reduce(const problem::ProblemSpec &spec, const std::string &kind, const std::string &raw,
                     std::size_t budget, const std::function<bool(const std::string &)> &same) {
    return detail::Reducer(spec, detail::kindOf(kind), raw, budget, same).run();
}
} // namespace shrink
