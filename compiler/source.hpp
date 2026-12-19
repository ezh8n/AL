#pragma once
#include <cctype>
#include <cstddef>
#include <cstdio>
#include <istream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

struct Error : std::runtime_error {
    using std::runtime_error::runtime_error;
};

struct Span {
    int line = 1, column = 1;
    std::size_t begin = 0, end = 0;
    unsigned file = 0;
};

[[noreturn]] inline void fail(Span s, const std::string &msg) {
    throw Error("ez:" + std::to_string(s.line) + ":" + std::to_string(s.column) + ": " + msg);
}

enum class TokenKind { Name, Decimal, Text, Punctuation, Eol };
struct Token {
    std::string text;
    Span span;
    TokenKind kind = TokenKind::Punctuation;
};
struct Line {
    int no, indent;
    std::vector<Token> t;
    Token eol;
};

inline std::vector<Line> lex(std::istream &in) {
    std::vector<Line> ls;
    std::string s;
    std::size_t base = 0;
    int no = 0;
    while (std::getline(in, s)) {
        ++no;
        const auto bytes = s.size() + (in.eof() ? 0 : 1);
        if (!s.empty() && s.back() == '\r')
            s.pop_back();
        std::size_t p = 0;
        auto span = [&](std::size_t pos, std::size_t n) {
            return Span{no, int(pos + 1), base + pos, base + pos + n};
        };
        while (p < s.size() && s[p] == ' ')
            ++p;
        if (p < s.size() && s[p] == '\t')
            fail(span(p, 1), "use spaces, not tabs, for indentation");
        if (p < s.size() && std::isspace(static_cast<unsigned char>(s[p])))
            fail(span(p, 1), "only spaces are allowed for indentation");
        Line l{no, int(p), {}, {}};
        auto token = [&](std::size_t start, TokenKind k) {
            l.t.push_back({s.substr(start, p - start), span(start, p - start), k});
        };
        while (p < s.size() && s[p] != '#') {
            const auto start = p;
            unsigned char c = s[p++];
            if (std::isspace(c))
                continue;
            if (c == '"') {
                std::string data;
                while (p < s.size() && s[p] != '"') {
                    char value = s[p++];
                    if (value == '\\') {
                        if (p == s.size()) fail(span(start, p-start), "unfinished escape");
                        value = s[p++];
                        if (value == 'n') value = '\n';
                        else if (value == 't') value = '\t';
                        else if (value == 'r') value = '\r';
                        else if (value != '"' && value != '\\')
                            fail(span(p-2, 2), "unknown escape");
                    }
                    if (value == 0) fail(span(start, p-start), "NUL in string");
                    data += value;
                }
                if (p == s.size()) fail(span(start, p-start), "unclosed string literal");
                ++p;
                l.t.push_back({'"' + data + '"', span(start, p-start), TokenKind::Text});
            } else if (std::isalpha(c) || c == '_') {
                while (p < s.size() && (std::isalnum((unsigned char)s[p]) || s[p] == '_'))
                    ++p;
                token(start, TokenKind::Name);
            } else if (std::isdigit(c)) {
                while (p < s.size() && std::isdigit((unsigned char)s[p]))
                    ++p;
                token(start, TokenKind::Decimal);
            } else {
                for (std::string op : {"..=", "..<", "==", "!=", "<=", ">=", "+=", "-=", "*=", "/=", "%=",
                                       "&&", "||", "->", "|>", "=>"}) {
                    if (s.compare(start, op.size(), op) == 0) {
                        p = start + op.size();
                        break;
                    }
                }
                if (p == start + 1 && std::string("+-*/%()[]<>=!,:;.").find(c) == std::string::npos) {
                    char hex[5];
                    std::snprintf(hex, sizeof hex, "%02X", unsigned(c));
                    fail(span(start, 1), "unexpected byte 0x" + std::string(hex));
                }
                token(start, TokenKind::Punctuation);
            }
        }
        l.eol = {"", span(p, 0), TokenKind::Eol};
        if (!l.t.empty())
            ls.push_back(std::move(l));
        base += bytes;
    }
    if (in.bad() || !in.eof())
        throw Error("source read failed");
    return ls;
}

struct Tokens {
    const Line &l;
    std::size_t p = 0;
    const Token &here(std::size_t look = 0) const {
        return p + look < l.t.size() ? l.t[p + look] : l.eol;
    }
    const std::string &peek() const {
        return here().text;
    }
    bool at(const std::string &s) const {
        return peek() == s;
    }
    bool eat(const std::string &s) {
        if (!at(s))
            return false;
        ++p;
        return true;
    }
    Token next() {
        if (p == l.t.size())
            fail(l.eol.span, "unexpected end of line");
        return l.t[p++];
    }
    std::string take() {
        return next().text;
    }
    void need(const std::string &s) {
        if (!eat(s))
            fail(here().span, "expected '" + s + "', got '" + peek() + "'");
    }
    void end() const {
        if (p < l.t.size())
            fail(here().span, "unexpected token '" + peek() + "'");
    }
};
