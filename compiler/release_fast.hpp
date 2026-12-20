// Included inside CppEmitter. These rewrites are only enabled for native
// Release code with no execution observer (Debug, trace or counters).
std::map<int, const ir::Function*> scalarFunctions;

// The planner proves all input and grid accesses, including the shifted
// predecessor, and bounds every path sum. Retain the full grid and the
// forward visitation order. Its constructor already filled row 0 with zero.
bool fullTable(const ir::Stmt& s) {
    if (s.kind != ir::Kind::For || s.op != "verified_full_rows") return false;
    const auto& columns = s.body.at(0);
    const auto& assignment = columns.body.at(0).other.at(0);
    const auto& step = assignment.args.at(1);
    const auto& cost = step.args.at(0).args.at(1);
    const auto& reward = step.args.at(1).args.at(1).args.at(1);
    const string table = variable(assignment.args.at(0).args.at(0).id);
    const string i = variable(s.id), j = variable(columns.id);
    const string width = expr(columns.args.at(1));
    const auto w = fresh(), v = fresh(), row = fresh(), prev = fresh();
    runtime.use("algorithm");
    emit("for (ez::I "+i+" = 1; "+i+" < "+expr(s.args.at(1))+"; ++"+i+") {",s.span.line);
    ++depth;
    emit("const ez::I "+w+" = "+expr(cost)+", "+v+" = "+expr(reward)+";");
    emit("auto* "+row+" = "+table+".v.data() + "+i+" * "+width+";");
    emit("const auto* "+prev+" = "+row+" - "+width+";");
    emit("ez::I "+j+" = 0;");
    emit("for (; "+j+" < "+width+" && "+j+" < "+w+"; ++"+j+") "+row+"["+j+"] = "+prev+"["+j+"];");
    emit("for (; "+j+" < "+width+"; ++"+j+") "+row+"["+j+"] = std::max<ez::I>("+
         prev+"["+j+"], "+prev+"["+j+" - "+w+"] + "+v+");");
    --depth;
    emit("}");
    return true;
}

static bool integerVar(const ir::Expr& e) {
    return e.op==ir::Op::Var && e.type==Type::Int;
}
static bool constant(const ir::Expr& e, const char* value) {
    return e.op==ir::Op::Int && e.text==value;
}

// A loop counting divisions by two can use bit_width for positive inputs.
// For a near-overflowing starting counter run the original checked loop.
bool halfCount(const ir::Stmt& s) {
    using K = ir::Kind;
    if (s.kind!=K::While || s.body.size()!=2) return false;
    const auto& test=s.args[0];
    if (test.op!=ir::Op::Binary || test.text!=">" ||
        !integerVar(test.args[0]) || !constant(test.args[1],"0")) return false;
    const auto& add=s.body[0];
    const auto& halve=s.body[1];
    if (add.kind!=K::Store || add.op!="+=" || !integerVar(add.args[0]) ||
        !constant(add.args[1],"1") || halve.kind!=K::Store || halve.op!="/=" ||
        !integerVar(halve.args[0]) || !constant(halve.args[1],"2") ||
        test.args[0].id!=halve.args[0].id || add.args[0].id==halve.args[0].id) return false;
    headers.insert("bit");
    runtime.use("limits");
    const auto x=variable(halve.args[0].id), n=variable(add.args[0].id);
    emit("if ("+x+" > 0 && "+n+" <= std::numeric_limits<ez::I>::max()-63) {",s.span.line);
    ++depth;
    emit(n+" += ez::I(std::bit_width(std::uint64_t("+x+")));");
    emit(x+" = 0;");
    --depth;
    emit("} else {");
    ++depth; emitLoop(s); --depth;
    emit("}");
    return true;
}

// Only primitive elements have no destructor, and the size token is a
// scalar value, not an alias into the erased range. A negative token must
// still report the failing pop_back at its original source location.
bool truncateTrail(const ir::Stmt& s) {
    if (s.kind!=ir::Kind::While || s.body.size()!=1) return false;
    const auto& test=s.args[0];
    if (test.op!=ir::Op::Binary || test.text!=">" || !integerVar(test.args[1])) return false;
    const auto& size=test.args[0];
    if (size.op!=ir::Op::Builtin || size.text!="c:len" || size.args.size()!=1 ||
        size.args[0].op!=ir::Op::Var || !composite::is(size.args[0].type)) return false;
    const auto& info=layouts->at(composite::value(size.args[0].type));
    if (info.kind!="Vector" || info.parts.front()!=Type::Int) return false;
    const auto& pop=s.body[0];
    if (pop.kind!=ir::Kind::Effect || pop.args.size()!=1) return false;
    const auto& e=pop.args[0];
    if (e.op!=ir::Op::Builtin || e.text!="c:pop_back" || e.args.size()!=1 ||
        e.args[0].op!=ir::Op::Var || e.args[0].id!=size.args[0].id) return false;
    const auto t=expr(test.args[1]), v=variable(size.args[0].id);
    emit("if ("+t+" < 0) {",s.span.line);
    ++depth; emitLoop(s); --depth;
    emit("} else if (std::uint64_t("+t+") < "+v+".size()) {");
    ++depth;
    emit(v+".erase("+v+".begin() + "+t+", "+v+".end());");
    --depth;
    emit("}");
    return true;
}

// Bound a small integer map followed by a scalar sum. Expand only single-
// expression pure functions, and materialize every result once. An unsigned
// magnitude witness is checked once before entering the counted loop. Even
// intermediate values not used in the result must pass the witness.
struct MapProof {
    struct Value { string code, bound; };
    using Env = std::map<int,Value>;
    std::vector<string> guards, statements;
    const std::map<int, const ir::Function*>& functions;
    int index, sum, fuel=48;
    bool residue=false, product=false;

    string combine(const string& a, const string& b, bool multiply) {
        auto result="bound"+to_string(guards.size());
        auto op=multiply ? "__builtin_mul_overflow" : "__builtin_add_overflow";
        guards.push_back("std::uint64_t "+result+"; if ("+op+"("+a+", "+b+", &"+result+
                         ") || "+result+" > 9223372036854775807ULL) return false;");
        return result;
    }
    std::optional<Value> value(const ir::Expr& e, const Env& env, bool local=false) {
        using O = ir::Op;
        if (--fuel<0 || e.type!=Type::Int) return {};
        if (e.op==O::Int) {
            if (e.text.empty() || e.text[0]=='-') return {};
            return Value{e.text+"LL",e.text+"ULL"};
        }
        if (e.op==O::Var) {
            if (auto it=env.find(e.id);it!=env.end()) return it->second;
            if (local || e.id==index || e.id==sum) return {};
            const auto x=variable(e.id);
            return Value{"ez::I("+x+")", "magnitude("+x+")"};
        }
        if (e.op==O::Call) {
            auto rule=functions.find(e.id);
            if (rule==functions.end()) return {};
            const auto& f=*rule->second;
            if (f.params.size()!=e.args.size()) return {};
            Env args;
            for (size_t i=0;i<e.args.size();++i) {
                auto arg=value(e.args[i],env,local);
                if (!arg || f.types[i]!=Type::Int) return {};
                args.emplace(f.params[i],*arg);
            }
            return value(f.body.front().args.front(),args,true);
        }
        if (e.op!=O::Binary || e.args.size()!=2) return {};
        const auto& left=e.args[0];
        const auto& right=e.args[1];
        if (e.text=="%" && !local && integerVar(left) && left.id==index &&
            right.op==O::Int && !right.text.empty() && right.text[0]!='-' && right.text!="0") {
            residue=true;
            return Value{"("+variable(index)+" % "+right.text+"LL)", "("+right.text+"ULL-1)"};
        }
        if (e.text!="+" && e.text!="-" && e.text!="*") return {};
        auto a=value(left,env,local);
        if (!a) return {};
        auto b=value(right,env,local);
        if (!b) return {};
        product|=e.text=="*";
        auto limit=combine(a->bound,b->bound,e.text=="*");
        const auto name="term"+to_string(statements.size());
        statements.push_back("const ez::I "+name+" = "+a->code+" "+e.text+" "+b->code+";");
        return Value{name,limit};
    }
};

// Structured multi-yield reduction. Only generated stream loops qualify:
// inputs are scalar copies and no item or index aliases the accumulator.
// The bound counts all sites, even mutually exclusive sites. Never pull
// producer expressions out of their branch or infer from the sample input.
bool streamSum(const ir::Stmt& s) {
    using K=ir::Kind;
    if (s.args.size()!=2 || !constant(s.args[0],"0") || !integerVar(s.args[1])) return false;
    int sumId=-1;
    auto destination=[&](const auto& self,const ir::Block& b) -> void {
        for (const auto& st:b) {
            if (st.kind==K::Store && st.args.size()==2 && integerVar(st.args[0]))
                sumId=st.args[0].id;
            if (st.kind==K::If) { self(self,st.body); self(self,st.other); }
        }
    };
    destination(destination,s.body);
    if (sumId<0 || sumId==s.args[1].id || sumId==s.id) return false;
    MapProof proof{{},{},scalarFunctions,s.id,sumId};
    string row="0ULL";
    int sites=0, budget=32;
    auto visit=[&](const auto& self,const ir::Block& b) -> bool {
        for (size_t pos=0;pos<b.size();++pos) {
            if (--budget<0) return false;
            const auto& st=b[pos];
            if (st.kind==K::If && st.args.size()==1) {
                const auto& test=st.args[0];
                const auto& op=test.text;
                if (test.op!=ir::Op::Binary || test.args.size()!=2 ||
                    (op!="==" && op!="!=" && op!="<" && op!=">" && op!="<=" && op!=">="))
                    return false;
                auto a=proof.value(test.args[0],{});
                auto c=proof.value(test.args[1],{});
                if (!a || !c) return false;
                proof.statements.push_back("if ("+a->code+" "+op+" "+c->code+") {");
                if (!self(self,st.body)) return false;
                if (!st.other.empty()) {
                    proof.statements.push_back("} else {");
                    if (!self(self,st.other)) return false;
                }
                proof.statements.push_back("}");
                continue;
            }
            if (st.kind!=K::Let || st.args.size()!=1 || pos+1>=b.size()) return false;
            const auto& store=b[++pos];
            if (store.kind!=K::Store || store.op!="+=" || store.args.size()!=2 ||
                !integerVar(store.args[0]) || store.args[0].id!=sumId ||
                !integerVar(store.args[1]) || store.args[1].id!=st.id) return false;
            auto term=proof.value(st.args[0],{});
            if (!term) return false;
            row=proof.combine(row,term->bound,false);
            proof.statements.push_back(variable(sumId)+" += "+term->code+";");
            ++sites;
        }
        return true;
    };
    if (!visit(visit,s.body) || sites<2 || !proof.residue) return false;
    const auto n=variable(s.args[1].id), i=variable(s.id);
    auto total=proof.combine(row,"std::uint64_t("+n+")",true);
    proof.combine(total,"magnitude("+variable(sumId)+")",false);
    emit("if ("+n+" > 0 && [&]() { // stream sum bound",s.span.line);
    ++depth;
    emit("const auto magnitude = [](ez::I x) { return x < 0 ? std::uint64_t(0)-std::uint64_t(x) : std::uint64_t(x); };");
    for (auto& line:proof.guards) emit(line);
    emit("return true;");
    --depth;
    emit("}()) {");
    ++depth;
    emit("for (ez::I "+i+" = 0; "+i+" < "+n+"; ++"+i+") {");
    ++depth;
    for (auto& line:proof.statements) {
        if (line.starts_with("}")) --depth;
        emit(line);
        if (line.ends_with("{")) ++depth;
    }
    --depth;
    emit("}");
    --depth;
    emit("} else {");
    ++depth; emitLoop(s); --depth;
    emit("}");
    return true;
}

bool mappedSum(const ir::Stmt& s) {
    if (s.kind==ir::Kind::For && s.op=="stream_items") return streamSum(s);
    using K = ir::Kind;
    if (s.kind!=K::For || s.args.size()!=2 || !constant(s.args[0],"0") ||
        !integerVar(s.args[1]) || s.body.empty() || s.body.size()>5) return false;
    const auto& update=s.body.back();
    if (update.kind!=K::Store || update.op!="+=" || !integerVar(update.args[0])) return false;
    const int sumId=update.args[0].id;
    if (sumId==s.args[1].id || sumId==s.id) return false;
    MapProof proof{{},{},scalarFunctions,s.id,sumId};
    MapProof::Env env;
    for (size_t i=0;i+1<s.body.size();++i) {
        const auto& st=s.body[i];
        if (st.kind!=K::Let || st.args.size()!=1 || st.id==sumId) return false;
        auto term=proof.value(st.args[0],env);
        if (!term) return false;
        env.emplace(st.id,*term);
    }
    auto value=proof.value(update.args[1],env);
    if (!value || !proof.residue || !proof.product) return false;
    const auto n=variable(s.args[1].id), sum=variable(sumId), i=variable(s.id);
    auto total=proof.combine(value->bound,"std::uint64_t("+n+")",true);
    proof.combine(total,"magnitude("+sum+")",false);
    emit("if ("+n+" > 0 && [&]() {",s.span.line);
    ++depth;
    emit("const auto magnitude = [](ez::I x) { return x < 0 ? std::uint64_t(0)-std::uint64_t(x) : std::uint64_t(x); };");
    for (auto& line:proof.guards) emit(line);
    emit("return true;");
    --depth;
    emit("}()) {");
    ++depth;
    emit("for (ez::I "+i+" = 0; "+i+" < "+n+"; ++"+i+") {");
    ++depth;
    for (auto& line:proof.statements) emit(line);
    emit(sum+" += "+value->code+";");
    --depth;
    emit("}");
    --depth;
    emit("} else {");
    ++depth; emitLoop(s); --depth;
    emit("}");
    return true;
}

// Move a small nonrecursive arm to an inline entry point. The recursive
// continuation stays in one out-of-line body. Passing only scalar values
// and borrowed objects avoids new ownership or lifetime effects.
bool emitLeafEntry(const ir::Function& f) {
    using K = ir::Kind;
    using O = ir::Op;
    if (checked || tracing || profile || f.result!=Type::Void || f.body.size()!=1 ||
        f.body[0].kind!=K::If || f.body[0].args.size()!=1) return false;
    const auto& test=f.body[0];
    if (test.body.size()!=1 || (test.body[0].kind!=K::Store && test.body[0].kind!=K::Effect))
        return false;
    for (auto t:f.types) {
        if (t==Type::Int || t==Type::Bool || isView(t)) continue;
        if (!composite::is(t) || layouts->at(composite::value(t)).kind!="Vector") return false;
    }
    // Do not peel a recursive condition or base case, nor duplicate
    // arbitrarily large expressions even if written as one statement.
    int budget=24;
    auto small=[&](const auto& self, const ir::Expr& e) -> bool {
        if (--budget<0 || e.op==O::Call || e.text.starts_with("fold:")) return false;
        for (auto& arg:e.args)
            if (!self(self,arg)) return false;
        return true;
    };
    if (!small(small,test.args[0])) return false;
    for (auto& arg:test.body[0].args)
        if (!small(small,arg)) return false;
    int calls=0;
    auto count=[&](const auto& self, const ir::Block& block) -> void {
        for (auto& s:block) {
            if (s.kind==K::Effect && s.args.size()==1 && s.args[0].op==O::Call && s.args[0].id==f.id)
                ++calls;
            self(self,s.body);
            self(self,s.other);
        }
    };
    count(count,test.other);
    if (calls<2) return false;

    const string name="ez_branch_"+to_string(f.id);
    auto branch=signature(f);
    branch.replace(branch.find(functions.at(f.id)),functions.at(f.id).size(),name);
    string call=name+"(";
    for (size_t i=0;i<f.params.size();++i) {
        if (i) call+=", ";
        call+=variable(f.params[i]);
    }
    out<<"\nstatic "<<branch<<";\n";
    out<<"inline "<<signature(f)<<" { // ez:"<<f.span.line<<"\n";
    emit("if ("+expr(test.args[0],false)+") {",test.span.line);
    ++depth; block(test.body); --depth;
    emit("} else {");
    ++depth; emit(call+");"); --depth;
    emit("}");
    out<<"}\n\nstatic "<<branch<<" {\n";
    block(test.other);
    out<<"}\n";
    return true;
}
