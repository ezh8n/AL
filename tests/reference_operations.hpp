#pragma once
// Included from reference.hpp. Interpret the body tree over a coordinate map,
// regardless of which optimized strategy the compiler selected.
inline I executeOperation(const algorithm::body::Operation &op,Structure &state,
                          const std::vector<I> &args,int line) {
    using C=algorithm::body::Code;
    const I begin=args[0], end=op.range?args[1]:begin;
    if (op.range) {
        if (begin<state.lo || end<begin || end>state.end)
            throw Failure{line,"invalid collection range"};
    } else if (!state.cells.contains(begin)) throw Failure{line,"collection index out of bounds"};
    auto apply=[&](C code,I a,I b,int at)->I {
        if (op.wrapping) {
            std::uint64_t x=a,y=b;
            if (code==C::Add) return I(x+y);
            if (code==C::Sub) return I(x-y);
            if (code==C::Mul) return I(x*y);
        }
        switch (code) {
        case C::Add: return binary("+",a,b,at);
        case C::Sub: return binary("-",a,b,at);
        case C::Mul: return binary("*",a,b,at);
        case C::Div: return binary("/",a,b,at);
        case C::Rem: return binary("%",a,b,at);
        case C::Min: return std::min(a,b);
        case C::Max: return std::max(a,b);
        default: throw std::logic_error("unknown operation arithmetic");
        }
    };
    auto evaluate=[&](auto &&self,int id,I point)->I {
        const auto &term=op.nodes.at(id);
        const auto k=term.code;
        switch (k) {
        case C::First: return begin;
        case C::Last: return end;
        case C::Index: return point;
        case C::Value: return args.back();
        case C::Cell: return state.cells.at(point);
        case C::Literal: return term.value;
        case C::SumRange:
        case C::MinRange:
        case C::MaxRange: {
            if (k!=C::SumRange && begin==end)
                throw Failure{line,k==C::MinRange?"empty minimum":"empty maximum"};
            I total=0;
            if (k==C::MinRange) total=INT64_MAX;
            if (k==C::MaxRange) total=INT64_MIN;
            C fold=k==C::SumRange?C::Add:k==C::MinRange?C::Min:C::Max;
            for (I p=begin;p<end;++p)
                total=apply(fold,total,self(self,term.left,p),term.span.line);
            return total;
        }
        default: {
            auto a=self(self,term.left,point);
            auto b=self(self,term.right,point);
            return apply(k,a,b,term.span.line);
        }
        }
    };
    int root=int(op.nodes.size())-1;
    if (!op.write) return evaluate(evaluate,root,begin);
    if (op.range) {
        for (I p=begin;p<end;++p) state.cells.at(p)=evaluate(evaluate,root,p);
    } else state.cells.at(begin)=evaluate(evaluate,root,begin);
    return 0;
}
