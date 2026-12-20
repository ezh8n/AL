// Included inside ast::Specializer. No callback value crosses the HIR boundary.
// Keep a residual ordinary template for each list of statically chosen targets.
// Its remaining type parameters can still be inferred by the ordinary checker.
struct Requirement {
    Token parameter;
    string pattern;
    string target;
};
std::map<string,Function> higher;
std::map<vector<string>,string> choices;
std::map<string,vector<Requirement>> requirements;
std::map<string,string> signatures;
std::size_t anonymous=0;
unsigned depth=0;

// Every lifted callback has one static target and zero or more values.
// The visible signature excludes the trailing environment slots.
std::map<string,vector<Param>> slots;
static const Expr &ungroup(const Expr &arg) {
    const Expr *p=&arg;
    while (p->form==Form::Group) p=&p->args.front();
    return *p;
}
static Expr capturedValue(const Expr &arg,const Param &slot,std::size_t i) {
    const auto &source=ungroup(arg);
    if (source.form!=Form::Lambda) return {Form::Name,slot.name};
    const auto &init=source.args.at(i);
    if (init.form==Form::BorrowCapture || init.form==Form::MoveCapture) return init;
    return {Form::Capture,slot.name,{init}};
}

static string signature(const Function &f) {
    vector<string> parts;
    for (const auto &p:f.params) parts.push_back(p.type.text);
    parts.push_back(f.result.text);
    return type_syntax::join("$fn",parts);
}
static string display(const string &sig) {
    auto types=type_syntax::parts(sig);
    string out="fn(";
    for (std::size_t i=0;i+1<types.size();++i)
        out+=(i?", ":"")+types[i];
    return out+") -> "+types.back();
}
static bool decimal(const string &s) {
    return !s.empty() && (s[0]=='-' || (s[0]>='0' && s[0]<='9'));
}
static string constant(const string &s, Span at) {
    if (!decimal(s)) fail(at,"expected an integer literal for const int");
    std::int64_t value{};
    const auto end=s.data()+s.size();
    auto result=std::from_chars(s.data(),end,value);
    if (result.ec!=std::errc{} || result.ptr!=end)
        fail(at,"constant argument outside int64 range");
    return std::to_string(value);
}
static void checkBound(const Token &name,const Env &env) {
    if (env.contains("$const$"+name.text) || env.contains("$fn$"+name.text))
        fail(name.span,"cannot shadow a static parameter or binding '"+name.text+"'");
}
static void verify(const Requirement &item, const Env &env, const string &actual,Span at) {
    auto expected=type_syntax::substitute(item.pattern,env,item.parameter.span);
    if (expected!=actual)
        fail(at,"callback '"+item.parameter.text+"' expects "+
             display(expected)+", got "+display(actual));
}
static void checkCallbackScope(const Token &name,const Env &env) {
    if (env.contains("$outer$"+name.text))
        fail(name.span,"implicit capture of callback '"+name.text+"' requires an outer environment");
}
static string resolved(const Expr &e,const Env &env) {
    checkCallbackScope(e.token,env);
    if (auto it=env.find("$fn$"+e.token.text);it!=env.end()) return it->second;
    if (auto it=env.find(e.token.text);it!=env.end()) return it->second;
    return e.special.empty()?e.token.text:e.special.front().text;
}

string lambda(const Expr &e,const Env &env) {
    if (anonymous>=512) fail(e.token.span,"lambda instance limit exceeded");
    Function fn;
    fn.name={"_$lambda$"+std::to_string(anonymous++),e.token.span,TokenKind::Name};
    for (std::size_t i=0;i+1<e.special.size();i+=2) {
        checkBound(e.special[i],env);
        auto type=e.special[i+1];
        replace(type,env);
        fn.params.push_back({e.special[i],type});
    }
    fn.result=e.special.back();
    replace(fn.result,env);
    const bool effect=fn.result.text=="void";
    if (effect && e.args.back().form!=Form::Apply)
        fail(fn.result.span,"void lambda requires an effect call");
    Stmt ret{effect?Kind::Effect:Kind::Return,e.token};
    ret.args.push_back(e.args.back());
    fn.body.push_back(std::move(ret));
    auto name=fn.name.text;
    signatures[name]=signature(fn);
    for (std::size_t i=0;i<e.captures.size();i+=2) {
        auto field=e.captures[i];
        checkBound(field,env);
        auto ty=e.captures[i+1];
        replace(ty,env);
        fn.params.push_back({field,ty});
        field.text=name+"$env"+std::to_string(i/2);
        slots[name].push_back({field,ty});
    }
    // The lifted body has a fresh scope. Only explicit slots cross it.
    Env local=env;
    for (const auto &[key,id]:env)
        if (key.starts_with("$fn$") && slots.contains(id))
            local["$outer$"+key.substr(4)]=id;
    block(fn.body,local,&fn.params);
    pending.push_back(std::move(fn));
    return name;
}

string target(const Expr &arg,const string &expected,const Env &env,bool defer=false) {
    if (arg.form==Form::Group) return target(arg.args.front(),expected,env,defer);
    if (arg.form==Form::Lambda) return lambda(arg,env);
    if (composition(arg)) return compose(arg,env);
    if (arg.form!=Form::Name &&
        !(arg.form==Form::Index && arg.args.front().form==Form::Name))
        fail(arg.token.span,"expected a static function name or a typed lambda");
    const auto &base=arg.form==Form::Name?arg:arg.args.front();
    auto name=resolved(base,env);
    Expr call{Form::Apply,base.token};
    call.token.text=name;
    if (arg.form==Form::Index) {
        if (!definitions.contains(name)) fail(base.token.span,"callback is not generic");
        for (std::size_t i=1;i<arg.args.size();++i) {
            auto token=Parser::argumentType(arg.args[i]);
            replace(token,env);
            call.special.push_back(token);
        }
    } else if (auto def=definitions.find(name);def!=definitions.end()) {
        if (defer) return name;
        // A concrete expected signature can determine an ordinary generic
        // target without evaluating any of the call's runtime expressions.
        Env inferred;
        for (auto &p:def->second.generic) inferred[p.text]="";
        type_syntax::infer(signature(def->second),expected,inferred,base.token.span);
        for (auto &p:def->second.generic) {
            if (inferred.at(p.text).empty())
                fail(base.token.span,"callback needs explicit generic arguments");
            call.special.push_back({inferred.at(p.text),base.token.span,TokenKind::Name});
        }
    }
    if (!call.special.empty()) {
        expression(call,{});
        name=call.token.text;
    }
    if (!signatures.contains(name))
        fail(base.token.span,"expected a named ez function or a typed lambda");
    return name;
}

void bind(Expr &call,const Function &source,const Env &env) {
    if (source.params.size()!=call.args.size()) fail(call.token.span,"wrong function argument count");
    Env explicitTypes;
    if (!call.special.empty()) {
        if (call.special.size()!=source.generic.size()) fail(call.token.span,"wrong generic argument count");
        for (std::size_t i=0;i<call.special.size();++i)
            explicitTypes[source.generic[i].text]=type_syntax::substitute(
                call.special[i].text,env,call.special[i].span);
    }
    vector<string> key{source.name.text};
    vector<Requirement> needs;
    vector<Expr> runtime;
    vector<Param> params;
    std::set<string> forwarded;
    for (std::size_t i=0;i<source.params.size();++i) {
        auto &param=source.params[i];
        auto &arg=call.args[i];
        if (!type_syntax::callback(param.type.text)) {
            params.push_back(param);
            runtime.push_back(std::move(arg));
            continue;
        }
        auto type=type_syntax::substitute(param.type.text,explicitTypes,param.type.span);
        auto name=target(arg,type,env,true);
        auto at=param.name;
        at.span=arg.token.span;
        needs.push_back({at,param.type.text,name});
        key.push_back(name);
        if (auto found=slots.find(name); found!=slots.end()) {
            const auto &fields=found->second;
            for (std::size_t j=0;j<fields.size();++j) {
                if (!forwarded.insert(fields[j].name.text).second) continue;
                params.push_back(fields[j]);
                runtime.push_back(capturedValue(arg,fields[j],j));
            }
        }
    }
    call.args=std::move(runtime);
    auto [entry,created]=choices.emplace(key,"_$bound$"+std::to_string(choices.size()));
    call.token.text=entry->second;
    if (!created) return;
    if (choices.size()>512) fail(call.token.span,"callback specialization limit exceeded");
    auto residual=source;
    residual.name.text=entry->second;
    residual.params=std::move(params);
    definitions.emplace(entry->second,std::move(residual));
    requirements.emplace(entry->second,std::move(needs));
}

void attach(const Function &source,Env &bindings,Span at) {
    auto it=requirements.find(source.name.text);
    if (it==requirements.end()) return;
    for (const auto &item:it->second) {
        auto id=item.target;
        if (definitions.contains(id)) {
            auto expected=type_syntax::substitute(item.pattern,bindings,at);
            id=target({Form::Name,{id,at,TokenKind::Name}},expected,{});
        }
        verify(item,bindings,signatures.at(id),at);
        bindings["$fn$"+item.parameter.text]=id;
    }
}
