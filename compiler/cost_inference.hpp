#pragma once
#include "cost.hpp"
#include "jobs.hpp"
#include <bit>
#include <charconv>

// A separate abstract interpretation of the selected IR. Never feeds the
// optimizer or the profile v1 counters. All sums and products are nonnegative.
namespace inference {
using namespace ir;
using cost::Bound;
using cost::U;
using std::string;
using std::to_string;
using jobs::quote;

#include "cost_growth.hpp"
inline U magnitude(std::int64_t x) { return x<0 ? U(0)-U(x) : U(x); }
inline Amount one() { return Amount::number(1); }

struct Usage {
    Amount work=one(), auxiliary, frames, calls, iterations, arrays, cells;
    static Usage unknown() {
        auto u = Amount::unknown();
        return {u,u,u,u,u,u,u};
    }
    // Adjacent arrays may remain live in the same lexical scope. A branch
    // takes one side. A loop releases the body's locals on every back edge.
    void add(const Usage &b, bool branch=false) {
        auto merge = [branch](Amount x, Amount y) { return branch ? join(x,y) : x+y; };
        work=merge(work,b.work);
        auxiliary=merge(auxiliary,b.auxiliary);
        frames=join(frames,b.frames);
        calls=merge(calls,b.calls);
        iterations=merge(iterations,b.iterations);
        arrays=merge(arrays,b.arrays);
        cells=merge(cells,b.cells);
    }
    void multiply(Amount n, bool recursive=false) {
        work=work*n;
        calls=calls*n;
        iterations=iterations*n;
        arrays=arrays*n;
        cells=cells*n;
        if (recursive || n.upper==0) {
            frames=frames*n;
            auxiliary=auxiliary*n;
        }
    }
    Amount space() const { return auxiliary+frames+one(); }
    string json() const {
        return "\"worst\":"+quote(work.growth())+",\"extra_space\":"+quote(space().growth())+
               ",\"calls\":"+calls.json()+",\"stack_frames\":"+frames.json()+
               ",\"iterations\":"+iterations.json()+",\"array_allocations\":"+arrays.json()+
               ",\"array_cells\":"+cells.json()+",\"auxiliary_cells\":"+auxiliary.json()+
               ",\"array_payload_bytes\":"+(cells*Amount::number(8)).json()+
               ",\"auxiliary_payload_bytes\":"+(auxiliary*Amount::number(8)).json();
    }
};

inline bool variable(const Expr &x, int id) { return x.op==Op::Var && x.id==id; }
inline bool literal(const Expr &x, const string &s) { return x.op==Op::Int && x.type==Type::Int && x.text==s; }
inline bool atLeast(const Expr &x, U minimum) {
    if (x.op!=Op::Int || x.type!=Type::Int) return false;
    U n;
    auto end=x.text.data()+x.text.size();
    auto result=std::from_chars(x.text.data(),end,n);
    return result.ec==std::errc() && result.ptr==end && n>=minimum;
}
struct Shape {
    Amount lo=Amount::unknown(), end=Amount::unknown(), cells=Amount::unknown();
};
struct Environment {
    std::map<int,Amount> values;
    std::map<int,Shape> arrays;
    std::set<int> modified, nonnegative;
    explicit Environment(const Block &b) {
        cost::Facts facts;
        facts.writes(b);
        modified=std::move(facts.modified);
    }
    void bind(int id, Amount value, bool positiveOrZero=false) {
        if (modified.contains(id)) return;
        values[id]=value;
        if (positiveOrZero) nonnegative.insert(id);
    }
    bool unsignedValue(const Expr &x) const {
        return atLeast(x,0) || (x.op==Op::Var && nonnegative.contains(x.id)) ||
               (x.op==Op::Builtin && x.text=="len");
    }
    Amount size(const Expr &x) const {
        if (x.type!=Type::Int) return Amount::unknown();
        if (x.op==Op::Int) {
            std::int64_t n;
            auto end=x.text.data()+x.text.size();
            auto result=std::from_chars(x.text.data(),end,n);
            return result.ec==std::errc() && result.ptr==end ? Amount::number(magnitude(n)) : Amount::unknown();
        }
        if (x.op==Op::Var && values.contains(x.id)) return values.at(x.id);
        if (x.args.empty()) return Amount::unknown();
        const auto &a=x.args.front();
        if (x.op==Op::Builtin && a.op==Op::Var && arrays.contains(a.id)) {
            const auto &shape=arrays.at(a.id);
            if (x.text=="len") return shape.cells;
            if (x.text=="lo") return shape.lo;
            if (x.text=="end") return shape.end;
        }
        if (x.op==Op::Unary && (x.text=="+" || x.text=="-")) return size(a);
        if (x.op==Op::Builtin && x.text=="closed_end") return size(a)+one();
        if (x.args.size()!=2) return Amount::unknown();
        const auto &b=x.args.back();
        if (x.op==Op::Binary) {
            if (x.text=="+" || x.text=="-") return size(a)+size(b);
            if (x.text=="*") return size(a)*size(b);
            if (x.text=="/" && atLeast(b,1)) return size(a);
        }
        if (x.op==Op::Builtin && (x.text=="min" || x.text=="max")) return join(size(a),size(b));
        return Amount::unknown();
    }
    Amount width(const Expr &a,const Expr &b) const {
        return size(a)+size(b);
    }
};

// Only the final return expression may contain the unique recursive edge.
// A self call inside a fold can execute more than once per frame.
inline bool contains(const Expr &x, int id) {
    if (x.op==Op::Call && x.id==id) return true;
    for (const auto &a:x.args) if (contains(a,id)) return true;
    return false;
}
inline bool contains(const Stmt &s,int id) {
    for (const auto &x:s.args) if (contains(x,id)) return true;
    for (const auto &x:s.body) if (contains(x,id)) return true;
    for (const auto &x:s.other) if (contains(x,id)) return true;
    return false;
}
inline bool unique(const Expr &x, int id, const Expr *&site) {
    if (x.op==Op::Call && x.id==id) {
        if (site) return false;
        site=&x;
    }
    if (x.op==Op::Builtin && x.text.starts_with("fold:")) return !contains(x,id);
    for (const auto &a:x.args) if (!unique(a,id,site)) return false;
    return true;
}

inline Amount recurrence(const Function &f,Environment &env,const Expr *&edge) {
    if (f.body.size()<2 || f.params.size()!=1 || f.types[0]!=Type::Int ||
        f.body.back().kind!=Kind::Return || f.body.back().args.size()!=1) return Amount::unknown();
    const int id=f.params[0];
    if (!env.values.contains(id)) return Amount::unknown();
    const Stmt &guard=f.body.front();
    if (guard.kind!=Kind::If || guard.body.size()!=1 || guard.body[0].kind!=Kind::Return ||
        !guard.other.empty()) return Amount::unknown();
    const auto &test=guard.args[0];
    if (test.op!=Op::Binary || !variable(test.args[0],id)) return Amount::unknown();
    const bool includesNegative=(test.text=="<=" && atLeast(test.args[1],0)) ||
                                (test.text=="<" && atLeast(test.args[1],1));
    if (!includesNegative && !(test.text=="==" && literal(test.args[1],"0"))) return Amount::unknown();
    for (size_t i=0;i+1<f.body.size();++i)
        if (contains(f.body[i],f.id)) return Amount::unknown();
    const Expr *site=nullptr;
    if (!unique(f.body.back().args[0],f.id,site) || !site || site->args.size()!=1) return Amount::unknown();
    const auto &step=site->args[0];
    if (step.op!=Op::Binary || !variable(step.args[0],id) || !atLeast(step.args[1],1)) return Amount::unknown();
    const auto n=env.values.at(id);
    if (step.text=="/" && atLeast(step.args[1],2)) {
        edge=site;
        return bits(n)+one();
    }
    if (step.text=="-" && (includesNegative ||
        (env.nonnegative.contains(id) && literal(step.args[1],"1")))) {
        // x <= 0 is checked in the *next* frame. With k > 1, the final
        // argument may be 1-k, and the base expression can observe it.
        if (atLeast(step.args[1],2)) {
            env.values[id]=join(n,env.size(step.args[1]));
            env.nonnegative.erase(id);
        }
        edge=site;
        return n+one();
    }
    return Amount::unknown();
}

inline bool skipsStep(const Block &b, int id, const Stmt *step) {
    for (const auto &s:b) {
        if (&s==step) continue;
        if (s.kind==Kind::Continue ||
            ((s.kind==Kind::Scope || s.kind==Kind::Store) && variable(s.args[0],id)) ||
            skipsStep(s.body,id,step) || skipsStep(s.other,id,step)) return true;
    }
    return false;
}
inline Amount whileBound(const Stmt &s, const Stmt *initial, const Environment &env) {
    if (!initial || initial->kind!=Kind::Let || initial->args.size()!=1 || s.body.empty())
        return Amount::unknown();
    int id=initial->id;
    const auto &test=s.args[0];
    const auto &last=s.body.back();
    if (test.op!=Op::Binary || !variable(test.args[0],id) ||
        last.kind!=Kind::Store || !variable(last.args[0],id) || skipsStep(s.body,id,&last))
        return Amount::unknown();
    const auto &rhs=last.args[1];
    const auto &bound=test.args[1];
    const auto start=env.size(initial->args[0]);
    const auto shift=start+env.size(bound);
    const bool up=test.text=="<" || test.text=="<=";
    const bool down=test.text==">" || test.text==">=";
    const bool plain=last.op=="=" && rhs.op==Op::Binary && variable(rhs.args[0],id);
    auto step=[&](const string &op,U min) {
        return (last.op==op+"=" && atLeast(rhs,min)) ||
               (plain && rhs.text==op && atLeast(rhs.args[1],min));
    };
    if ((up && step("+",1)) || (down && step("-",1)))
        return test.text.size()==1 ? shift : shift+one();
    if (up && atLeast(initial->args[0],1) && step("*",2)) return bits(env.size(bound));
    if (test.text==">" && literal(bound,"0") && step("/",2)) return bits(start);
    return Amount::unknown();
}

struct Analysis {
    const Program &p;
    analysis::Ranges ranges;
    std::map<int,const Function*> functions;
    std::set<int> active;
    const Expr *recursive=nullptr;
    std::set<string> notes, operations;
    int remaining=40000;
    std::map<int,unsigned> axes;
    std::set<int> rowTables;
    string axisRows, axisText;
    Usage total;

    explicit Analysis(const Program &program,bool firstOnly=false): p(program), ranges(analysis::inputs(p)) {
        for (auto &f:p.functions) functions[f.id]=&f;
        for (auto &s:p.main) if (s.kind==Kind::Read && s.op.empty()) {
            const auto index=unsigned(axes.size());
            if (index>=Amount::axisLimit) {
                note(s.span,"independent axis limit reached");
                break;
            }
            axes.emplace(s.id,index);
            if (index) { axisRows+=","; axisText+=", "; }
            axisRows+="{\"symbol\":"+quote(symbol(index))+",\"input\":"+quote(s.label)+
                ",\"line\":"+to_string(s.span.line)+",\"column\":"+to_string(s.span.column)+"}";
            axisText+=symbol(index)+" = max(1, |"+s.label+"|)";
            if (firstOnly) break;
        }
        // Recurrence planners may introduce specialised kernels without
        // explicit loop or allocation statements. Never infer from a stub.
        for (const auto &d:p.decisions) {
            if (d.rowArray<0) {
                total=reject(d.span,"separate DP plan, no whole-program rule");
                return;
            }
            rowTables.insert(d.rowArray);
        }
        total=block(p.main,Environment(p.main));
    }
    void note(Span where,const string &reason) {
        if (notes.size()<128) notes.insert("line "+to_string(where.line)+": "+reason);
    }
    Usage reject(Span where,const string &why) {
        note(where,why);
        return Usage::unknown();
    }
    void local(const Expr &x) {
        if (!x.text.starts_with("c:") || x.args.empty() || x.args[0].op!=Op::Var) return;
        auto it=p.composites.find(composite::value(x.args[0].type));
        if (it==p.composites.end() || operations.size()>=128) return;
        auto &k=it->second.kind;
        for (auto t:it->second.parts) if (!isScalar(t)) return;
        string op=x.text.substr(2);
        string worst="O(K)", amortized="UNKNOWN", expected="UNKNOWN", assumption;
        if (k=="Vector" && op=="push_back") {
            amortized="O(1)";
            assumption="successive appends, no intervening capacity changes";
        } else if ((k=="HashMap" || k=="HashSet") &&
                   (op=="contains" || op=="count" || op=="insert" || op=="put" || op=="erase")) {
            expected="O(1)";
            assumption="well-distributed keys, bounded load; updates averaged over growth";
        } else if ((k=="Map" || k=="Set") &&
                   (op=="contains" || op=="count" || op=="insert" || op=="put" || op=="erase")) {
            worst="O(log K)";
            assumption="ordered keys";
        } else return;
        operations.insert("{\"line\":"+to_string(x.span.line)+",\"operation\":"+quote(k+"."+op)+
            ",\"worst\":"+quote(worst)+",\"amortized\":"+quote(amortized)+
            ",\"expected\":"+quote(expected)+",\"assumption\":"+quote(assumption)+"}");
    }
    // A row describes one invocation in its caller's abstract environment.
    // Repeated visits may have different extents. Never merge by name.
    int context=-1;
    string callRows, callText;
    unsigned recorded=0;
    bool truncated=false;
    Usage call(const Expr &x,const Environment &env) {
        auto parent=context;
        context=x.id;
        auto usage=callee(x,env);
        context=parent;
        if (recorded==128) {
            truncated=true;
            return usage;
        }
        ++recorded;
        auto caller=parent<0 ? string("<main>") : functions.at(parent)->name;
        auto target=functions.contains(x.id) ? functions.at(x.id)->name : string("<unknown>");
        bool edge=&x==recursive;
        if (!callRows.empty()) callRows+=",";
        callRows+="{\"caller\":"+quote(caller)+",\"callee\":"+quote(target)+
                  ",\"line\":"+to_string(x.span.line)+",\"column\":"+to_string(x.span.column)+
                  ",\"recursive_edge\":"+(edge?"true":"false")+
                  ",\"per_invocation\":"+(edge?string("null"):"{"+usage.json()+"}")+"}";
        callText+="line "+to_string(x.span.line)+" "+caller+" -> "+target+
                  (edge?" recursive edge (included in parent)":" per invocation "+usage.work.growth()+
                   ", extra "+usage.space().growth())+"\n";
        return usage;
    }
    // Bound a value passed from one scalar adapter to the next. Traverse
    // each argument once and refuse effects, nontrivial bodies and cycles.
    int resultBudget=10000;
    Amount resultSize(const Expr &x,const Environment &env,unsigned depth=0) {
        if (depth>=32 || resultBudget<=0 || x.type!=Type::Int) return Amount::unknown();
        --resultBudget;
        if (x.op==Op::Call) {
            if (!functions.contains(x.id) || active.contains(x.id)) return Amount::unknown();
            const auto &f=*functions.at(x.id);
            if (f.external || f.body.size()!=1 || f.body[0].kind!=Kind::Return ||
                f.body[0].args.size()!=1 || f.result!=Type::Int) return Amount::unknown();
            Environment inner(f.body);
            for (std::size_t i=0;i<x.args.size();++i) {
                if (f.types[i]!=Type::Int) return Amount::unknown();
                inner.bind(f.params[i],resultSize(x.args[i],env,depth+1));
            }
            active.insert(x.id);
            auto result=resultSize(f.body[0].args[0],inner,depth+1);
            active.erase(x.id);
            return result;
        }
        if (x.op==Op::Binary && (x.text=="+" || x.text=="-" || x.text=="*")) {
            auto l=resultSize(x.args[0],env,depth+1);
            auto r=resultSize(x.args[1],env,depth+1);
            return x.text=="*" ? l*r : l+r;
        }
        return env.size(x);
    }
    Usage callee(const Expr &x,const Environment &env) {
        if (&x==recursive) return {};
        if (active.contains(x.id)) return reject(x.span,"unproved recursive edge");
        if (!functions.contains(x.id) || functions[x.id]->external)
            return reject(x.span,"external call without a cost model");
        if (active.size()>=48 || remaining<=0) return reject(x.span,"call analysis budget reached");
        auto &f=*functions[x.id];
        Environment inner(f.body);
        for (size_t i=0;i<x.args.size();++i) {
            const auto &arg=x.args[i];
            if (isScalar(f.types[i])) inner.bind(f.params[i],resultSize(arg,env),env.unsignedValue(arg));
            else if (isView(f.types[i]) && arg.op==Op::Var && env.arrays.contains(arg.id))
                inner.arrays[f.params[i]]=env.arrays.at(arg.id);
            else return reject(x.span,"unsupported parameter representation in "+f.name);
        }
        const Expr *saved=recursive;
        recursive=nullptr;
        auto depth=recurrence(f,inner,recursive);
        active.insert(x.id);
        auto u=block(f.body,inner);
        active.erase(x.id);
        u.calls=u.calls+one();
        u.frames=u.frames+one();
        if (recursive) {
            note(x.span,f.name+" direct recursion depth <= "+depth.growth());
            u.multiply(depth,true);
        }
        recursive=saved;
        return u;
    }
    Usage expression(const Expr &x,const Environment &env) {
        if (remaining--<=0) return reject(x.span,"IR analysis budget reached");
        local(x);
        Usage u;
        if (x.op==Op::Builtin && x.text.starts_with("fold:") && isScalar(x.type)) {
            const auto &a=x.args;
            if (a.size()==5 && !env.arrays.contains(a[4].id))
                return reject(x.span,"unsupported reduction input");
            u.add(expression(a[0],env));
            u.add(expression(a[1],env));
            Environment inner=env;
            const auto n=env.width(a[0],a[1]);
            const auto index=join(env.size(a[0]),env.size(a[1]));
            inner.bind(a.size()==5 ? x.foldIndex : x.id,index);
            Usage body=expression(a[2],inner);
            body.add(expression(a[3],inner));
            body.iterations=body.iterations+one();
            body.multiply(n);
            if (!n.known()) note(x.span,"unresolved reduction extent");
            u.add(body);
            return u;
        }
        for (const auto &arg:x.args) u.add(expression(arg,env));
        if (x.op==Op::Var && (env.arrays.contains(x.id) || x.type==Type::Domain)) return u;
        if (!isScalar(x.type) && x.type!=Type::Void) return reject(x.span,"unmodelled data representation");
        if (x.op==Op::Call) u.add(call(x,env));
        if (x.op==Op::Builtin) {
            if (cost::scan(x) && env.arrays.contains(x.args[0].id))
                u.work=u.work+env.arrays.at(x.args[0].id).cells;
            else if (x.text!="len" && x.text!="lo" && x.text!="end" && x.text!="closed_end" &&
                     x.text!="when" && x.text!="abs" && !x.text.starts_with("chain ") &&
                     !((x.text=="min" || x.text=="max") && x.args.size()==2) &&
                     cost::operation(x)!=cost::Arithmetic)
                return reject(x.span,"missing worst-case rule for "+x.text);
        }
        return u;
    }
    Usage block(const Block &b, Environment env) {
        Usage total;
        const Stmt *previous=nullptr;
        for (const auto &s:b) {
            if (remaining--<=0) return reject(s.span,"IR analysis budget reached");
            Usage args;
            for (const auto &x:s.args) args.add(expression(x,env));
            total.add(args);
            const auto &a=s.args;
            using K=Kind;
            switch (s.kind) {
            case K::Read:
                if (!s.op.empty()) total.add(reject(s.span,"only scalar int input is modelled"));
                else if (active.empty() && axes.contains(s.id)) {
                    Bound upper;
                    if (ranges.contains(s.id)) {
                        auto r=ranges.at(s.id);
                        upper=std::max(magnitude(r.lo),magnitude(r.hi));
                    }
                    env.bind(s.id,Amount::input(axes.at(s.id),upper),ranges.contains(s.id) && ranges.at(s.id).lo>=0);
                }
                break;
            case K::Let:
                if (s.op=="collection" || a.empty() || !isScalar(a[0].type))
                    total.add(reject(s.span,"dynamic object storage is outside this model"));
                else env.bind(s.id,resultSize(a[0],env),env.unsignedValue(a[0]));
                break;
            case K::ReadArray:
            case K::Array:
            case K::Domain: {
                if (s.op=="rows" || s.op=="strings") {
                    total.add(reject(s.span,"non-integer array"));
                    break;
                }
                Shape shape{env.size(a[0]),env.size(a[1]),env.width(a[0],a[1])};
                if (s.kind!=K::Domain) {
                    Amount initialization=shape.cells;
                    // The planner allocates min(height,period) nonnegative
                    // rows. Charge initialization to height and live cells
                    // to the period. Both share the tighter numeric cap.
                    const auto &end=a[1];
                    if (rowTables.contains(s.id) && literal(a[0],"0") &&
                        end.op==Op::Builtin && end.text=="min" && end.args.size()==2) {
                        initialization=env.size(end.args[0]);
                        shape.cells=env.size(end.args[1]);
                        auto cap=initialization.upper;
                        if (shape.cells.upper && (!cap || *shape.cells.upper<*cap)) cap=shape.cells.upper;
                        shape.cells.upper=initialization.upper=cap;
                    }
                    for (size_t i=1;i<s.axes.size();++i) {
                        auto width=env.width(a[2*i],a[2*i+1]);
                        shape.cells=shape.cells*width;
                        initialization=initialization*width;
                    }
                    total.cells=total.cells+shape.cells;
                    total.arrays=total.arrays+one();
                    total.work=total.work+initialization;
                    if (s.kind==K::Array) total.auxiliary=total.auxiliary+shape.cells;
                }
                if (!shape.cells.known()) note(s.span,"unresolved array or domain extent");
                env.arrays[s.id]=shape;
                break;
            }
            case K::For:
            case K::While: {
                Environment inner=env;
                const bool counted=s.kind==K::For;
                const auto n=counted ? env.width(a[0],a[1]) : whileBound(s,previous,env);
                if (counted) inner.bind(s.id,join(env.size(a[0]),env.size(a[1])));
                auto body=block(s.body,inner);
                if (!counted) body.add(args);
                body.iterations=body.iterations+one();
                body.multiply(n);
                total.add(body);
                if (!n.known()) note(s.span,counted?"unresolved counted loop extent":"while progress not established");
                else if (!counted) note(s.span,"monotone while bound "+n.growth());
                break;
            }
            case K::If: {
                auto either=block(s.body,env);
                either.add(block(s.other,env),true);
                total.add(either);
                break;
            }
            case K::Scope:
                if (s.op=="rollback" || s.op=="custom_rollback") total.add(reject(s.span,"unmodelled rollback"));
                else total.add(block(s.body,env));
                break;
            case K::Break:
            case K::Continue:
            case K::Return:
                return total;
            case K::Store:
            case K::Effect:
            case K::FinishInput:
            case K::Print:
                break;
            default:
                total.add(reject(s.span,"unmodelled statement or instrumentation"));
            }
            previous=&s;
        }
        return total;
    }
    string scope() const {
        if (axes.size()>1) return axisText+", excludes input storage and external I/O";
        return axes.empty() ? "no scalar size parameter, excludes input storage and external I/O" :
            "N = max(1, absolute first top-level int input), excludes input storage and external I/O";
    }
    string reason(bool time) const {
        const auto value = time ? total.work : total.space();
        if (!value.known()) {
            for (const auto &s:notes)
                if (s.find("monotone while")==string::npos && s.find("direct recursion depth")==string::npos)
                    return s;
            return "unresolved input extent, effect or invocation";
        }
        if (value.goalIndex()<0) return "independent input dimensions cannot be bounded by N alone";
        if (!time) return "lexical array lifetimes and active ez function frames";
        if (!notes.empty()) return *notes.begin();
        return "IR traversal, array initialization and bounded invocations";
    }
    string json() const {
        string out="{\"version\":1,\"scope\":"+quote(scope())+","+total.json()+",\"operations\":[";
        for (auto &s:operations) {
            if (out.back()!='[') out+=",";
            out+=s;
        }
        out+="],\"notes\":[";
        for (auto &s:notes) {
            if (out.back()!='[') out+=",";
            out+=quote(s);
        }
        out+="]";
        if (axes.size()>1) {
            // Keep a comparable projection for historical N-only reports.
            const auto old=Analysis(p,true).total;
            out+=",\"axes\":["+axisRows+"],\"first_axis\":{\"worst\":"+quote(old.work.growth())+
                 ",\"extra_space\":"+quote(old.space().growth())+"}";
        }
        return out+"}";
    }
    string text() const {
        string out=scope()+"\n";
        auto print=[&](string label,Amount a) {
            out+=label+": "+a.growth()+", ceiling "+(a.upper?to_string(*a.upper):"UNKNOWN")+"\n";
        };
        print("Calls",total.calls);
        print("Stack frames",total.frames);
        print("Loop entries",total.iterations);
        print("Array constructions",total.arrays);
        print("Cumulative array cells",total.cells);
        print("Peak auxiliary cells",total.auxiliary);
        for (auto &s:notes) out+=s+"\n";
        for (auto &s:operations) out+="Local cost (K = container size) "+s+"\n";
        return out;
    }
};
} // namespace inference
