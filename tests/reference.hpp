#pragma once
#include <bit>
#include <iomanip>

// Test oracle for resolved, unoptimized ez. No C++ emitter or generated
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
#include <cmath>
#include <utility>
#include <vector>

namespace reference {
using I = std::int64_t;
using ir::Expr;
using ir::Kind;
using ir::Op;
using ir::Stmt;

struct Failure {
    int line;
    std::string reason;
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

// DSU maps each coordinate directly to its component label. Fenwick and
// SegTree store individual values and fold in logical order. Differential
// fixtures must avoid overflow in any grouping of partial aggregates.
struct Structure {
    I lo, end, identity;
    int merge;
    std::map<I, I> cells;

    I size(I label) const {
        I count = 0;
        for (const auto &[index, value] : cells)
            if (value == label) ++count;
        return count;
    }
};

#include "reference_operations.hpp"

// Resolved symbol IDs are unique within an invocation, including shadowed
// names. Each recursive call has its own frame, and declarations reset slots.
struct Frame {
    std::map<int, I> scalar;
    std::map<int, std::vector<I>> records;
    std::map<int, std::vector<std::vector<I>>> rows;
    std::map<int, std::string> strings;
    std::map<int, std::vector<std::string>> words;
    std::map<int, long double> fractions;
    std::map<int, Array> arrays;
    std::map<int, Array *> views;
    Array &array(int id) {
        auto it = views.find(id);
        return it == views.end() ? arrays.at(id) : *it->second;
    }
    std::map<int,std::pair<I,I>> domains;
    std::map<int, Structure> structures;
    std::map<int,std::vector<std::map<I,I>>> snapshots;
};

struct Flow {
    enum State { Next, Break, Continue, Return } state = Next;
    I value = 0;
    std::vector<I> fields{};
};

class Interpreter {
    std::istream &input;
    std::ostream &output;
    bool debug;
    const algorithm::Program *plans=nullptr;
    std::map<int, const ir::Function *> functions;

    I read(int line) {
        std::string token;
        if (!(input >> token)) throw Failure{line, "expected integer input"};
        return decimal(token, line);
    }

    std::vector<I> &slot(const Expr &e, Frame &f) {
        if (e.op==Op::Var) return f.records.at(e.id);
        auto &rows=f.rows.at(e.args[0].id);
        auto i=eval(e.args[1],f);
        if (i<0 || std::uint64_t(i)>=rows.size()) throw Failure{e.span.line,"invalid struct index"};
        return rows[i];
    }
    Frame arguments(const Expr &e, Frame &f) {
        const auto &fn = *functions.at(e.id);
        Frame local;
        for (std::size_t i=0; i<fn.params.size(); ++i) {
            int id=fn.params[i];
            if (isView(fn.types[i])) local.views[id]=&f.array(e.args[i].id);
            else if (fn.types[i]==Type::String) local.strings[id]=text(e.args[i],f);
            else if (isRecord(fn.types[i])) local.records[id]=record(e.args[i],f);
            else local.scalar[id]=eval(e.args[i],f);
        }
        return local;
    }
    std::vector<I> record(const Expr &e, Frame &f) {
        if (e.op==Op::Call) {
            auto local=arguments(e,f);
            return block(functions.at(e.id)->body,local).fields;
        }
        if (e.op!=Op::Builtin) return slot(e,f);
        std::vector<I> row;
        for (auto &arg:e.args) row.push_back(eval(arg,f));
        return row;
    }
    I &place(const Expr &e, Frame &f) {
        if (e.op==Op::Builtin && e.text=="field") return slot(e.args.at(0),f).at(e.id);
        if (e.op == Op::Var) return f.scalar.at(e.id);
        if (e.op != Op::Index) throw std::logic_error("expected location");
        auto &a = f.array(e.args.at(0).id);
        std::vector<I> i;
        for (std::size_t k=1; k<e.args.size(); ++k)
            i.push_back(eval(e.args[k], f));
        if (!a.cells.contains(i)) throw Failure{e.span.line, "invalid index"};
        return a.cells.at(i);
    }

    I call(const ir::Function &fn, Frame &local) {
        auto flow = block(fn.body, local);
        if (fn.result == Type::Void) return 0;
        if (flow.state != Flow::Return) throw std::logic_error("missing return");
        return flow.value;
    }

    I structure(const Expr &e, Frame &f) {
        const auto &name = e.text;
        const auto &receiver = e.args.at(0);
        auto &s = f.structures.at(receiver.id);
        const int line = e.span.line;
        I x = eval(e.args.at(1), f);
        I y = e.args.size() == 3 ? eval(e.args.at(2), f) : 0;
        if (name == "prefix" || name == "query") {
            I lo = name == "prefix" ? s.lo : x;
            I end = name == "prefix" ? x : y;
            if (lo < s.lo || lo > end || end > s.end) throw Failure{line, "invalid range"};
            I result = s.identity;
            for (auto it = s.cells.lower_bound(lo); it != s.cells.end() && it->first < end; ++it) {
                if (s.merge < 0) result = binary("+", result, it->second, line);
                else {
                    const auto &fn = *functions.at(s.merge);
                    Frame local;
                    local.scalar[fn.params.at(0)] = result;
                    local.scalar[fn.params.at(1)] = it->second;
                    result = call(fn, local);
                }
            }
            return result;
        }
        if (!s.cells.contains(x)) throw Failure{line, "invalid index"};
        auto &value = s.cells.at(x);
        if (name == "find") return value;
        if (name == "size") return s.size(value);
        if (name == "add") return value = binary("+", value, y, line);
        if (name == "set") return value = y;
        if (name != "same" && name != "unite")
            throw std::logic_error("unexpected structure operation " + name);
        if (!s.cells.contains(y)) throw Failure{line, "invalid index"};
        I a = value, b = s.cells.at(y);
        if (name == "same") return a == b;
        if (a == b) return false;
        if (s.size(a) < s.size(b)) std::swap(a, b);
        for (auto &[index, label] : s.cells)
            if (label == b) label = a;
        return true;
    }

    I builtin(const Expr &e, Frame &f) {
        const auto &name = e.text;
        const auto &arg = e.args.at(0);
        const int line = e.span.line;
        if (arg.type == Type::Collection) {
            auto &s=f.structures.at(arg.id);
            const auto &spec=plans->spec(plans->binding(arg.id).owner);
            if (spec.observation) {
                std::vector<I> args;
                for (size_t k=1;k<e.args.size();++k) args.push_back(eval(e.args[k],f));
                const auto &op=e.type==Type::Void?*spec.modification:*spec.observation;
                return executeOperation(op,s,args,line);
            }
            auto &history=f.snapshots[arg.id];
            if (name=="snapshot") {
                history.push_back(s.cells);
                return I(history.size()-1);
            }
            if (name=="restore") {
                s.cells=history.at(eval(e.args.at(1),f));
                return 0;
            }
            int start=name=="sum_at"?2:1;
            auto &cells=start==2?history.at(eval(e.args.at(1),f)):s.cells;
            auto l=eval(e.args.at(start),f);
            auto r=name=="get"?0:eval(e.args.at(start+1),f);
            if (name=="get" || name=="set") {
                if (!s.cells.contains(l)) throw Failure{line,"collection index out of bounds"};
                if (name=="set") s.cells[l]=r;
                return s.cells[l];
            }
            auto delta=name=="add"?eval(e.args.at(3),f):0;
            if (l<s.lo || l>r || r>s.end) throw Failure{line,"invalid collection range"};
            if (name=="min" && l==r) throw Failure{line,"empty minimum"};
            I result=name=="min"?s.cells.at(l):0;
            for (I k=l;k<r;++k) {
                auto &v=cells.at(k);
                if (name=="add") v=I(std::uint64_t(v)+std::uint64_t(delta));
                else if (name=="min") result=std::min(result,v);
                else result=I(std::uint64_t(result)+std::uint64_t(v));
            }
            return result;
        }
        if (arg.type == Type::DSU || arg.type == Type::Fenwick || arg.type == Type::SegTree)
            return structure(e, f);
        if(arg.type==Type::Domain) {
            const auto [lo,hi]=f.domains.at(arg.id);
            if(name=="lo") return lo;
            if(name=="end") return hi;
            I value=eval(e.args.at(1),f);
            if(value<lo || value>=hi) throw Failure{line,"coordinate outside domain"};
            return value;
        }
        if (arg.type == Type::Array) {
            const auto &a = f.array(arg.id);
            if (name=="require_sorted") {
                I last=INT64_MIN;
                for (const auto &[_,v]:a.cells) {
                    if (v<last) throw Failure{line,"expected sorted input"};
                    last=v;
                }
                return 0;
            }
            if (name=="contains_sorted") {
                auto key=eval(e.args.at(1),f);
                for (const auto &[_,v]:a.cells) if (v==key) return 1;
                return 0;
            }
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
        const auto u = static_cast<std::uint64_t>(a);
        if (name == "bit_not") return ~u;
        if (name == "popcount") return std::popcount(u);
        if (name == "countl_zero") return std::countl_zero(u);
        if (name == "countr_zero") return std::countr_zero(u);
        if (name == "bit_width") return std::bit_width(u);
        if (name == "lowbit") return u & -u;
        if (name == "abs") return a < 0 ? binary("-", 0, a, line) : a;
        I b = eval(e.args.at(1), f);
        if (name == "bit_xor") return a ^ b;
        if (name == "bit_and") return a & b;
        if (name == "bit_or") return a | b;
        if (name == "wrapping_add") return u + b;
        if (name == "wrapping_sub") return u - b;
        if (name == "wrapping_mul") return u * b;
        if (name == "shl" || name == "shr") {
            if (b < 0 || b >= 64) throw Failure{line,"invalid shift"};
            return name == "shl" ? u << b : u >> b;
        }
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

    std::string &word(const Expr &e, Frame &f) {
        if (e.op == Op::Var) return f.strings.at(e.id);
        auto &a = f.words.at(e.args.at(0).id);
        auto i = eval(e.args.at(1), f);
        if (i < 0 || std::uint64_t(i) >= a.size()) throw Failure{e.span.line,"invalid string index"};
        return a[i];
    }

    std::string text(const Expr &e, Frame &f) {
        if (e.op == Op::Index) return word(e, f);
        if (e.text == "chr") {
            auto i = eval(e.args[0], f);
            if (i < 0 || i > 255) throw Failure{e.span.line,"invalid byte"};
            return std::string(1, char(i));
        }
        if (e.text == "+") {
            auto left = text(e.args[0], f);
            return left + text(e.args[1], f);
        }
        if (e.text == "slice") {
            auto value = text(e.args[0], f);
            auto lo = eval(e.args[1], f);
            auto hi = eval(e.args[2], f);
            if (lo < 0 || hi < lo || std::uint64_t(hi) > value.size()) throw Failure{e.span.line,"invalid slice"};
            return std::string(value.begin()+lo,value.begin()+hi);
        }
        if (e.op == Op::Var) return f.strings.at(e.id);
        if (e.text.starts_with("text:")) return e.text.substr(5);
        throw std::logic_error("invalid text");
    }
    long double real(const Expr &e, Frame &f) {
        if (e.op == Op::Var) return f.fractions.at(e.id);
        if (e.text == "fp_real") return eval(e.args[0], f);
        if (e.text == "fp_sqrt") {
            long double x = e.args[0].type == Type::Real ? real(e.args[0], f) : eval(e.args[0], f);
            if (x < 0) throw Failure{e.span.line,"negative square root"};
            return std::sqrt(x);
        }
        if (e.op == Op::Binary) {
            auto x = real(e.args[0], f);
            auto y = real(e.args[1], f);
            if (y == 0 && e.text == "/") throw Failure{e.span.line,"division by zero"};
            auto z = e.text == "+" ? x+y : e.text == "-" ? x-y : e.text == "*" ? x*y : x/y;
            if (!std::isfinite(z)) throw Failure{e.span.line,"nonfinite real"};
            return z;
        }
        auto a = eval(e.args.at(0), f);
        auto b = eval(e.args.at(1), f);
        if (!b) throw Failure{e.span.line, "division by zero"};
        return static_cast<long double>(a)/b;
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
            if (e.args[0].type == Type::Real) {
                auto x = real(e.args[0], f);
                auto y = real(e.args[1], f);
                return binary(op,(x>y)-(x<y),0,e.span.line);
            }
            if (e.args[0].type == Type::String) {
                auto left = text(e.args[0], f);
                return binary(op, left.compare(text(e.args[1], f)), 0, e.span.line);
            }
            I a = eval(e.args.at(0), f);
            if (op == "&&") return a && eval(e.args.at(1), f);
            if (op == "||") return a || eval(e.args.at(1), f);
            I b = eval(e.args.at(1), f);
            return binary(op, a, b, e.span.line);
        }
        case Op::Builtin:
            if (op=="when") return eval(e.args[eval(e.args[0],f)?1:2],f);
            if (op.starts_with("chain ")) {
                std::istringstream ops(op.substr(6));
                I last=eval(e.args[0],f);
                for (size_t k=1;k<e.args.size();++k) {
                    std::string sign;
                    ops>>sign;
                    I next=eval(e.args[k],f);
                    if (!binary(sign,last,next,e.span.line)) return false;
                    last=next;
                }
                return true;
            }
            if (op.starts_with("fold:")) {
                if (op=="fold:collect" || op=="fold:distinct")
                    throw std::logic_error("reference interpreter does not implement owned containers");
                I lo=eval(e.args[0],f);
                I end=eval(e.args[1],f);
                bool elements=e.args.size()==5, text=elements && e.args[4].type==Type::String;
                int id=elements ? e.args[4].id : -1;
                if (elements && (lo>end || (text ? lo<0 || std::uint64_t(end)>f.strings.at(id).size() :
                    lo<f.array(id).lo[0] || end>f.array(id).end[0]))) throw Failure{e.span.line,"invalid slice"};
                I total=(op=="fold:product" || op=="fold:all");
                bool seen=false;
                for (I i=lo;i<end;++i) {
                    if (e.foldIndex>=0) f.scalar[e.foldIndex]=i;
                    f.scalar[e.id]=!elements ? i : text ? (unsigned char)f.strings.at(id).at(i) :
                        f.array(id).cells.at({i});
                    bool take=eval(e.args[2],f);
                    if (op=="fold:all") { if (!take) return false; continue; }
                    if (!take) continue;
                    if (op=="fold:any") return true;
                    I x=eval(e.args[3],f);
                    if (op=="fold:min" || op=="fold:max")
                        total=seen ? binary(op.substr(5),total,x,e.span.line) : x;
                    else total=binary(op=="fold:product"?"*":"+",total,x,e.span.line);
                    seen=true;
                }
                if (!seen && (op=="fold:min" || op=="fold:max")) throw Failure{e.span.line,"empty extremum"};
                return total;
            }
            if (op=="field") return record(e.args[0],f).at(e.id);
            if (op=="len" && isRows(e.args.at(0).type)) return f.rows.at(e.args[0].id).size();
            if (op=="push_back" || op=="reserve" || op=="pop_back" || op=="clear") {
                auto &a=f.array(e.args[0].id);
                I &n=a.end[0];
                if (op=="clear") { a.cells.clear(); n=0; }
                if (op=="pop_back") {
                    if (!n) throw Failure{e.span.line,"empty vector"};
                    a.cells.erase(std::vector<I>{--n});
                }
                if (op=="push_back") {
                    auto x=eval(e.args[1],f);
                    a.cells[{n++}]=x;
                }
                if (op=="reserve" && eval(e.args[1],f)<0) throw Failure{e.span.line,"invalid capacity"};
                return 0;
            }
            if (op == "mul_le") {
                std::vector<I> terms;
                for (auto &arg : e.args) terms.push_back(eval(arg,f));
                return __int128(terms[0])*terms[1] <= __int128(terms[2])*terms[3];
            }
            if (op == "fp_trunc" || op == "fp_round") {
                auto x = real(e.args[0], f);
                x = op == "fp_trunc" ? std::trunc(x) : std::round(x);
                if (!(x >= -0x1p63L && x < 0x1p63L)) throw Failure{e.span.line,"real out of range"};
                return I(x);
            }
            if (op == "eof") { input >> std::ws; return input.eof(); }
            if (!e.args.empty() && e.args[0].type == Type::Strings) {
                auto &a = f.words.at(e.args[0].id);
                if (op == "len") return a.size();
                if (op == "sort_text") {
                    std::stable_sort(a.begin(), a.end());
                    return 0;
                }
                auto target = text(e.args[1], f);
                return std::count_if(a.begin(),a.end(),[&](const auto &s){
                    return s < target || (op == "upper_bound_text" && s == target);
                });
            }
            if (op == "byte" || op == "bytes") {
                auto s = text(e.args.at(0), f);
                if (op == "bytes") return s.size();
                auto i = eval(e.args.at(1), f);
                if (i < 0 || std::uint64_t(i) >= s.size()) throw Failure{e.span.line,"invalid byte index"};
                return static_cast<unsigned char>(s[i]);
            }
            return builtin(e, f);
        case Op::Call: {
            const auto &fn = *functions.at(e.id);
            auto local=arguments(e,f);
            return call(fn, local);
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
            case Kind::Domain: {
                I lo=arg(0),hi=arg(1);
                if(hi<lo) throw Failure{line,"reversed domain"};
                f.domains[s.id]={lo,hi};
                break;
            }
            case Kind::Effect:
                if (!arg(0) && s.op.starts_with("dp_check:")) throw Failure{line, s.op.substr(9)};
                break;
            case Kind::Structure: {
                I lo = arg(0), end = arg(1);
                if (end < lo) throw Failure{line, "reversed domain"};
                const __int128 width = static_cast<__int128>(end) - lo;
                if (width > std::vector<I>{}.max_size()) throw Failure{line, "data structure too large"};
                if (width > 1000000) throw std::logic_error("fixture exceeds reference structure budget");
                Structure data{lo, end, s.identity, s.merge, {}};
                if (s.args.size() == 3) {
                    const auto &a = f.array(s.args.at(2).id);
                    if (a.cells.size() != width) throw Failure{line, "initial length mismatch"};
                    I i = lo;
                    for (const auto &[index, value] : a.cells) data.cells.emplace(i++, value);
                } else {
                    for (I i = lo; i < end; ++i)
                        data.cells.emplace(i, s.op == "dsu" ? i : s.identity);
                }
                f.structures[s.id] = std::move(data);
                break;
            }
            case Kind::FinishInput:
                input >> std::ws;
                if(!input.eof()) throw Failure{line,"extra input"};
                break;
            case Kind::Read:
                if (s.op == "string") {
                    if (!(input >> f.strings[s.id])) throw Failure{line,"expected string"};
                } else if (s.op == "line") {
                    auto &value = f.strings[s.id];
                    if (!std::getline(input,value)) throw Failure{line,"expected line"};
                    if (!value.empty() && value.back() == '\r') value.pop_back();
                } else { prepare(); f.scalar[s.id] = checked(); }
                break;
            case Kind::Let:
                if (s.op=="collection") {
                    const auto &a=f.array(s.args.at(0).id);
                    Structure state{a.lo.front(),a.end.front(),0,-1,{}};
                    for (auto &[index,value]:a.cells) state.cells[index.front()]=value;
                    f.structures[s.id]=std::move(state);
                    break;
                }
                if (isRecord(s.args[0].type)) f.records[s.id]=record(s.args[0],f);
                else if (s.args[0].type == Type::String) f.strings[s.id] = text(s.args[0],f);
                else if (s.args[0].type == Type::Real) f.fractions[s.id] = real(s.args[0],f);
                else f.scalar[s.id] = arg(0);
                break;
            case Kind::Array:
            case Kind::ReadArray: {
                if (s.op=="rows") {
                    auto n=arg(1);
                    if (n<0 || n>1000000) throw Failure{line,"invalid row count"};
                    f.rows[s.id].assign(n,record(s.args[2],f));
                    break;
                }
                if (s.op == "strings") {
                    I n = arg(1);
                    if (n < 0 || n > 1000000) throw Failure{line,"invalid string array size"};
                    auto &a = f.words[s.id];
                    a.assign(n,s.kind == Kind::Array ? text(s.args[2], f) : "");
                    if (s.kind == Kind::ReadArray)
                        for (auto &v : a) if (!(input >> v)) throw Failure{line,"expected string"};
                    break;
                }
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
                if (s.op == "query cf1167b") output << "? ";
                if (s.op == "answer cf1167b") output << "! ";
                for (std::size_t i = 0; i < s.args.size(); ++i) {
                    if (i && s.op != "write") output << ' ';
                    if (s.args[i].type == Type::String) output << text(s.args[i],f);
                    else if (s.args[i].type == Type::Real) output << std::setprecision(18) << real(s.args[i],f);
                    else output << arg(i);
                }
                if (s.op != "write") output << '\n';
                break;
            case Kind::Contract:
            case Kind::Trace:
                throw std::logic_error("diagnostic instructions require ez2cpp");
            case Kind::Assert:
                if (debug && !arg(0)) throw Failure{line, "assertion failed"};
                break;
            case Kind::If: {
                auto flow = block(arg(0) ? s.body : s.other, f);
                if (flow.state != Flow::Next) return flow;
                break;
            }
            case Kind::Scope: {
                if (s.op=="rollback") {
                    auto &d=f.structures.at(s.args[0].id);
                    auto original=d.cells;
                    auto flow=block(s.body,f);
                    d.cells=std::move(original);
                    if (flow.state!=Flow::Next) return flow;
                } else {
                    auto &dst=place(s.args[0],f);
                    I old=dst;
                    dst=arg(1);
                    auto flow=block(s.body,f);
                    dst=old;
                    if (flow.state!=Flow::Next) return flow;
                }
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
            case Kind::Return:
                if (isRecord(s.args[0].type)) return {Flow::Return,0,record(s.args[0],f)};
                return {Flow::Return, arg(0)};
            case Kind::Store: {
                if (isRecord(s.args[0].type)) {
                    auto &dst=slot(s.args[0],f);
                    dst=record(s.args[1],f);
                    break;
                }
                if (s.args[0].type == Type::String) {
                    auto &target = word(s.args[0],f);
                    target = text(s.args[1],f);
                    break;
                }
                if (s.args[0].type == Type::Real) {
                    f.fractions.at(s.args[0].id) = real(s.args[1],f);
                    break;
                }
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
        plans=&program.plans;
        if (program.trace || !program.contracts.empty())
            throw std::logic_error("contract and trace profiles require ez2cpp");
        for (const auto &fn : program.functions) {
            if (fn.external) throw std::logic_error("external functions unsupported by reference interpreter");
            functions.emplace(fn.id, &fn);
        }
        Frame main;
        if (block(program.main, main).state != Flow::Next)
            throw std::logic_error("invalid top-level flow");
    }
};
} // namespace reference
