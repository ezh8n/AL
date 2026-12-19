#pragma once
#include "source.hpp"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <set>
#include <string_view>

namespace interop {
struct Source {
    std::string ez, cpp;
    std::vector<std::filesystem::path> dependencies;
};

namespace detail {
namespace fs = std::filesystem;
using std::string;
using View = std::string_view;

inline bool space(char c) {
    return std::isspace(static_cast<unsigned char>(c));
}
inline bool word(char c) {
    return std::isalnum(static_cast<unsigned char>(c)) || c == '_';
}
inline View trim(View s) {
    while (!s.empty() && space(s.front()))
        s.remove_prefix(1);
    while (!s.empty() && space(s.back()))
        s.remove_suffix(1);
    return s;
}
inline View identifier(View s) {
    size_t n = 0;
    while (n < s.size() && word(s[n]))
        ++n;
    return s.substr(0, n);
}
inline string utf8(const fs::path &p) {
    auto u = p.generic_u8string();
    return string(u.begin(), u.end());
}

struct Location {
    string name;
    int line, column;
    [[noreturn]] void error(const string &message) const {
        throw Error(name + ":" + std::to_string(line) + ":" + std::to_string(column) + ": " + message);
    }
};

// Keep byte offsets into the untouched C++ source. Comments count as spaces
// when reading directives, but stay in the output outside replaced directives.
struct Row {
    Location loc;
    size_t start, end;
    string directive, arg;
};
struct Scan {
    std::vector<Row> rows;
    size_t size;
};

inline Scan scan(View s, Location here, bool block) {
    Scan result{{}, s.size()};
    const Location opening = here;
    int depth = 0;
    size_t p = 0;
    auto advance = [&](size_t end) {
        while (p < end) {
            if (s[p] == '\0' || (s[p] == '\r' && s.substr(p, 2) != "\r\n"))
                here.error("expected C++ text with LF or CRLF line endings");
            if (s[p++] == '\n') {
                ++here.line;
                here.column = 1;
            } else
                ++here.column;
        }
    };
    auto splice = [&](size_t at) -> size_t {
        if (s.substr(at, 2) == "\\\n")
            return 2;
        if (s.substr(at, 3) == "\\\r\n")
            return 3;
        return 0;
    };
    while (p < s.size()) {
        size_t first = View::npos;
        Location loc = here;
        string text;
        bool directive = false;
        while (p < s.size() && s[p] != '\n') {
            char c = s[p];
            if (s.substr(p, 2) == "//") {
                while (p < s.size() && s[p] != '\n')
                    advance(p + std::max<size_t>(1, splice(p)));
                break;
            }
            if (s.substr(p, 2) == "/*") {
                auto end = s.find("*/", p + 2);
                if (end == View::npos)
                    here.error("unterminated C++ block comment");
                advance(end + 2);
                if (directive)
                    text += ' ';
                continue;
            }
            if (space(c)) {
                if (directive)
                    text += c;
                advance(p + 1);
                continue;
            }
            if (first == View::npos) {
                first = p;
                loc = here;
                if (c == '#' || s.substr(p, 2) == "%:") {
                    directive = true;
                    advance(p + (c == '#' ? 1 : 2));
                    continue;
                }
            }
            if (auto n = splice(p)) {
                if (!directive || identifier(trim(text)) != "define")
                    here.error("unsupported C++ line splice");
                advance(p + n);
                continue;
            }
            auto begin = p;
            if (std::isdigit(static_cast<unsigned char>(c))) {
                // Apostrophes in preprocessing numbers are digit separators.
                do {
                    advance(p + 1);
                } while (p < s.size() && (word(s[p]) || s[p] == '.' || s[p] == '\''));
            } else if (word(c)) {
                auto id = identifier(s.substr(p));
                if (id == "__INCLUDE_LEVEL__")
                    here.error("cannot preserve __INCLUDE_LEVEL__ when bundling C++");
                advance(p + id.size());
                if (p < s.size() && s[p] == '"' &&
                    (id == "R" || id == "u8R" || id == "uR" || id == "UR" || id == "LR")) {
                    auto paren = s.find('(', p + 1);
                    if (paren == View::npos || paren - p > 17 ||
                        s.substr(p + 1, paren - p - 1).find_first_of(" \t\r\n\v\f)\\") != View::npos)
                        here.error("invalid C++ raw string delimiter");
                    auto finish = ")" + string(s.substr(p + 1, paren - p - 1)) + "\"";
                    auto end = s.find(finish, paren + 1);
                    if (end == View::npos)
                        here.error("unterminated C++ raw string");
                    advance(end + finish.size());
                }
            } else if (c == '"' || c == '\'') {
                auto start = here;
                advance(p + 1);
                while (p < s.size() && s[p] != c && s[p] != '\n') {
                    if (s[p] != '\\')
                        advance(p + 1);
                    else if (auto n = splice(p))
                        advance(p + n);
                    else
                        advance(std::min(s.size(), p + 2));
                }
                if (p == s.size() || s[p] != c)
                    start.error("unterminated C++ literal");
                advance(p + 1);
            } else {
                if (block && !directive) {
                    if (c == '{')
                        ++depth;
                    if (c == '}' && depth == 0) {
                        result.size = p;
                        return result;
                    }
                    if (c == '}')
                        --depth;
                }
                advance(p + 1);
            }
            if (directive)
                text += s.substr(begin, p - begin);
        }
        if (p < s.size())
            advance(p + 1);
        if (first == View::npos)
            continue;
        auto body = trim(text);
        auto key = identifier(body);
        result.rows.push_back(
            {loc, first, p, directive ? string(key) : ".", string(trim(body.substr(key.size())))});
    }
    if (block)
        opening.error("unterminated cpp block");
    return result;
}

inline bool condition(const string &key) {
    return key == "if" || key == "ifdef" || key == "ifndef";
}

// Only a whole-file guard may enclose local includes. Other conditions
// would require knowing which branch the native preprocessor will select.
inline string guardName(const std::vector<Row> &rows, size_t first) {
    if (rows.size() < first + 3 || rows[first + 1].directive != "define" ||
        rows.back().directive != "endif")
        return {};
    View name = rows[first].arg;
    if (rows[first].directive == "if" && name.starts_with('!')) {
        name = trim(name.substr(1));
        if (identifier(name) != "defined")
            return {};
        name = trim(name.substr(7));
        if (name.starts_with('(') && name.ends_with(')'))
            name = trim(name.substr(1, name.size() - 2));
    } else if (rows[first].directive != "ifndef")
        return {};
    if (name.empty() || identifier(name) != name || identifier(rows[first + 1].arg) != name)
        return {};
    int depth = 0;
    for (size_t i = first + 1; i + 1 < rows.size(); ++i) {
        auto &key = rows[i].directive;
        if (condition(key))
            ++depth;
        if (key == "endif")
            --depth;
        if (depth < 0 || (depth == 0 && (key == "else" || key.starts_with("elif"))))
            return {};
    }
    return depth == 0 ? string(name) : string{};
}

inline bool systemHeader(View path) {
    if (!path.starts_with('<') || path.size() < 3 || path.find('>') != path.size() - 1)
        return false;
    auto name = path.substr(1, path.size() - 2);
    return !name.starts_with('/') && name.find_first_of("<\\:\"") == View::npos && name != ".." &&
           !name.starts_with("../") && !name.ends_with("/..") && name.find("/../") == View::npos;
}

struct Bundler {
    Source output;
    fs::path root;
    std::set<fs::path> seen, once, active;
    std::set<string> guards, writes;

    explicit Bundler(const fs::path &origin) {
        std::error_code ec;
        root = origin.empty() ? fs::current_path(ec) : fs::absolute(origin, ec);
        if (!ec && !origin.empty())
            root = fs::weakly_canonical(root, ec).parent_path();
        if (ec || root.empty())
            throw Error("cannot resolve source directory");
    }
    void include(View name, const fs::path &dir, const Location &loc) {
        if (name.empty() || name.front() == '/' || name.find_first_of("\\:\"\r\n") != View::npos ||
            name.find('\0') != View::npos)
            loc.error("expected a relative local header path using '/'");
        std::error_code ec;
        fs::path requested;
        try {
            requested = dir / fs::path(std::u8string(name.begin(), name.end()));
        } catch (const fs::filesystem_error &) {
            loc.error("invalid local header path");
        }
        auto outside = [&](const fs::path &p) {
            auto rel = p.lexically_relative(root);
            return rel.empty() || *rel.begin() == "..";
        };
        if (outside(requested.lexically_normal()))
            loc.error("local header escapes the source directory");
        // Quoted includes search the spelling's own directory first, then
        // the origin directory (-iquote in the standalone C++ build).
        if (dir != root && !fs::exists(requested, ec) && !ec) {
            auto fallback = root / requested.lexically_relative(dir);
            if (!outside(fallback.lexically_normal()))
                requested = fallback;
        }
        auto path = fs::canonical(requested, ec);
        if (ec || !fs::is_regular_file(path, ec))
            loc.error("cannot read local header '" + string(name) + "'");
        if (outside(path))
            loc.error("local header escapes the source directory");
        // canonical() alone need not unify case aliases or hard links.
        if (!seen.contains(path))
            for (const auto &prior : seen)
                if (fs::equivalent(prior, path, ec)) {
                    path = prior;
                    break;
                }
        if (once.contains(path))
            return;
        if (!active.insert(path).second)
            loc.error("unguarded include cycle at '" + string(name) + "'");
        if (seen.insert(path).second)
            output.dependencies.push_back(path);
        std::ifstream file(path, std::ios::binary);
        if (!file)
            loc.error("cannot open local header '" + string(name) + "'");
        string bytes{std::istreambuf_iterator<char>(file), {}};
        if (file.bad())
            loc.error("failed reading local header '" + string(name) + "'");
        View src(bytes);
        if (src.starts_with("\xef\xbb\xbf"))
            src.remove_prefix(3);
        expand(src, requested, {utf8(requested.lexically_relative(root)), 1, 1}, true, false, path);
        // A final backslash in a line comment must not absorb the parent line.
        if (trim(src).ends_with('\\'))
            output.cpp += '\n';
        active.erase(path);
    }

    size_t expand(View s, const fs::path &file, Location loc, bool header, bool block,
                  const fs::path &identity = {}) {
        auto info = scan(s, loc, block);
        s = s.substr(0, info.size);
        auto &rows = info.rows;
        bool pragma = header && !rows.empty() && rows[0].directive == "pragma" && rows[0].arg == "once";
        auto guard = header ? guardName(rows, pragma) : string{};
        if (pragma || !guard.empty())
            once.insert(identity);
        if (!guard.empty() && (writes.contains(guard) || !guards.insert(guard).second))
            rows[pragma].loc.error("ambiguous C++ header guard '" + guard + "'");
        // A guard already provided by a system header could silently suppress
        // nested includes that were recorded as unconditional dependencies.
        if (!guard.empty())
            output.cpp += "\n#ifdef " + guard + "\n#error ez local header guard already defined\n#endif\n";
        int depth = 0;
        size_t start = 0;
        for (size_t i = 0; i < rows.size(); ++i) {
            auto &[where, begin, end, key, arg] = rows[i];
            if (condition(key))
                ++depth;
            if (key == "endif")
                --depth;
            if (depth < 0 || ((key == "else" || key.starts_with("elif")) && depth == 0))
                where.error("unmatched C++ preprocessor directive");
            if (key == "define" || key == "undef") {
                string macro(identifier(arg));
                if (!guard.empty() && i == size_t(pragma) + 1)
                    continue;
                if (guards.contains(macro))
                    where.error("cannot change C++ header guard '" + macro + "'");
                writes.insert(macro);
            }
            if (key == "import" || key == "include_next")
                where.error("unsupported C++ include directive");
            if (key == "if" || key == "elif" || key == "define") {
                View expr = arg;
                constexpr View probe = "__has_include";
                while (expr.find(probe) != View::npos) {
                    expr = trim(expr.substr(expr.find(probe) + probe.size()));
                    if (!expr.starts_with('(') && key != "define")
                        continue;
                    auto finish = expr.find(')');
                    if (!expr.starts_with('(') || finish == View::npos ||
                        !systemHeader(trim(expr.substr(1, finish - 1))))
                        where.error("unsupported local or macro __has_include");
                    expr.remove_prefix(finish + 1);
                }
            }
            if (key == "pragma" && identifier(arg) == "once") {
                if (i != 0 || !pragma)
                    where.error("expected #pragma once at start of local header");
            } else if (key == "include") {
                if (systemHeader(arg))
                    continue;
                if (!arg.starts_with('"') || arg.size() < 2 || arg.find('"', 1) != arg.size() - 1)
                    where.error("expected literal C++ include path, macro includes are unsupported");
                if (depth > int(!guard.empty()))
                    where.error("conditional local include is unsupported");
            } else
                continue;
            output.cpp += s.substr(start, begin - start);
            if (key == "include")
                include(View(arg).substr(1, arg.size() - 2), file.parent_path(), where);
            output.cpp += '\n';
            start = end;
        }
        if (depth)
            rows.back().loc.error("unterminated C++ preprocessor condition");
        output.cpp += s.substr(start);
        return info.size;
    }
};
} // namespace detail

inline Source bundle(const std::string &raw, const std::filesystem::path &origin) {
    using namespace detail;
    Bundler b(origin);
    View text(raw);
    if (text.starts_with("\xef\xbb\xbf"))
        text.remove_prefix(3);
    b.expand(text, b.root / origin.filename(), {utf8(origin.filename()), 1, 1}, false, false);
    return std::move(b.output);
}

inline Source extract(const std::string &raw, const std::filesystem::path &origin) {
    using namespace detail;
    Bundler b(origin);
    b.output.ez = raw;
    View s(raw);
    int line = 1;
    for (size_t pos = 0; pos < s.size(); ++line) {
        auto end = std::min(s.find('\n', pos), s.size());
        View row = s.substr(pos, end - pos);
        auto text = trim(row);
        bool import = identifier(text) == "import";
        if (import)
            text = trim(text.substr(6));
        if (identifier(text) != "cpp" || (!import && !trim(text.substr(3)).starts_with('{'))) {
            pos = end + 1;
            continue;
        }
        if (space(row.front()))
            fail({line, 1}, "C++ imports and blocks must be at top level");
        text = trim(text.substr(3));
        int column = int(text.data() - row.data()) + 1;
        if (import) {
            auto last = text.find('"', 1);
            if (!text.starts_with('"') || last == View::npos)
                fail({line, column}, "expected a quoted local header after import cpp");
            b.include(text.substr(1, last - 1), b.root, {"ez", line, column});
            text = trim(text.substr(last + 1));
        } else {
            auto start = pos + column;
            auto close = start + b.expand(s.substr(start), b.root / origin.filename(),
                                          {"ez", line, column + 1}, false, true);
            line += int(std::count(s.begin() + pos, s.begin() + close, '\n'));
            end = std::min(s.find('\n', close), s.size());
            auto last = s.rfind('\n', close);
            auto base = last == View::npos ? 0 : last + 1;
            row = s.substr(base, end - base);
            text = trim(s.substr(close + 1, end - close - 1));
        }
        if (!text.empty() && text.front() != '#')
            fail({line, int(text.data() - row.data()) + 1}, "unexpected text after C++ import or block");
        b.output.cpp += '\n';
        // Preserve CRLF and byte offsets as well as physical line numbers.
        for (size_t i = pos; i < end; ++i)
            if (raw[i] != '\n' && raw[i] != '\r')
                b.output.ez[i] = ' ';
        pos = end + 1;
    }
    return std::move(b.output);
}
} // namespace interop
