#pragma once
#include "parser.hpp"
#include <map>

namespace ast {
// Keep one site for every nontrivial sink, including nested consumers.
class Streams {
    using Env=std::map<string,string>;
    std::map<string,Function> sources;
    unsigned serial=0;
    Token fresh(Token t) {
        t.text="_$stream$"+std::to_string(serial++);
        return t;
    }
    static bool scalar(const string &s) {
        return s=="int" || s=="bool" || numeric_type::find(s).has_value();
    }
    static void rewrite(Expr &e,const Env &names) {
        if (e.form==Form::Name) {
            if (!names.contains(e.token.text)) fail(e.token.span,"free variable in generator");
            e.token.text=names.at(e.token.text);
        } else if (e.form!=Form::Number && e.form!=Form::Boolean && e.form!=Form::Group &&
                   e.form!=Form::Unary && e.form!=Form::Binary && e.form!=Form::Chain)
            fail(e.token.span,"generator expression must be scalar arithmetic or a predicate");
        for (auto &a:e.args) rewrite(a,names);
    }
    // Validate even unused declarations. Expansion repeats the traversal with
    // fresh names so nested producers never capture the consumer's locals.
    std::size_t prepare(Block &body, const Env &names, bool rename, bool loop=false) {
        std::size_t yields=0;
        for (auto &s:body) {
            if (s.type=="$yield") {
                rewrite(s.args.at(0),names);
                ++yields;
            } else if (s.kind==Kind::If && s.type.empty()) {
                rewrite(s.args.at(0),names);
                yields+=prepare(s.body,names,rename,loop);
                yields+=prepare(s.other,names,rename,loop);
            } else if (s.kind==Kind::For &&
                       (s.shape==Shape::HalfOpen || s.shape==Shape::Closed)) {
                for (auto &e:s.args) rewrite(e,names);
                auto inner=names;
                auto &index=s.names.at(0);
                const auto original=index.text;
                if (rename) index=fresh(index);
                inner[original]=index.text;
                yields+=prepare(s.body,inner,rename,true);
            } else if (s.kind==Kind::Break || s.kind==Kind::Continue) {
                if (!loop) fail(s.head.span,"generator loop control outside a range loop");
            } else {
                fail(s.head.span,"Generator requires at least one yield and only range loops, if or loop control");
            }
        }
        return yields;
    }
    void validate(Function &f) {
        auto types=type_syntax::parts(f.result.text);
        if (f.external || !f.generic.empty() || types.size()!=1 || !scalar(types[0]))
            fail(f.name.span,"Generator needs a concrete scalar type");
        Env names;
        for (auto &p:f.params) {
            if (!scalar(p.type.text)) fail(p.type.span,"expected scalar generator parameter");
            if (!names.emplace(p.name.text,p.name.text).second) fail(p.name.span,"duplicate generator parameter");
        }
        if (prepare(f.body,names,false)==0) fail(f.name.span,"Generator requires at least one yield");
    }
    // Preserve the original single-loop fast path byte for byte.
    static Stmt *direct(Block &body) {
        if (body.size()!=1 || body.front().kind!=Kind::For) return nullptr;
        auto *s=&body.front();
        while (s->body.size()==1 && s->other.empty()) {
            s=&s->body.front();
            if (s->type=="$yield") return s;
            if (s->kind!=Kind::If) break;
        }
        return nullptr;
    }
    // Multiple suspension sites share one consumer. Emit only ordinary
    // checked scalar operations and structured control flow, before HIR.
    // Labels are local to a stream. Label 0 means the producer is exhausted.
    class Resume {
        Streams &streams;
        Block &locals;
        Token pc,item;
        vector<Block> states;
        static Token tok(const string &text,Span at) {
            return {text,at,TokenKind::Name};
        }
        static Expr literal(std::size_t n,Span at) {
            return {Form::Number,{std::to_string(n),at,TokenKind::Decimal}};
        }
        static Expr name(Token n) { return {Form::Name,n}; }
        static Expr binary(Expr x,const string &op,Expr y,Span at) {
            return {Form::Binary,{op,at,TokenKind::Punctuation},{std::move(x),std::move(y)}};
        }
        static Stmt decl(Token n, const string &type,Expr value) {
            return {Kind::Decl,n,{n},type,Shape::None,{std::move(value)}};
        }
        static Stmt set(Token n,Expr value,Span at) {
            return {Kind::Store,{"=",at,TokenKind::Punctuation},{},{},Shape::None,
                    {name(n),std::move(value)}};
        }
        static Stmt branch(Expr test,Block yes,Block no,Span at) {
            return {Kind::If,tok("if",at),{},{},Shape::None,{std::move(test)},std::move(yes),std::move(no)};
        }
        Stmt jump(std::size_t dst,Span at) const {
            return set(pc,literal(dst,at),at);
        }
        std::size_t add(Block b) {
            states.push_back(std::move(b));
            return states.size();
        }
        // Build backwards so each site knows its continuation. The entry
        // number and the chosen successors preserve source evaluation order.
        std::size_t lower(Block &b,std::size_t next,std::size_t leave=0,std::size_t advance=0) {
            for (auto it=b.rbegin();it!=b.rend();++it) {
                auto &s=*it;
                const auto at=s.head.span;
                if (s.type=="$yield") {
                    next=add({set(item,std::move(s.args[0]),at),jump(next,at),
                              {Kind::Break,tok("break",at)}});
                } else if (s.kind==Kind::If) {
                    auto no=lower(s.other,next,leave,advance);
                    auto yes=lower(s.body,next,leave,advance);
                    next=add({branch(std::move(s.args[0]),{jump(yes,at)},{jump(no,at)},at)});
                } else if (s.kind==Kind::For) {
                    auto index=s.names[0], end=streams.fresh(s.head);
                    locals.push_back(decl(index,"int",literal(0,at)));
                    locals.push_back(decl(end,"int",literal(0,at)));
                    auto step=add({});
                    auto body=lower(s.body,step,next,step);
                    auto test=add({branch(binary(name(index),"<",name(end),at),
                                          {jump(body,at)},{jump(next,at)},at)});
                    states[step-1]={set(index,binary(name(index),"+",literal(1,at),at),at),
                                    jump(test,at)};
                    auto hi=std::move(s.args[1]);
                    auto bound=hi.token.span;
                    if (s.shape==Shape::Closed)
                        hi=binary(std::move(hi),"+",literal(1,bound),bound);
                    next=add({set(index,std::move(s.args[0]),at),set(end,std::move(hi),bound),jump(test,at)});
                } else {
                    // prepare already checked the enclosing loop.
                    next=s.kind==Kind::Break ? leave : advance;
                }
            }
            return next;
        }
        // At this point pc is in [lo, hi]. Execute exactly one basic block.
        // Non-yield edges re-enter dispatch unless state 0 ends production.
        Block select(std::size_t lo,std::size_t hi) {
            if (lo==hi) return std::move(states[lo-1]);
            const auto mid=lo+(hi-lo)/2;
            const auto at=states[mid-1].front().head.span;
            return {branch(binary(name(pc),"<=",literal(mid,at),at),
                           select(lo,mid),select(mid+1,hi),at)};
        }
      public:
        Resume(Streams &owner,Block &outer,Token head)
            :streams(owner),locals(outer),pc(owner.fresh(head)),item(owner.fresh(head)) {}
        Stmt build(Block &source,Stmt &sink,const string &type) {
            auto at=sink.head.span;
            auto start=lower(source,0);
            locals.push_back(decl(pc,"int",literal(start,at)));
            Expr initial=literal(0,at);
            if (type=="bool") initial={Form::Boolean,tok("false",at)};
            else if (type!="int") initial={Form::Apply,tok(type,at),{literal(0,at)}};
            locals.push_back(decl(item,type,std::move(initial)));
            auto active=binary(name(pc),">",literal(0,at),at);
            Stmt dispatch{Kind::While,tok("while",at),{},{},Shape::None,{active}};
            dispatch.body=select(1,states.size());
            // A final yield can have continuation 0, just like falling off
            // the end. Only the latter reaches the exhaustion marker.
            auto ready=streams.fresh(sink.head);
            dispatch.body.push_back(branch(binary(name(pc),"==",literal(0,at),at),
                                           {set(ready,{Form::Boolean,tok("false",at)},at)}, {},at));
            Stmt consumer{Kind::While,tok("while",at),{},{},Shape::None,{active}};
            consumer.body.push_back(decl(ready,"bool",{Form::Boolean,tok("true",at)}));
            consumer.body.push_back(std::move(dispatch));
            consumer.body.push_back(branch({Form::Unary,tok("not",at),{name(ready)}},
                                           {{Kind::Break,tok("break",at)}},{},at));
            consumer.body.push_back(decl(sink.names[0],"$item$"+type,name(item)));
            for (auto &s:sink.body) consumer.body.push_back(std::move(s));
            return consumer;
        }
    };
    static void bind(Stmt &target,Stmt &sink,const string &type) {
        Stmt item{Kind::Decl,target.head,sink.names,type};
        item.args=std::move(target.args);
        target=std::move(item);
    }
    // Inject the sink into the innermost filter block, after its item.
    static void attach(Block &body,Stmt &sink) {
        auto &last=body.back();
        if (last.kind==Kind::If) return attach(last.body,sink);
        for (auto &s:sink.body) body.push_back(std::move(s));
    }
    // A single named update has no control transfer, user declaration or
    // observation site to duplicate. Keep the typed binding before the store
    // so an invalid yield is rejected and its expression is evaluated once.
    static bool simpleUpdate(const Stmt &sink) {
        if (sink.body.size()!=1) return false;
        const auto &s=sink.body.front();
        if (s.kind!=Kind::Store || s.args.size()!=2 ||
            (s.head.text!="+=" && s.head.text!="-=" && s.head.text!="*=" &&
             s.head.text!="/=" && s.head.text!="%=")) return false;
        const auto &item=sink.names.front().text;
        return s.args[0].form==Form::Name && s.args[0].token.text!=item &&
               s.args[1].form==Form::Name && s.args[1].token.text==item;
    }
    Block fuse(Block &source,const Stmt &update) {
        Block result;
        for (auto &s:source) {
            if (s.type=="$yield") {
                auto site=update;
                auto item=fresh(site.args[1].token);
                site.args[1].token=item;
                result.push_back({Kind::Decl,s.head,{item},"$item$int",Shape::None,std::move(s.args)});
                result.push_back(std::move(site));
            } else {
                if (s.kind==Kind::For) s.strategy="stream_items";
                s.body=fuse(s.body,update);
                s.other=fuse(s.other,update);
                result.push_back(std::move(s));
            }
        }
        return result;
    }
    Stmt expand(Stmt &sink) {
        auto &call=sink.args.at(0);
        const auto &key=call.token.text;
        if (call.form!=Form::Apply || !call.special.empty())
            fail(call.token.span,"expected a direct generator call");
        if (key=="each" && !sources.contains(key)) {
            if (call.args.size()!=1 || call.args[0].form!=Form::Name)
                fail(call.token.span,"each requires one named sequence");
            auto xs=call.args[0];
            auto at=call.token.span;
            auto index=fresh(call.token);
            Stmt loop{Kind::For,sink.head,{index},"$each",Shape::Indices};
            loop.args={xs};
            Stmt value{Kind::Decl,sink.head,sink.names,"$pattern"};
            value.args={{Form::Index,{"[",at},{xs,{Form::Name,index}}}};
            loop.body.push_back(std::move(value));
            attach(loop.body,sink);
            return loop;
        }
        if (!sources.contains(key)) fail(call.token.span,"unknown generator '"+key+"'");
        const auto &f=sources.at(key);
        if (f.params.size()!=call.args.size()) fail(call.token.span,"wrong generator arity");
        Env names;
        Stmt scope{Kind::If,sink.head};
        scope.args.push_back({Form::Boolean,{"true",sink.head.span,TokenKind::Name}});
        for (std::size_t i=0;i<f.params.size();++i) {
            const auto &param=f.params[i];
            auto id=fresh(param.name);
            names[param.name.text]=id.text;
            Stmt arg{Kind::Decl,call.token,{id},param.type.text};
            arg.args.push_back(std::move(call.args[i]));
            scope.body.push_back(std::move(arg));
        }
        auto source=f.body;
        prepare(source,names,true);
        auto type=type_syntax::parts(f.result.text)[0];
        if (auto *yield=direct(source)) {
            bind(*yield,sink,"$item$"+type);
            attach(source[0].body,sink);
            scope.body.push_back(std::move(source[0]));
        } else if (type=="int" && simpleUpdate(sink)) {
            auto fused=fuse(source,sink.body.front());
            for (auto &s:fused) scope.body.push_back(std::move(s));
        } else {
            Resume machine(*this,scope.body,sink.head);
            auto loop=machine.build(source,sink,type);
            scope.body.push_back(std::move(loop));
        }
        return scope;
    }
    void lower(Block &body) {
        for (auto &s:body) {
            if (s.type=="$yield") fail(s.head.span,"yield outside Generator");
            lower(s.body);
            lower(s.other);
            if (s.type=="$iterate") s=expand(s);
        }
    }
  public:
    void run(Program &p) {
        std::set<string> names;
        vector<Function> keep;
        for (auto &f:p.functions) {
            auto key=f.name.text;
            if (!names.insert(key).second) fail(f.name.span,"duplicate function '"+key+"'");
            if (f.generator) {
                validate(f);
                sources.emplace(key,std::move(f));
            } else keep.push_back(std::move(f));
        }
        p.functions=std::move(keep);
        for (auto &f:p.functions) lower(f.body);
        lower(p.main);
    }
};
} // namespace ast
