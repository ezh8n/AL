#pragma once
#include "parser.hpp"
#include <map>

namespace ast {
// Single-pass push iterators. Keep exactly one source loop and one sink
// site, so break, continue and return in the sink retain their meaning.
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
    static Stmt &site(Stmt &loop,const Env &names) {
        auto *s=&loop;
        while (s->body.size()==1 && s->other.empty()) {
            s=&s->body[0];
            for (auto &e:s->args) rewrite(e,names);
            if (s->type=="$yield") return *s;
            if (s->kind!=Kind::If) break;
        }
        fail(s->head.span,"generator requires one yield site under optional if filters");
    }
    void validate(Function &f) {
        auto types=type_syntax::parts(f.result.text);
        if (f.external || !f.generic.empty() || types.size()!=1 || !scalar(types[0]) ||
            f.body.size()!=1 || f.body[0].kind!=Kind::For ||
            (f.body[0].shape!=Shape::HalfOpen && f.body[0].shape!=Shape::Closed))
            fail(f.name.span,"Generator needs a concrete scalar type and one range loop");
        Env names;
        for (auto &p:f.params) {
            if (!scalar(p.type.text)) fail(p.type.span,"expected scalar generator parameter");
            if (!names.emplace(p.name.text,p.name.text).second) fail(p.name.span,"duplicate generator parameter");
        }
        auto &loop=f.body[0];
        for (auto &a:loop.args) rewrite(a,names);
        names[loop.names[0].text]=loop.names[0].text;
        site(loop,names);
    }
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
            Stmt loop{Kind::For,sink.head,{index},"",Shape::HalfOpen};
            loop.args={{Form::Number,{"0",at,TokenKind::Decimal}},
                       {Form::Apply,{"len",at,TokenKind::Name},{xs}}};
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
        auto loop=f.body[0];
        for (auto &a:loop.args) rewrite(a,names);
        auto id=fresh(loop.names[0]);
        names[loop.names[0].text]=id.text;
        loop.names[0]=id;
        bind(site(loop,names),sink,"$item$"+type_syntax::parts(f.result.text)[0]);
        attach(loop.body,sink);
        scope.body.push_back(std::move(loop));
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
            if (f.result.text.starts_with("Generator<")) {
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
