#pragma once
#include "parser.hpp"
#include "composite_types.hpp"
#include <charconv>
#include <cstdint>
#include <map>

namespace ast {
// Explicit type and function-name arguments. Instances are ASTs, rechecked by
// the ordinary resolver and HIR checker, never C++ template text.
class Specializer {
    using Env = std::map<string,string>;
    std::map<string, Function> definitions;
    std::map<vector<string>, string> keys;
    vector<Function> pending;

#include "static_functions.hpp"
#include "traits.hpp"
#include "composition.hpp"
#include "closure_lift.hpp"

    static void replace(Token &tok, const Env &env) {
        tok.text = type_syntax::substitute(tok.text,env,tok.span);
    }
    void expression(Expr &e, const Env &env) {
        if (escape(e,env)) return;
        if (composition(e)) fail(e.token.span,"composition requires a static callback position");
        if (e.form==Form::Lambda)
            fail(e.token.span,"a lambda requires a static function type");
        if (e.form==Form::Name && !env.empty()) {
            if (auto it=env.find("$const$"+e.token.text);it!=env.end()) {
                e.form=Form::Number;
                e.token={it->second,e.token.span,TokenKind::Decimal};
            } else if (env.contains("$fn$"+e.token.text))
                fail(e.token.span,"a static function cannot be stored as a runtime value");
        }
        if (e.form==Form::Aggregate && !env.empty()) {
            checkBound(e.special[0],env);
            if (e.special.size()>2) checkBound(e.special[2],env);
        }
        if (e.form==Form::Apply) {
            if (e.token.text.find("::")!=string::npos) {
                auto found=env.find("$method$"+e.token.text);
                if (found==env.end()) fail(e.token.span,"unbound trait method '"+e.token.text+"'");
                e.token.text=found->second;
            }
            checkCallbackScope(e.token,env);
            if (auto it=env.find("$fn$"+e.token.text);it!=env.end()) {
                e.token.text=it->second;
                if (auto found=slots.find(e.token.text);found!=slots.end()) {
                    for (const auto &field:found->second) e.args.push_back({Form::Name,field.name});
                }
            }
            else replace(e.token,env);
            if (auto it=higher.find(e.token.text);it!=higher.end()) bind(e,it->second,env);
        }
        for (auto &arg : e.args) expression(arg,env);
        if (e.form != Form::Apply) return;
        auto it=definitions.find(e.token.text);
        if (it==definitions.end()) {
            if (!e.special.empty()) {
                vector<string> names;
                for (auto &arg : e.special) {
                    replace(arg,env);
                    // Record constructors validate constant arguments against their layout.
                    names.push_back(arg.text);
                }
                e.token.text=type_syntax::join(e.token.text,names);
                e.special.clear();
            }
            return;
        }
        const auto &source=it->second;
        // Inference needs the resolved argument types. Keep this application
        // intact until HIR checking, sharing the explicit-instance cache.
        if (e.special.empty() && !source.generic.empty()) return;
        if (source.generic.size()!=e.special.size())
            fail(e.token.span,"wrong generic argument count");
        Env bindings;
        vector<string> key{e.token.text};
        for (auto &arg : e.special) {
            replace(arg,env);
            auto i = key.size()-1;
            if (source.constraints[i]=="const int")
                arg.text=constant(arg.text,arg.span);
            else {
                if (decimal(arg.text)) fail(arg.span,"constant argument requires a const int parameter");
                satisfy(source.generic[i],source.constraints[i],arg.text,arg.span,bindings);
            }
            key.push_back(arg.text);
        }
        e.special.clear();
        auto [found,fresh]=keys.emplace(key,"_$special$"+std::to_string(keys.size()));
        e.token.text=found->second;
        if (!fresh) return;
        if (keys.size()>512) fail(e.token.span,"generic instance limit exceeded");
        Function fn=source;
        fn.name.text=e.token.text;
        for (size_t i=0;i<fn.generic.size();++i) {
            bindings.emplace(fn.generic[i].text,key[i+1]);
            if (fn.constraints[i]=="const int") bindings["$const$"+fn.generic[i].text]=key[i+1];
        }
        attach(source,bindings,e.token.span);
        fn.generic.clear();
        for (auto &p : fn.params) {
            checkBound(p.name,bindings);
            replace(p.type,bindings);
        }
        replace(fn.result,bindings);
        signatures[fn.name.text]=signature(fn);
        if (++depth>96) fail(e.token.span,"specialization nesting limit exceeded");
        block(fn.body,bindings,&fn.params);
        --depth;
        pending.push_back(std::move(fn));
    }
    void block(Block &body, const Env &input, const vector<Param> *params=nullptr) {
        Env env=input;
        auto alias=[](const Stmt &s){return s.kind==Kind::Decl && type_syntax::callback(s.type);};
        const bool aliases=std::any_of(body.begin(),body.end(),alias);
        std::set<string> names;
        std::map<const Stmt*,Block> snapshots;
        if (aliases && params)
            for (const auto &p:*params) names.insert(p.name.text);
        for (auto &s : body) {
            if (aliases) {
                if (alias(s) && names.contains(s.names[0].text))
                    fail(s.head.span,"duplicate static function binding");
                if (s.kind==Kind::Decl || s.kind==Kind::Read || s.kind==Kind::Structure ||
                    s.kind==Kind::Domain)
                    for (const auto &n:s.names) names.insert(n.text);
                if (s.kind==Kind::Store && s.args[0].form==Form::Name) names.insert(s.args[0].token.text);
            }
            if (!env.empty()) {
                if (s.kind==Kind::Decl || s.kind==Kind::Read || s.kind==Kind::For ||
                    s.kind==Kind::DP || s.kind==Kind::Domain || s.kind==Kind::Structure)
                    for (const auto &name:s.names) checkBound(name,env);
                if (s.kind==Kind::Store && s.args[0].form==Form::Name) checkBound(s.args[0].token,env);
            }
            if (alias(s)) {
                auto name=s.names.front();
                auto type=type_syntax::substitute(s.type,env,name.span);
                auto id=binding(s.args.front(),type,env,snapshots[&s]);
                verify({name,type,id},{},signatures.at(id),name.span);
                env["$fn$"+name.text]=id;
                continue;
            }
            if (s.kind==Kind::Decl) s.type=type_syntax::substitute(s.type,env,s.head.span);
            if (s.merge) {
                if (auto it=env.find("$fn$"+s.merge->text);it!=env.end()) s.merge->text=it->second;
                else replace(*s.merge,env);
                if (slots.contains(s.merge->text))
                    fail(s.merge->span,"merge function must be capture-free");
            }
            if (s.identity) expression(*s.identity,env);
            for (auto &e : s.args) expression(e,env);
            if (!s.body.empty()) block(s.body,env);
            if (!s.other.empty()) block(s.other,env);
        }
        if (aliases) {
            Block expanded;
            for (auto &s:body) {
                if (!alias(s)) expanded.push_back(std::move(s));
                else if (auto found=snapshots.find(&s); found!=snapshots.end())
                    for (auto &init:found->second) expanded.push_back(std::move(init));
            }
            body=std::move(expanded);
        }
    }

  public:
    bool generic(const string &name) const { return definitions.contains(name); }
    string infer(const Token &name, const vector<string> &types, vector<Function> &instances) {
        const auto &fn=definitions.at(name.text);
        if (fn.params.size()!=types.size()) fail(name.span,"wrong function argument count");
        Env bindings;
        for (auto &p:fn.generic) bindings[p.text]="";
        if (auto it=requirements.find(name.text);it!=requirements.end())
            for (const auto &item:it->second)
                if (signatures.contains(item.target))
                    type_syntax::infer(item.pattern,signatures.at(item.target),bindings,name.span);
        for (std::size_t i=0; i<types.size(); ++i) {
            if (types[i]=="int[]" && fn.params[i].type.text!="int[]" && fn.params[i].type.text!="mut int[]")
                fail(name.span,"use an explicit int[] parameter to borrow an array");
            type_syntax::infer(fn.params[i].type.text,types[i],bindings,name.span);
        }
        Expr call{Form::Apply,name};
        for (auto &p:fn.generic) {
            auto &ty=bindings[p.text];
            if (ty.empty()) fail(name.span,"wrong generic argument count, cannot infer "+p.text);
            call.special.push_back({ty,name.span,TokenKind::Name});
        }
        expression(call,{});
        instances.swap(pending);
        return call.token.text;
    }
    void run(Program &p) {
        // The optional closure form must not reserve an existing constructor,
        // enum variant or external function name.
        for (const auto &r:p.records) {
            if (r.name.text=="closure") closureDeclared=true;
            if (r.choice) for (const auto &field:r.fields)
                if (field.text=="closure") closureDeclared=true;
        }
        for (const auto &fn:p.functions)
            if (fn.name.text=="closure") closureDeclared=true;
        traitHeaders(p);
        vector<Function> regular;
        std::set<string> unique;
        for (auto &fn:p.functions) {
            if (!unique.insert(fn.name.text).second)
                fail(fn.name.span,"duplicate function '"+fn.name.text+"'");
            if (type_syntax::callback(fn.result.text)) {
                registerFactory(std::move(fn));
                continue;
            }
            bool callbacks=std::any_of(fn.params.begin(),fn.params.end(),
                [](const Param &p){return type_syntax::callback(p.type.text);});
            if (callbacks) {
                std::set<string> names;
                for (const auto &g:fn.generic) names.insert(g.text);
                for (const auto &p:fn.params)
                    if (!names.insert(p.name.text).second) fail(p.name.span,"duplicate parameter");
                higher.emplace(fn.name.text,std::move(fn));
            } else if (fn.generic.empty()) {
                if (!fn.external) signatures[fn.name.text]=signature(fn);
                regular.push_back(std::move(fn));
            }
            else definitions.emplace(fn.name.text,std::move(fn));
        }
        implementations(p);
        p.functions=std::move(regular);
        for (auto &f:p.functions) block(f.body,{},&f.params);
        block(p.main,{});
        for (auto &fn:pending) p.functions.push_back(std::move(fn));
        pending.clear();
    }
};
} // namespace ast
