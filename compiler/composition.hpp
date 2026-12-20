// Included in Specializer. A statically selected function is a code identity
// plus immutable fields, never a runtime pointer. Wrappers re-use the same
// fields as their inputs, including two aliases of one captured callback.
std::map<string,Function> factories;
static Token synthetic(const string &text,Span at) {
    return {text,at,TokenKind::Name};
}
static bool composition(const Expr &e) {
    return e.form==Form::Binary && e.token.text==">>";
}
string endpoint(const Expr &e,const Env &env) {
    const auto &arg=ungroup(e);
    if (composition(arg)) return compose(arg,env);
    if (arg.form!=Form::Name && arg.form!=Form::Index)
        fail(arg.token.span,"bind the callback before composing it");
    return target(arg,"",env);
}
Expr invokeStatic(const string &callee,vector<Expr> args,Function &wrapper) {
    auto &name=wrapper.name;
    if (auto it=slots.find(callee);it!=slots.end()) {
        for (const auto &field:it->second) {
            auto &fields=slots[name.text];
            if (std::none_of(fields.begin(),fields.end(),[&](const Param &p){
                return p.name.text==field.name.text;
            })) {
                fields.push_back(field);
                wrapper.params.push_back(field);
            }
            args.push_back({Form::Name,field.name});
        }
    }
    return {Form::Apply,synthetic(callee,name.span),std::move(args)};
}
string wrapper(const Expr &e,const Env &env,const string &second,Block *init) {
    const auto at=e.token.span;
    auto first=endpoint(e.args.front(),env);
    auto types=type_syntax::parts(signatures.at(first));
    const auto total=types.size()-1;
    const auto count=init ? e.args.size()-1 : 0;
    if (count>total) fail(at,"too many arguments in partial application");
    if (anonymous>=512) fail(at,"callback wrapper limit exceeded");
    Function fn;
    const auto name="_$compose$"+std::to_string(anonymous++);
    fn.name=synthetic(name,at);
    string result=types.back();
    if (!second.empty()) {
        auto right=type_syntax::parts(signatures.at(second));
        if (right.size()!=2 || result=="void" || right[0]!=result)
            fail(at,"incompatible composition: "+display(signatures.at(first))+" then "+display(signatures.at(second)));
        result=right[1];
    }
    fn.result=synthetic(result,at);
    vector<Expr> args;
    vector<Param> fixed;
    for (std::size_t i=0;i<total;++i) {
        Param p{synthetic(name+"$arg"+std::to_string(i),at),synthetic(types[i],at)};
        args.push_back({Form::Name,p.name});
        if (i>=count) {
            fn.params.push_back(p);
            continue;
        }
        if (types[i].starts_with("mut ") || types[i]=="int[]" || types[i].starts_with("Slice<"))
            fail(at,"cannot partially bind a borrowed or mutable argument");
        fixed.push_back(p);
        Stmt value{Kind::Decl,p.name,{p.name},types[i]};
        value.args.push_back({Form::Capture,p.name,{e.args[i+1]}});
        expression(value.args.front(),env);
        init->push_back(std::move(value));
    }
    signatures[name]=signature(fn);
    if (!fixed.empty()) {
        slots[name]=fixed;
        fn.params.insert(fn.params.end(),fixed.begin(),fixed.end());
    }
    auto call=invokeStatic(first,std::move(args),fn);
    if (!second.empty()) call=invokeStatic(second,{std::move(call)},fn);
    Stmt ret{result=="void"?Kind::Effect:Kind::Return,e.token};
    ret.args.push_back(std::move(call));
    fn.body.push_back(std::move(ret));
    pending.push_back(std::move(fn));
    return name;
}
string compose(const Expr &e,const Env &env) {
    if (++depth>96) fail(e.token.span,"composition nesting limit exceeded");
    auto after=endpoint(e.args[1],env);
    auto id=wrapper(e,env,after,nullptr);
    --depth;
    return id;
}

// Only a single, statically known return shape can be lifted. All factory
// parameters must be captured once in parameter order. Thus no arguments
// disappear or change evaluation order when the factory call is erased.
void registerFactory(Function fn) {
    auto at=fn.name.span;
    if (fn.body.size()!=1 || fn.body.front().kind!=Kind::Return)
        fail(at,"static factory requires a single return");
    const auto &body=ungroup(fn.body.front().args.front());
    if (body.form!=Form::Lambda || body.captures.size()!=2*fn.params.size())
        fail(at,"factory must return a lambda capturing each parameter in order");
    std::set<string> seen;
    for (std::size_t i=0;i<fn.params.size();++i) {
        const auto &p=fn.params[i];
        if (!seen.insert(p.name.text).second || p.type.text.starts_with("mut ") ||
            type_syntax::callback(p.type.text) || p.type.text=="int[]" || p.type.text.starts_with("Slice<"))
            fail(p.name.span,"factory requires distinct value parameters");
        if (body.args[i].form==Form::BorrowCapture || body.args[i].form==Form::MoveCapture)
            fail(body.args[i].token.span,"a factory cannot return a borrowed or moved parameter");
        if (body.args[i].form!=Form::Name || body.args[i].token.text!=p.name.text ||
            body.captures[2*i+1].text!=p.type.text)
            fail(body.args[i].token.span,"factory captures must match parameter order and types");
    }
    vector<string> shape;
    for (std::size_t i=1;i<body.special.size();i+=2) shape.push_back(body.special[i].text);
    shape.push_back(body.special.back().text);
    if (type_syntax::join("$fn",shape)!=fn.result.text)
        fail(at,"factory result does not match its declared function type");
    auto key=fn.name.text;
    factories.emplace(key,std::move(fn));
}
string binding(const Expr &input,const string &type,const Env &env,Block &before) {
    const auto &arg=ungroup(input);
    if (arg.form==Form::Apply && arg.token.text=="partial" && !factories.contains("partial")) {
        if (arg.args.size()<2 || !arg.special.empty()) fail(arg.token.span,"partial expects a callback and fixed arguments");
        return wrapper(arg,env,"",&before);
    }
    const Expr *literal=&arg;
    Env bindings;
    bool factory=false;
    if (arg.form==Form::Apply && factories.contains(arg.token.text)) {
        const auto &fn=factories.at(arg.token.text);
        if (arg.args.size()!=fn.params.size()) fail(arg.token.span,"wrong factory argument count");
        if (!arg.special.empty() && arg.special.size()!=fn.generic.size())
            fail(arg.token.span,"wrong factory type argument count");
        for (const auto &p:fn.generic) bindings[p.text]="";
        if (arg.special.empty()) type_syntax::infer(fn.result.text,type,bindings,arg.token.span);
        for (std::size_t i=0;i<fn.generic.size();++i) {
            const auto &p=fn.generic[i];
            auto &ty=bindings.at(p.text);
            if (!arg.special.empty()) ty=type_syntax::substitute(arg.special[i].text,env,arg.token.span);
            if (ty.empty() || decimal(ty)) fail(arg.token.span,"factory needs a concrete type argument");
            satisfy(p,fn.constraints[i],ty,arg.token.span,bindings);
        }
        literal=&ungroup(fn.body.front().args.front());
        factory=true;
    }
    if (literal->form!=Form::Lambda) return target(arg,type,env);
    auto id=lambda(*literal,factory?bindings:env);
    if (auto it=slots.find(id);it!=slots.end()) {
        for (std::size_t i=0;i<it->second.size();++i) {
            const auto &field=it->second[i];
            Stmt init{Kind::Decl,field.name,{field.name},field.type.text};
            if (factory) init.args.push_back({Form::Capture,field.name,{arg.args[i]}});
            else init.args.push_back(capturedValue(*literal,field,i));
            expression(init.args.front(),env);
            before.push_back(std::move(init));
        }
    }
    return id;
}
