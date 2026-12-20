// Only the direct initializer of a fresh binding or a return may consume
// locals. In particular, a later argument cannot invalidate an earlier loan.
void moveLocal(const Token &source,const Expr &value) {
    const auto at=source.span;
    auto &scope=scopes.back();
    auto local=scope.find(source.text);
    if (local==scope.end() || parameterIds.contains(value.id) || !value.place || !catalog.owns(value.type))
        fail(at,"move capture requires an owned local in this block");
    for (const auto &[key,sym]:scope)
        if (sym.id==value.id && sym.borrowedCapture)
            fail(at,"cannot move a variable with a live ref capture");
    local->second.moved=true;
}

Expr makeClosure(const ast::Expr &x,bool transfer) {
    auto at=x.token.span;
    const auto target=x.token.text.substr(9);
    auto fn=signatures.find(target);
    if (fn==signatures.end() || fn->second.external)
        fail(at,"closure requires an ez function");
    const auto &sig=fn->second;
    Type ty=catalog.resolve(x.special.at(0).text,at);
    const auto &layout=catalog.types.at(ty);
    if (layout.kind!="Closure") fail(at,"Closure type is shadowed by a record");
    const auto n=layout.parts.size()-1;
    if (sig.types.size()!=n+x.args.size() || sig.result!=layout.parts.back() ||
        !std::equal(layout.parts.begin(),layout.parts.end()-1,sig.types.begin()))
        fail(at,"incompatible closure signature");
    vector<Expr> values;
    for (const auto &init:x.args) {
        Type expected=sig.types[n+values.size()];
        if (init.form==ast::Form::MoveCapture) {
            if (!transfer) fail(init.token.span,"move requires a new closure binding or a direct return");
            const auto &source=init.args.at(0);
            auto value=expr(source);
            matching(value,expected);
            moveLocal(source.token,value);
            values.push_back({Op::Builtin,expected,source.token.span,"c:take",-1,false,{value}});
        } else {
            auto value=expr(init);
            matching(value,expected);
            own(value);
            values.push_back(std::move(value));
        }
    }
    return {Op::Builtin,ty,at,"c:closure",sig.id,false,std::move(values)};
}

Expr invokeClosure(Span at,vector<Expr> a,bool effect) {
    const auto &parts=catalog.types.at(a[0].type).parts;
    if (parts.size()!=a.size()) fail(at,"wrong closure argument count");
    for (std::size_t i=1;i<a.size();++i) matching(a[i],parts[i-1]);
    if (parts.back()==Type::Void && !effect) fail(at,"void call requires its own statement");
    return {Op::Builtin,parts.back(),at,"c:invoke",-1,false,std::move(a)};
}
