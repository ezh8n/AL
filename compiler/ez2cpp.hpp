#pragma once
#include "ir.hpp"
#include "runtime.hpp"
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
    bool checked = true;
    std::map<int, string> functions;
    string signature(const ir::Function &f) {
        string text = type(f.result) + " " + functions.at(f.id) + "(";
        for (std::size_t i = 0; i < f.params.size(); ++i) {
            if (i)
                text += ", ";
            text += type(f.types[i]) + " " + variable(f.params[i]);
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
        using O = ir::Op;
        const auto &op = e.text;
        const auto line = to_string(e.span.line);
        if (e.op == O::Int) {
            if (op == "-9223372036854775808") {
                runtime.use("limits");
                return "std::numeric_limits<ez::I>::min()";
            }
            return op + "LL";
        }
        if (e.op == O::Var) {
            auto v = variable(e.id);
            if (isView(e.type))
                return type(e.type) + "{" + v + ".v, " + v + ".lo}";
            return v;
        }
        if (e.op == O::Bool)
            return op;
        if (e.op == O::Index) {
            if (e.args.size() > 2) {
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
                pre += "auto " + tmp + " = " + value + "; ";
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
            if (op == "+" || op == "-" || op == "*" || op == "/" || op == "%")
                code = arith(op, a[0], a[1], e.span.line);
            else {
                code = a[0] + " " + op + " " + a[1];
                if (groupComparison)
                    code = "(" + code + ")";
            }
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
            code = runtime.use(fn) + "(" + a[0] + (a.size() == 2 ? ", " + a[1] : "") + ", " + line + ")";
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
                string initial = s.args.size() > 2 ? ", " + arg(2) + ".v" : "";
                emit(container + " " + v + "{" + lo + ", " + hi + ", " + line + initial + "};", l);
                break;
            }
            case K::Effect:
                emit(arg(0) + ";", l);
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
                emit("ez::I " + v + " = " + readValue() + ";", l);
                break;
            case K::Let:
                emit(type(s.args[0].type) + " " + v + " = " + arg(0) + ";", l);
                break;
            case K::ReadArray:
            case K::Array: {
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
                if (s.kind == K::ReadArray)
                    emit("for (auto& item : " + v + ".v) item = " + reader + ";", l);
                break;
            }
            case K::Print: {
                string code = "std::cout";
                for (std::size_t i = 0; i < s.args.size(); ++i) {
                    if (i)
                        code += " << ' '";
                    code += " << (" + arg(i) + ")";
                }
                emit(code + " << '\\n';", l);
                break;
            }
            case K::Assert:
                emit("if (!(" + arg(0) + ")) " + runtime.use("die") + "(" + line +
                         ", \"assertion failed\");",
                     l);
                break;
            case K::If:
            case K::While:
                // The condition already encloses the entire comparison.
                emit(string(s.kind == K::If ? "if" : "while") + " (" + expr(s.args.at(0), false) + ") {",
                     l);
                nested(s.body);
                if (!s.other.empty()) {
                    emit("else {");
                    nested(s.other);
                }
                break;
            case K::For: {
                auto end = fresh();
                auto lo = arg(0), hi = arg(1);
                emit("for (" + runtime.use("I") + " " + v + " = " + lo + ", " + end + " = " + hi + "; " +
                         v + " < " + end + "; ++" + v + ") {",
                     l);
                nested(s.body);
                break;
            }
            case K::Break:
                emit("break;", l);
                break;
            case K::Continue:
                emit("continue;", l);
                break;
            case K::Return:
                emit("return " + arg(0) + ";", l);
                break;
            case K::Store: {
                auto dest = arg(0), rhs = arg(1);
                const bool needsRef = s.args[0].op == ir::Op::Index && (s.op != "=" || mayFail(s.args[1]));
                string pre;
                if (needsRef) {
                    auto ref = fresh();
                    pre = "auto& " + ref + " = " + dest + "; ";
                    dest = ref;
                }
                if (s.op == "maximize" || s.op == "minimize") {
                    runtime.use("algorithm");
                    rhs = "std::" + s.op.substr(0, 3) + "<ez::I>(" + dest + ", " + rhs + ")";
                } else if (s.op != "=")
                    rhs = arith(s.op.substr(0, 1), dest, rhs, l);
                emit(pre + dest + " = " + rhs + ";", l);
                break;
            }
            }
        }
    }

  public:
    string generate(const ir::Program &p, bool debug, const string &foreign = {}) {
        checked = debug;
        // An imported header may define more wrappers than the ez client declares.
        if (foreign.find("IntView") != string::npos) {
            runtime.use("IntView");
            runtime.use("MutIntView");
        }
        for (const auto &f : p.functions) {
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
            out << "\n" << signature(f) << " { // ez:" << f.span.line << "\n";
            block(f.body);
            out << "}\n";
        }
        out << "\nint main(){\n    std::ios::sync_with_stdio(false); std::cin.tie(nullptr);\n";
        block(p.main);
        out << "    return 0;\n}\n";
        return runtime.prelude(debug) + foreign + out.str();
    }
};

class ez2cpp final : public Backend {
  public:
    string generate(const ir::Program &p, bool debug) const override {
        return CppEmitter().generate(p, debug);
    }
};
} // namespace backend
