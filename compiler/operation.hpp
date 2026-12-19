#pragma once
#include "source.hpp"
#include <cstdint>
#include <optional>
#include <set>

// Bound, integer-only operation IR. Each read refers to a particular slot,
// never a user-supplied C++ identifier. An operation may only access its own
// point or the current cell of one bounded scan at a time.
namespace algorithm::body {
using std::string;
using std::vector;
enum class Code {
    Literal, First, Last, Value, Index, Cell,
    Add, Sub, Mul, Div, Rem, Min, Max, SumRange, MinRange, MaxRange
};
struct Node {
    Code code;
    Span span;
    int left=-1, right=-1;
    std::int64_t value=0;
};
struct Operation {
    Token name;
    vector<Token> params;
    vector<Node> nodes;
    bool write=false, range=false, wrapping=false, scans=false;

    // Classify the *whole* expression after binding. No unproved algebraic
    // simplification: dropping a checked subexpression could hide a failure.
    string shape() const {
        const auto &root=nodes.back();
        const auto is=[&](int id,Code code) { return id>=0 && nodes[id].code==code; };
        if (write) {
            if (!range && root.code==Code::Value) return "set";
            if (range && wrapping && root.code==Code::Add &&
                ((is(root.left,Code::Cell) && is(root.right,Code::Value)) ||
                 (is(root.left,Code::Value) && is(root.right,Code::Cell)))) return "add";
            return "change";
        }
        if (!range && root.code==Code::Cell) return "get";
        if (range && is(root.left,Code::Cell)) {
            if (root.code==Code::MinRange) return "min";
            if (wrapping && root.code==Code::SumRange) return "sum";
        }
        return "evaluate";
    }
};

class Parser {
    const Token &state;
    Operation op;
    string index;
    bool iterating=false;

    static Token name(Tokens &t) {
        auto n=t.next();
        if (n.kind!=TokenKind::Name || n.text=="for" || n.text=="in" ||
            n.text=="true" || n.text=="false")
            fail(n.span,"expected operation identifier");
        return n;
    }
    void bind(const Token &n) {
        if (n.text==state.text) fail(n.span,"operation name conflicts with state");
        for (const auto &p:op.params)
            if (p.text==n.text) fail(n.span,"duplicate operation parameter or loop index");
    }
    int node(Code code, Span at, int left=-1, int right=-1, std::int64_t value=0) {
        if (op.nodes.size()>=256) fail(at,"operation expression exceeds 256 nodes");
        op.nodes.push_back({code,at,left,right,value});
        return int(op.nodes.size())-1;
    }
    void range(Tokens &t) {
        t.need(op.params[0].text);
        t.need("..<");
        t.need(op.params[1].text);
    }
    // Determine the single binder before resolving the expression to its left.
    // No nested scans: a Direct call remains at most linear in the state size.
    std::optional<Token> binder(Tokens t) {
        int depth=0;
        while (t.here().kind!=TokenKind::Eol) {
            if (depth==0) {
                if (t.eat("for")) return name(t);
                if (t.at(")") || t.at(",")) break;
            }
            if (t.at("(")) ++depth;
            if (t.at(")")) --depth;
            t.next();
        }
        return {};
    }
    int function(Tokens &t, const Token &fn, int depth) {
        auto at=fn.span;
        const auto &s=fn.text;
        if (s!="sum" && s!="min" && s!="max")
            fail(at,"only pure sum, min and max are allowed in operation bodies");
        bool slice=t.at(state.text) && t.here(1).text=="[" && t.here(3).text=="..<";
        auto loop=binder(t);
        if (slice || loop) {
            if (op.write || !op.range || iterating)
                fail(at,"reduction requires a range query without a nested scan");
            int term;
            if (loop) {
                bind(*loop);
                index=loop->text;
                iterating=true;
                term=expr(t,depth+1);
                iterating=false;
                index.clear();
                t.need("for"); t.need(loop->text); t.need("in"); range(t);
            } else {
                t.need(state.text); t.need("["); range(t); t.need("]");
                term=node(Code::Cell,at);
            }
            t.need(")");
            op.scans=true;
            auto k=s=="sum"?Code::SumRange:s=="min"?Code::MinRange:Code::MaxRange;
            return node(k,at,term);
        }
        if (s=="sum") fail(at,"expected sum over the declared state range");
        auto a=expr(t,depth+1);
        t.need(",");
        auto b=expr(t,depth+1);
        t.need(")");
        return node(s=="min"?Code::Min:Code::Max,at,a,b);
    }
    int atom(Tokens &t, int depth) {
        auto n=t.next();
        auto at=n.span;
        if (n.text=="(") {
            int inner=expr(t,depth+1);
            t.need(")");
            return inner;
        }
        if (n.kind==TokenKind::Decimal || (n.text=="-" && t.here().kind==TokenKind::Decimal)) {
            string digits=n.text=="-"?"-"+t.take():n.text;
            try { return node(Code::Literal,at,-1,-1,std::stoll(digits)); }
            catch (const std::out_of_range &) { fail(at,"operation literal outside int64 range"); }
        }
        if (n.text=="-" || n.text=="+") {
            int operand=expr(t,depth+1,3);
            return n.text=="+" ? operand : node(Code::Sub,at,node(Code::Literal,at),operand);
        }
        if (n.kind!=TokenKind::Name) fail(at,"expected integer expression in operation");
        if (t.eat("(")) return function(t,n,depth);
        if (n.text==state.text) {
            if (index.empty()) fail(at,"state read requires a bound cell");
            t.need("["); t.need(index); t.need("]");
            return node(Code::Cell,at);
        }
        if (n.text==op.params[0].text) return node(Code::First,at);
        if (op.range && n.text==op.params[1].text) return node(Code::Last,at);
        if (op.write && n.text==op.params.back().text) return node(Code::Value,at);
        if (iterating && n.text==index) return node(Code::Index,at);
        fail(at,"unbound name in operation '"+n.text+"'");
    }
    static Code binary(const Token &n) {
        switch (n.text.front()) {
        case '+': return Code::Add;
        case '-': return Code::Sub;
        case '*': return Code::Mul;
        case '/': return Code::Div;
        case '%': return Code::Rem;
        default: fail(n.span,"invalid operation arithmetic");
        }
    }
    int expr(Tokens &t,int depth=0,int minLevel=0) {
        if (depth>64) fail(t.here().span,"operation expression too deep");
        int result=atom(t,depth);
        for (;;) {
            int level=t.at("+")||t.at("-")?1:t.at("*")||t.at("/")||t.at("%")?2:-1;
            if (level<minLevel) return result;
            auto sign=t.next();
            int rhs=expr(t,depth+1,level+1);
            result=node(binary(sign),sign.span,result,rhs);
        }
    }
    void store(Tokens &t) {
        t.need(state.text); t.need("["); t.need(index); t.need("]");
        auto sign=t.next();
        if (sign.text!="=" && sign.text!="+=" && sign.text!="-=" && sign.text!="*=" &&
            sign.text!="/=" && sign.text!="%=") fail(sign.span,"expected operation assignment");
        int old=sign.text=="="?-1:node(Code::Cell,sign.span);
        int rhs=expr(t);
        if (old>=0) node(binary(sign),sign.span,old,rhs);
        t.end();
    }

  public:
    explicit Parser(const Token &state):state(state) {}
    Operation parse(Tokens &t, const vector<Line> &lines, size_t &pos, bool wrap) {
        if (state.text.empty()) fail(t.here().span,"declare state before operation bodies");
        op.wrapping=wrap;
        op.name=name(t);
        t.need("(");
        do {
            auto p=name(t); bind(p);
            op.params.push_back(p);
        } while (t.eat(","));
        t.need(")"); t.need(":"); t.end();
        if (pos>=lines.size() || lines[pos].indent<=t.l.indent)
            fail(op.name.span,"expected an indented operation body");
        Tokens b{lines[pos++]};
        op.write=!b.eat("return");
        size_t axes=op.params.size()-size_t(op.write);
        if (axes!=1 && axes!=2) fail(op.name.span,op.write?
            "update requires (index, value) or (first, last, value)":
            "query requires (index) or (first, last)");
        op.range=axes==2;
        if (!op.range) index=op.params[0].text;
        if (!op.write) {
            expr(b);
            b.end();
        } else if (!op.range) store(b);
        else {
            b.need("forall");
            auto i=name(b); bind(i);
            b.need("in"); range(b); b.need(":"); b.end();
            index=i.text;
            iterating=op.scans=true;
            if (pos>=lines.size() || lines[pos].indent<=b.l.indent)
                fail(i.span,"expected an indented cell assignment");
            Tokens assignment{lines[pos++]};
            store(assignment);
        }
        if (pos<lines.size() && lines[pos].indent>t.l.indent)
            fail(lines[pos].t.front().span,"operation permits exactly one return or update");
        return std::move(op);
    }
};
} // namespace algorithm::body
