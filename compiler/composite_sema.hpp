// Included inside hir::Analyzer. Composite types are resolved before emission.
void signature(const ast::Function &f) {
    if (records.contains(f.name.text) || catalog.record(f.name.text))
        fail(f.name.span,"function shadows constructor");
    Signature sig{int(signatures.size()), f.result.text=="void" ? Type::Void :
                  declaredType(f.result.text,f.result.span,true), {}, f.external};
    if (catalog.slice(sig.result)) fail(f.result.span,"cannot return a borrowed slice");
    for (const auto &param : f.params) {
        auto type=declaredType(param.type.text,param.type.span,true);
        if (f.external && type==Type::MutView && sig.result!=Type::Void)
            fail(param.type.span,"mutable C++ views require a void function");
        if (composite::mut(type) && sig.result!=Type::Void)
            fail(param.type.span,"mutable container parameters require a void function");
        sig.types.push_back(type);
    }
    if (!signatures.emplace(f.name.text,sig).second)
        fail(f.name.span,"duplicate function '"+f.name.text+"'");
}

void matching(const Expr &arg, Type expected) const {
    if (arg.type==expected) return;
    auto show=[&](Type t){return composite::is(t) ? catalog.name(t,arg.span) : tn(t);};
    fail(arg.span,"expected "+show(expected)+", got "+show(arg.type));
}

// Every projection has one stable owner. No mutable user call can return
// a value and no stored or returned slice can outlive its owner.
static int owner(const Expr &x) {
    if (x.op==Op::Var) return x.id;
    if (x.op==Op::Index || (x.op==Op::Builtin && (x.text=="field" ||
        x.text=="c:field" || x.text=="c:slice" || x.text=="c:unbox" || x.text=="c:unwrap" ||
        x.text=="c:unwrap_err" || x.text=="c:front" || x.text=="c:back" || x.text=="c:top"))) return owner(x.args[0]);
    return -1;
}
void own(const Expr &x) const {
    if (catalog.slice(x.type)) fail(x.span,"a borrowed slice cannot be stored");
    if (catalog.owns(x.type) && owner(x)>=0)
        fail(x.span,"use clone(value) for an explicit container copy");
}

Expr constructor(const Token &tok, vector<Expr> a) {
    auto at=tok.span;
    const auto base=type_syntax::base(tok.text);
    if (base=="Box" && catalog.builtinBox()) {
        if (a.size()>1) fail(at,"Box expects at most one value");
        auto ty=tok.text;
        if (ty=="Box" && a.size()==1) ty=type_syntax::join(ty,{catalog.name(a[0].type,a[0].span)});
        auto t=catalog.resolve(ty,at);
        if (!a.empty()) {
            matching(a[0],catalog.types.at(t).parts.at(0));
            own(a[0]);
        }
        return {Op::Builtin,t,at,"c:box",-1,false,std::move(a)};
    }
    if (catalog.tag(base) || (base=="Optional" && !catalog.record(base))) {
        const bool optional=base=="Some" || base=="None" || base=="Optional";
        const bool none=base=="None" || (base=="Optional" && a.empty());
        if (a.size()!=(none?0u:1u)) fail(at,"wrong constructor arguments for "+base);
        auto args=type_syntax::parts(tok.text);
        if (optional && !none && args.empty())
            args.push_back(catalog.name(a[0].type,a[0].span));
        if (args.size()!=(optional?1u:2u))
            fail(at,optional ? "expected an explicit element type" : "expected success and error types");
        const string kind=optional?"Optional":"Result";
        if (catalog.record(kind) || records.contains(kind))
            fail(at,"the outcome type is shadowed by a user record");
        auto t=catalog.resolve(type_syntax::join(kind,args),at);
        int index=base=="Err"?1:0;
        if (!none) {
            matching(a[0],catalog.types.at(t).parts[index]);
            own(a[0]);
        }
        return {Op::Builtin,t,at,none?"c:none":"c:tag",index,false,std::move(a)};
    }
    vector<string> names;
    if (tok.text=="Pair" || tok.text=="Tuple" || catalog.generic(tok.text))
        for (auto &arg:a) names.push_back(catalog.name(arg.type,arg.span));
    auto t=catalog.construct(tok.text,names,at);
    const auto &info=catalog.types.at(t);
    if (info.kind=="Result") fail(at,"construct a Result with Ok[T,E] or Err[T,E]");
    if (!info.fields.empty()) {
        if (a.size()!=info.parts.size()) fail(at,"wrong field count for "+tok.text);
        for (std::size_t i=0; i<a.size(); ++i) {
            matching(a[i],info.parts[i]);
            own(a[i]);
        }
        return {Op::Builtin,t,at,"c:record",-1,false,std::move(a)};
    }
    if (info.kind=="choice") fail(at,"use an enum case constructor");
    if (info.kind=="Slice") fail(at,"use slice(vector, start, end) to borrow a slice");
    if ((info.kind=="Array" || info.kind=="Vector" || info.kind=="Deque") && a.size()==2) {
        expect(a[0],Type::Int);
        matching(a[1],info.parts.front());
        own(a[1]);
    } else if (info.kind=="Bitset" && a.size()==1) {
        expect(a[0],Type::Int);
    } else if (!a.empty() || info.kind=="Array") fail(at,"wrong constructor arguments for "+tok.text);
    return {Op::Builtin,t,at,"c:new",-1,false,std::move(a)};
}
Expr member(const Token &tok, vector<Expr> a) {
    const auto &info=catalog.types.at(a[0].type);
    auto it=std::find(info.fields.begin(),info.fields.end(),tok.text);
    if (it==info.fields.end()) fail(tok.span,"unknown struct field '"+tok.text+"'");
    int id=int(it-info.fields.begin());
    return {Op::Builtin,info.parts[id],tok.span,"c:field",id,a[0].place,std::move(a)};
}
Expr subscript(Span at, vector<Expr> a) {
    const auto &info=catalog.types.at(a[0].type);
    if (a.size()!=2) fail(at,"container requires one subscript");
    if (composite::map(info.kind)) matching(a[1],info.parts[0]);
    else if (composite::sequence(info.kind)) expect(a[1],Type::Int);
    else fail(at,"container does not support indexing");
    const bool writable=a[0].place && info.kind!="Slice";
    return {Op::Index,info.parts.back(),at,"c:index",-1,writable,std::move(a)};
}

Expr collection(const Token &tok, vector<Expr> a, bool effect) {
    const auto &n=tok.text;
    auto at=tok.span;
    auto t=a[0].type;
    const auto &info=catalog.types.at(t);
    const auto &k=info.kind;
    const bool map=composite::map(k), set=composite::set(k);
    const bool seq=composite::sequence(k);
    const auto key=info.parts.front(), item=info.parts.back();
    auto arity=[&](std::size_t count) {
        if (a.size()!=count) fail(at,n+" expects "+std::to_string(count)+" arguments");
    };
    auto result=[&](Type resultType, std::size_t count) -> Expr {
        arity(count);
        if (resultType==Type::Void) {
            if (!effect) fail(at,"void call requires its own statement");
            if (!a[0].place) fail(at,"container mutation requires writable storage");
        }
        return {Op::Builtin,resultType,at,"c:"+n,-1,false,std::move(a)};
    };
    if (n=="clone" && k!="Slice") return result(t,1);
    if (k=="Closure") {
        if (n=="invoke") return invokeClosure(at,std::move(a),effect);
        fail(at,"unsupported closure operation '"+n+"'");
    }
    if (k=="Box") {
        if (n=="empty") return result(Type::Bool,1);
        if (n=="unbox") {
            arity(1);
            return {Op::Builtin,item,at,"c:unbox",-1,a[0].place,std::move(a)};
        }
        if (n=="swap_boxes") {
            arity(2);
            matching(a[1],t);
            if (!a[1].place || owner(a[0])<0 || owner(a[1])<0 || owner(a[0])==owner(a[1]))
                fail(at,"box exchange requires distinct writable owners");
            return result(Type::Void,2);
        }
        fail(at,"unsupported operation '"+n+"' on "+info.name);
    }
    if (composite::outcome(k)) {
        if (k=="Optional" && (n=="is_some" || n=="is_none")) return result(Type::Bool,1);
        if (k=="Result" && (n=="is_ok" || n=="is_err")) return result(Type::Bool,1);
        if (n=="unwrap") return result(key,1);
        if (k=="Result" && n=="unwrap_err") return result(item,1);
        if (n=="unwrap_or") {
            arity(2);
            matching(a[1],key);
            if (catalog.owns(key)) fail(at,"use a guarded unwrap and clone for an owned payload");
            return result(key,2);
        }
        fail(at,"unsupported operation '"+n+"' on "+info.name);
    }
    if (!info.fields.empty()) fail(at,"unknown function '"+n+"'");
    if (n=="len" || ((n=="lo" || n=="end") && seq)) return result(Type::Int,1);
    if (n=="empty") return result(Type::Bool,1);
    if ((n=="contains" || n=="count" || n=="erase") && (map || set)) {
        arity(2);
        matching(a[1],key);
        return result(n=="erase" ? Type::Void : n=="count" ? Type::Int : Type::Bool,2);
    }
    if (n=="keys" && (map || set)) {
        auto ty=catalog.resolve("Vector<"+catalog.name(key,at)+">",at);
        return result(ty,1);
    }
    if (n=="put" && map) {
        arity(3);
        matching(a[1],key);
        matching(a[2],item);
        own(a[2]);
        return result(Type::Void,3);
    }
    if (n=="slice" && (k=="Array" || k=="Vector") && owner(a[0])>=0) {
        arity(3);
        expect(a[1],Type::Int);
        expect(a[2],Type::Int);
        auto ty=catalog.resolve("Slice<"+catalog.name(item,at)+">",at);
        return result(ty,3);
    }
    if (n=="reserve" && k=="Vector") {
        arity(2);
        expect(a[1],Type::Int);
        return result(Type::Void,2);
    }
    if (n=="clear" && k!="Fixed" && k!="Array" && k!="Slice" && k!="Bitset")
        return result(Type::Void,1);
    if (n=="count" && k=="Bitset") return result(Type::Int,1);
    if (n=="flip" && k=="Bitset") return result(Type::Void,1);
    if (n=="sort" && (k=="Array" || k=="Vector" || k=="Fixed") && catalog.sortable(item))
        return result(Type::Void,1);
    bool adaptor=k=="Stack" || k=="Queue" || k=="PriorityQueue";
    if ((n=="push" && adaptor) || (n=="push_front" && k=="Deque") ||
        (n=="push_back" && (k=="Vector" || k=="Deque")) || (n=="insert" && set)) {
        arity(2);
        matching(a[1],item);
        own(a[1]);
        return result(Type::Void,2);
    }
    if ((n=="pop" && adaptor) || (n=="pop_front" && k=="Deque") ||
        (n=="pop_back" && (k=="Vector" || k=="Deque"))) return result(Type::Void,1);
    if ((n=="front" && (seq || k=="Queue")) || (n=="back" && (seq || k=="Queue")) ||
        (n=="top" && (k=="Stack" || k=="PriorityQueue"))) return result(item,1);
    fail(at,"unsupported operation '"+n+"' on "+info.name);
}
