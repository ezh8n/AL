// Included in Specializer. Trait satisfaction checks a concrete signature
// dictionary. Algebraic laws are separate evidence, never implied here.
std::map<string,Trait> traits;
using Methods=std::map<string,string>;
std::map<std::pair<string,string>, Methods> dictionaries;
composite::Catalog boundLayouts;
void traitHeaders(const Program &p) {
    for (const auto &tr:p.traits) {
        auto name=tr.name.text;
        if (name=="Integer" || name=="Scalar" || name=="Ordered" || !traits.emplace(name,tr).second)
            fail(tr.name.span,"duplicate or built-in trait '"+name+"'");
    }
    // Explicit specializations precede HIR. Query the same structural layout
    // algorithm in a separate catalog to leave HIR tag numbering unchanged.
    boundLayouts.registerTraits(p);
    auto validate=[&](const auto &decl) {
        for (std::size_t i=0;i<decl.generic.size();++i) {
            std::set<string> names;
            for (const auto &c:type_syntax::bounds(decl.constraints[i])) {
                if (traits.contains(c)) {
                    for (const auto &method:traits.at(c).methods)
                        if (!names.insert(method.name.text).second)
                            fail(decl.generic[i].span,"ambiguous trait method '"+method.name.text+"'");
                } else if (c!="const int" && c!="Integer" && c!="Scalar" && c!="Ordered" &&
                           !type_syntax::storageBound(c))
                    fail(decl.generic[i].span,"unknown generic constraint '"+c+"'");
            }
        }
    };
    unsigned id=0;
    for (const auto &r:p.records) {
        validate(r);
        boundLayouts.add(r,recordType(id++,r.fields.size()));
    }
    for (const auto &fn:p.functions) validate(fn);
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
void satisfy(const Token &p,const string &rules,const string &ty,Span at,Env &env) {
    for (const auto &c:type_syntax::bounds(rules)) {
        boundLayouts.require(p,c,ty,at);
        if (!traits.contains(c)) continue;
        for (const auto &[method,target]:dictionaries.at({c,ty}))
            env["$method$"+p.text+"::"+method]=target;
    }
}
