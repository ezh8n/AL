#include "runtime.hpp"
#include <algorithm>
#include <cctype>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using namespace std;

struct Error : runtime_error {
    using runtime_error::runtime_error;
};
[[noreturn]] void fail(int line, const string &msg) {
    throw Error("AL:" + to_string(line) + ": " + msg);
}
struct Line {
    int no, indent;
    vector<string> t;
};
vector<Line> lex(istream &in) {
    vector<Line> ls;
    string s;
    int no = 0;
    while (getline(in, s)) {
        ++no;
        if (!s.empty() && s.back() == '\r')
            s.pop_back();
        int p = 0;
        while (p < (int)s.size() && s[p] == ' ')
            ++p;
        if (p < (int)s.size() && s[p] == '\t')
            fail(no, "use spaces, not tabs, for indentation");
        Line l{no, p, {}};
        while (p < (int)s.size()) {
            unsigned char c = s[p];
            if (c == '#')
                break;
            if (isspace(c)) {
                ++p;
                continue;
            }
            if (isalpha(c) || c == '_') {
                int b = p++;
                while (p < (int)s.size() && (isalnum((unsigned char)s[p]) || s[p] == '_'))
                    ++p;
                l.t.push_back(s.substr(b, p - b));
                continue;
            }
            if (isdigit(c)) {
                int b = p++;
                while (p < (int)s.size() && isdigit((unsigned char)s[p]))
                    ++p;
                l.t.push_back(s.substr(b, p - b));
                continue;
            }
            bool found = false;
            for (string op :
                 {"..=", "..<", "==", "!=", "<=", ">=", "+=", "-=", "*=", "/=", "%=", "&&", "||"})
                if (s.compare(p, op.size(), op) == 0) {
                    l.t.push_back(op);
                    p += op.size();
                    found = true;
                    break;
                }
            if (found)
                continue;
            if (string("+-*/%()[]<>=!,:;").find(c) != string::npos) {
                l.t.push_back(string(1, c));
                ++p;
                continue;
            }
            fail(no, "unexpected character '" + string(1, c) + "'");
        }
        if (!l.t.empty())
            ls.push_back(move(l));
    }
    return ls;
}
enum class Type { Int, Bool, Array };
string tn(Type t) {
    return t == Type::Int ? "int" : t == Type::Bool ? "bool" : "int array";
}
struct Expr {
    Type t;
    string c;
    bool place = false;
};
struct Sym {
    Type t;
    string c;
    bool mut;
};
struct Compiler;
struct Tokens {
    const Line &l;
    size_t p = 0;
    string peek() const {
        return p < l.t.size() ? l.t[p] : "";
    }
    bool at(const string &s) const {
        return peek() == s;
    }
    bool eat(const string &s) {
        if (at(s)) {
            ++p;
            return true;
        }
        return false;
    }
    string take() {
        if (p == l.t.size())
            fail(l.no, "unexpected end of line");
        return l.t[p++];
    }
    void need(const string &s) {
        if (!eat(s))
            fail(l.no, "expected '" + s + "', got '" + peek() + "'");
    }
    void end() {
        if (p < l.t.size())
            fail(l.no, "unexpected token '" + peek() + "'");
    }
};
struct Compiler {
    vector<Line> ls;
    size_t pos = 0;
    vector<map<string, Sym>> scopes{{}};
    int uid = 0, depth = 1, loops = 0;
    ostringstream out;
    bool debug;
    backend::Runtime runtime;
    Compiler(vector<Line> x, bool d) : ls(move(x)), debug(d) {}
    string fresh() {
        return "al_v" + to_string(++uid);
    }
    void emit(const string &s, int l = 0) {
        out << string(depth * 4, ' ') << s;
        if (l)
            out << " // AL:" << l;
        out << '\n';
    }
    void push() {
        scopes.emplace_back();
    }
    void pop() {
        scopes.pop_back();
    }
    bool ident(const string &x) {
        if (x.empty() || !(isalpha((unsigned char)x[0]) || x[0] == '_'))
            return false;
        for (char c : x)
            if (!(isalnum((unsigned char)c) || c == '_'))
                return false;
        return true;
    }
    bool reserved(const string &x) {
        static const vector<string> a = {"read",  "print", "int",      "bool",     "if",       "else",
                                         "for",   "in",    "while",    "repeat",   "assert",   "true",
                                         "false", "break", "continue", "maximize", "minimize", "indices",
                                         "sum",   "min",   "max",      "len",      "lo",       "end",
                                         "abs",   "gcd",   "and",      "or",       "not"};
        return find(a.begin(), a.end(), x) != a.end();
    }
    string name(Tokens &t) {
        string x = t.take();
        if (!ident(x) || reserved(x))
            fail(t.l.no, "expected a variable name, got '" + x + "'");
        return x;
    }
    Sym *lookup(const string &x) {
        for (auto it = scopes.rbegin(); it != scopes.rend(); ++it) {
            auto f = it->find(x);
            if (f != it->end())
                return &f->second;
        }
        return nullptr;
    }
    Sym declare(const string &x, Type t, int l, bool mut = true) {
        if (scopes.back().count(x))
            fail(l, "duplicate declaration '" + x + "'");
        if (t == Type::Array)
            runtime.use("Arr");
        else if (t == Type::Int)
            runtime.use("I");
        Sym s{t, fresh(), mut};
        scopes.back()[x] = s;
        return s;
    }
    void expect(const Expr &e, Type t, int l) {
        if (e.t != t)
            fail(l, "expected " + tn(t) + ", got " + tn(e.t));
    }
    string argl(int l) {
        return "," + to_string(l) + ")";
    }
    int prec(string op) {
        if (op == "or" || op == "||")
            return 1;
        if (op == "and" || op == "&&")
            return 2;
        if (op == "==" || op == "!=")
            return 3;
        if (op == "<" || op == ">" || op == "<=" || op == ">=")
            return 4;
        if (op == "+" || op == "-")
            return 5;
        if (op == "*" || op == "/" || op == "%")
            return 6;
        return -1;
    }
    string arith(string op, string a, string b, int l) {
        string f = op == "+" ? "add" : op == "-" ? "sub" : op == "*" ? "mul" : op == "/" ? "divi" : "rem";
        return runtime.use(f) + "(" + a + "," + b + argl(l);
    }
    Expr call(const string &n, Tokens &t) {
        int l = t.l.no;
        vector<Expr> a;
        if (!t.eat(")")) {
            do {
                a.push_back(expr(t));
            } while (t.eat(","));
            t.need(")");
        }
        auto arity = [&](size_t k) {
            if (a.size() != k)
                fail(l, n + " expects " + to_string(k) + " arguments");
        };
        if (n == "sum" || n == "len" || n == "lo" || n == "end") {
            arity(1);
            expect(a[0], Type::Array, l);
            string x = a[0].c;
            if (n == "sum")
                return {Type::Int, runtime.use("sum") + "(" + x + argl(l)};
            if (n == "len")
                return {Type::Int, runtime.use("len") + "(" + x + ")"};
            return {Type::Int, x + (n == "lo" ? ".lo" : ".hi")};
        }
        if (n == "min" || n == "max") {
            if (a.size() == 1) {
                expect(a[0], Type::Array, l);
                return {Type::Int, runtime.use("a" + n) + "(" + a[0].c + argl(l)};
            }
            arity(2);
            expect(a[0], Type::Int, l);
            expect(a[1], Type::Int, l);
            runtime.use("algorithm");
            return {Type::Int, "std::" + n + "<al::I>(" + a[0].c + "," + a[1].c + ")"};
        }
        if (n == "abs") {
            arity(1);
            expect(a[0], Type::Int, l);
            return {Type::Int, runtime.use("ab") + "(" + a[0].c + argl(l)};
        }
        if (n == "gcd") {
            arity(2);
            expect(a[0], Type::Int, l);
            expect(a[1], Type::Int, l);
            return {Type::Int, runtime.use("gcd") + "(" + a[0].c + "," + a[1].c + argl(l)};
        }
        fail(l, "unknown function '" + n + "'");
    }
    Expr primary(Tokens &t) {
        int l = t.l.no;
        string x = t.take();
        Expr e{Type::Int, ""};
        if (x == "(") {
            e = expr(t);
            t.need(")");
            e.c = "(" + e.c + ")";
        } else if (x == "true" || x == "false")
            e = {Type::Bool, x};
        else if (isdigit((unsigned char)x[0])) {
            try {
                auto v = stoll(x);
                e = {Type::Int, to_string(v) + "LL"};
            } catch (...) {
                fail(l, "integer literal outside int64 range");
            }
        } else if (ident(x)) {
            if (t.eat("("))
                e = call(x, t);
            else {
                auto s = lookup(x);
                if (!s)
                    fail(l, "unknown variable '" + x + "'");
                e = {s->t, s->c, s->mut};
            }
        } else
            fail(l, "expected expression, got '" + x + "'");
        while (t.eat("[")) {
            expect(e, Type::Array, l);
            auto i = expr(t);
            expect(i, Type::Int, l);
            t.need("]");
            runtime.use("at");
            e = {Type::Int, e.c + ".at(" + i.c + argl(l), e.place};
        }
        return e;
    }
    static bool minimum_magnitude(const string &token) {
        const auto first = token.find_first_not_of('0');
        return first != string::npos && token.compare(first, string::npos, "9223372036854775808") == 0;
    }
    Expr unary(Tokens &t) {
        int l = t.l.no;
        if (t.eat("-")) {
            if (minimum_magnitude(t.peek())) {
                t.take();
                runtime.use("limits");
                return {Type::Int, "std::numeric_limits<al::I>::min()"};
            }
            auto a = unary(t);
            expect(a, Type::Int, l);
            return {Type::Int, runtime.use("neg") + "(" + a.c + argl(l)};
        }
        if (t.eat("+")) {
            auto a = unary(t);
            expect(a, Type::Int, l);
            a.place = false;
            return a;
        }
        if (t.eat("!") || t.eat("not")) {
            auto a = unary(t);
            expect(a, Type::Bool, l);
            return {Type::Bool, "(!" + a.c + ")"};
        }
        return primary(t);
    }
    Expr expr(Tokens &t, int minp = 1) {
        auto a = unary(t);
        int l = t.l.no;
        while (prec(t.peek()) >= minp) {
            string op = t.take();
            int p = prec(op);
            auto b = expr(t, p + 1);
            if (p >= 5) {
                expect(a, Type::Int, l);
                expect(b, Type::Int, l);
                a = {Type::Int, arith(op, a.c, b.c, l)};
            } else if (p == 4) {
                expect(a, Type::Int, l);
                expect(b, Type::Int, l);
                a = {Type::Bool, "(" + a.c + op + b.c + ")"};
            } else if (p == 3) {
                if (a.t != b.t || a.t == Type::Array)
                    fail(l, "equality requires matching scalar types");
                a = {Type::Bool, "(" + a.c + op + b.c + ")"};
            } else {
                expect(a, Type::Bool, l);
                expect(b, Type::Bool, l);
                a = {Type::Bool, "(" + a.c + (p == 1 ? "||" : "&&") + b.c + ")"};
            }
        }
        return a;
    }
    pair<string, string> domain(Tokens &t, bool size_allowed) {
        int l = t.l.no;
        auto a = expr(t);
        expect(a, Type::Int, l);
        if (t.at("..<") || t.at("..=")) {
            bool closed = t.take() == "..=";
            auto b = expr(t);
            expect(b, Type::Int, l);
            return {a.c, closed ? runtime.use("closed_end") + "(" + b.c + argl(l) : b.c};
        }
        if (size_allowed)
            return {"0LL", a.c};
        fail(l, "expected range '..<' or '..='");
    }
    void child(int parent, int l) {
        if (pos >= ls.size() || ls[pos].indent <= parent)
            fail(l, "expected indented block");
        ++depth;
        push();
        block(ls[pos].indent);
        pop();
        --depth;
    }
    void block(int indent) {
        while (pos < ls.size() && ls[pos].indent == indent)
            stmt();
        if (pos < ls.size() && ls[pos].indent > indent)
            fail(ls[pos].no, "unexpected indentation");
    }
    void stmt() {
        const Line &ln = ls[pos++];
        Tokens t{ln};
        int l = ln.no;
        string op = t.peek();
        if (t.eat("read")) {
            runtime.use("read");
            vector<string> names;
            do {
                names.push_back(name(t));
            } while (t.eat(","));
            t.need(":");
            t.need("int");
            if (t.eat("[")) {
                if (names.size() != 1)
                    fail(l, "read one array at a time");
                auto [a, b] = domain(t, true);
                t.need("]");
                t.end();
                auto s = declare(names[0], Type::Array, l);
                emit("al::Arr " + s.c + "(" + a + "," + b + ",0," + to_string(l) + ");", l);
                string x = fresh();
                emit("for(auto& " + x + ":" + s.c + ".v) " + x + "=al::read(" + to_string(l) + ");", l);
            } else {
                t.end();
                for (auto &n : names) {
                    auto s = declare(n, Type::Int, l);
                    emit("al::I " + s.c + "=al::read(" + to_string(l) + ");", l);
                }
            }
            return;
        }
        if (t.eat("print")) {
            vector<Expr> a;
            do {
                a.push_back(expr(t));
                if (a.back().t == Type::Array)
                    fail(l, "print array elements using a loop");
            } while (t.eat(","));
            t.end();
            string s = "std::cout";
            for (size_t i = 0; i < a.size(); ++i) {
                if (i)
                    s += "<<' '";
                s += "<<(" + a[i].c + ")";
            }
            emit(s + "<<'\\n';", l);
            return;
        }
        if (t.eat("assert")) {
            // Release still checks the expression's type, but has no dependency
            // on any helper referenced only by this assertion.
            auto saved = runtime;
            auto condition = expr(t);
            expect(condition, Type::Bool, l);
            t.end();
            if (debug)
                emit("if(!(" + condition.c + ")) " + runtime.use("die") + "(" + to_string(l) +
                         ",\"assertion failed\");",
                     l);
            else
                runtime = std::move(saved);
            return;
        }
        if (t.eat("if") || t.eat("while")) {
            auto a = expr(t);
            expect(a, Type::Bool, l);
            t.need(":");
            t.end();
            emit(op + "(" + a.c + "){", l);
            if (op == "while")
                ++loops;
            child(ln.indent, l);
            if (op == "while")
                --loops;
            emit("}");
            if (op == "if" && pos < ls.size() && ls[pos].indent == ln.indent && ls[pos].t[0] == "else") {
                const Line &el = ls[pos++];
                Tokens et{el};
                et.need("else");
                et.need(":");
                et.end();
                emit("else{", el.no);
                child(ln.indent, el.no);
                emit("}");
            }
            return;
        }
        if (t.eat("for") || t.eat("repeat")) {
            string n, a, b;
            if (op == "for") {
                n = name(t);
                t.need("in");
                if (t.eat("indices")) {
                    t.need("(");
                    auto x = expr(t);
                    expect(x, Type::Array, l);
                    t.need(")");
                    a = x.c + ".lo";
                    b = x.c + ".hi";
                } else {
                    auto r = domain(t, false);
                    a = r.first;
                    b = r.second;
                }
            } else {
                auto x = expr(t);
                expect(x, Type::Int, l);
                a = "0LL";
                b = x.c;
            }
            t.need(":");
            t.end();
            runtime.use("I");
            string start = fresh(), last = fresh(), it = fresh();
            emit("{", l);
            ++depth;
            emit("al::I " + start + "=" + a + ", " + last + "=" + b + ";");
            emit("for(al::I " + it + "=" + start + ";" + it + "<" + last + ";++" + it + "){");
            ++loops;
            ++depth;
            push();
            if (!n.empty()) {
                if (scopes.back().count(n))
                    fail(l, "duplicate loop variable");
                scopes.back()[n] = {Type::Int, it, false};
            }
            if (pos >= ls.size() || ls[pos].indent <= ln.indent)
                fail(l, "expected indented block");
            block(ls[pos].indent);
            pop();
            --depth;
            --loops;
            emit("}");
            --depth;
            emit("}");
            return;
        }
        if (t.eat("break") || t.eat("continue")) {
            if (!loops)
                fail(l, op + " outside a loop");
            t.end();
            emit(op + ";", l);
            return;
        }
        if (t.eat("maximize") || t.eat("minimize")) {
            auto a = expr(t);
            t.need(",");
            auto b = expr(t);
            t.end();
            if (!a.place)
                fail(l, "expected mutable target");
            expect(a, Type::Int, l);
            expect(b, Type::Int, l);
            runtime.use("algorithm");
            string ref = fresh();
            emit("{auto& " + ref + "=" + a.c + "; " + ref + "=std::" + (op == "maximize" ? "max" : "min") +
                     "<al::I>(" + ref + "," + b.c + ");}",
                 l);
            return;
        }
        if (ln.t.size() >= 2 && ln.t[1] == ":") {
            string n = name(t);
            t.need(":");
            string ty = t.take();
            if (ty != "int" && ty != "bool")
                fail(l, "expected int or bool");
            if (t.eat("[")) {
                if (ty != "int")
                    fail(l, "only int arrays supported");
                auto [a, b] = domain(t, true);
                t.need("]");
                t.need("=");
                auto val = expr(t);
                expect(val, Type::Int, l);
                t.end();
                auto s = declare(n, Type::Array, l);
                emit("al::Arr " + s.c + "(" + a + "," + b + "," + val.c + "," + to_string(l) + ");", l);
            } else {
                t.need("=");
                auto v = expr(t);
                Type k = ty == "int" ? Type::Int : Type::Bool;
                expect(v, k, l);
                t.end();
                auto s = declare(n, k, l);
                emit(string(k == Type::Int ? "al::I " : "bool ") + s.c + "=" + v.c + ";", l);
            }
            return;
        }
        if (ln.t.size() >= 2 && ln.t[1] == "=" && ident(ln.t[0]) && !lookup(ln.t[0])) {
            string n = name(t);
            t.need("=");
            auto v = expr(t);
            t.end();
            if (v.t == Type::Array)
                fail(l, "array copy not supported");
            auto s = declare(n, v.t, l);
            emit(string(v.t == Type::Int ? "al::I " : "bool ") + s.c + "=" + v.c + ";", l);
            return;
        }
        auto a = expr(t);
        string ass = t.take();
        if (ass != "=" && ass != "+=" && ass != "-=" && ass != "*=" && ass != "/=" && ass != "%=")
            fail(l, "expected assignment");
        if (!a.place || a.t == Type::Array)
            fail(l, "expected mutable scalar target");
        auto b = expr(t);
        expect(b, a.t, l);
        t.end();
        if (ass == "=")
            emit(a.c + "=" + b.c + ";", l);
        else {
            expect(a, Type::Int, l);
            string ref = fresh();
            emit("{auto& " + ref + "=" + a.c + "; " + ref + "=" + arith(ass.substr(0, 1), ref, b.c, l) +
                     ";}",
                 l);
        }
    }
    string compile() {
        if (!ls.empty()) {
            if (ls[0].indent != 0)
                fail(ls[0].no, "top-level statement must not be indented");
            block(0);
            if (pos != ls.size())
                fail(ls[pos].no, "invalid indentation");
        }
        return runtime.prelude(debug) +
               "\nint main(){\n    std::ios::sync_with_stdio(false); std::cin.tie(nullptr);\n" + out.str() +
               "    return 0;\n}\n";
    }
};

namespace fs = std::filesystem;

struct Options {
    string input, output;
    bool check = false;
    bool debug = false;
};

Options parse_options(int argc, char **argv) {
    if (argc < 3)
        throw Error("usage: alc check FILE | alc emit FILE [-o FILE] [--debug|--release]");
    const string cmd = argv[1];
    if (cmd != "check" && cmd != "emit")
        throw Error("unknown command: " + cmd);
    Options options{argv[2], "", cmd == "check", false};
    for (int i = 3; i < argc; ++i) {
        const string arg = argv[i];
        if (arg == "--debug")
            options.debug = true;
        else if (arg == "--release")
            options.debug = false;
        else if (arg == "-o" && i + 1 < argc) {
            if (options.check)
                throw Error("check does not accept -o");
            options.output = argv[++i];
            if (options.output.empty())
                throw Error("empty output path");
        } else
            throw Error("unknown option: " + arg);
    }
    return options;
}

void write_cpp(const Options &options, const string &code) {
    if (options.output.empty()) {
        cout << code << flush;
        if (!cout)
            throw Error("write failed: stdout");
        return;
    }
    // Check file identity before opening anything for writing. A normalized
    // path alone cannot distinguish a separate file from a second hard link.
    const fs::path dest(options.output);
    if (fs::exists(dest) && fs::equivalent(options.input, dest))
        throw Error("input and output paths must differ");
    ofstream file(dest);
    if (!file)
        throw Error("cannot write " + options.output);
    file << code;
    file.close();
    if (!file)
        throw Error("write failed: " + options.output);
}

int main(int argc, char **argv) {
    try {
        if (argc == 2 && string(argv[1]) == "--version") {
            cout << "alc " << backend::version << "\n";
            return 0;
        }
        const auto options = parse_options(argc, argv);
        ifstream input(options.input);
        if (!input)
            throw Error("cannot open " + options.input);
        Compiler compiler(lex(input), options.debug);
        if (input.bad() || !input.eof())
            throw Error("read failed: " + options.input);
        auto cpp = compiler.compile();
        if (!options.check)
            write_cpp(options, cpp);
        return 0;
    } catch (const exception &e) {
        cerr << e.what() << '\n';
        return 1;
    }
}
