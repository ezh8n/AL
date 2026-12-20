#pragma once
#include "jobs.hpp"
#include "plan_report.hpp"

namespace report {
using std::string;
using namespace ir;
using jobs::quote;

// Only certify a program-wide bound for the bounded scalar/byte subset.
// N is the input length. Existing profile counters remain separate.
struct ByteCost {
    int source = -1, degree = 0;
    bool expr(const Expr &x, int depth, int index) {
        if (x.op==Op::Call || x.op==Op::Index || (x.type!=Type::Int && x.type!=Type::Bool &&
            !(x.type==Type::String && x.op==Op::Var && x.id==source))) return false;
        if (x.op==Op::Binary && (x.args[0].type==Type::String || x.args[1].type==Type::String)) return false;
        if (x.op==Op::Builtin) {
            if (x.text.starts_with("fold:")) {
                if (!folds::literal(x.args[0],"0") || x.args.size()!=4 ||
                    !(length(x.args[1]) || (index>=0 && folds::var(x.args[1],index)))) return false;
                degree=std::max(degree,++depth);
            } else if (x.text!="byte" && x.text!="bytes" && x.text!="min" && x.text!="max" &&
                       x.text!="when" && !x.text.starts_with("chain ")) return false;
        }
        for (const auto &arg : x.args) if (!expr(arg,depth,index)) return false;
        return true;
    }
    bool length(const Expr &e) const {
        return source>=0 && folds::operation(e,"bytes") && folds::var(e.args[0],source);
    }
    bool block(const Block &b, int depth=0, int index=-1) {
        for (auto &s : b) {
            if (s.kind==Kind::Read && source<0 && !depth && (s.op=="string" || s.op=="line")) {
                source=s.id;
                degree=1;
                continue;
            }
            if (s.kind==Kind::For) {
                if (!folds::literal(s.args[0],"0") || !length(s.args[1])) return false;
                degree=std::max(degree,depth+1);
                if (!block(s.body,depth+1,s.id)) return false;
                continue;
            }
            if (s.kind!=Kind::Let && s.kind!=Kind::Store && s.kind!=Kind::If && s.kind!=Kind::Print)
                return false;
            for (const auto &x : s.args)
                if (x.type==Type::String || !expr(x,depth,index)) return false;
            if (s.kind==Kind::If && (!block(s.body,depth,index) || !block(s.other,depth,index))) return false;
        }
        return true;
    }
};

inline string aggregates(const Program &p) {
    string out="[";
    for (const auto &d : p.aggregates) {
        if (out.size()>1) out+=",";
        out+="{\"operation\":"+quote(d.operation)+",\"requested\":"+quote(d.requested)+
             ",\"selected\":"+quote(d.selected)+",\"reason\":"+quote(d.reason)+
             ",\"line\":"+std::to_string(d.span.line)+",\"column\":"+std::to_string(d.span.column)+
             ",\"time\":"+quote(d.time)+",\"extra_space\":"+quote(d.space)+"}";
    }
    return out+"]";
}
inline string explain(const Program &p, bool json) {
    ByteCost cost;
    bool bounded=cost.block(p.main) && cost.source>=0 && cost.degree<=2;
    inference::Analysis model(p);
    string time=bounded?(cost.degree==1?"O(N)":"O(N^2)"):model.total.work.growth();
    string space=bounded?"O(1)":model.total.space().growth();
    string scope=bounded?"N = bytes in the input string, excluding input storage and output":model.scope();
    Plans plans(p,time,space,bounded?nullptr:&model);
    string widths="[", description;
    if (p.spec) for (auto &f : p.spec->fields) if (f.axes.empty()) {
        string t=p.storage.contains(f.symbol)?numeric_type::name(p.storage.at(f.symbol)):"i64";
        if (widths.size()>1) widths+=",";
        widths+="{\"field\":"+quote(f.name.text)+",\"storage\":"+quote(t)+",\"arithmetic\":\"i64\"}";
        description+=f.name.text+" storage: "+t+", arithmetic: i64\n";
    }
    string composition="{\"calls\":["+model.callRows+"],\"truncated\":"+
        (model.truncated?"true":"false")+",\"inlined\":[";
    for (const auto &[where,name]:p.adapters) {
        if (composition.back()!='[') composition+=",";
        composition+="{\"line\":"+std::to_string(where.line)+",\"column\":"+std::to_string(where.column)+
            ",\"callee\":"+quote(name)+",\"reason\":\"strict single-use int argument, literal sibling\"}";
        description+="line "+std::to_string(where.line)+" inlined "+name+" (strict single-use argument)\n";
    }
    composition+="]}";
    if (json)
        return "{\"version\":1,\"composition\":"+composition+",\"dp\":"+jobs::decisionsJson(p.decisions)+",\"aggregates\":"+aggregates(p)+
               ",\"algorithms\":"+plans.algorithms+",\"costs\":"+plans.costs+
               ",\"diagnostics\":"+plans.diagnostics+"],\"input_widths\":"+widths+"],\"time\":"+quote(time)+",\"extra_space\":"+quote(space)+
               ",\"resources\":"+(bounded?"null":model.json())+",\"scope\":"+quote(scope)+","
               "\"default_int\":\"i64\",\"fused_loops\":"+std::to_string(p.fusions.size())+"}\n";
    string out="Time upper bound: "+time+"\nExtra space: "+space+"\nDefault int: i64\n";
    out+=description+plans.lines+model.callText;
    if (model.truncated) out+="Call detail limited to 128 rows\n";
    if (bounded) out+="N = input bytes. Excludes input storage and output.\n";
    else out+=model.text();
    for (auto &d : p.aggregates)
        out+="line "+std::to_string(d.span.line)+" "+d.operation+" "+d.requested+" -> "+d.selected+
            " ("+d.reason+"), "+d.time+", "+d.space+" extra\n";
    for (auto &d : p.decisions)
        out+="DP "+d.name+" "+d.requested+" -> "+d.selected+" ("+d.reason+")\n";
    for (auto &s : p.fusions)
        out+="line "+std::to_string(s.line)+" fused adjacent full counts over invariant bytes\n";
    return out;
}
} // namespace report
