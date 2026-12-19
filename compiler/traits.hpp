// Included in Specializer. Trait satisfaction checks a concrete signature
// dictionary. Algebraic laws are separate evidence, never implied here.
std::map<string,Trait> traits;
using Methods=std::map<string,string>;
std::map<std::pair<string,string>, Methods> dictionaries;
void traitHeaders(const Program &p) {
    for (const auto &tr:p.traits) {
        auto name=tr.name.text;
        if (name=="Integer" || name=="Scalar" || name=="Ordered" || !traits.emplace(name,tr).second)
            fail(tr.name.span,"duplicate or built-in trait '"+name+"'");
    }
    for (const auto &r:p.records)
        for (std::size_t i=0;i<r.generic.size();++i) {
            const auto &c=r.constraints[i];
            if (!c.empty() && c!="const int" && c!="Integer" && c!="Scalar" && c!="Ordered")
                fail(r.generic[i].span,"unknown generic constraint '"+c+"' on record");
        }
    for (const auto &fn:p.functions)
        for (std::size_t i=0;i<fn.generic.size();++i) {
            const auto &c=fn.constraints[i];
            if (!c.empty() && c!="const int" && c!="Integer" && c!="Scalar" && c!="Ordered" && !traits.contains(c))
                fail(fn.generic[i].span,"unknown generic constraint '"+c+"'");
        }
}
void implementations(const Program &p) {
    for (const auto &impl:p.impls) {
        const auto &key=impl.name.text;
        if (!traits.contains(key)) fail(impl.name.span,"unknown trait '"+key+"'");
        const auto &tr=traits.at(key);
        const auto &ty=impl.type.text;
        auto [it,fresh]=dictionaries.emplace(std::make_pair(key,ty),Methods{});
        if (!fresh) fail(impl.name.span,"duplicate trait implementation");
        Env sub{{tr.param.text,ty}};
        for (const auto &requirement:tr.methods) {
            auto method=requirement.name.text;
            auto binding=impl.methods.find(method);
            if (binding==impl.methods.end()) fail(impl.name.span,"missing trait method '"+method+"'");
            const auto &value=binding->second;
            auto sig=signatures.find(value.text);
            if (sig==signatures.end()) fail(value.span,"expected a concrete ez function for '"+method+"'");
            auto expected=type_syntax::substitute(signature(requirement),sub,value.span);
            if (expected!=sig->second)
                fail(value.span,"trait method '"+method+"' expects "+display(expected)+", got "+display(sig->second));
            it->second[method]=value.text;
        }
        if (it->second.size()!=impl.methods.size()) fail(impl.name.span,"extra trait method in implementation");
    }
}
void satisfy(const Token &p,const string &c,const string &ty,Span at,Env &env) {
    if (!traits.contains(c)) {
        type_syntax::constraint(p,c,ty,at);
        return;
    }
    auto dict=dictionaries.find({c,ty});
    if (dict==dictionaries.end()) fail(at,"no implementation of "+c+" for "+ty);
    for (const auto &[method,target]:dict->second)
        env["$method$"+p.text+"::"+method]=target;
}
