#pragma once
#include "jobs.hpp"
#include "cost_inference.hpp"

namespace report {
using jobs::quote;
using std::string;
using std::to_string;

inline string bound(const string &name) {
    if (name=="constant") return "O(1)";
    if (name=="log") return "O(log N)";
    if (name=="linear") return "O(N)";
    if (name=="nlogn") return "O(N log N)";
    return "O(N^2)";
}

struct Plans {
    string costs="[", algorithms="[", lines;
    void check(const algorithm::Cost &c,const string &owner,const string &derived,bool tight,string why,int inferred=-1) {
        const std::vector<string> rank={"O(1)","O(log N)","O(N)","O(N log N)","O(N^2)"};
        const auto declared=bound(c.goal.text);
        auto upper=std::find(rank.begin(),rank.end(),derived);
        const int index=inferred>=0 ? inferred : upper==rank.end()?-1:int(upper-rank.begin());
        string status=index<0?"UNKNOWN":
            index<=std::find(rank.begin(),rank.end(),declared)-rank.begin()?"PROVEN_WITHIN_BOUND":
            tight?"PROVEN_VIOLATION":"UPPER_BOUND_TOO_LOOSE";
        const auto line=to_string(c.metric.span.line);
        if (costs.size()>1) costs+=",";
        costs+="{\"line\":"+line+",\"instance\":"+quote(owner)+",\"metric\":"+quote(c.metric.text)+
            ",\"declared\":"+quote(declared)+",\"derived\":"+quote(derived)+
            ",\"status\":"+quote(status)+",\"reason\":"+quote(why)+"}";
        lines+="line "+line+" "+owner+" "+c.metric.text+" target "+declared+", upper "+derived+
            " "+status+" ("+why+")\n";
    }
    Plans(const ir::Program &p,const string &time,const string &space,const inference::Analysis *model=nullptr) {
        for (const auto &c:p.plans.goals) {
            const bool work=c.metric.text=="time";
            const int order=model?(work?model->total.work:model->total.space()).goalIndex():-1;
            check(c,"program",work?time:space,false,
                  model?model->reason(work):"byte traversal depth, excluding input and output",order);
        }
        for (const auto &[_,i]:p.plans.declarations) {
            const auto &s=p.plans.spec(i.owner);
            const auto line=to_string(i.name.span.line);
            if (algorithms.size()>1) algorithms+=",";
            algorithms+="{\"name\":"+quote(i.owner.text)+",\"instance\":"+quote(i.name.text)+
                ",\"line\":"+line+",\"requested\":"+quote(i.requested.text)+",\"selected\":"+quote(i.selected)+
                ",\"reason\":"+quote(i.reason)+",\"evidence\":\"CHECKED_CONSTRUCTION\",\"state\":"+quote(s.state.text)+
                ",\"update\":"+quote(s.update.text)+",\"query\":"+quote(s.query.text)+
                (s.observation?",\"body\":{\"arithmetic\":"+quote(s.observation->wrapping?"wrapping":"checked")+
                    ",\"update_shape\":"+quote(s.updateKind())+",\"query_shape\":"+quote(s.queryKind())+"}":"")+
                ",\"reference\":"+quote(s.verify?"Direct":"")+",\"candidates\":[";
            lines+="line "+line+" "+i.owner.text+" "+i.name.text+" -> "+i.selected+" ("+i.reason+")\n";
            for (const auto &c:i.candidates) {
                if (algorithms.back()!='[') algorithms+=",";
                string build=c.name=="SparseTable"?"O(N log N)":"O(N)";
                algorithms+="{\"name\":"+quote(c.name)+",\"build\":"+quote(build)+",\"update\":"+quote(c.update)+
                    ",\"query\":"+quote(c.query)+",\"space\":"+quote(c.space)+",\"eligible\":"+
                    (c.eligible?"true":"false")+",\"reason\":"+quote(c.reason)+"}";
                lines+="  "+c.name+(c.eligible?" eligible":" excluded")+"  build "+build+"  update "+
                    c.update+"  query "+c.query+"  space "+c.space+"  "+c.reason+"\n";
                if (c.name==i.selected) for (const auto &goal:s.costs) {
                    const auto &m=goal.metric.text;
                    const string &upper=m=="space"?c.space:m=="query"?c.query:c.update;
                    // An arbitrary checked expression can always trap before
                    // the final cell. A scan bound alone need not be tight.
                    bool scan=c.name=="Direct" && upper=="O(N)" &&
                        (!s.observation || (m=="update"?s.updateKind()=="add":s.queryKind()!="evaluate"));
                    check(goal,i.name.text,upper,m=="space" || scan,scan?
                          "Direct visits N cells on the full range":m=="space"?
                          "tight storage of "+i.selected:"worst-case upper bound of "+i.selected);
                }
            }
            algorithms+="]}";
        }
        for (const auto &[use,guard]:p.ordered) {
            const string msg="sorted lookup O(log N), requires successful O(N) validation at line "+to_string(guard.line);
            lines+="line "+to_string(use.line)+" "+msg+"\n";
            if (diagnostics.size()>1) diagnostics+=",";
            diagnostics+="{\"line\":"+to_string(use.line)+",\"reason\":"+quote(msg)+
                ",\"evidence\":\"CHECKED_CONSTRUCTION\",\"validation_line\":"+to_string(guard.line)+"}";
        }
        algorithms+="]";
        costs+="]";
        diagnose(p.main,0);
    }
    void inspect(const ir::Expr &e,int depth) {
        bool fold=e.op==ir::Op::Builtin && e.text.starts_with("fold:");
        if (depth && fold && e.text=="fold:any" && e.args.size()==5 &&
            e.args[2].op==ir::Op::Binary && e.args[2].text=="==") {
            string msg="possible repeated linear membership scan, O(N*M) for N traversals and M elements per scan. Consider Set or HashSet for invariant keys";
            lines+="line "+to_string(e.span.line)+" "+msg+"\n";
            if (diagnostics.size()>1) diagnostics+=",";
            diagnostics+="{\"line\":"+to_string(e.span.line)+",\"reason\":"+quote(msg)+"}";
        }
        for (const auto &a:e.args) inspect(a,depth+fold);
    }
    string diagnostics="[";
    void diagnose(const ir::Block &block,int depth) {
        for (const auto &s:block) {
            for (const auto &e:s.args) inspect(e,depth+(s.kind==ir::Kind::While));
            diagnose(s.body,depth+(s.kind==ir::Kind::For || s.kind==ir::Kind::While));
            diagnose(s.other,depth);
        }
    }
};
} // namespace report
