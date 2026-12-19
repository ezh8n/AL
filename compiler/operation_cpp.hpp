#pragma once
#include "algorithm.hpp"
#include <limits>

namespace algorithm::body {
// Direct expands the bound tree even for a recognized update or projection.
// Emit subexpressions into temporaries left-to-right. The only C++ names
// derived from the source are compiler-provided IDs and fixed opcodes.
class Emitter {
    const Operation &op;
    string code;
    string site() const {
        return op.range?"cells[U(cursor)-U(lo)]":"cells[U(first)-U(lo)]";
    }
    void calculate(Code kind, int line, const string &result, const string &a, const string &b) {
        if (kind==Code::Min || kind==Code::Max) {
            code+=result+" = std::"+(kind==Code::Min?"min":"max")+"<I>("+a+","+b+"); ";
            return;
        }
        const auto at=std::to_string(line);
        if (kind==Code::Div || kind==Code::Rem) {
            const bool div=kind==Code::Div;
            code+="if (!"+b+") die("+at+",\""+(div?"division":"remainder")+" by zero\"); ";
            code+="if ("+a+"==std::numeric_limits<I>::min() && "+b+"==-1) die("+at+",\"integer overflow\"); ";
            code+=result+" = "+a+(div?" / ":" % ")+b+"; ";
            return;
        }
        if (op.wrapping) {
            const char *symbol=kind==Code::Add?"+":kind==Code::Sub?"-":"*";
            code+=result+" = I(U("+a+")"+symbol+"U("+b+")); ";
        } else {
            const char *fn=kind==Code::Add?"add":kind==Code::Sub?"sub":"mul";
            code+=string("if (__builtin_")+fn+"_overflow("+a+","+b+",&"+result+
                  ")) die("+at+",\"integer overflow\"); ";
        }
    }
    string expression(int id) {
        const auto &node=op.nodes.at(id);
        auto result="t"+std::to_string(id);
        auto k=node.code;
        switch (k) {
        case Code::Literal:
            return node.value==std::numeric_limits<std::int64_t>::min()?
                "std::numeric_limits<I>::min()":"I("+std::to_string(node.value)+"LL)";
        case Code::First: return "first";
        case Code::Last: return "last";
        case Code::Value: return "value";
        case Code::Cell: return site();
        case Code::Index: return "cursor";
        case Code::SumRange:
        case Code::MinRange:
        case Code::MaxRange: {
            code+="I "+result+"=0; ";
            if (k!=Code::SumRange)
                code+=string("if (first==last) die(line,\"empty ")+(k==Code::MinRange?"minimum":"maximum")+"\"); ";
            code+="for (I cursor=first;cursor<last;++cursor) { ";
            auto term=expression(node.left);
            if (k==Code::SumRange) calculate(Code::Add,node.span.line,result,result,term);
            else {
                code+="if (cursor==first) "+result+"="+term+"; else ";
                calculate(k==Code::MinRange?Code::Min:Code::Max,node.span.line,result,result,term);
            }
            code+="} ";
            return result;
        }
        default:
            auto a=expression(node.left);
            auto b=expression(node.right);
            code+="I "+result+"; ";
            calculate(k,node.span.line,result,a,b);
            return result;
        }
    }
  public:
    explicit Emitter(const Operation &op):op(op) {}
    string emit() {
        code=string("    ")+(op.write?"void ":"I ")+op.shape()+"(I first,"+
            (op.range?"I last,":"")+(op.write?"I value,":"")+"int line)"+(op.write?"":" const")+" {\n";
        code+=op.range?"        if (first<lo || last>hi || first>last) die(line,\"invalid collection range\");\n":
                       "        if (first<lo || first>=hi) die(line,\"collection index out of bounds\");\n";
        code+="        ";
        if (op.write && op.range) code+="for (I cursor=first;cursor<last;++cursor) { ";
        auto result=expression(int(op.nodes.size())-1);
        code+=op.write ? site()+" = "+result+";" : "return "+result+";";
        if (op.write && op.range) code+=" }";
        return code+"\n    }\n";
    }
};

inline string emitDirect(const string &name,const Specification &s) {
    string code="// Direct\nstruct "+name+" {\n    using U=std::uint64_t;\n    I lo,hi;\n"
        "    std::vector<I> cells;\n    explicit "+name+
        "(const Arr &src):lo(src.lo),hi(src.hi),cells(src.v) {}\n";
    if (s.modification) code+=Emitter(*s.modification).emit();
    code+=Emitter(*s.observation).emit();
    return code+"};\n";
}
} // namespace algorithm::body
