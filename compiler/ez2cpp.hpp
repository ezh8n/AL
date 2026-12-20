#pragma once
#include "number_runtime.hpp"
#include "algorithm_cpp.hpp"
#include "ir.hpp"
#include "analysis.hpp"
#include "runtime.hpp"
#include "contracts.hpp"
#include "trace.hpp"
#include "cost.hpp"
#include <map>

namespace backend {
using std::string;
using std::to_string;

struct Backend {
    virtual ~Backend() = default;
    virtual string generate(const ir::Program &program, bool debug) const = 0;
};

// A fresh emitter owns every compilation's dependency set and temporary IDs.
class CppEmitter {
    Runtime runtime;
    numeric_type::Support widths;
    bool locations=false;
    std::map<int,Type> storage;
    void numeric() {
        widths.active=true;
        runtime.use("die");
    }
    string parseNumber(Type t,const string &source,const string &l) {
        numeric();
        widths.text=true;
        auto f=t==Type::Char?"ez::parse_char":"ez::parse_number<"+type(t)+">";
        return f+"("+source+", "+l+")";
    }
    string calculation(const string &op,const string &a,const string &b,const string &l) {
        numeric();
        widths.arithmetic=true;
        return "ez::calculate<'"+op+"'>("+a+", "+b+", "+l+")";
    }
    bool checked = true, profile = false, tracing = false;
    const analysis::DescendingRange *descending = nullptr;
    static string hit(cost::Metric m, const string &n = "1") {
        return "ez_cost::hit(" + to_string(m) + ", " + n + ")";
    }
    std::map<int, string> functions;
#include "box_cpp.hpp"
#include "composite_cpp.hpp"
    string signature(const ir::Function &f) {
        string text = type(f.result) + " " + functions.at(f.id) + "(";
        for (std::size_t i = 0; i < f.params.size(); ++i) {
            if (i)
                text += ", ";
            const auto t = f.types[i];
            if (composite::is(t)) {
                if (!composite::mut(t)) text+="const ";
                text+=type(t)+"& ";
            } else if (t==Type::String) {
                text += "const "+type(t)+"& ";
            } else if (isView(t)) {
                if (t == Type::View) {
                    runtime.use("readonly");
                    text += "const ";
                }
                text += runtime.use("Arr") + "& ";
            } else
                text += type(t) + " ";
            text += variable(f.params[i]);
        }
        return text + ")";
    }
    std::ostringstream out;
    int depth = 1, uid = 0;
    static string variable(int id) {
        return "v" + to_string(id);
    }
    string fresh() {
        return "t" + to_string(++uid);
    }
    void emit(const string &line, int no = 0) {
        out << string(4 * depth, ' ') << line;
        if (no)
            out << " // ez:" << no;
        out << '\n';
    }
    string type(Type t) {
        if (t==Type::Snapshot) return "std::size_t";
        if (numeric_type::is(t)) { numeric(); return numeric_type::cpp(t); }
        if (composite::is(t)) return compositeType(t);
        if (isRecord(t)) {
            runtime.use("record");
            return "std::array<ez::I," + to_string(width(t)) + ">";
        }
        if (t == Type::String) {
            runtime.use("string");
            return "std::string";
        }
        if (t == Type::Real) {
            runtime.use("real");
            return "long double";
        }
        if (t == Type::Void)
            return "void";
        if (isView(t))
            return runtime.use(t == Type::View ? "IntView" : "MutIntView");
        return t == Type::Bool ? "bool" : runtime.use("I");
    }
    string arith(const string &op, const string &a, const string &b, int line) {
        string f = op == "+" ? "add" : op == "-" ? "sub" : op == "*" ? "mul" : op == "/" ? "divi" : "rem";
        return runtime.use(f) + "(" + a + ", " + b + ", " + to_string(line) + ")";
    }

    // A child with a possible failure must finish before a later such child.
    // Keep these temporaries local to the expression, including within && and ||.
    static bool mayFail(const ir::Expr &e) {
        return e.op != ir::Op::Var && e.op != ir::Op::Int && e.op != ir::Op::Bool;
    }
    string expr(const ir::Expr &e, bool groupComparison = true) {
        auto code = expression(e, groupComparison);
        if (!profile)
            return code;
        // Comma preserves lvalue places and stays inside the short-circuit operand.
        if (cost::scan(e))
            return "(" + hit(cost::Accesses, variable(e.args[0].id) + ".v.size()") + ", " + code + ")";
        auto m = cost::operation(e);
        return m == cost::Count ? code : "(" + hit(m) + ", (" + code + "))";
    }
    string foldExpression(const ir::Expr &e) {
        const auto op = e.text.substr(5), line = to_string(e.span.line);
        const bool quant = op == "any" || op == "all";
        const bool extrema = op == "min" || op == "max";
        const bool materialize = op == "collect" || op == "distinct";
        const bool elements = e.args.size() == 5;
        const auto i = !elements ? variable(e.id) : e.foldIndex < 0 ? fresh() : variable(e.foldIndex);
        const auto stop = fresh(), acc = fresh(), seen = fresh();
        const auto integer = runtime.use("I");
        string code = "([&]() -> " + type(e.type) + " { ";
        if (materialize) code += type(e.type) + " " + acc + "; ";
        else if (!quant) code += type(e.type) + " " + acc + (op == "product" ? " = 1; " : " = 0; ");
        if (extrema) code += "bool " + seen + " = false; ";
        code += integer + " " + i + " = " + expr(e.args[0]) + "; ";
        code += "const " + integer + " " + stop + " = " + expr(e.args[1]) + "; ";
        if (elements) {
            auto v = variable(e.args[4].id);
            bool text = e.args[4].type == Type::String;
            bool sequence = composite::is(e.args[4].type);
            auto lo = text || sequence ? "0" : v + ".lo";
            auto hi = text ? runtime.use("bytes") + "(" + v + ", " + line + ")" :
                      sequence ? "ez::I(" + v + ".size())" : v + ".hi";
            code += "if (" + i + " < " + lo + " || " + stop + " < " + i + " || " + stop + " > " +
                    hi + ") " + runtime.use("die") + "(" + line + ", \"invalid slice\"); ";
        }
        code += "for (; " + i + " < " + stop + "; ++" + i + ") { ";
        if (profile) code += hit(cost::Iterations) + "; ";
        if (elements) {
            auto v = variable(e.args[4].id);
            if (profile) code += hit(cost::Accesses) + "; ";
            const Type element=composite::is(e.args[4].type) ?
                layouts->at(e.args[4].type).parts.front() : Type::Int;
            const bool borrow=composite::is(element) || isRecord(element) || element==Type::String;
            code += "const " + type(element) + (borrow?"& ":" ") + variable(e.id) + " = ";
            if (e.args[4].type == Type::String)
                code += runtime.use("byte") + "(" + v + ", " + i + ", " + line + "); ";
            else if (composite::is(e.args[4].type))
                // The validated interval is fixed. Resizing a composite requires a statement.
                code += v + "[std::size_t(" + i + ")]; ";
            else {
                runtime.use("at");
                code += v + ".at(" + i + ", " + line + "); ";
            }
        }
        auto cond = expr(e.args[2], false);
        if (quant) {
            bool any = op == "any";
            return code + "if (" + (any ? "" : "!") + "(" + cond + ")) return " +
                   (any ? "true; } return false; }())" : "false; } return true; }())");
        }
        code += "if (" + cond + ") { ";
        auto val = expr(e.args[3]);
        if (materialize) {
            // Filter before projection. Do not reserve the input length on sparse results.
            headers.insert("exception");
            const auto tmp = fresh();
            code += "const " + type(e.args[3].type) + " " + tmp + " = " + val + "; try { " + acc +
                    (op == "collect" ? ".push_back(" : ".insert(") + tmp +
                    "); } catch (const std::exception&) { " + runtime.use("die") +
                    "(" + line + ", \"container allocation failed\"); } ";
        } else if (extrema) {
            const auto tmp = fresh();
            code += "const auto " + tmp + " = " + val + "; if (!" + seen + " || " + tmp +
                    (op == "min" ? " < " : " > ") + acc + ") " + acc + " = " + tmp +
                    "; " + seen + " = true; ";
        } else {
            if (profile) code += hit(cost::Arithmetic) + "; ";
            const string symbol=op=="product" ? "*" : "+";
            const string step=numeric_type::is(e.type) ? calculation(symbol,acc,val,line) :
                arith(symbol,acc,val,e.span.line);
            code += acc + " = " + step + "; ";
        }
        code += "} } ";
        if (extrema) code += "if (!" + seen + ") " + runtime.use("die") +
                             "(" + line + ", \"empty extremum\"); ";
        return code + "return " + acc + "; }())";
    }
    string expression(const ir::Expr &e, bool groupComparison) {
        using O = ir::Op;
        const auto &op = e.text;
        const bool access=e.op==O::Index || (e.op==O::Builtin && (op=="index" || op=="byte"));
        const auto line=locations && access ? runtime.location(e.span.line,e.span.column) : to_string(e.span.line);
        if (e.op == O::Builtin && op.starts_with("fold:")) return foldExpression(e);
        if (e.op == O::Builtin && op == "byte" && !checked && e.domainIndex>=0)
            return "static_cast<ez::I>(static_cast<unsigned char>(" + variable(e.args[0].id) +
                   "[" + variable(e.domainIndex) + "]))";
        if (e.op == O::Builtin && op == "when")
            return "(" + expr(e.args[0]) + " ? " + expr(e.args[1]) + " : " + expr(e.args[2]) + ")";
        if (e.op == O::Builtin && op.starts_with("chain ")) {
            std::istringstream ops(op.substr(6));
            string last = fresh(), sign;
            string code = "([&](){ const auto " + last + " = " + expr(e.args[0]) + "; ";
            for (size_t k=1; k<e.args.size(); ++k) {
                auto next = fresh();
                ops >> sign;
                code += "const auto " + next + " = " + expr(e.args[k]) + "; ";
                if (profile) code += hit(cost::Comparisons) + "; ";
                code += "if (!(" + last + " " + sign + " " + next + ")) return false; ";
                last = next;
            }
            return code + "return true; }())";
        }
        if ((e.op==O::Builtin || e.op==O::Index) && op.starts_with("c:"))
            return collectionExpr(e);
        if (e.op == O::Builtin && e.type == Type::String && op.starts_with("text:")) {
            runtime.use("string");
            string literal = "std::string(\"";
            for (size_t i=5; i<op.size(); ++i) {
                const unsigned char c = op[i];
                if (c >= 32 && c <= 126 && c != '\\' && c != '"')
                    literal += char(c);
                else {
                    literal += '\\';
                    for (int b : {6,3,0}) literal += char('0' + ((c >> b) & 7));
                }
            }
            return literal + "\")";
        }
        if (e.op == O::Builtin && op == "field")
            return "(" + expr(e.args[0]) + ")[" + to_string(e.id) + "]";
        if (e.op == O::Builtin && op == "record") {
            string code = type(e.type) + "{";
            for (const auto &field : e.args) code += expr(field) + ", ";
            return code + "}";
        }
        if (e.op == O::Builtin && op == "eof") return runtime.use("eof") + "()";
        if (e.op == O::Int) {
            if (op == "-9223372036854775808") {
                runtime.use("limits");
                return "std::numeric_limits<ez::I>::min()";
            }
            return op + "LL";
        }
        if (e.op == O::Var) {
            auto v = variable(e.id);
            if (storage.contains(e.id)) return "static_cast<ez::I>("+v+")";
            if (isView(e.type))
                return type(e.type) + "{" + v + ".v, " + v + ".lo}";
            return v;
        }
        if (e.op == O::Bool)
            return op;
        if (e.op == O::Index) {
            if (descending) {
                string index = variable(descending->counter);
                if (e.args[1].op == O::Binary)
                    index += " - " + variable(descending->lower);
                return variable(e.args[0].id) + ".v[" + index + "]";
            }
            if (e.args.size() > 2) {
                // Generated by orderedItems on a zero-based two-row grid.
                // Rows are 0 or 1, 0 <= j < width and 0 <= j-weight <= j
                // in the take loop. Storage size was checked on allocation.
                if (!checked && !tracing && !profile && op == "bounded_row" && e.args.size() == 3) {
                    const auto table = variable(e.args[0].id);
                    string column = e.args[2].op == O::Var ? variable(e.args[2].id)
                        : variable(e.args[2].args[0].id) + " - " + variable(e.args[2].args[1].id);
                    return table + ".v[" + variable(e.args[1].id) + "*" + table +
                           ".bounds[3] + (" + column + ")]";
                }
                runtime.use("grid_at");
                string indices = "{";
                for (std::size_t i = 1; i < e.args.size(); ++i) {
                    if (i > 1)
                        indices += ", ";
                    indices += expr(e.args[i]);
                }
                return variable(e.args[0].id) + ".at(" + indices + "}, " + line + ")";
            }
            if (!checked && e.domainIndex >= 0) {
                const auto array = variable(e.args[0].id);
                return array + ".v[" + variable(e.domainIndex) + " - " + array + ".lo]";
            }
            runtime.use("at");
            return variable(e.args[0].id) + ".at(" + expr(e.args[1]) + ", " + line + ")";
        }
        if (e.op == O::Unary) {
            auto a = expr(e.args[0]);
            if (numeric_type::is(e.type))
                return calculation("-", "static_cast<"+type(e.type)+">(0)",a,line);
            if (op == "-")
                return runtime.use("neg") + "(" + a + ", " + line + ")";
            return "(" + op + a + ")";
        }
        if (e.op == O::Binary && (op == "||" || op == "&&")) {
            auto left = expr(e.args[0]);
            return "(" + left + " " + op + " " + expr(e.args[1]) + ")";
        }
        std::size_t remaining = 0;
        for (const auto &arg : e.args)
            remaining += mayFail(arg);
        string pre;
        std::vector<string> a;
        for (const auto &arg : e.args) {
            auto value = expr(arg);
            if (mayFail(arg) && --remaining) {
                auto tmp = fresh();
                pre += string(composite::is(arg.type) && stable(arg) ? "const auto& " : "auto ") +
                       tmp + " = " + value + "; ";
                value = tmp;
            }
            a.push_back(value);
        }
        string code;
        if (e.op == O::Call) {
            code = functions.at(e.id) + "(";
            for (std::size_t i = 0; i < a.size(); ++i) {
                if (i)
                    code += ", ";
                code += a[i];
            }
            code += ")";
        } else if (e.op == O::Binary) {
            if (numeric_type::is(e.type)) {
                code=calculation(op,a[0],a[1],line);
            } else if (e.type == Type::Real) {
                auto fn = op == "+" ? "fp_add" : op == "-" ? "fp_sub" : op == "*" ? "fp_mul" : "fp_div";
                code = runtime.use(fn) + "(" + a[0] + ", " + a[1] + ", " + line + ")";
            } else if (e.type != Type::String && (op == "+" || op == "-" || op == "*" || op == "/" || op == "%"))
                code = arith(op, a[0], a[1], e.span.line);
            else {
                code = a[0] + " " + op + " " + a[1];
                if (groupComparison)
                    code = "(" + code + ")";
            }
        } else if (op=="ncast") {
            numeric();
            code=e.args[0].type==Type::String ? parseNumber(e.type,a[0],line) :
                 "ez::convert<"+type(e.type)+">("+a[0]+", "+line+")";
        } else if (op.starts_with("num:")) {
            numeric();
            if (op=="num:shl" || op=="num:shr") {
                widths.shifts=true;
                code="ez::shift("+a[0]+", "+a[1]+", "+(op=="num:shl"?"true":"false")+", "+line+")";
            } else {
                auto sign=op=="num:bit_and"?" & ":op=="num:bit_or"?" | ":" ^ ";
                code="static_cast<"+type(e.type)+">("+(a.size()==1?"~"+a[0]:a[0]+sign+a[1])+")";
            }
        } else if (op=="require_sorted" || op=="contains_sorted") {
            runtime.use("algorithm");
            const auto range=a[0]+".v.begin(), "+a[0]+".v.end()";
            if (op=="require_sorted")
                code="([&]{ if (!std::is_sorted("+range+")) "+runtime.use("die")+"("+line+", \"expected sorted input\"); }())";
            else code="std::binary_search("+range+", "+a[1]+")";
        } else if (!e.args.empty() && isStructure(e.args[0].type)) {
            code = a[0] + "." + op + "(";
            for (size_t i = 1; i < a.size(); ++i)
                code += a[i] + ", ";
            code += line + ")";
        } else if (op == "index") {
            runtime.use("index");
            code = a[0] + ".index(" + a[1] + ", " + line + ")";
        } else if (op == "lo" || op == "end")
            code = a[0] + (op == "lo" ? ".lo" : ".hi");
        else if (op == "len")
            code = runtime.use("len") + "(" + a[0] + ")";
        else if ((op == "min" || op == "max") && a.size() == 2) {
            runtime.use("algorithm");
            code = "std::" + op + "<ez::I>(" + a[0] + ", " + a[1] + ")";
        } else {
            string fn = op == "abs" ? "ab" : (op == "min" || op == "max") ? "a" + op : op;
            code = runtime.use(fn) + "(";
            for (const auto &value : a) code += value + ", ";
            code += line + ")";
        }
        if (!pre.empty())
            return "([&](){ " + pre + "return " + code + "; }())";
        return code;
    }

    void nested(const ir::Block &body) {
        ++depth;
        block(body);
        --depth;
        emit("}");
    }
    static bool clause(const ir::Stmt &s) {
        return s.kind == ir::Kind::Contract &&
               (s.op == "invariant" || s.op == "ensures" || s.op == "decreases");
    }
    void diagnostic(const ir::Stmt &s) {
        const auto line = s.span.line;
        auto arg = [&](size_t i) { return expr(s.args.at(i)); };
        const auto n = to_string(s.id);
        const string record = "ez_contract::records[" + n + "]";
        if (s.op == "monoid") {
            emit("ez_contract::monoid(" + record + ", " + functions.at(s.merge) + ", " + arg(0) +
                     ", " + arg(1) + ");", line);
        } else if (s.op == "topological") {
            emit("ez_contract::topological(" + record + ", " + arg(0) + ", " + arg(1) +
                     ", " + arg(2) + ");", line);
        } else if (s.op == "sorted" || s.op == "nonnegative" || s.op == "monotone") {
            const auto mode = s.op == "sorted" ? "0" : s.op == "nonnegative" ? "1" : "2";
            emit("ez_contract::scan(" + record + ", " + arg(0) + ", " + mode + ");", line);
        } else if (s.op == "decreases") {
            const auto current = fresh(), prev = "prev" + n;
            emit("const auto " + current + " = " + arg(0) + ";", line);
            emit(record + ".require(" + current + " >= 0 && (" + prev + " < 0 || " + current +
                     " < " + prev + "), \"expected strictly decreasing nonnegative measure\", {" +
                     prev + ", " + current + "});", line);
            emit(prev + " = " + current + ";");
        } else {
            string witnesses;
            for (size_t i = 1; i < s.args.size(); ++i) {
                if (i > 1)
                    witnesses += ", ";
                witnesses += arg(i);
            }
            emit("if (!" + record + ".check(" + arg(0) + ")) " + record +
                     ".reject(\"condition is false\", {" + witnesses + "});", line);
        }
    }

    // Clauses are scoped to a single activation. The innermost loop owns
    // break; a function return exits every enclosing loop, inside out.
    std::vector<const ir::Block *> loops;
    void onExit(const ir::Block &body) {
        for (const auto &c : body) {
            if (!clause(c))
                break;
            if (c.op == "ensures")
                diagnostic(c);
        }
    }
#include "release_fast.hpp"
    void loop(const ir::Stmt &s) {
        if (!checked && !profile && !tracing) {
            if (fullTable(s) || halfCount(s) || truncateTrail(s) || mappedSum(s)) return;
            if (auto proof = analysis::descending(s)) {
                string guard = variable(proof->lower) + " >= 0";
                for (int id : proof->arrays) {
                    auto a = variable(id);
                    guard += " && " + a + ".lo == 0 && " + variable(proof->counter) + " < " + a + ".hi";
                }
                emit("if (" + guard + ") {");
                ++depth;
                descending = &*proof;
                emitLoop(s);
                descending = nullptr;
                --depth;
                emit("} else {");
                ++depth;
                emitLoop(s);
                --depth;
                emit("}");
                return;
            }
        }
        emitLoop(s);
    }
    void emitLoop(const ir::Stmt &s) {
        const auto &body = s.body;
        const bool guarded = !body.empty() && clause(body.front());
        for (const auto &c : body) {
            if (!clause(c))
                break;
            if (c.op == "decreases")
                emit(runtime.use("I") + " prev" + to_string(c.id) + " = -1;");
        }
        string test;
        if (s.kind == ir::Kind::While) {
            test = expr(s.args.at(0), false);
            emit("while (" + (guarded ? "true" : test) + ") {", s.span.line);
        } else {
            auto end = fresh(), v = variable(s.id);
            auto lo = expr(s.args[0]), hi = expr(s.args[1]);
            test = v + " < " + end;
            emit("for (" + runtime.use("I") + " " + v + " = " + lo + ", " + end + " = " + hi +
                     "; " + (guarded ? "" : test) + "; ++" + v + ") {", s.span.line);
        }
        ++depth;
        loops.push_back(&body);
        if (guarded) {
            for (const auto &c : body) {
                if (!clause(c))
                    break;
                if (c.op != "ensures")
                    diagnostic(c);
            }
            emit("if (!(" + test + ")) {");
            ++depth;
            onExit(body);
            emit("break;");
            --depth;
            emit("}");
        }
        if (profile)
            emit(hit(cost::Iterations) + ";");
        block(body);
        loops.pop_back();
        --depth;
        emit("}");
    }
    void block(const ir::Block &body) {
        using K = ir::Kind;
        for (const auto &s : body) {
            const auto v = variable(s.id);
            int l = s.span.line;
            auto line = to_string(l);
            auto arg = [&](std::size_t i) { return expr(s.args.at(i)); };
            auto readValue = [&]() {
                auto read = runtime.use("read");
                if (s.valueRule < 0)
                    return read + "(" + line + ")";
                auto rule = fresh();
                auto lo = arg(s.args.size() - 2), hi = arg(s.args.size() - 1);
                emit(runtime.use("Interval") + " " + rule + "{" + lo + ", " + hi + ", " +
                         (s.closed ? "true" : "false") + ", " + line + "};",
                     l);
                return rule + ".next(" + line + ")";
            };
            if (profile && cost::statement(s) != cost::Count)
                emit(hit(cost::statement(s)) + ";");
            switch (s.kind) {
            case K::Structure: {
                auto container = runtime.use(s.op == "dsu"       ? "DSU"
                                             : s.op == "fenwick" ? "Fenwick"
                                                                 : "SegTree");
                if (s.op == "segtree") {
                    auto merge = s.merge < 0
                                     ? runtime.use("add")
                                     : runtime.use("ordered_merge") + "<" + functions.at(s.merge) + ">";
                    container += "<" + merge + ", " +
                                 expr({ir::Op::Int, Type::Int, s.span, to_string(s.identity)}) + ">";
                }
                auto lo = arg(0), hi = arg(1);
                if (profile) {
                    const auto a = fresh(), b = fresh();
                    emit("const auto " + a + " = " + lo + ";");
                    emit("const auto " + b + " = " + hi + ";");
                    lo = a;
                    hi = b;
                }
                string initial = s.args.size() > 2 ? ", " + arg(2) + ".v" : "";
                emit(container + " " + v + "{" + lo + ", " + hi + ", " + line + initial + "};", l);
                if (profile) {
                    emit(hit(cost::Structures) + ";");
                    emit(hit(cost::Points, hi + " - " + lo) + ";");
                }
                break;
            }
            case K::Scope: {
                auto slot=fresh(), name=fresh(), guard=fresh();
                const bool rollback=s.op=="rollback";
                const bool custom=s.op=="custom_rollback";
                emit("{",l);
                ++depth;
                emit("auto& "+slot+" = "+arg(0)+";");
                string key="0";
                if (tracing && !rollback && s.args[0].op==ir::Op::Index) {
                    auto array=variable(s.args[0].args[0].id);
                    key="("+array+".lo + (&"+slot+" - "+array+".v.data()))";
                }
                const string event = "ez_trace::event(false, \""+s.label+"\", "+line+", "+
                                     to_string(s.span.column)+", ";
                string restore=custom ? functions.at(s.merge)+"(cell, old);" :
                               rollback ? "cell.restore(old);" : "cell = old;";
                if (tracing)
                    restore+=" "+event+"key, "+(custom?"old":rollback?"cell.level()":"cell")+");";
                if (rollback) runtime.use("rollback");
                auto prev=custom ? arg(1) : rollback ? slot+".checkpoint()" : slot;
                string valueType=custom ? type(Type::Int) : rollback ? "std::size_t" : type(s.args[0].type);
                emit("struct "+name+" { decltype("+slot+") cell; "+valueType+" old; "+
                     (tracing?"ez::I key; ":"")+"~"+name+"(){ "+restore+" } } "+guard+
                     "{"+slot+", "+prev+(tracing?", "+key:"")+"};");
                if (!rollback && !custom) emit(slot+" = "+arg(1)+";",l);
                if (tracing) emit(event+guard+".key, "+(custom?guard+".old":slot+(rollback?".level()":""))+");");
                block(s.body);
                --depth;
                emit("}");
                break;
            }
            case K::Effect:
                if (s.op.starts_with("dp_check:"))
                    emit("if (!(" + arg(0) + ")) " + runtime.use("die") + "(" + line +
                             ", \"" + s.op.substr(9) + "\");", l);
                else emit(arg(0) + ";", l);
                break;
            case K::Domain: {
                auto lo = arg(0), hi = arg(1);
                emit("const " + runtime.use("Domain") + " " + v + "{" + lo + ", " + hi + ", " + line + "};",
                     l);
                break;
            }
            case K::FinishInput:
                emit(runtime.use("finish_input") + "(" + line + ");", l);
                break;
            case K::Read:
                if (auto t=numeric_type::find(s.op))
                    emit(type(*t)+" "+v+" = "+parseNumber(*t,runtime.use("read_word")+"("+line+")",line)+";",l);
                else if (!s.op.empty())
                    emit("std::string " + v + " = " + runtime.use(s.op == "line" ? "read_line" : "read_word") + "(" + line + ");", l);
                else if (storage.contains(s.id)) {
                    const auto t=numeric_type::cpp(storage.at(s.id));
                    emit("const "+t+" "+v+" = static_cast<"+t+">("+readValue()+");",l);
                } else
                    emit("ez::I " + v + " = " + readValue() + ";", l);
                break;
            case K::Let:
                if (s.op=="collection") {
                    emit("ez::Collection"+to_string(s.id)+" "+v+"{"+arg(0)+"};",l);
                    if (profile) {
                        emit(hit(cost::Structures)+";");
                        emit(hit(cost::Points,arg(0)+".v.size()")+";");
                    }
                    break;
                }
                emit(type(s.args[0].type) + " " + v + " = " + arg(0) + ";", l);
                break;
            case K::ReadArray:
            case K::Array: {
                if (s.op == "rows") {
                    const auto element = type(s.args.at(2).type);
                    emit(runtime.use("Rows")+"<"+element+"> "+v+"{"+arg(1)+", "+arg(2)+", "+line+"};",l);
                    if (profile) {
                        emit(hit(cost::Arrays)+";");
                        emit(hit(cost::Cells,v+".v.size()")+";");
                    }
                    break;
                }
                if (s.op == "strings") {
                    const auto init = s.kind == K::ReadArray ? "std::string{}" : arg(2);
                    emit(runtime.use("Strings") + " " + v + "{" + arg(1) + ", " + init + ", " + line + "};", l);
                    if (profile) {
                        emit(hit(cost::Arrays) + ";");
                        emit(hit(cost::Cells, v + ".v.size()") + ";");
                    }
                    if (s.kind == K::ReadArray)
                        emit("for (auto& item : " + v + ".v) item = " + runtime.use("read_word") + "(" + line + ");", l);
                    break;
                }
                auto reader = s.kind == K::ReadArray ? readValue() : string{};
                auto rank = s.axes.size();
                string values;
                for (std::size_t k = 0; k < 2 * rank; ++k) {
                    if (k)
                        values += ", ";
                    values += arg(k);
                }
                auto init = s.kind == K::Array ? arg(2 * rank) : "0";
                auto container =
                    rank == 1 ? runtime.use("Arr") : runtime.use("Grid") + "<" + to_string(rank) + ">";
                if (rank > 1)
                    values = "{" + values + "}";
                emit(container + " " + v + "{" + values + ", " + init + ", " + line + "};", l);
                if (profile) {
                    emit(hit(cost::Arrays) + ";");
                    emit(hit(cost::Cells, v + ".v.size()") + ";");
                }
                if (s.kind == K::ReadArray)
                    emit("for (auto& item : " + v + ".v) item = " + reader + ";", l);
                break;
            }
            case K::Print: {
                string code = "std::cout";
                if (s.op == "query cf1167b")
                    code += " << \"? \"";
                if (s.op == "answer cf1167b")
                    code += " << \"! \"";
                for (std::size_t i = 0; i < s.args.size(); ++i) {
                    if (i && s.op != "write")
                        code += " << ' '";
                    if (s.args[i].type == Type::Real) {
                        runtime.use("real");
                        code += " << std::setprecision(18)";
                    }
                    auto t=s.args[i].type;
                    if (t==Type::I128 || t==Type::U128) {
                        widths.output=true;
                        code+=" << ez::Decimal{"+arg(i)+"}";
                    } else if (t==Type::I8 || t==Type::U8)
                        code+=" << static_cast<int>("+arg(i)+")";
                    else {
                        if (numeric_type::fp(t)) {
                            runtime.use("real");
                            code+=" << std::setprecision("+string(t==Type::F32?"9":"17")+")";
                        }
                        code += " << (" + arg(i) + ")";
                    }
                }
                emit(code + (s.op == "write" ? ";" : s.op.empty() ? " << '\\n';" : " << '\\n' << std::flush;"), l);
                break;
            }
            case K::Assert:
                emit("if (!(" + arg(0) + ")) " + runtime.use("die") + "(" + line +
                         ", \"assertion failed\");",
                     l);
                break;
            case K::Trace: {
                const auto key = fresh();
                emit("if (ez_trace::enabled()) {", l);
                ++depth;
                emit("const auto " + key + " = " + arg(0) + ";");
                emit(string("ez_trace::event(") + (s.op == "observe" ? "true" : "false") +
                         ", \"" + s.label + "\", " + line + ", " + to_string(s.span.column) +
                         ", " + key + ", " + arg(1) + ");");
                --depth;
                emit("}");
                break;
            }
            case K::Contract:
                if (!clause(s))
                    diagnostic(s);
                break;
            case K::If:
                if (!profile && s.body.size()==1 && s.body[0].label=="bounded-count") {
                    // This flag is set only by the IR pass on proven, total predicates.
                    emit(variable(s.body[0].args[0].id) + " += static_cast<ez::I>(" + arg(0) + ");",l);
                    break;
                }
                emit("if (" + expr(s.args.at(0), false) + ") {", l);
                nested(s.body);
                if (!s.other.empty()) {
                    emit("else {");
                    nested(s.other);
                }
                break;
            case K::While:
            case K::For:
                loop(s);
                break;
            case K::Break:
                onExit(*loops.back());
                emit("break;", l);
                break;
            case K::Continue:
                emit("continue;", l);
                break;
            case K::Return:
                for (auto it = loops.rbegin(); it != loops.rend(); ++it)
                    onExit(**it);
                emit("return " + arg(0) + ";", l);
                break;
            case K::Store: {
                auto dest = arg(0), rhs = arg(1);
                if (s.label == "bounded-count" && !profile) {
                    emit("++" + dest + ";", l);
                    break;
                }
                if (descending && s.args[0].op == ir::Op::Var) {
                    emit("--" + dest + ";", l);
                    break;
                }
                const bool access = s.args[0].op == ir::Op::Index || s.args[0].text == "field" ||
                                    s.args[0].text == "c:field" || s.args[0].text == "c:unbox";
                const bool needsRef = access && (s.op != "=" || mayFail(s.args[1]));
                string pre;
                if (needsRef) {
                    auto ref = fresh();
                    const bool proxy=s.args[0].text=="c:index" && s.args[0].type==Type::Bool;
                    pre = string(proxy ? "auto&& " : "auto& ") + ref + " = " + dest + "; ";
                    dest = ref;
                }
                // Complete effects on the RHS before reading an aliased destination.
                if (s.op != "=" && mayFail(s.args[1]) && access) {
                    const auto val = fresh();
                    pre += "auto " + val + " = " + rhs + "; ";
                    rhs = val;
                }
                if (s.op == "maximize" || s.op == "minimize") {
                    runtime.use("algorithm");
                    rhs = "std::" + s.op.substr(0, 3) + "<"+type(s.args[0].type)+">(" + dest + ", " + rhs + ")";
                } else if (s.op!="=" && numeric_type::is(s.args[0].type))
                    rhs = calculation(s.op.substr(0,1),dest,rhs,line);
                else if (s.op != "=")
                    rhs = arith(s.op.substr(0, 1), dest, rhs, l);
                emit(pre + dest + " = " + rhs + ";", l);
                break;
            }
            }
        }
    }

  public:
    string generate(const ir::Program &p, bool debug, const string &foreign = {}, bool measure = false, bool columns = false) {
        locations=debug && columns;
        layouts=&p.composites;
        checked = debug;
        profile = measure;
        tracing = p.trace;
        if (foreign.empty()) selectCallbacks(p);
        // An imported header may define more wrappers than the ez client declares.
        if (foreign.find("IntView") != string::npos) {
            runtime.use("IntView");
            runtime.use("MutIntView");
        }
        for (const auto &f : p.functions) {
            if (!f.external && f.result==Type::Int && f.body.size()==1 &&
                f.body[0].kind==ir::Kind::Return && f.body[0].args.size()==1)
                scalarFunctions.emplace(f.id,&f);
            string name = "ez_fn" + to_string(f.id);
            if (!f.name.starts_with("_") && f.name.find("__") == string::npos)
                name += "_" + f.name;
            functions.emplace(f.id, std::move(name));
        }
        for (const auto &f : p.functions) {
            if (!f.external) {
                out << signature(f) << ";\n";
                continue;
            }
            // A typed function pointer rejects parameter and result conversions,
            // resolves overloads, and never introduces runtime dispatch.
            string sig = type(f.result) + " (*)(";
            for (std::size_t i = 0; i < f.types.size(); ++i) {
                if (i)
                    sig += ", ";
                sig += type(f.types[i]);
            }
            out << "#line " << f.span.line << " \"ez\"\n"
                << "constexpr auto " << functions.at(f.id) << " = static_cast<" << sig << ")>(&::" << f.name
                << ");\n"
                << "#line 1 \"generated.cpp\"\n";
        }
        for (const auto &f : p.functions) {
            if (f.external)
                continue;
            if (foreign.empty() && emitLeafEntry(f)) continue;
            out << "\n" << signature(f) << " { // ez:" << f.span.line << "\n";
            block(f.body);
            out << "}\n";
        }
        out << (p.trace ? "\nint main(int argc, char** argv){\n" : "\nint main(){\n");
        out << "    std::ios::sync_with_stdio(false); std::cin.tie(nullptr);\n";
        if (p.trace)
            emit("ez_trace::start(argc, argv);");
        storage=p.storage;
        block(p.main);
        if (profile)
            emit("ez_cost::save();");
        if (p.trace)
            emit("ez_trace::finish();");
        out << "    return 0;\n}\n";
        const auto boxes=boxDeclarations();
        return runtime.prelude(debug) + widths.prelude() + compositeIncludes() + boxes + contractPrelude(p) + (p.trace ? tracePrelude() : "") +
               (profile ? cost::prelude() : "") + algorithm::cpp(p.plans) + foreign + out.str();
    }
};

class ez2cpp final : public Backend {
  public:
    string generate(const ir::Program &p, bool debug) const override {
        return CppEmitter().generate(p, debug);
    }
};
} // namespace backend
