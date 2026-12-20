// A closure is a value with an owned environment. The lifted function still
// goes through normal specialization and type checking. Its symbol, not
// any backend spelling, survives as the target of the construction.
bool escape(Expr &e,const Env &env) {
    if (e.form!=Form::Apply || e.token.text!="closure" || signatures.contains("closure") ||
        definitions.contains("closure") || higher.contains("closure") ||
        env.contains("$fn$closure") || factories.contains("closure")) return false;
    if (e.args.size()!=1 || !e.special.empty())
        fail(e.token.span,"closure expects one fully typed lambda or function");
    const auto &body=ungroup(e.args.front());
    if (body.form!=Form::Name && body.form!=Form::Lambda && body.form!=Form::Index)
        fail(body.token.span,"closure expects a named function or a typed lambda");
    if (body.form==Form::Name && definitions.contains(body.token.text))
        fail(body.token.span,"use explicit arguments for a generic closure target");
    const auto id=target(body,"",env);
    auto parts=type_syntax::parts(signatures.at(id));
    for (const auto &p:parts)
        if (p.starts_with("mut ") || p=="int[]" || p.starts_with("Slice<"))
            fail(body.token.span,"a closure signature must use value types");
    vector<Expr> captures;
    if (auto it=slots.find(id);it!=slots.end()) {
        if (body.form!=Form::Lambda)
            fail(body.token.span,"use explicit captures for a stored callback");
        for (std::size_t i=0;i<it->second.size();++i) {
            auto init=capturedValue(body,it->second[i],i);
            if (init.form==Form::BorrowCapture)
                fail(init.token.span,"a reference cannot escape in a closure");
            expression(init,env);
            captures.push_back(std::move(init));
        }
    }
    e.args=std::move(captures);
    e.token.text="$closure$"+id;
    e.special={synthetic(type_syntax::join("Closure",parts),e.token.span)};
    return true;
}
