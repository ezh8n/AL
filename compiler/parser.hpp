#pragma once
#include "source.hpp"
#include <algorithm>
#include <set>

namespace ast {
using std::string;
using std::vector;

enum class Form { Number, Boolean, Name, Group, Unary, Binary, Index, Apply };
struct Expr {
    Form form;
    Token token;
    vector<Expr> args{};
};
enum class Kind { Read, Decl, Print, Assert, If, While, For, Repeat, Break, Continue, Store, Return };
enum class Shape { None, Size, Closed, HalfOpen, Indices };
struct Stmt {
    Kind kind;
    Token head;
    vector<Token> names{};
    string type{};
    Shape shape = Shape::None;
    vector<Expr> args{};
    vector<Stmt> body{}, other{};
};
using Block = vector<Stmt>;
struct Param {
    Token name, type;
};
struct Function {
    Token name;
    vector<Param> params;
    Token result;
    Block body;
};
struct Program {
    vector<Function> functions;
    Block main;
};

inline bool reserved(const string &name) {
    static const std::set<string> words = {"read",  "print", "int",      "bool",     "if",       "else",
                                           "for",   "in",    "while",    "repeat",   "assert",   "true",
                                           "false", "break", "continue", "maximize", "minimize", "indices",
                                           "sum",   "min",   "max",      "len",      "lo",       "end",
                                           "abs",   "gcd",   "and",      "or",       "not"};
    return words.contains(name);
}

inline Token name(Tokens &t) {
    auto n = t.next();
    if (n.kind != TokenKind::Name || reserved(n.text))
        fail(n.span, "expected a variable name, got '" + n.text + "'");
    return n;
}

inline int prec(const string &op) {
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

class Parser {
    const vector<Line> &lines;
    std::size_t pos = 0;
    Expr primary(Tokens &t) {
        Token tok = t.next();
        const auto &x = tok.text;
        Expr e{Form::Name, tok};
        if (x == "(") {
            e.form = Form::Group;
            e.args.push_back(expr(t));
            t.need(")");
        } else if (x == "true" || x == "false")
            e.form = Form::Boolean;
        else if (tok.kind == TokenKind::Decimal)
            e.form = Form::Number;
        else if (tok.kind == TokenKind::Name) {
            if (t.eat("(")) {
                e.form = Form::Apply;
                if (!t.eat(")")) {
                    do {
                        e.args.push_back(expr(t));
                    } while (t.eat(","));
                    t.need(")");
                }
            }
        } else
            fail(tok.span, "expected expression, got '" + x + "'");
        while (t.at("[")) {
            Expr index{Form::Index, t.next()};
            index.args.push_back(std::move(e));
            index.args.push_back(expr(t));
            t.need("]");
            e = std::move(index);
        }
        return e;
    }
    Expr unary(Tokens &t) {
        if (t.at("-") || t.at("+") || t.at("!") || t.at("not")) {
            Expr e{Form::Unary, t.next()};
            e.args.push_back(unary(t));
            return e;
        }
        return primary(t);
    }
    Expr expr(Tokens &t, int minp = 1) {
        auto a = unary(t);
        while (prec(t.peek()) >= minp) {
            int p = prec(t.peek());
            Expr e{Form::Binary, t.next()};
            e.args.push_back(std::move(a));
            e.args.push_back(expr(t, p + 1));
            a = std::move(e);
        }
        return a;
    }
    void domain(Tokens &t, Stmt &s, bool sizeAllowed) {
        s.args.push_back(expr(t));
        if (t.at("..<") || t.at("..=")) {
            s.shape = t.take() == "..<" ? Shape::HalfOpen : Shape::Closed;
            s.args.push_back(expr(t));
        } else if (sizeAllowed)
            s.shape = Shape::Size;
        else
            fail(t.here().span, "expected range '..<' or '..='");
    }
    Block child(Tokens &t) {
        t.need(":");
        t.end();
        if (pos == lines.size() || lines[pos].indent <= t.l.indent)
            fail(t.l.eol.span, "expected indented block");
        return block(lines[pos].indent);
    }
    Block block(int indent) {
        Block result;
        while (pos < lines.size() && lines[pos].indent == indent)
            result.push_back(statement());
        if (pos < lines.size() && lines[pos].indent > indent)
            fail(lines[pos].t.front().span, "unexpected indentation");
        return result;
    }
    static Token scalarType(Tokens &t) {
        auto ty = t.next();
        if (ty.text != "int" && ty.text != "bool")
            fail(ty.span, "expected int or bool");
        return ty;
    }
    Function function() {
        Tokens t{lines[pos++]};
        t.need("fn");
        Function f;
        f.name = name(t);
        t.need("(");
        if (!t.eat(")")) {
            do {
                auto param = name(t);
                t.need(":");
                f.params.push_back({param, scalarType(t)});
            } while (t.eat(","));
            t.need(")");
        }
        t.need("->");
        f.result = scalarType(t);
        f.body = child(t);
        return f;
    }
    static bool startsFunction(const Tokens &t) {
        return t.at("fn") && t.here(1).kind == TokenKind::Name;
    }
    static bool startsReturn(const Tokens &t) {
        if (!t.at("return"))
            return false;
        const auto &op = t.here(1).text;
        return op != ":" && op != "[" && op != "=" && op != "+=" && op != "-=" && op != "*=" &&
               op != "/=" && op != "%=";
    }
    Stmt statement() {
        const auto &line = lines[pos++];
        Tokens t{line};
        Stmt s{Kind::Store, t.here()};
        const auto op = t.peek();
        if (startsFunction(t))
            fail(s.head.span, "functions must be top-level");
        if (startsReturn(t)) {
            t.need("return");
            s.kind = Kind::Return;
            s.args.push_back(expr(t));
        } else if (t.eat("read")) {
            s.kind = Kind::Read;
            do {
                s.names.push_back(name(t));
            } while (t.eat(","));
            t.need(":");
            t.need("int");
            if (t.eat("[")) {
                if (s.names.size() != 1)
                    fail(s.names[1].span, "read one array at a time");
                domain(t, s, true);
                t.need("]");
            }
        } else if (t.eat("print")) {
            s.kind = Kind::Print;
            do {
                s.args.push_back(expr(t));
            } while (t.eat(","));
        } else if (t.eat("assert")) {
            s.kind = Kind::Assert;
            s.args.push_back(expr(t));
        } else if (t.eat("if") || t.eat("while")) {
            s.kind = op == "if" ? Kind::If : Kind::While;
            s.args.push_back(expr(t));
            s.body = child(t);
            if (s.kind == Kind::If && pos < lines.size() && lines[pos].indent == line.indent &&
                lines[pos].t.front().text == "else") {
                Tokens branch{lines[pos++]};
                branch.need("else");
                s.other = child(branch);
            }
        } else if (t.eat("for")) {
            s.kind = Kind::For;
            s.names.push_back(name(t));
            t.need("in");
            if (t.eat("indices")) {
                t.need("(");
                s.shape = Shape::Indices;
                s.args.push_back(expr(t));
                t.need(")");
            } else
                domain(t, s, false);
            s.body = child(t);
        } else if (t.eat("repeat")) {
            s.kind = Kind::Repeat;
            s.args.push_back(expr(t));
            s.body = child(t);
        } else if (t.eat("break") || t.eat("continue")) {
            s.kind = op == "break" ? Kind::Break : Kind::Continue;
        } else if (t.eat("maximize") || t.eat("minimize")) {
            s.args.push_back(expr(t));
            t.need(",");
            s.args.push_back(expr(t));
        } else if (t.here(1).text == ":") {
            s.kind = Kind::Decl;
            s.names.push_back(name(t));
            t.need(":");
            auto ty = t.next();
            s.type = ty.text;
            if (s.type != "int" && s.type != "bool")
                fail(ty.span, "expected int or bool");
            if (t.eat("[")) {
                if (s.type != "int")
                    fail(ty.span, "only int arrays supported");
                domain(t, s, true);
                t.need("]");
            }
            t.need("=");
            s.args.push_back(expr(t));
        } else {
            s.args.push_back(expr(t));
            s.head = t.next();
            const auto &ass = s.head.text;
            if (ass != "=" && ass != "+=" && ass != "-=" && ass != "*=" && ass != "/=" && ass != "%=")
                fail(s.head.span, "expected assignment");
            s.args.push_back(expr(t));
        }
        t.end();
        return s;
    }

  public:
    explicit Parser(const vector<Line> &source) : lines(source) {}
    Program parse() {
        if (!lines.empty() && lines.front().indent)
            fail(lines.front().t.front().span, "top-level statement must not be indented");
        Program result;
        while (pos < lines.size()) {
            if (lines[pos].indent)
                fail(lines[pos].t.front().span, "unexpected indentation");
            if (startsFunction(Tokens{lines[pos]}))
                result.functions.push_back(function());
            else
                result.main.push_back(statement());
        }
        return result;
    }
};
} // namespace ast
