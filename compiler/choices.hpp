#pragma once
#include "parser.hpp"
#include "composite.hpp"

namespace ast {
// Match evaluates its subject once. Private projection names cannot be
// spelled in source. The last arm is unconditional only after coverage.
class Choices {
    std::map<string,const Record*> owners;
    unsigned count=0;
    static Token token(const string &s,Span at) { return {s,at,TokenKind::Name}; }
    void lower(Block &body) {
        Block result;
        for (auto &s:body) {
            if (s.type!="$match") {
                if (!s.body.empty()) lower(s.body);
                if (!s.other.empty()) lower(s.other);
                result.push_back(std::move(s));
                continue;
            }
            auto first=s.body.front().head;
            if (!owners.contains(first.text)) fail(first.span,"unknown enum case '"+first.text+"'");
            auto &r=*owners.at(first.text);
            auto id=token("_$case$"+std::to_string(count++),s.head.span);
            Stmt subject{Kind::Decl,s.head,{id},"$subject$"+r.name.text};
            subject.args=std::move(s.args);
            result.push_back(std::move(subject));
            Block chain;
            for (auto it=s.body.rbegin();it!=s.body.rend();++it) {
                auto &arm=*it;
                auto at=arm.head.span;
                auto key=arm.head.text;
                if (!owners.contains(key) || owners.at(key)!=&r) fail(at,"case does not belong to "+r.name.text);
                auto index=std::find_if(r.fields.begin(),r.fields.end(),[&](const Token &x){return x.text==key;})-r.fields.begin();
                if (type_syntax::parts(r.types.at(index).text).size()!=arm.names.size())
                    fail(at,"wrong number of pattern bindings");
                lower(arm.body);
                Block action;
                for (std::size_t i=0;i<arm.names.size();++i) {
                    auto &name=arm.names[i];
                    if (name.text=="_") continue;
                    Stmt binding{Kind::Decl,name,{name},"$pattern"};
                    Expr payload{Form::Apply,token("$payload$"+key,at),{{Form::Name,id}}};
                    binding.args.push_back({Form::Field,token("_"+std::to_string(i),at),{std::move(payload)}});
                    action.push_back(std::move(binding));
                }
                for (auto &item:arm.body) action.push_back(std::move(item));
                if (chain.empty()) chain=std::move(action);
                else {
                    Stmt cond{Kind::If,token("if",at)};
                    cond.args.push_back({Form::Apply,token("$case$"+key,at),{{Form::Name,id}}});
                    cond.body=std::move(action);
                    cond.other=std::move(chain);
                    chain.clear();
                    chain.push_back(std::move(cond));
                }
            }
            if (s.body.size()!=r.fields.size()) fail(first.span,"non-exhaustive match for "+r.name.text);
            for (auto &item:chain) result.push_back(std::move(item));
        }
        body=std::move(result);
    }
  public:
    void run(Program &p) {
        std::set<string> names;
        for (auto &f:p.functions) names.insert(f.name.text);
        for (auto &r:p.records) names.insert(r.name.text);
        for (auto &r:p.records) if (r.choice) {
            for (auto &tag:r.fields) {
                if (names.contains(tag.text) || composite::builtin(tag.text) || numeric_type::find(tag.text) ||
                    !owners.emplace(tag.text,&r).second) fail(tag.span,"duplicate or reserved enum case '"+tag.text+"'");
            }
        }
        for (auto &f:p.functions) lower(f.body);
        lower(p.main);
    }
};
}
