#pragma once

// Test oracle for resolved, unoptimized AL. No C++ emitter or generated
// runtime helpers are used here. The resolver already guaranteed types.
#include "../compiler/pipeline.hpp"
#include <charconv>
#include <cstdint>
#include <istream>
#include <limits>
#include <map>
#include <ostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace reference {
using I = std::int64_t;
using ir::Expr;
using ir::Kind;
using ir::Op;
using ir::Stmt;

struct Failure {
    int line;
    const char *reason;
};

inline I decimal(const std::string &token, int line) {
    I value;
    auto first = token.data();
    auto last = first + token.size();
    if (first != last && *first == '+') {
        ++first;
        if (first == last || *first < '0' || *first > '9')
            throw Failure{line, "expected integer input"};
    }
    auto parsed = std::from_chars(first, last, value);
    if (parsed.ec != std::errc{} || parsed.ptr != last)
        throw Failure{line, "expected integer input"};
    return value;
}

inline I binary(const std::string &op, I a, I b, int line) {
    if (op == "==") return a == b;
    if (op == "!=") return a != b;
    if (op == "<") return a < b;
    if (op == ">") return a > b;
    if (op == "<=") return a <= b;
    if (op == ">=") return a >= b;
    if (op == "min" || op == "minimize") return a < b ? a : b;
    if (op == "max" || op == "maximize") return a > b ? a : b;
    if (op == "/" || op == "%") {
        if (b == 0) throw Failure{line, "zero divisor"};
        if (a == std::numeric_limits<I>::min() && b == -1)
            throw Failure{line, "integer overflow"};
        return op == "/" ? a / b : a % b;
    }
    __int128 result;
    if (op == "+") result = static_cast<__int128>(a) + b;
    else if (op == "-") result = static_cast<__int128>(a) - b;
    else if (op == "*") result = static_cast<__int128>(a) * b;
    else throw std::logic_error("unexpected binary operator " + op);
    if (result < std::numeric_limits<I>::min() || result > std::numeric_limits<I>::max())
        throw Failure{line, "integer overflow"};
    return static_cast<I>(result);
}

// Logical coordinates are stored directly so an offset bug in codegen will
// not be repeated by the test oracle. Only small fixtures are interpreted.
struct Array {
    std::vector<I> lo, end;
    std::map<std::vector<I>, I> cells;
};

// Resolved symbol IDs are unique within an invocation, including shadowed
// names. Each recursive call has its own frame, and declarations reset slots.
struct Frame {
    std::map<int, I> scalar;
    std::map<int, Array> arrays;
    std::map<int,std::pair<I,I>> domains;
};

struct Flow {
    enum State { Next, Break, Continue, Return } state = Next;
    I value = 0;
};

class Interpreter {
    std::istream &input;
    std::ostream &output;
    bool debug;
    std::map<int, const ir::Function *> functions;

    I read(int line) {
        std::string token;
        if (!(input >> token)) throw Failure{line, "expected integer input"};
        return decimal(token, line);
    }

    I &place(const Expr &e, Frame &f) {
        if (e.op == Op::Var) return f.scalar.at(e.id);
        if (e.op != Op::Index) throw std::logic_error("expected location");
        auto &a = f.arrays.at(e.args.at(0).id);
        std::vector<I> i;
        for (std::size_t k=1; k<e.args.size(); ++k)
            i.push_back(eval(e.args[k], f));
        if (!a.cells.contains(i)) throw Failure{e.span.line, "invalid index"};
        return a.cells.at(i);
    }

    I builtin(const Expr &e, Frame &f) {
        const auto &name = e.text;
        const auto &arg = e.args.at(0);
        const int line = e.span.line;
        if(arg.type==Type::Domain) {
            const auto [lo,hi]=f.domains.at(arg.id);
            if(name=="lo") return lo;
            if(name=="end") return hi;
            I value=eval(e.args.at(1),f);
            if(value<lo || value>=hi) throw Failure{line,"coordinate outside domain"};
            return value;
        }
        if (arg.type == Type::Array) {
            const auto &a = f.arrays.at(arg.id);
            if (name == "lo") return a.lo.front();
            if (name == "end") return a.end.front();
            if (name == "len") return static_cast<I>(a.cells.size());
            if (name != "sum" && name != "min" && name != "max")
                throw std::logic_error("unexpected aggregate " + name);
            if (name != "sum" && a.cells.empty())
                throw Failure{line, "extremum of empty array"};
            I result = name == "sum" ? 0 : a.cells.begin()->second;
            for (const auto &[index, value] : a.cells)
                result = binary(name == "sum" ? "+" : name, result, value, line);
            return result;
        }
        I a = eval(arg, f);
        if (name == "closed_end") return binary("+", a, 1, line);
        if (name == "abs") return a < 0 ? binary("-", 0, a, line) : a;
        I b = eval(e.args.at(1), f);
        if (name == "gcd") {
            if (a < 0) a = binary("-", 0, a, line);
            if (b < 0) b = binary("-", 0, b, line);
            while (b != 0) {
                I remainder = a % b;
                a = b;
                b = remainder;
            }
            return a;
        }
        return binary(name, a, b, line);
    }

    I eval(const Expr &e, Frame &f) {
        const auto &op = e.text;
        switch (e.op) {
        case Op::Int: return decimal(op, e.span.line);
        case Op::Bool: return op == "true";
        case Op::Var:
        case Op::Index: return place(e, f);
        case Op::Unary: {
            I a = eval(e.args.at(0), f);
            if (op == "+") return a;
            if (op == "-") return binary("-", 0, a, e.span.line);
            if (op == "!") return !a;
            throw std::logic_error("unexpected unary operator " + op);
        }
        case Op::Binary: {
            I a = eval(e.args.at(0), f);
            if (op == "&&") return a && eval(e.args.at(1), f);
            if (op == "||") return a || eval(e.args.at(1), f);
            I b = eval(e.args.at(1), f);
            return binary(op, a, b, e.span.line);
        }
        case Op::Builtin: return builtin(e, f);
        case Op::Call: {
            const auto &fn = *functions.at(e.id);
            Frame local;
            for (std::size_t i = 0; i < fn.params.size(); ++i)
                local.scalar[fn.params[i]] = eval(e.args.at(i), f);
            auto flow = block(fn.body, local);
            if (flow.state != Flow::Return) throw std::logic_error("missing return");
            return flow.value;
        }
        }
        throw std::logic_error("unexpected expression");
    }

    Flow block(const std::vector<Stmt> &body, Frame &f) {
        for (const auto &s : body) {
            const int line = s.span.line;
            auto arg = [&](std::size_t i) { return eval(s.args.at(i), f); };
            I lower=0, upper=0;
            auto prepare=[&](){
                if(s.valueRule<0) return;
                lower=arg(s.args.size()-2); upper=arg(s.args.size()-1);
                if(lower>upper || (!s.closed && lower==upper)) throw Failure{line,"empty value range"};
            };
            auto checked=[&](){
                I v=read(line);
                if(s.valueRule>=0 && (v<lower || v>upper || (!s.closed && v==upper))) throw Failure{line,"constraint violation"};
                return v;
            };
            switch (s.kind) {
            case Kind::Effect: throw std::logic_error("C++ calls require AL2CPP");
            case Kind::Domain: {
                I lo=arg(0),hi=arg(1);
                if(hi<lo) throw Failure{line,"reversed domain"};
                f.domains[s.id]={lo,hi};
                break;
            }
            case Kind::FinishInput:
                input >> std::ws;
                if(!input.eof()) throw Failure{line,"extra input"};
                break;
            case Kind::Read: prepare(); f.scalar[s.id] = checked(); break;
            case Kind::Let: f.scalar[s.id] = arg(0); break;
            case Kind::Array:
            case Kind::ReadArray: {
                prepare();
                Array data;
                for (std::size_t k=0; k<s.axes.size(); ++k) {
                    data.lo.push_back(arg(k*2));
                    data.end.push_back(arg(k*2+1));
                }
                I init = s.kind == Kind::Array ? arg(s.axes.size()*2) : 0;
                bool empty = false;
                std::vector<I> widths;
                for (std::size_t k=0; k<s.axes.size(); ++k) {
                    if (data.end[k]<data.lo[k]) throw Failure{line,"reversed array domain"};
                    I width=binary("-",data.end[k],data.lo[k],line);
                    widths.push_back(width);
                    empty |= width==0;
                }
                I size=empty ? 0 : 1;
                for (auto width:widths)
                    size=binary("*",size,width,line);
                if (static_cast<std::uint64_t>(size)>std::vector<I>{}.max_size())
                    throw Failure{line,"array too large"};
                if (size > 1000000) throw std::logic_error("fixture exceeds reference array budget");
                auto index=data.lo;
                for (I i=0; i<size; ++i) {
                    data.cells.emplace(index, s.kind==Kind::Array ? init : checked());
                    // A lexicographic counter avoids sharing the backend's stride calculation.
                    for (std::size_t k=index.size(); k>0; --k) {
                        if (++index[k-1]<data.end[k-1]) break;
                        index[k-1]=data.lo[k-1];
                    }
                }
                f.arrays[s.id]=std::move(data);
                break;
            }
            case Kind::Print:
                for (std::size_t i = 0; i < s.args.size(); ++i) {
                    if (i) output << ' ';
                    output << arg(i);
                }
                output << '\n';
                break;
            case Kind::Assert:
                if (debug && !arg(0)) throw Failure{line, "assertion failed"};
                break;
            case Kind::If: {
                auto flow = block(arg(0) ? s.body : s.other, f);
                if (flow.state != Flow::Next) return flow;
                break;
            }
            case Kind::While:
                while (arg(0)) {
                    auto flow = block(s.body, f);
                    if (flow.state == Flow::Return) return flow;
                    if (flow.state == Flow::Break) break;
                }
                break;
            case Kind::For: {
                I lo = arg(0);
                I end = arg(1);
                for (I i = lo; i < end; ++i) {
                    f.scalar[s.id] = i;
                    auto flow = block(s.body, f);
                    if (flow.state == Flow::Return) return flow;
                    if (flow.state == Flow::Break) break;
                }
                break;
            }
            case Kind::Break: return {Flow::Break};
            case Kind::Continue: return {Flow::Continue};
            case Kind::Return: return {Flow::Return, arg(0)};
            case Kind::Store: {
                I &target = place(s.args.at(0), f);
                I rhs = arg(1);
                if (s.op == "=") target = rhs;
                else {
                    auto op = s.op.ends_with('=') ? s.op.substr(0, 1) : s.op;
                    target = binary(op, target, rhs, line);
                }
                break;
            }
            }
        }
        return {};
    }

  public:
    Interpreter(std::istream &in, std::ostream &out, bool checks)
        : input(in), output(out), debug(checks) {}

    void run(const ir::Program &program) {
        for (const auto &fn : program.functions) functions.emplace(fn.id, &fn);
        Frame main;
        if (block(program.main, main).state != Flow::Next)
            throw std::logic_error("invalid top-level flow");
    }
};
} // namespace reference
