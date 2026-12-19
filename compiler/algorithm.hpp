#pragma once
#include "source.hpp"
#include "operation.hpp"
#include <algorithm>
#include <map>
#include <set>

namespace algorithm {
using std::string;
using std::vector;

struct Cost {
    Token metric, goal;
};
struct Specification {
    Token name, state, update, query;
    vector<Cost> costs;
    bool verify = false, versions = false;
    std::optional<body::Operation> modification, observation;
    string updateKind() const { return modification ? modification->shape() : update.text; }
    string queryKind() const { return observation ? observation->shape() : query.text; }
};
struct Strategy {
    Token owner, implementation;
};
struct Candidate {
    string name, update, query, space, reason;
    bool eligible;
};
struct Instance {
    Token name, owner, requested;
    string selected, reason;
    vector<Candidate> candidates;
    int symbol = -1;
};
struct Program {
    std::map<string, Specification> specs;
    std::map<string, Strategy> strategies;
    std::map<int, Instance> declarations;
    vector<Cost> goals;
    const Specification &spec(const Token &owner) const {
        auto it = specs.find(owner.text);
        if (it == specs.end()) fail(owner.span,"unknown algorithm '" + owner.text + "'");
        return it->second;
    }
    const Instance &binding(int symbol) const {
        for (const auto &[_,i] : declarations)
            if (i.symbol == symbol) return i;
        throw std::logic_error("unbound collection");
    }
    void select(bool reference);
};

inline Token identifier(Tokens &t) {
    Token n=t.next();
    if (n.kind!=TokenKind::Name) fail(n.span,"expected a name");
    return n;
}
inline void cost(Tokens &t, vector<Cost> &goals, bool global) {
    auto m=identifier(t), b=identifier(t);
    if (m.text!="space" && (global ? m.text!="time" : (m.text!="query" && m.text!="update")))
        fail(m.span,"invalid cost metric");
    if (b.text!="constant" && b.text!="log" && b.text!="linear" && b.text!="nlogn" && b.text!="quadratic")
        fail(b.span,"expected constant, log, linear, nlogn or quadratic");
    for (const auto &c:goals)
        if (c.metric.text==m.text) fail(m.span,"duplicate cost goal");
    goals.push_back({m,b});
}
inline void operation(Tokens &t, Token &op, bool write) {
    if (!op.text.empty()) fail(t.here().span,"duplicate operation");
    op=identifier(t);
    const auto &n=op.text;
    if (write ? (n!="add" && n!="set") : (n!="sum" && n!="min" && n!="get"))
        fail(op.span,"unsupported collection operation");
    t.need("(");
    int arity=n=="add" ? 3 : n=="get" ? 1 : 2;
    std::set<string> names;
    for (int i=0; i<arity; i++) {
        if (i) t.need(",");
        Token arg=identifier(t);
        if (!names.insert(arg.text).second) fail(arg.span,"duplicate operation parameter");
    }
    t.need(")");
}
inline Specification specification(const Token &name, const vector<Line> &lines, size_t &pos) {
    Specification s{};
    s.name=name;
    bool wrap=false;
    const int indent=pos<lines.size()?lines[pos].indent:0;
    while (pos<lines.size() && lines[pos].indent>0) {
        Tokens t{lines[pos++]};
        if (t.l.indent!=indent) fail(t.here().span,"unexpected algorithm indentation");
        if (t.eat("state")) {
            if (!s.state.text.empty()) fail(t.here().span,"duplicate algorithm state");
            s.state=identifier(t);
            t.need(":"); t.need("int"); t.need("["); t.need("]");
            wrap=t.eat("wrapping");
        } else if (t.eat("operation")) {
            auto op=body::Parser(s.state).parse(t,lines,pos,wrap);
            Token &slot=op.write?s.update:s.query;
            if (!slot.text.empty()) fail(op.name.span,"duplicate operation");
            slot=op.name;
            (op.write?s.modification:s.observation)=std::move(op);
        } else if (t.eat("update")) operation(t,s.update,true);
        else if (t.eat("query")) operation(t,s.query,false);
        else if (t.eat("cost")) cost(t,s.costs,false);
        else if (t.eat("versions")) {
            if (s.versions) fail(t.l.t.front().span,"duplicate versions");
            s.versions=true;
        } else if (t.eat("verify")) {
            if (s.verify) fail(t.here().span,"duplicate reference");
            t.need("reference"); t.need("Direct");
            s.verify=true;
        } else fail(t.here().span,"expected state, update, query, cost or verify");
        t.end();
    }
    if (s.state.text.empty() || s.query.text.empty()) fail(name.span,"expected state and query");
    if (s.observation || s.modification) {
        if (!s.observation || (!s.update.text.empty() && !s.modification))
            fail(name.span,"cannot mix signatures and operation bodies");
        if (s.versions) fail(name.span,"versions require built-in signatures");
        if (s.update.text==s.query.text) fail(s.query.span,"operation names must be distinct");
    } else if ((s.query.text=="sum" || s.update.text=="add") && !wrap)
        fail(s.state.span,"sum and add require explicit wrapping state");
    if (s.versions && (s.query.text!="sum" || s.update.text!="set"))
        fail(name.span,"versions require set and sum");
    if (!s.observation && s.query.text=="min" && s.update.text=="add")
        fail(s.update.span,"wrapping addition is not order preserving");
    for (const auto &c:s.costs)
        if (s.update.text.empty() && c.metric.text=="update") fail(c.metric.span,"no update declared");
    return s;
}

// Keep source coordinates. The ordinary parser sees only the binding and its
// initializer. HIR resolves this declaration by source line before any copy.
inline Program parse(vector<Line> &lines) {
    Program p;
    vector<Line> body;
    for (size_t i=0; i<lines.size();) {
        Line &l=lines[i++];
        Tokens t{l};
        if (l.indent!=0 || t.here(1).kind!=TokenKind::Name) {
            body.push_back(std::move(l));
            continue;
        }
        if (t.eat("algorithm")) {
            auto n=identifier(t);
            t.need(":"); t.end();
            if (!p.specs.emplace(n.text,specification(n,lines,i)).second)
                fail(n.span,"duplicate algorithm");
        } else if (t.eat("strategy")) {
            auto n=identifier(t);
            t.need("for");
            auto owner=identifier(t);
            t.need(":"); t.end();
            if (i==lines.size() || !lines[i].indent) fail(n.span,"expected strategy body");
            Tokens u{lines[i++]};
            u.need("implement"); u.need("using");
            Strategy strategy{owner,identifier(u)};
            u.end();
            if (!p.strategies.emplace(n.text,strategy).second) fail(n.span,"duplicate strategy");
        } else if (t.eat("collection")) {
            auto n=identifier(t);
            Token eq=t.here();
            t.need("=");
            auto owner=identifier(t);
            t.need("(");
            auto init=identifier(t);
            t.need(")"); t.need("using");
            auto requested=identifier(t);
            t.end();
            p.declarations.emplace(l.no,Instance{n,owner,requested,{},{},{}});
            body.push_back({l.no,l.indent,{n,eq,init},l.eol});
        } else if (t.eat("cost")) {
            cost(t,p.goals,true); t.end();
        } else body.push_back(std::move(l));
    }
    lines=std::move(body);
    return p;
}

inline vector<Candidate> alternatives(const Specification &s) {
    const bool add=s.updateKind()=="add", set=s.updateKind()=="set", frozen=s.update.text.empty();
    const bool sum=s.queryKind()=="sum", get=s.queryKind()=="get", minimum=s.queryKind()=="min";
    string point="O(1)", log="O(log N)", linear="O(N)", none="-";
    if (s.versions) return {
        {"PersistentTree",log,log,"O(N + U log N)","path copying, immutable version roots",true},
        {"Direct",point,"O(N * (U+1))","O(N + U)","latest applicable write per point",true}
    };
    vector<Candidate> choices={
        {"PrefixSum",none,point,linear,"immutable sums in the additive group",frozen && sum},
        {"SparseTable",none,point,"O(N log N)","immutable idempotent minimum",frozen && minimum},
        {"Fenwick",log,log,linear,"point assignment via delta or range add via differences",
            (set && sum) || (add && get)},
        {"TwoFenwick",log,log,linear,"two moments of additive differences",add && sum},
        {"LazySegmentTree",log,log,linear,"length distributes over range addition",add && sum},
        {"SegmentTree",frozen?none:log,log,linear,"associative reduction with single writes",
            (frozen || set) && (minimum || sum)},
        {"Direct",add?linear:set?point:none,get?point:linear,linear,"element-wise semantics",true}
    };
    if (s.observation) {
        const bool fallback=s.updateKind()=="change" || s.queryKind()=="evaluate";
        for (auto &c:choices) {
            if (c.name=="Direct") {
                c.update=frozen?none:s.modification->scans?linear:point;
                c.query=s.observation->scans?linear:point;
                c.reason="evaluate the bound operation bodies in source order";
            } else if (fallback) {
                c.eligible=false;
                c.reason="an exact structural match for all operations and arithmetic checks";
            } else if (c.eligible)
                c.reason="verified operation shape ("+s.updateKind()+","+s.queryKind()+"), "+c.reason;
        }
    }
    return choices;
}
inline void Program::select(bool reference) {
    for (const auto &[name,st]:strategies) {
        auto options=alternatives(spec(st.owner));
        bool found=false;
        for (const auto &o:options) {
            if (o.name==name || name=="auto") fail(st.owner.span,"reserved strategy name");
            found |= o.eligible && o.name==st.implementation.text;
        }
        if (!found) fail(st.implementation.span,"incompatible implementation");
    }
    for (auto &[_,i]:declarations) {
        if (i.symbol<0) fail(i.name.span,"unresolved collection binding");
        const auto &s=spec(i.owner);
        i.candidates=alternatives(s);
        string request=i.requested.text;
        if (auto it=strategies.find(request); it!=strategies.end()) {
            if (it->second.owner.text!=i.owner.text) fail(i.requested.span,"strategy belongs to another algorithm");
            request=it->second.implementation.text;
        }
        for (auto &c:i.candidates) {
            if (!c.eligible) c.reason="requires "+c.reason;
            else if (i.selected.empty() && (request=="auto" || request==c.name)) {
                i.selected=c.name;
                i.reason=(request=="auto"?"first eligible online plan: ":"explicit plan: ")+c.reason;
            }
        }
        if (i.selected.empty()) fail(i.requested.span,"unknown or incompatible strategy");
        if (reference) {
            i.selected="Direct";
            i.reason=s.observation?"reference override: evaluate operation bodies":
                                   "reference override: element-wise semantics";
        }
    }
}
} // namespace algorithm
