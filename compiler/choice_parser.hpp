// Included inside ast::Parser. Each choice keeps its own payload pattern.
// Match arms are expanded after all declarations have been read.
Record enumeration() {
    Tokens t{lines[pos++]};
    t.need("enum");
    Record r{name(t)};
    r.choice=true;
    parameters(t,r.generic,r.constraints);
    t.need(":");
    t.end();
    if (pos==lines.size() || !lines[pos].indent) fail(r.name.span,"expected enum cases");
    int indent=lines[pos].indent;
    while (pos<lines.size() && lines[pos].indent==indent) {
        Tokens arm{lines[pos++]};
        auto tag=name(arm);
        if (r.fields.size()>=64) fail(tag.span,"too many enum cases");
        vector<string> payload;
        if (arm.eat("(") && !arm.eat(")")) {
            do {
                if (payload.size()>=32) fail(tag.span,"too many enum fields");
                payload.push_back(type_syntax::parse(arm).text);
            } while (arm.eat(","));
            arm.need(")");
        }
        arm.end();
        r.fields.push_back(tag);
        r.types.push_back({payload.empty() ? "bool" : type_syntax::join("Tuple",payload),tag.span,TokenKind::Name});
    }
    if (r.fields.size()<2) fail(r.name.span,"enum requires at least two cases");
    return r;
}
Stmt match(Tokens &t) {
    Stmt s{Kind::If,t.next()};
    s.type="$match";
    s.args.push_back(expr(t));
    t.need(":");
    t.end();
    if (pos==lines.size() || lines[pos].indent<=t.l.indent) fail(s.head.span,"expected match arms");
    int indent=lines[pos].indent;
    std::set<string> seen;
    while (pos<lines.size() && lines[pos].indent==indent) {
        Tokens arm{lines[pos++]};
        auto tag=name(arm);
        if (!seen.insert(tag.text).second) fail(tag.span,"unreachable duplicate match arm");
        Stmt item{Kind::If,tag};
        std::set<string> used;
        if (arm.eat("(") && !arm.eat(")")) {
            do {
                auto field=name(arm);
                if (field.text!="_" && !used.insert(field.text).second) fail(field.span,"duplicate pattern binding");
                item.names.push_back(field);
            } while (arm.eat(","));
            arm.need(")");
        }
        item.body=child(arm);
        s.body.push_back(std::move(item));
    }
    return s;
}
