#pragma once
#include "source.hpp"
#include "type_syntax.hpp"
#include <algorithm>
#include <set>
#include <optional>
namespace ast {
using std::string;
using std::vector;

enum class Form { Number, Boolean, Text, Name, Group, Unary, Binary, Index, Apply, Field, Aggregate, Chain, Lambda, Capture, BorrowCapture, MoveCapture };
struct Expr {
    Form form;
    Token token;
    vector<Expr> args{};
    vector<Token> special{};
    vector<Token> captures{}; // binder/type pairs, initializer expressions precede the body
};
struct Axis {
    Expr lo, hi;
    bool closed;
    Span span;
};
struct Input {
    Token name;
    vector<Axis> axes{};
    std::optional<Axis> values{};
};
struct Problem {
    Token start;
    vector<Input> fields{};
    struct Budget {
        Token name, value, unit;
    };
    vector<Budget> budgets{};
};
enum class Kind {
    DP,
    Domain,
    Read,
    Decl,
    Print,
    Assert,
    Contract,
    Trace,
    If,
    While,
    For,
    Repeat,
    Break,
    Continue,
    Store,
    Structure,
    Effect,
    Scope,
    Parallel,
    Return
};
enum class Shape { None, Size, Closed, HalfOpen, Indices };
struct Stmt {
    Kind kind;
    Token head;
    vector<Token> names{};
    string type{};
    Shape shape = Shape::None;
    vector<Expr> args{};
    vector<Stmt> body{}, other{};
    vector<Shape> dimensions{};
    std::optional<Token> merge{};
    std::optional<Expr> identity{};
    string strategy = "reference", reduction{};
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
    bool external = false;
    vector<Token> generic{};
    vector<string> constraints{};
    bool generator=false;
};
struct Record {
    Token name;
    vector<Token> fields{};
    vector<Token> types{}, generic{};
    bool choice=false;
    vector<string> constraints{};
};
struct Trait { Token name,param; vector<Function> methods; };
struct Implementation { Token name,type; std::map<string,Token> methods; };
struct Program {
    vector<Function> functions;
    Block main;
    std::optional<Problem> problem{};
    vector<Record> records{};
    vector<Trait> traits{};
    vector<Implementation> impls{};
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
    bool generatorBody=false;
    // Metadata order is value binder, source kind, optional logical index.
    void aggregate(Tokens &t, Expr &e, Expr projection) {
        e.form = Form::Aggregate;
        std::optional<Token> position;
        if (t.eat("(")) {
            position = name(t);
            t.need(",");
        }
        e.special.push_back(name(t));
        if (position) t.need(")");
        t.need("in");
        Token source = t.here();
        if (t.eat("indices")) {
            t.need("(");
            e.args.push_back(expr(t));
            t.need(")");
        } else {
            e.args.push_back(expr(t));
            if (t.at("..<") || t.at("..=")) {
                source = t.next();
                e.args.push_back(expr(t));
            } else
                source.text = "elements";
        }
        e.special.push_back(source);
        if (position) e.special.push_back(*position);
        if (t.eat("where"))
            e.args.push_back(expr(t));
        else
            e.args.push_back({Form::Boolean, {"true", e.token.span, TokenKind::Name}});
        e.args.push_back(std::move(projection));
        t.need(")");
    }
  public:
    static Token argumentType(const Expr &e) {
        if (e.form == Form::Name || e.form == Form::Number) return e.token;
        if (e.form==Form::Unary && e.token.text=="-" && e.args[0].form==Form::Number)
            return {"-"+e.args[0].token.text,e.token.span,TokenKind::Decimal};
        if (e.form != Form::Index || e.args.front().form != Form::Name)
            fail(e.token.span,"expected a type or function name");
        auto ty = e.args.front().token;
        vector<string> args;
        for (std::size_t i=1; i<e.args.size(); ++i)
            args.push_back(argumentType(e.args[i]).text);
        ty.text = type_syntax::join(ty.text,args);
        return ty;
    }
  private:
    static void parameters(Tokens &t, vector<Token> &params, vector<string> &bounds, bool values=false) {
        if (!t.eat("<")) return;
        std::set<string> seen;
        do {
            bool constant = values && t.at("const") && t.here(1).kind==TokenKind::Name;
            if (constant) t.next();
            auto param = name(t);
            if (!seen.insert(param.text).second) fail(param.span,"duplicate generic parameter");
            params.push_back(param);
            string bound;
            if (constant) {
                t.need(":");
                t.need("int");
                bound="const int";
            } else if (t.eat(":")) {
                std::set<string> rules;
                do {
                    auto rule = t.next();
                    if (rule.kind!=TokenKind::Name)
                        fail(rule.span,"expected generic constraint");
                    if (!rules.insert(rule.text).second)
                        fail(rule.span,"duplicate generic constraint '"+rule.text+"'");
                    if (!bound.empty()) bound+="+";
                    bound+=rule.text;
                } while (t.eat("+"));
            }
            bounds.push_back(bound);
        } while (t.eat(","));
        t.need(">");
    }
    Expr primary(Tokens &t) {
        Token tok = t.next();
        const auto &x = tok.text;
        Expr e{Form::Name, tok};
        const bool captured=x=="lambda" && t.at("[") &&
            (t.here(2).text==":" || ((t.here(1).text=="ref" || t.here(1).text=="move") && t.here(3).text==":"));
        if (captured || (x=="lambda" && t.at("(") &&
            (t.here(2).text==":" || (t.here(1).text==")" && t.here(2).text=="->")))) {
            e.form=Form::Lambda;
            if (captured) {
                t.need("[");
                std::set<string> seen;
                do {
                    auto mode=Form::Capture;
                    if (t.here(1).kind==TokenKind::Name && (t.at("ref") || t.at("move")))
                        mode=t.next().text=="ref" ? Form::BorrowCapture : Form::MoveCapture;
                    auto field=name(t);
                    if (!seen.insert(field.text).second) fail(field.span,"duplicate capture");
                    t.need(":");
                    e.captures.push_back(field);
                    e.captures.push_back(type_syntax::parse(t));
                    auto init=t.eat("=") ? expr(t) : Expr{Form::Name,field};
                    if (mode!=Form::Capture) {
                        if (init.form!=Form::Name) fail(init.token.span,"ref and move capture require a named variable");
                        init={mode,field,{std::move(init)}};
                    }
                    e.args.push_back(std::move(init));
                } while (t.eat(","));
                t.need("]");
            }
            t.need("(");
            if (!t.eat(")")) {
                do {
                    e.special.push_back(name(t));
                    t.need(":");
                    e.special.push_back(type_syntax::parameter(t,false));
                } while (t.eat(","));
                t.need(")");
            }
            t.need("->");
            e.special.push_back(type_syntax::parse(t));
            t.need(":");
            e.args.push_back(expr(t));
        } else if (x == "(") {
            e.form = Form::Group;
            e.args.push_back(expr(t));
            t.need(")");
        } else if (x == "true" || x == "false")
            e.form = Form::Boolean;
        else if (tok.kind == TokenKind::Text)
            e.form = Form::Text;
        else if (tok.kind == TokenKind::Decimal)
            e.form = Form::Number;
        else if (tok.kind == TokenKind::Name) {
            if (t.at(":") && t.here(1).text==":") {
                t.next(); t.next();
                e.token.text+="::"+name(t).text;
                if (!t.at("(")) fail(tok.span,"trait member must be called");
            }
            if (t.eat("(")) {
                e.form = Form::Apply;
                if ((x == "count" || x == "any" || x == "all") &&
                    (t.here(1).text == "in" || (t.at("(") && t.here(2).text == "," &&
                                                t.here(4).text == ")" && t.here(5).text == "in"))) {
                    aggregate(t, e, {Form::Number, {"1", tok.span, TokenKind::Decimal}});
                } else if (!t.eat(")")) {
                    auto first = expr(t);
                    if ((x == "sum" || x == "product" || x == "min" || x == "max" ||
                         x == "collect" || x == "distinct") && t.eat("for"))
                        aggregate(t, e, std::move(first));
                    else {
                        e.args.push_back(std::move(first));
                        while (t.eat(",")) e.args.push_back(expr(t));
                        t.need(")");
                    }
                }
            }
        } else
            fail(tok.span, "expected expression, got '" + x + "'");
        while (t.at("[") || t.at(".")) {
            if (t.eat(".")) {
                auto method=t.here();
                // Calls use the receiver as their first ordinary argument.
                bool invoke=method.kind==TokenKind::Name && t.here(1).text=="(";
                Expr field{invoke ? Form::Apply : Form::Field, invoke ? t.next() : name(t)};
                field.args.push_back(std::move(e));
                if (invoke) {
                    t.need("(");
                    if (!t.eat(")")) {
                        do { field.args.push_back(expr(t)); } while (t.eat(","));
                        t.need(")");
                    }
                }
                e = std::move(field);
                continue;
            }
            Expr index{Form::Index, t.next()};
            index.args.push_back(std::move(e));
            do {
                index.args.push_back(expr(t));
            } while (t.eat(","));
            t.need("]");
            if (t.eat("(")) {
                const auto form=index.args[0].form;
                if (form!=Form::Name && form!=Form::Field)
                    fail(index.token.span,"expected a generic function name");
                e = Expr{Form::Apply,index.args[0].token};
                if (form==Form::Field) e.args.push_back(std::move(index.args[0].args.front()));
                for (size_t i=1; i<index.args.size(); ++i)
                    e.special.push_back(argumentType(index.args[i]));
                if (!t.eat(")")) {
                    do { e.args.push_back(expr(t)); } while (t.eat(","));
                    t.need(")");
                }
            } else e = std::move(index);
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
            if (t.at(">") && t.here(1).text==">") break;
            int p = prec(t.peek());
            if (p == 4 && (a.form == Form::Chain ||
                           (a.form == Form::Binary && prec(a.token.text) == 4))) {
                if (a.form != Form::Chain) {
                    a.form = Form::Chain;
                    a.special.push_back(a.token);
                }
                a.special.push_back(t.next());
                a.args.push_back(expr(t, p+1));
                continue;
            }
            Expr e{Form::Binary, t.next()};
            e.args.push_back(std::move(a));
            e.args.push_back(expr(t, p + 1));
            a = std::move(e);
        }
        if (minp==1) {
            while (t.at("|>") || (t.at(">") && t.here(1).text==">")) {
                Token op=t.next();
                if (op.text==">") {
                    t.need(">");
                    op.text=">>";
                    Expr pair{Form::Binary,op};
                    pair.args.push_back(std::move(a));
                    pair.args.push_back(primary(t));
                    a=std::move(pair);
                } else {
                    auto stage=primary(t);
                    if (stage.form==Form::Name) stage.form=Form::Apply;
                    if (stage.form!=Form::Apply)
                        fail(stage.token.span,"pipeline stage requires a function name or call");
                    stage.args.insert(stage.args.begin(),std::move(a));
                    a=std::move(stage);
                }
            }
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
    void dimensions(Tokens &t, Stmt &s) {
        do {
            domain(t, s, true);
            s.dimensions.push_back(s.shape);
        } while (t.eat(","));
        s.shape = s.dimensions.front();
    }
    Axis axis(Tokens &t, bool size) {
        auto first = expr(t);
        if (t.at("..=") || t.at("..<")) {
            auto op = t.next();
            return {std::move(first), expr(t), op.text == "..=", op.span};
        }
        if (!size)
            fail(t.here().span, "expected constraint range");
        auto at = first.token.span;
        return {{Form::Number, {"0", at, TokenKind::Decimal}}, std::move(first), false, at};
    }
    Problem problemBlock() {
        Tokens header{lines[pos++]};
        Problem result{header.next()};
        header.need(":");
        header.end();
        if (pos == lines.size() || !lines[pos].indent)
            fail(header.l.eol.span, "expected problem fields");
        int indent = lines[pos].indent;
        while (pos < lines.size() && lines[pos].indent) {
            Tokens t{lines[pos++]};
            if (t.l.indent != indent)
                fail(t.here().span, "unexpected indentation in problem");
            if (t.at("each") && t.here(1).text == "(") {
                t.next();
                t.need("(");
                auto n = name(t);
                t.need(")");
                t.need("in");
                auto f = std::find_if(result.fields.begin(), result.fields.end(),
                                      [&](auto &v) { return n.text == v.name.text; });
                if (f == result.fields.end() || f->axes.empty())
                    fail(n.span, "each requires a preceding array field");
                if (f->values)
                    fail(n.span, "duplicate element constraint");
                f->values = axis(t, false);
            } else if ((t.at("time") || t.at("memory")) && t.here(1).text == "=") {
                auto key = t.next();
                t.need("=");
                auto value = t.next();
                if (value.kind != TokenKind::Decimal)
                    fail(value.span, "expected positive budget");
                result.budgets.push_back({key, value, t.next()});
            } else {
                Input field{name(t)};
                t.need(":");
                t.need("int");
                if (t.eat("[")) {
                    do {
                        field.axes.push_back(axis(t, true));
                    } while (t.eat(","));
                    t.need("]");
                } else {
                    t.need("in");
                    field.values = axis(t, false);
                }
                result.fields.push_back(std::move(field));
            }
            t.end();
        }
        if (result.fields.empty())
            fail(result.start.span, "problem needs at least one input field");
        return result;
    }
    static bool startsProblem(const Tokens &t) {
        return t.at("problem") && t.here(1).text == ":" && t.here(2).kind == TokenKind::Eol;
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
#include "choice_parser.hpp"
    Trait trait() {
        Tokens head{lines[pos++]};
        head.need("trait");
        auto key=name(head);
        head.need("<");
        auto param=name(head);
        head.need(">");
        head.need(":");
        head.end();
        Trait result{key,param,{}};
        if (pos==lines.size() || !lines[pos].indent) fail(key.span,"expected trait methods");
        auto indent=lines[pos].indent;
        std::set<string> seen;
        while (pos<lines.size() && lines[pos].indent==indent) {
            Tokens t{lines[pos++]};
            t.need("fn");
            Function fn;
            fn.name=name(t);
            if (!seen.insert(fn.name.text).second) fail(fn.name.span,"duplicate trait method");
            std::set<string> used;
            t.need("(");
            if (!t.eat(")")) {
                do {
                    auto n=name(t);
                    if (!used.insert(n.text).second) fail(n.span,"duplicate trait parameter");
                    t.need(":");
                    fn.params.push_back({n,type_syntax::parameter(t,false)});
                } while (t.eat(","));
                t.need(")");
            }
            t.need("->");
            fn.result=type_syntax::parse(t);
            t.end();
            result.methods.push_back(std::move(fn));
        }
        return result;
    }
    Implementation implementation() {
        Tokens head{lines[pos++]};
        head.need("impl");
        auto key=name(head);
        head.need("<");
        auto type=type_syntax::parse(head);
        head.need(">");
        head.need(":");
        head.end();
        Implementation result{key,type,{}};
        if (pos==lines.size() || !lines[pos].indent) fail(key.span,"expected trait bindings");
        auto indent=lines[pos].indent;
        while (pos<lines.size() && lines[pos].indent==indent) {
            Tokens t{lines[pos++]};
            auto method=name(t);
            t.need("=");
            auto target=name(t);
            t.end();
            if (!result.methods.emplace(method.text,target).second) fail(method.span,"duplicate method binding");
        }
        return result;
    }
    Record record() {
        Tokens t{lines[pos++]};
        t.need("struct");
        Record result{name(t)};
        parameters(t,result.generic,result.constraints,true);
        t.need(":");
        t.end();
        if (pos == lines.size() || !lines[pos].indent)
            fail(result.name.span, "expected fields");
        int indent = lines[pos].indent;
        std::set<string> seen;
        while (pos < lines.size() && lines[pos].indent == indent) {
            Tokens field{lines[pos++]};
            auto f = name(field);
            if (!seen.insert(f.text).second) fail(f.span,"duplicate field");
            if (seen.size() > 127) fail(f.span,"too many fields");
            field.need(":");
            result.types.push_back(type_syntax::parse(field));
            field.end();
            result.fields.push_back(f);
        }
        return result;
    }
    static Token scalarType(Tokens &t, bool external) {
        auto ty = external ? t.next() : type_syntax::parse(t);
        if (ty.kind != TokenKind::Name || (external && ty.text != "int" && ty.text != "bool"))
            fail(ty.span, "expected int or bool");
        return ty;
    }
    Function function(bool external = false) {
        Tokens t{lines[pos++]};
        if (external) {
            t.need("extern");
            t.need("cpp");
        }
        t.need("fn");
        Function f;
        f.external = external;
        f.name = name(t);
        if (!external) parameters(t,f.generic,f.constraints,true);
        t.need("(");
        if (!t.eat(")")) {
            do {
                auto param = name(t);
                t.need(":");
                if (!external) {
                    f.params.push_back({param,type_syntax::parameter(t)});
                    continue;
                }
                bool mut = t.eat("mut");
                auto type = scalarType(t, true);
                if (t.eat("[")) {
                    if (type.text != "int")
                        fail(type.span, "only int views supported");
                    t.need("]");
                    type.text = mut ? "mut int[]" : "int[]";
                } else if (mut)
                    fail(type.span, "mut requires int[]");
                f.params.push_back({param, type});
            } while (t.eat(","));
            t.need(")");
        }
        t.need("->");
        f.result = !external && t.at("fn") && t.here(1).text=="(" ?
            type_syntax::parameter(t) : t.at("void") ? t.next() : scalarType(t, external);
        if (external)
            t.end();
        else {
            generatorBody=f.result.text.starts_with("Generator<") &&
                std::none_of(lines.begin(),lines.end(),[](const Line &line) {
                    return !line.indent && line.t.size()>=2 && (line.t[0].text=="struct" ||
                           line.t[0].text=="enum") && line.t[1].text=="Generator";
                });
            f.generator=generatorBody;
            f.body = child(t);
            generatorBody=false;
        }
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
    void recurrence(Tokens &t, Stmt &s) {
        t.need("dp");
        s.kind = Kind::DP;
        s.names.push_back(t.at("[") ? s.head : name(t));
        t.need("[");
        s.names.push_back(name(t));
        const bool interval = t.eat(",");
        if (interval) s.names.push_back(name(t));
        t.need(":");
        if (interval) {
            t.need("interval");
            t.need("(");
            s.args.push_back(expr(t));
            t.need(")");
            s.type = "interval";
        } else if (t.eat("indices")) {
            t.need("(");
            s.args.push_back(expr(t));
            t.need(")");
            s.shape = Shape::Indices;
        } else
            domain(t, s, true);
        if (interval || (s.shape == Shape::Size && t.eat("via"))) {
            if (!interval && t.eat("subsets")) s.type = "subsets";
            else if (!interval) {
                if (!t.at("dag") && !t.at("tree"))
                    fail(t.here().span, "expected dag, tree or subsets after via");
                s.type = t.take();
                t.need("(");
                s.args.push_back(expr(t));
                t.need(",");
                s.args.push_back(expr(t));
                t.need(")");
            }
            t.need("]");
            t.need("=");
            s.args.push_back(expr(t));
            t.need("then");
            if (!t.at("max") && !t.at("min") && !t.at("sum"))
                fail(t.here().span, "expected max, min or sum reduction");
            s.reduction = t.take();
            t.need("(");
            s.args.push_back(expr(t));
            t.need("where");
            s.names.push_back(name(t));
            if (!interval && s.type != "subsets") {
                t.need("via");
                s.names.push_back(name(t));
            }
            t.need(")");
        } else if (s.shape == Shape::Size && t.at("]")) {
            // Two ordered seeds, then an expression over the previous two states.
            t.need("]");
            t.need("=");
            s.type = "series";
            s.args.push_back(expr(t));
            t.need(",");
            s.args.push_back(expr(t));
            t.need("then");
            s.args.push_back(expr(t));
        } else if (s.shape == Shape::Size) {
            t.need(",");
            s.names.push_back(name(t));
            t.need(":");
            s.args.push_back(expr(t));
            t.need("]");
            t.need("=");
            s.type = "rows";
            s.args.push_back(expr(t));
            t.need("then");
            s.args.push_back(expr(t));
        } else {
            t.need("]");
            t.need("=");
            if (!t.at("max") && !t.at("min"))
                fail(t.here().span, "expected max or min reduction");
            s.type = t.take();
            t.need("(");
            s.args.push_back(expr(t));
            t.need("where");
            s.names.push_back(name(t));
            t.need("in");
            s.args.push_back(expr(t));
            t.need("..<");
            s.args.push_back(expr(t, 3));
            t.need("and");
            s.args.push_back(expr(t));
            t.need("default");
            s.args.push_back(expr(t));
            t.need(")");
            if (t.eat("choice"))
                s.names.push_back(name(t));
        }
        if (t.eat("using")) {
            auto method = t.next();
            s.strategy = method.text;
            if (s.strategy != "reference" && s.strategy != "tails" &&
                s.strategy != "rolling" && s.strategy != "auto" &&
                s.strategy != "descending" && s.strategy != "in_place" && s.strategy != "matrix_power" &&
                s.strategy != "topological" && s.strategy != "packed" && s.strategy != "set_bits")
                fail(method.span, "unknown DP strategy '" + s.strategy + "'");
        }
    }
    Stmt statement() {
        const auto &line = lines[pos++];
        Tokens t{line};
        Stmt s{Kind::Store, t.here()};
        const auto op = t.peek();
        if (startsProblem(t))
            fail(t.here().span, "problem must appear once at file start");
        if (startsFunction(t))
            fail(s.head.span, "functions must be top-level");
        if (t.at("match") && t.here(1).kind==TokenKind::Name && line.t.back().text==":")
            return match(t);
        if (t.at("with") && t.here(1).kind == TokenKind::Name) {
            s.kind = Kind::Scope;
            t.next();
            if (t.at("rollback") && t.here(1).text=="(") {
                t.next(); t.need("(");
                s.args.push_back(expr(t));
                s.head.text = "rollback";
                if (t.eat(",")) {
                    if (s.args[0].form!=Form::Name) fail(s.head.span,"rollback needs a named state");
                    auto save=name(t);
                    t.need(",");
                    s.merge=name(t);
                    s.args.push_back({Form::Apply,save,{s.args[0]}});
                    s.head.text="custom_rollback";
                }
                t.need(")");
            } else {
                s.args.push_back(expr(t));
                t.need("=");
                s.args.push_back(expr(t));
            }
            s.body=child(t);
        } else if (t.at("dp") && (t.here(1).kind == TokenKind::Name ||
                           (t.here(1).text == "[" && t.here(3).text == ":"))) {
            recurrence(t, s);
        } else if (t.at("domain") && t.here(1).kind == TokenKind::Name) {
            t.next();
            s.kind = Kind::Domain;
            s.names.push_back(name(t));
            t.need("=");
            domain(t, s, false);
        } else if (t.at("yield") && (generatorBody || t.here(1).text!="(") &&
                   t.here(1).text!="," && t.here(1).text!=":" && t.here(1).text!="[" &&
                   !t.here(1).text.ends_with("=") && t.here(1).text!=".") {
            t.next();
            s.kind=Kind::Effect;
            s.type="$yield";
            s.args.push_back(expr(t));
        } else if (startsReturn(t)) {
            t.need("return");
            s.kind = Kind::Return;
            s.args.push_back(expr(t));
        } else if (t.eat("read")) {
            s.kind = Kind::Read;
            do {
                s.names.push_back(name(t));
            } while (t.eat(","));
            t.need(":");
            if (t.at("string") || t.at("line") || numeric_type::find(t.here().text))
                s.type = t.take();
            else
                t.need("int");
            if (s.type != "line" && t.eat("[")) {
                if (s.names.size() != 1)
                    fail(s.names[1].span, "read one array at a time");
                dimensions(t, s);
                t.need("]");
            }
        } else if (t.at("print") || (t.at("write") && t.here(1).text != "=" &&
                                            t.here(1).text != ":" && t.here(1).text != "(") ||
                   ((t.at("query") || t.at("answer")) &&
                                     (t.here(1).text == "cf1167b" || t.here(1).text == "sphinx"))) {
            t.next();
            if (op != "print" && op != "write")
                s.head.text += " " + t.next().text;
            s.kind = Kind::Print;
            do {
                s.args.push_back(expr(t));
            } while (t.eat(","));
        } else if (t.here(1).kind == TokenKind::Name &&
                   (op == "contract" || op == "assume" || op == "invariant" || op == "decreases" || op == "ensures" ||
                    op == "monoid" || op == "sorted" || op == "monotone" || op == "nonnegative" ||
                    op == "topological" || op == "observe" || op == "track")) {
            t.next();
            s.kind = op == "observe" || op == "track" ? Kind::Trace : Kind::Contract;
            s.names.push_back(name(t));
            t.need(",");
            if (op == "monoid") {
                s.merge = name(t);
                t.need(",");
            }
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
            } else if (t.here().kind == TokenKind::Name && t.here(1).text == ":") {
                s.shape = Shape::Size;
                s.args.push_back(expr(t));
            } else {
                domain(t,s,true);
                if (s.shape==Shape::Size) {
                    if (s.args[0].form!=Form::Apply)
                        fail(t.here().span,"expected range '..<' or '..='");
                    s.type="$iterate";
                    s.body=child(t);
                    return s;
                }
            }
            s.strategy = "auto";
            if (t.eat("strategy")) {
                auto mode = t.next();
                if (mode.text != "auto" && mode.text != "reference" && mode.text != "prefix")
                    fail(mode.span, "expected reference, prefix or auto");
                s.strategy = mode.text;
            }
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
            if (t.at("fn") && t.here(1).text=="(") {
                s.type=type_syntax::parameter(t).text;
                t.need("=");
                if (t.here(1).text=="=>") {
                    auto types=type_syntax::parts(s.type);
                    if (types.size()!=2) fail(t.here().span,"arrow lambda requires one parameter");
                    auto p=name(t);
                    t.need("=>");
                    Expr body{Form::Lambda,p};
                    body.special={p,{types[0],p.span,TokenKind::Name},{types[1],p.span,TokenKind::Name}};
                    body.args.push_back(expr(t));
                    s.args.push_back(std::move(body));
                } else s.args.push_back(expr(t));
                t.end();
                return s;
            }
            auto ty = type_syntax::parse(t);
            s.type = ty.text;
            if (t.here().kind == TokenKind::Eol &&
                (s.type.find('<') != string::npos || s.type == "Bitset")) {
                s.args.push_back({Form::Apply,ty});
                return s;
            }
            if (s.type == "dsu" || s.type == "fenwick" || s.type == "segtree") {
                s.kind = Kind::Structure;
                t.need("[");
                domain(t, s, true);
                s.dimensions.push_back(s.shape);
                t.need("]");
                if (s.type == "segtree" && t.eat("using")) {
                    s.merge = name(t);
                    t.need(",");
                    s.identity = expr(t);
                }
                if (s.type != "dsu" && t.eat("="))
                    s.args.push_back(expr(t));
                t.end();
                return s;
            }
            if (ty.kind != TokenKind::Name)
                fail(ty.span, "expected int or bool");
            if (t.eat("[")) {
                if (s.type == "bool")
                    fail(ty.span, "only int arrays supported");
                dimensions(t, s);
                t.need("]");
            }
            t.need("=");
            s.args.push_back(expr(t));
        } else {
            s.args.push_back(expr(t));
            if (s.args.front().form == Form::Apply && t.here().kind == TokenKind::Eol) {
                s.kind = Kind::Effect;
                return s;
            }
            if (t.at(",")) {
                s.kind = Kind::Parallel;
                while (t.eat(",")) s.args.push_back(expr(t));
                size_t n=s.args.size();
                t.need("=");
                do { s.args.push_back(expr(t)); } while (t.eat(","));
                if (s.args.size()!=2*n) fail(s.head.span,"parallel assignment arity mismatch");
                t.end();
                return s;
            }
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
        // A foreign declaration consumes no input. Allow a block of them
        // before the first ProblemSpec while preserving the M2 placement rule.
        while (pos < lines.size() && !lines[pos].indent) {
            Tokens t{lines[pos]};
            if (!t.at("extern") || t.here(1).text != "cpp")
                break;
            result.functions.push_back(function(true));
        }
        if (pos < lines.size() && !lines[pos].indent && startsProblem(Tokens{lines[pos]}))
            result.problem = problemBlock();
        while (pos < lines.size()) {
            if (lines[pos].indent)
                fail(lines[pos].t.front().span, "unexpected indentation");
            Tokens t{lines[pos]};
            if (t.at("extern") && t.here(1).text == "cpp")
                result.functions.push_back(function(true));
            else if (t.at("enum") && t.here(1).kind==TokenKind::Name)
                result.records.push_back(enumeration());
            else if (t.at("trait") && t.here(1).kind==TokenKind::Name)
                result.traits.push_back(trait());
            else if (t.at("impl") && t.here(1).kind==TokenKind::Name)
                result.impls.push_back(implementation());
            else if (t.at("struct") && t.here(1).kind == TokenKind::Name)
                result.records.push_back(record());
            else if (startsFunction(t))
                result.functions.push_back(function());
            else
                result.main.push_back(statement());
        }
        return result;
    }
};
} // namespace ast
