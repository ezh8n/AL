#pragma once
#include "composite.hpp"
#include "parser.hpp"
#include <algorithm>

namespace composite {
using std::string;
using std::vector;

// Build each reachable structural layout once, keeping user record identity
// distinct even when two records have identical layouts.
class Catalog {
    std::map<string,const ast::Record*> declarations;
    std::map<string,Type> named;
    std::map<string,std::pair<const ast::Record*,int>> cases;
    std::set<string> building;
    std::map<string,std::set<string>> implementations;
    std::map<Type,string> simple;
    std::map<Type,std::size_t> expanded;
    struct Payload { Type tag; string name; Span at; unsigned depth; };
    std::vector<Payload> delayed;
    unsigned indirection=0;
    bool ordered(Type t) const {
        if (is(t)) return types.at(t).ordered;
        return isScalar(t) || numeric_type::is(t) || isRecord(t) || t==Type::String;
    }
    Info layout(const string &name, Span at) {
        auto k=type_syntax::base(name);
        auto args=type_syntax::parts(name);
        Info info{name,k};
        auto resolvePart = [&](const string &s,Span pos) {
            Type t=resolve(s,pos);
            if (slice(t)) fail(pos,"a borrowed slice cannot be stored");
            info.parts.push_back(t);
        };
        if (auto it=declarations.find(k); it!=declarations.end()) {
            const auto &record=*it->second;
            if (record.generic.size()!=args.size()) fail(at,"wrong generic argument count for "+k);
            type_syntax::Bindings env;
            for (std::size_t i=0; i<args.size(); ++i) {
                auto &param=record.generic[i];
                if (record.constraints[i]=="const int") {
                    type_syntax::natural(args[i],at);
                    env[param.text]=args[i];
                    continue;
                }
                for (const auto &rule:type_syntax::bounds(record.constraints[i]))
                    require(param,rule,args[i],at);
                if (slice(resolve(args[i],at))) fail(at,"a borrowed slice cannot be stored");
                env[param.text]=args[i];
            }
            info.kind=record.choice ? "choice" : "record";
            for (std::size_t i=0; i<record.fields.size(); ++i) {
                auto &f=record.types[i];
                if (!record.choice) info.fields.push_back(record.fields[i].text);
                resolvePart(type_syntax::substitute(f.text,env,f.span),f.span);
                if (record.choice && owns(info.parts.back())) fail(f.span,"enum payload must be a copyable value");
            }
        } else {
            if (k=="Closure") {
                if (args.empty()) fail(at,"Closure needs a result type");
                for (std::size_t i=0;i<args.size();++i) {
                    if (i+1==args.size() && args[i]=="void") info.parts.push_back(Type::Void);
                    else resolvePart(args[i],at);
                }
                return info;
            }
            if (k=="Fixed") {
                if (args.size()!=2) fail(at,"Fixed requires an element type and a constant length");
                const auto n=type_syntax::natural(args[1],at);
                resolvePart(args[0],at);
                const auto element=info.parts.front();
                unsigned stride=1;
                if (is(element) && types.at(element).kind=="Fixed") stride=types.at(element).cells;
                else if (!isScalar(element) && !numeric_type::is(element) && element!=Type::Real)
                    fail(at,"Fixed elements must be numeric, bool or Fixed");
                if (n<1 || n>4096/stride) fail(at,"Fixed storage requires 1..4096 scalar cells");
                info.extent=unsigned(n);
                info.cells=unsigned(n)*stride;
                return info;
            }
            if (!builtin(k)) fail(at,"unknown type '"+k+"'");
            std::size_t arity = map(k) || k=="Pair" || k=="Result" ? 2 : k=="Bitset" ? 0 : 1;
            if (k=="Tuple" ? args.empty() : arity!=args.size())
                fail(at,"wrong generic argument count for "+k);
            for (auto &arg:args) resolvePart(arg,at);
            if (k=="Bitset") info.parts.push_back(Type::Bool);
            // keys() has a deterministic ordering even on hash containers.
            // Structural keys are immutable products of ordered leaves.
            if ((k=="HashMap" || k=="HashSet") && !ordered(info.parts[0]))
                fail(at,"hash key must be a scalar or a statically ordered value record");
            if ((map(k) || set(k) || k=="PriorityQueue") && !ordered(info.parts[0]))
                fail(at,"key must have a static ordering");
            if (k=="Slice" && info.parts[0]==Type::Bool)
                fail(at,"packed bool storage cannot be sliced");
            if (k=="Pair") info.fields={"first","second"};
            if (k=="Tuple") {
                for (std::size_t j=0; j<args.size(); ++j)
                    info.fields.push_back("_"+std::to_string(j));
            }
        }
        if (!info.fields.empty())
            info.ordered=std::all_of(info.parts.begin(),info.parts.end(),[&](Type t){return ordered(t);});
        if (!info.fields.empty() || outcome(info.kind) || info.kind=="choice")
            info.owns=std::any_of(info.parts.begin(),info.parts.end(),[&](Type t){return owns(t);});
        return info;
    }
  public:
    Table types;
    bool owns(Type t) const { return is(t) && types.at(value(t)).owns; }
    bool slice(Type t) const { return is(t) && types.at(value(t)).kind=="Slice"; }
    void registerTraits(const ast::Program &p) {
        for (const auto &tr:p.traits) implementations.try_emplace(tr.name.text);
        for (const auto &impl:p.impls) implementations[impl.name.text].insert(impl.type.text);
    }
    void require(const Token &param,const string &rule,const string &actual,Span at) {
        if (auto it=implementations.find(rule);it!=implementations.end()) {
            if (!it->second.contains(actual))
                fail(at,"no implementation of "+rule+" for "+actual);
        } else if (type_syntax::storageBound(rule)) {
            auto t=resolve(actual,at);
            if (slice(t) || (rule=="Owned" && !owns(t)) || (rule=="Copy" && owns(t)))
                fail(at,"type argument "+actual+" does not satisfy "+param.text+": "+rule);
        } else type_syntax::constraint(param,rule,actual,at);
    }
    bool sortable(Type t) const { return ordered(t); }
    void add(const ast::Record &r, Type tag) {
        const string &k=r.name.text;
        if (declarations.contains(k) || named.contains(k)) fail(r.name.span,"duplicate struct name");
        if (r.choice) for (std::size_t i=0;i<r.fields.size();++i) cases.emplace(r.fields[i].text,std::make_pair(&r,int(i)));
        if (!r.choice && r.generic.empty() && std::all_of(r.types.begin(),r.types.end(),[](auto &f){return f.text=="int";})) {
            named[k]=tag;
            simple[tag]=k;
        } else {
            declarations.emplace(k,&r);
        }
    }
    string name(Type t, Span at) const {
        if (is(t)) return types.at(value(t)).name;
        if (numeric_type::is(t)) return numeric_type::name(t);
        if (t==Type::Int) return "int";
        if (t==Type::Bool) return "bool";
        if (t==Type::String) return "string";
        if (t==Type::Real) return "real";
        if (isRecord(t)) return simple.at(t);
        fail(at,"unsupported inferred type");
    }
    // Tags are constructor names, not additional types. User record declarations
    // keep their original meaning when their spelling happens to coincide.
    bool tag(const string &k) const {
        return (k=="Some" || k=="None" || k=="Ok" || k=="Err") &&
            !declarations.contains(k) && !named.contains(k);
    }
    bool accepts(const string &s) const {
        const auto k=type_syntax::base(s);
        return builtin(k) || declarations.contains(k) || tag(k);
    }
    bool record(const string &s) const { return declarations.contains(s); }
    bool generic(const string &s) const { return record(s) && !declarations.at(s)->generic.empty(); }
  private:
    Type intern(const string &s, Span at) {
        if (auto n=numeric_type::find(s)) return *n;
        if (s=="int") return Type::Int;
        if (s=="bool") return Type::Bool;
        if (s=="string") return Type::String;
        if (s=="real") return Type::Real;
        if (auto found=named.find(s);found!=named.end()) return found->second;
        if (s.size()>65536 || building.size()>=48 || types.size()>=1024)
            fail(at,"type nesting or instance limit exceeded");
        if (!building.insert(s).second)
            fail(at,"recursive value type '"+s+"', store node indices instead");
        // A box is a fixed-size owner. Its pointee is checked after all
        // enclosing by-value layouts have been interned.
        const bool box=type_syntax::base(s)=="Box" && !record("Box") && !named.contains("Box");
        auto info=box ? Info{s,"Box"} : layout(s,at);
        building.erase(s);
        Type id=Type(-10000-2*int(types.size()));
        // Expanding a DAG of repeated field types into a C++ type spelling
        // can grow exponentially even when the source nesting is shallow.
        std::size_t nodes=1;
        for (auto part:info.parts) {
            nodes+=is(part) ? expanded.at(part) : 1;
            if (nodes>4096) fail(at,"type expansion limit exceeded");
        }
        if (box) {
            const auto args=type_syntax::parts(s);
            if (args.size()!=1) fail(at,"Box requires one type argument");
            if (indirection>=48) fail(at,"recursive Box instantiation limit exceeded");
            delayed.push_back({id,args.front(),at,indirection+1});
        }
        expanded.emplace(id,nodes);
        types.emplace(id,std::move(info));
        named[s]=id;
        return id;
    }
  public:
    Type resolve(const string &s, Span at) {
        auto id=intern(s,at);
        if (!building.empty() || indirection) return id;
        for (std::size_t i=0;i<delayed.size();++i) {
            const auto pending=delayed[i]; // nested resolution may grow delayed
            indirection=pending.depth;
            auto child=intern(pending.name,pending.at);
            if (slice(child)) fail(pending.at,"a borrowed slice cannot be stored");
            types.at(pending.tag).parts.push_back(child);
        }
        delayed.clear();
        indirection=0;
        return id;
    }
    bool variant(const string &s) const { return cases.contains(type_syntax::base(s)); }
    std::pair<Type,int> constructCase(const string &s,const vector<string> &fields,Span at) {
        auto [record,index]=cases.at(type_syntax::base(s));
        const auto &pattern=record->types.at(index);
        auto types=type_syntax::parts(pattern.text);
        if (types.size()!=fields.size()) fail(at,"wrong enum constructor arity");
        auto args=type_syntax::parts(s);
        if (args.empty() && !record->generic.empty()) {
            type_syntax::Bindings env;
            for (const auto &p:record->generic) env[p.text]="";
            for (std::size_t i=0;i<fields.size();++i) type_syntax::infer(types[i],fields[i],env,at);
            for (const auto &p:record->generic) {
                if (env[p.text].empty()) fail(at,"cannot infer enum parameter "+p.text);
                args.push_back(env[p.text]);
            }
        }
        return {resolve(type_syntax::join(record->name.text,args),at),index};
    }
    int caseIndex(Type type,const string &name,Span at) const {
        if (!is(type) || types.at(type).kind!="choice" || !cases.contains(name) ||
            type_syntax::base(types.at(type).name)!=cases.at(name).first->name.text)
            fail(at,"mismatched enum projection");
        return cases.at(name).second;
    }
    bool builtinBox() const { return !record("Box") && !named.contains("Box"); }
    Type construct(const string &s, const vector<string> &fields, Span at) {
        if (s=="Pair" || s=="Tuple") return resolve(type_syntax::join(s,fields),at);
        if (!generic(s)) return resolve(s,at);
        auto &record=*declarations.at(s);
        if (record.fields.size()!=fields.size()) fail(at,"wrong field count for "+s);
        type_syntax::Bindings env;
        for (auto &p:record.generic) env[p.text]="";
        for (std::size_t i=0;i<fields.size();++i)
            type_syntax::infer(record.types[i].text,fields[i],env,at);
        vector<string> parts;
        for (auto &p:record.generic) {
            if (env[p.text].empty()) fail(at,"cannot infer type parameter "+p.text);
            parts.push_back(env[p.text]);
        }
        return resolve(type_syntax::join(s,parts),at);
    }
};
} // namespace composite
