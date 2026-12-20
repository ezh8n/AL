// Only explicit first-class values use type erasure. A plain fn remains
// a direct call. Composite parameters borrow for the duration of each call.
string closureParam(Type t) {
    if (composite::is(t) || t==Type::String) return "const "+type(t)+"&";
    return type(t);
}
string closureSignature(const std::vector<Type> &parts,bool named=false) {
    string s;
    for (size_t i=0;i+1<parts.size();++i) {
        if (i) s+=", ";
        s+=closureParam(parts[i]);
        if (named) s+=" p"+to_string(i);
    }
    return s;
}
// Select a single representation per signature, including factories in
// nested expressions. A capture-free target or one int/bool fits in two
// words. If any reachable constructor needs more, keep the general form.
std::map<Type,bool> inlineCallbacks;
void selectCallbacks(const ir::Program &p) {
    auto observe=[&](auto &self,const ir::Expr &e)->void {
        if (e.op==ir::Op::Builtin && e.text=="c:closure") {
            bool small=e.args.empty() || (e.args.size()==1 && isScalar(e.args[0].type));
            auto entry=inlineCallbacks.try_emplace(e.type,true).first;
            entry->second &= small;
        }
        for (const auto &a:e.args) self(self,a);
    };
    auto scan=[&](auto &self,const ir::Block &b)->void {
        for (const auto &s:b) {
            for (const auto &a:s.args) observe(observe,a);
            self(self,s.body);
            self(self,s.other);
        }
    };
    scan(scan,p.main);
    for (const auto &f:p.functions) scan(scan,f.body);
    for (auto &[ty,small]:inlineCallbacks) {
        if (!small) continue;
        runtime.use("I");
        out<<R"cpp(
template<class R, class... A> struct ez_inline_callback {
    R (*target)(ez::I, A...) = nullptr;
    ez::I state = 0;
    explicit operator bool() const { return target != nullptr; }
    R operator()(A... args) const { return target(state, args...); }
};
)cpp";
        break;
    }
}
bool inlineCallback(Type t) const {
    auto it=inlineCallbacks.find(composite::value(t));
    return it!=inlineCallbacks.end() && it->second;
}
string scalarClosure(const ir::Expr &e) {
    const auto &parts=layouts->at(e.type).parts;
    string args;
    for (size_t i=0;i+1<parts.size();++i)
        args+=string(i?", ":"")+"p"+to_string(i);
    if (!e.args.empty()) args+=string(args.empty()?"":", ")+"state";
    const auto field=e.args.empty()?string("0"):expr(e.args[0]);
    return type(e.type)+"{[](ez::I"+(e.args.empty()?"":" state")+
           (parts.size()==1?"":", ")+closureSignature(parts,true)+") -> "+type(parts.back())+
           " { return "+functions.at(e.id)+"("+args+"); }, "+field+"}";
}
string closureExpr(const ir::Expr &e) {
    headers.insert("utility");
    if (e.text=="c:take") return "std::move("+expr(e.args[0])+")";
    if (e.text=="c:invoke") {
        string code="([&]() -> "+type(e.type)+" { ";
        string args, target;
        for (std::size_t i=0;i<e.args.size();++i) {
            auto tmp=fresh();
            const auto &arg=e.args[i];
            // A projection from a temporary dies at the semicolon. Snapshot
            // scalars (including bool proxies) before evaluating the next arg.
            const bool borrow=composite::is(arg.type) && stable(arg);
            code+=(borrow ? "const auto& " : type(arg.type)+" ")+tmp+" = "+expr(arg)+"; ";
            if (!i) target=tmp;
            else args+=(i==1?"":", ")+tmp;
        }
        return code+"if (!"+target+") "+runtime.use("die")+"("+to_string(e.span.line)+
            ", \"empty closure\"); return "+target+"("+args+"); }())";
    }
    if (inlineCallback(e.type)) return scalarClosure(e);
    // Initialize in source order, independently of C++ capture ordering.
    // Copy into local snapshots before moving any environment into the value.
    headers.insert("new");
    string code="([&]() -> "+type(e.type)+" { try { ";
    const auto &parts=layouts->at(e.type).parts;
    string captures, args;
    for (size_t i=0;i+1<parts.size();++i)
        args+=string(i?", ":"")+"p"+to_string(i);
    for (const auto &a:e.args) {
        const auto tmp=fresh();
        code+=type(a.type)+" "+tmp+" = "+expr(a)+"; ";
        if (!captures.empty()) captures+=", ";
        captures+=tmp+" = std::move("+tmp+")";
        if (!args.empty()) args+=", ";
        args+=tmp;
    }
    return code+"return ["+captures+"]("+closureSignature(parts,true)+") -> "+type(parts.back())+
        " { return "+functions.at(e.id)+"("+args+"); }; } catch (const std::bad_alloc&) { "+
        runtime.use("die")+"("+to_string(e.span.line)+", \"closure allocation failed\"); } }())";
}
