#pragma once
#include "parser.hpp"
#include <map>

namespace ast {
// Explicit type and function-name arguments. Instances are ASTs, rechecked by
// the ordinary resolver and HIR checker, never C++ template text.
class Specializer {
    using Env = std::map<string,string>;
    std::map<string, Function> definitions;
    std::map<vector<string>, string> keys;
    vector<Function> pending;

    static void replace(Token &tok, const Env &env) {
        if (auto it=env.find(tok.text); it!=env.end()) tok.text=it->second;
    }
    void expression(Expr &e, const Env &env) {
        for (auto &arg : e.args) expression(arg,env);
        if (e.form != Form::Apply) return;
        replace(e.token,env);
        auto it=definitions.find(e.token.text);
        if (it==definitions.end()) {
            if (!e.special.empty()) fail(e.token.span,"function is not generic");
            return;
        }
        const auto &source=it->second;
        if (source.generic.size()!=e.special.size())
            fail(e.token.span,"wrong generic argument count");
        vector<string> key{e.token.text};
        for (auto &arg : e.special) {
            replace(arg,env);
            key.push_back(arg.text);
        }
        e.special.clear();
        auto [found,fresh]=keys.emplace(key,"_$special$"+std::to_string(keys.size()));
        e.token.text=found->second;
        if (!fresh) return;
        if (keys.size()>512) fail(e.token.span,"generic instance limit exceeded");
        Function fn=source;
        fn.name.text=e.token.text;
        Env bindings;
        for (size_t i=0;i<fn.generic.size();++i)
            bindings.emplace(fn.generic[i].text,key[i+1]);
        fn.generic.clear();
        for (auto &p : fn.params) replace(p.type,bindings);
        replace(fn.result,bindings);
        block(fn.body,bindings);
        pending.push_back(std::move(fn));
    }
    void block(Block &body, const Env &env) {
        for (auto &s : body) {
            if (s.kind==Kind::Decl && env.contains(s.type)) s.type=env.at(s.type);
            if (s.merge) replace(*s.merge,env);
            for (auto &e : s.args) expression(e,env);
            block(s.body,env);
            block(s.other,env);
        }
    }

  public:
    void run(Program &p) {
        if (std::none_of(p.functions.begin(),p.functions.end(),[](auto &f){return !f.generic.empty();})) {
            // Reject explicit arguments applied to ordinary functions, too.
            for (auto &f : p.functions) block(f.body,{});
            block(p.main,{});
            return;
        }
        vector<Function> regular;
        std::set<string> unique;
        for (auto &fn:p.functions) {
            if (!unique.insert(fn.name.text).second)
                fail(fn.name.span,"duplicate function '"+fn.name.text+"'");
            if (fn.generic.empty()) regular.push_back(std::move(fn));
            else definitions.emplace(fn.name.text,std::move(fn));
        }
        p.functions=std::move(regular);
        for (auto &f:p.functions) block(f.body,{});
        block(p.main,{});
        for (auto &fn:pending) p.functions.push_back(std::move(fn));
    }
};
} // namespace ast
