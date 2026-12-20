#pragma once
#include "parser.hpp"
#include <map>
#include <optional>

#include "types.hpp"
#include "composite_types.hpp"
#include "specialize.hpp"
#include <deque>
#include "schema.hpp"
#include "algorithm.hpp"

namespace hir {
using std::string;
using std::vector;

enum class Op { Int, Bool, Var, Index, Unary, Binary, Builtin, Call };
struct Expr {
    Op op;
    Type type;
    Span span;
    string text;
    int id = -1;
    bool place = false;
    vector<Expr> args{};
    int coordinate = -1;
    int foldIndex = -1;
};
// A rows transition can only name this same binder minus a distance.
// Input symbols also need a whole-program positivity and immutability
// proof in dp::Planner, including in forced reference mode.
inline const Expr *rowLag(const Expr &x, int row) {
    if (x.op != Op::Binary || x.text != "-" || x.args.size() != 2 ||
        x.args[0].op != Op::Var || x.args[0].id != row) return nullptr;
    const auto &k = x.args[1];
    if (k.op == Op::Var && k.type == Type::Int) return &k;
    return k.op == Op::Int && std::stoll(k.text) > 0 ? &k : nullptr;
}

enum class Kind {
    DP,
    Domain,
    Read,
    Let,
    Print,
    Assert,
    Contract,
    Trace,
    If,
    While,
    For,
    Repeat,
    Break,
    Continue,
    Store,
    Structure,
    Effect,
    Scope,
    Return
};
struct Recurrence {
    string name, strategy;
    int row, column, choice;
};
struct Stmt {
    Kind kind;
    Span span;
    int id = -1;
    string op{};
    ast::Shape shape = ast::Shape::None;
    vector<Expr> args{};
    vector<Stmt> body{}, other{};
    vector<int> axes{};
    int merge = -1;
    std::int64_t identity = 0;
    std::string label{};
    std::optional<Recurrence> dp{};
};
using Block = vector<Stmt>;
struct Function {
    int id;
    Token name;
    Type result;
    vector<Type> types;
    vector<int> params;
    Block body;
    bool external = false;
};
struct Program {
    vector<Function> functions;
    Block main;
    std::optional<problem::ProblemSpec> spec{};
    int lastSymbol = 0;
    composite::Table composites{};
};

inline string tn(Type t) {
    if (numeric_type::is(t)) return numeric_type::name(t);
    if (composite::is(t)) return "composite #"+std::to_string(-int(t));
    if (isRecord(t)) return "struct #" + std::to_string(int(t)/256);
    if (isRows(t)) return "struct array";
    if (t == Type::String) return "string";
    if (t == Type::Strings) return "string array";
    if (t == Type::Real) return "real";
    if (t == Type::Snapshot) return "state version";
    if (t == Type::Collection) return "algorithm collection";
    if (t == Type::DSU)
        return "dsu";
    if (t == Type::Fenwick)
        return "fenwick";
    if (t == Type::SegTree)
        return "segtree";
    if (t == Type::Void)
        return "void";
    if (t == Type::Domain)
        return "domain";
    return t == Type::Int ? "int" : t == Type::Bool ? "bool" : "int array";
}
inline void expect(const Expr &e, Type t) {
    if (e.type != t)
        fail(e.span, "expected " + tn(t) + ", got " + tn(e.type));
}
inline Type scalar(const string &name) {
    if (name == "string") return Type::String;
    if (name == "void")
        return Type::Void;
    if (name == "int[]")
        return Type::View;
    if (name == "mut int[]")
        return Type::MutView;
    return name == "int" ? Type::Int : Type::Bool;
}

class Analyzer {
    algorithm::Program *plans = nullptr;
    std::map<int,int> versions;
    composite::Catalog catalog;
    ast::Specializer *templates = nullptr;
    std::deque<ast::Function> deferred;
    std::map<string, Type> records;
    std::map<Type, std::map<string,int>> fields;
    Type declaredType(const string &name, Span span, bool signature = false) {
        if (auto n=numeric_type::find(name)) return *n;
        if (auto it=records.find(name); it != records.end()) return it->second;
        if (catalog.accepts(name)) return catalog.resolve(name,span);
        if (signature && name!="mut int[]" && name.starts_with("mut ")) {
            auto t=catalog.resolve(name.substr(4),span);
            if (!composite::is(t) || catalog.slice(t))
                fail(span,"mut requires an owned container or int[]");
            return composite::loan(t);
        }
        if (signature && name=="string") return Type::String;
        if (name == "int" || name == "bool" || (!signature && name == "string") ||
            (signature && (name=="int[]" || name=="mut int[]")))
            return scalar(name);
        fail(span,"expected int or bool, or a declared struct");
    }
    struct Symbol {
        Type type;
        int id;
        bool mut;
        int coordinate;
        bool moved=false;
        bool borrowedCapture=false;
    };
    std::set<int> parameterIds;
    vector<std::map<string, Symbol>> scopes{{}};
    int uid = 0;
    std::map<int, Token> domains;
    std::map<int, vector<int>> arrays;
    std::set<int> vectors;
    string describe(int id) const {
        if (id < 0)
            return "plain int";
        const auto &d = domains.at(id);
        return "'" + d.text + "' at " + std::to_string(d.span.line) + ":" + std::to_string(d.span.column);
    }
    void requireCoordinate(const Expr &x, int target) const {
        expect(x, Type::Int);
        if (target >= 0 && x.coordinate != target)
            fail(x.span, "expected index of " + describe(target) + ", got " + describe(x.coordinate));
    }
    static Expr edge(const Expr &d, const string &which) {
        return {Op::Builtin, Type::Int, d.span, which, -1, false, {d}};
    }
    int loops = 0;
    bool hasSpec = false;
    struct Signature {
        int id;
        Type result;
        vector<Type> types;
        bool external;
    };
    std::map<string, Signature> signatures;
    std::optional<Type> returnType;
#include "closure_sema.hpp"
#include "composite_sema.hpp"

    std::optional<Symbol> lookup(const string &x) const {
        for (auto it = scopes.rbegin(); it != scopes.rend(); ++it) {
            auto f = it->find(x);
            if (f != it->end())
                return f->second;
        }
        return {};
    }
    int declare(const Token &name, Type type, bool mut = true, int coordinate = -1) {
        if (scopes.back().contains(name.text))
            fail(name.span, "duplicate declaration '" + name.text + "'");
        int id = ++uid;
        scopes.back().emplace(name.text, Symbol{type, id, mut, coordinate});
        return id;
    }
    Expr apply(const Token &name, vector<Expr> args) {
        const string &n = name.text;
        auto arity = [&](std::size_t k) {
            if (args.size() != k)
                fail(name.span, n + " expects " + std::to_string(k) + " arguments");
        };
        if (n == "index" && !args.empty() && args[0].type == Type::Domain) {
            arity(2);
            expect(args[1], Type::Int);
            int domain = args[0].id;
            if (args[1].coordinate >= 0)
                requireCoordinate(args[1], domain);
            return {Op::Builtin, Type::Int, name.span, n, -1, false, std::move(args), domain};
        }
        if (!args.empty() && isStructure(args[0].type)) {
            auto ty = args[0].type;
            if (ty==Type::Snapshot) fail(name.span,"expected a collection before the version");
            int axis = arrays.at(args[0].id).front();
            Type result = Type::Int;
            int coordinate = -1;
            if (ty == Type::Collection) {
                const auto &spec=plans->spec(plans->binding(args[0].id).owner);
                if (spec.versions && n=="snapshot") {
                    arity(1);
                    return {Op::Builtin,Type::Snapshot,name.span,n,-1,false,std::move(args)};
                }
                if (spec.versions && (n=="restore" || n=="sum_at")) {
                    arity(n=="restore"?2:4);
                    if (args[1].type!=Type::Snapshot || args[1].op!=Op::Var ||
                        versions.at(args[1].id)!=args[0].id)
                        fail(args[1].span,"expected a bound version of the same collection");
                    for (size_t k=2;k<args.size();++k) {
                        expect(args[k],Type::Int);
                        if (args[k].coordinate>=0) requireCoordinate(args[k],axis);
                    }
                    return {Op::Builtin,n=="restore"?Type::Void:Type::Int,name.span,n,-1,false,std::move(args)};
                }
                const bool write=n==spec.update.text;
                if (!write && n!=spec.query.text) fail(name.span,"operation not declared for "+spec.name.text);
                if (spec.observation) {
                    const auto &op=write?*spec.modification:*spec.observation;
                    arity(1+op.params.size());
                    for (size_t k=1;k<args.size();++k) {
                        expect(args[k],Type::Int);
                        if (write && k+1==args.size()) continue;
                        if (!op.range || args[k].coordinate>=0) requireCoordinate(args[k],axis);
                    }
                    // Only an IR opcode chosen from the typed expression enters
                    // codegen. No source identifier becomes a C++ member name.
                    return {Op::Builtin,write?Type::Void:Type::Int,name.span,op.shape(),-1,false,std::move(args)};
                }
                arity(n=="add"?4:n=="get"?2:3);
                for (size_t k=1; k<args.size(); ++k) {
                    expect(args[k],Type::Int);
                    if (write && k+1==args.size()) continue;
                    if (args[k].coordinate>=0 || n=="get" || n=="set") requireCoordinate(args[k],axis);
                }
                if (write) result=Type::Void;
            } else if (ty == Type::DSU && (n == "unite" || n == "same" || n == "find" || n == "size")) {
                arity(n == "unite" || n == "same" ? 3 : 2);
                for (size_t i = 1; i < args.size(); ++i)
                    requireCoordinate(args[i], axis);
                if (n == "find")
                    coordinate = axis;
                if (n == "unite")
                    result = Type::Void;
                if (n == "same")
                    result = Type::Bool;
            } else if ((ty == Type::Fenwick && n == "add") || (ty == Type::SegTree && n == "set")) {
                arity(3);
                requireCoordinate(args[1], axis);
                expect(args[2], Type::Int);
                result = Type::Void;
            } else if ((ty == Type::Fenwick && n == "prefix") ||
                       ((ty == Type::Fenwick || ty == Type::SegTree) && n == "query")) {
                arity(n == "query" ? 3 : 2);
                // A half-open end may be one past the last nominal point.
                for (size_t i = 1; i < args.size(); ++i) {
                    expect(args[i], Type::Int);
                    if (args[i].coordinate >= 0)
                        requireCoordinate(args[i], axis);
                }
            } else
                fail(name.span, "unsupported operation '" + n + "' on " + tn(ty));
            return {Op::Builtin, result, name.span, n, -1, false, std::move(args), coordinate};
        }
        if (auto it = signatures.find(n); it != signatures.end()) {
            const auto &sig = it->second;
            arity(sig.types.size());
            std::map<int, bool> borrowed;
            for (std::size_t i = 0; i < args.size(); ++i) {
                auto type = sig.types[i];
                auto &a = args[i];
                if (composite::is(type)) {
                    matching(a,composite::value(type));
                    const bool mut=composite::mut(type);
                    if (mut && (!a.place || a.op!=Op::Var))
                        fail(a.span,"mutable container parameter requires a writable variable");
                    int id=owner(a);
                    if (id>=0) {
                        auto [it,inserted]=borrowed.emplace(id,mut);
                        if (!inserted && (mut || it->second))
                            fail(a.span,"overlapping mutable container loans");
                    }
                    continue;
                }
                if (!isView(type)) {
                    expect(a, type);
                    continue;
                }
                expect(a, Type::Array);
                if (arrays.at(a.id).size() != 1)
                    fail(a.span, sig.external ? "C++ views require a one-dimensional array" :
                                                "views require a one-dimensional array");
                if (!sig.external && arrays.at(a.id).front() != -1)
                    fail(a.span, "cannot erase a nominal index domain at a function boundary");
                bool mut = type == Type::MutView;
                if (mut && !a.place)
                    fail(a.span, "mutable view requires writable storage");
                auto [it, inserted] = borrowed.emplace(a.id, mut);
                if (!inserted && (mut || it->second))
                    fail(a.span, sig.external ? "overlapping mutable C++ views" : "overlapping mutable views");
                if (sig.external)
                    a.type = type;
            }
            return {Op::Call, sig.result, name.span, n, sig.id, false, std::move(args)};
        }
        if (n == "push_back" || n == "pop_back" || n == "reserve" || n == "clear") {
            arity(n == "push_back" || n == "reserve" ? 2 : 1);
            if (args[0].op != Op::Var || !vectors.contains(args[0].id))
                fail(name.span,"resizing requires an owned vector");
            if (args.size()==2) expect(args[1],Type::Int);
            return {Op::Builtin,Type::Void,name.span,n,-1,false,std::move(args)};
        }
        if (n == "chr" || n == "slice") {
            arity(n == "chr" ? 1 : 3);
            for (size_t i = 0; i < args.size(); ++i)
                expect(args[i], i == 0 && n == "slice" ? Type::String : Type::Int);
            return {Op::Builtin, Type::String, name.span, n, -1, false, std::move(args)};
        }
        if (!args.empty() && args[0].type == Type::Strings) {
            if (n == "sort" || n == "len") {
                arity(1);
                return {Op::Builtin, n == "sort" ? Type::Void : Type::Int, name.span,
                        n == "sort" ? "sort_text" : n, -1, false, std::move(args)};
            }
            if (n == "lower_bound" || n == "upper_bound") {
                arity(2);
                expect(args[1], Type::String);
                return {Op::Builtin, Type::Int, name.span, n + "_text", -1, false, std::move(args)};
            }
        }
        if (n=="require_sorted" || n=="contains_sorted") {
            arity(n=="require_sorted"?1:2);
            expect(args[0],Type::Array);
            if (args[0].op!=Op::Var || arrays.at(args[0].id).size()!=1)
                fail(args[0].span,"expected one-dimensional owned array");
            if (args.size()==2) expect(args[1],Type::Int);
            return {Op::Builtin,n=="require_sorted"?Type::Void:Type::Bool,name.span,n,-1,false,std::move(args)};
        }
        if (n == "eof") {
            arity(0);
            if (returnType || hasSpec) fail(name.span, "eof requires stream input in main");
            return {Op::Builtin, Type::Bool, name.span, n};
        }
        if (n == "real" || n == "sqrt" || n == "round" || n == "trunc") {
            arity(1);
            bool cast = n == "round" || n == "trunc";
            if (n != "sqrt" || args[0].type != Type::Real)
                expect(args[0], cast ? Type::Real : Type::Int);
            return {Op::Builtin, cast ? Type::Int : Type::Real, name.span, "fp_"+n, -1, false, std::move(args)};
        }
        if (n == "mul_le") {
            arity(4);
            for (const auto &x : args) expect(x,Type::Int);
            return {Op::Builtin,Type::Bool,name.span,n,-1,false,std::move(args)};
        }
        if (n == "ratio") {
            arity(2);
            for (auto &arg : args) expect(arg, Type::Int);
            return {Op::Builtin, Type::Real, name.span, n, -1, false, std::move(args)};
        }
        if (n == "byte" || (n == "len" && args.size() == 1 && args[0].type == Type::String)) {
            arity(n == "len" ? 1 : 2);
            expect(args[0], Type::String);
            if (n == "byte") expect(args[1], Type::Int);
            return {Op::Builtin, Type::Int, name.span, n == "len" ? "bytes" : n, -1, false, std::move(args)};
        }
        const bool extremum = n == "min" || n == "max";
        if (n == "sum" || n == "len" || n == "lo" || n == "end" || (extremum && args.size() == 1)) {
            arity(1);
            expect(args[0], Type::Array);
            if ((n == "lo" || n == "end") && arrays.at(args[0].id).size() != 1)
                fail(name.span, n + " requires a one-dimensional array");
        } else if (n == "bit_and" || n == "bit_or" || n == "bit_xor" || n == "bit_not" ||
                   n == "popcount" || n == "bit_width" || n == "countl_zero" || n == "countr_zero" ||
                   n == "lowbit" || n == "shl" || n == "shr" || n == "wrapping_add" ||
                   n == "wrapping_sub" || n == "wrapping_mul") {
            arity(n == "bit_not" || n == "popcount" || n == "bit_width" || n == "countl_zero" ||
                  n == "countr_zero" || n == "lowbit" ? 1 : 2);
            for (const auto &arg : args)
                expect(arg, Type::Int);
        } else if (n == "abs" || n == "gcd" || extremum) {
            arity(n == "abs" ? 1 : 2);
            for (auto &arg : args)
                expect(arg, Type::Int);
            if (args.size() == 2 && args[0].coordinate >= 0 && args[1].coordinate >= 0)
                requireCoordinate(args[1], args[0].coordinate);
        } else
            fail(name.span, "unknown function '" + n + "'");
        return {Op::Builtin, Type::Int, name.span, n, -1, false, std::move(args)};
    }
    Expr aggregate(const ast::Expr &x) {
        const Token &binder = x.special[0];
        const auto &source = x.special[1].text;
        const auto &op = x.token.text;
        const auto at = x.token.span;
        const bool quantifier = op == "any" || op == "all";
        const bool elements = source == "elements";
        const bool indexed = x.special.size() == 3;
        if (indexed && !elements)
            fail(x.special[2].span, "an (index, value) binder requires element traversal");
        const auto &range = x.args[0];
        const bool slice = elements && range.form == ast::Form::Apply && range.token.text == "slice"
                           && range.args.size() == 3;
        auto first = expr(slice ? range.args[0] : range);
        int coord = -1;
        Expr lo = first, hi = first;
        Type element=Type::Int;
        if (source == "indices" || elements) {
            if (first.type == Type::String) {
                lo = {Op::Int,Type::Int,at,"0"};
                hi = edge(first,"bytes");
            } else if (composite::is(first.type)) {
                const auto &info = catalog.types.at(first.type);
                if (!composite::sequence(info.kind))
                    fail(first.span, "expected an indexed sequence");
                if (elements) {
                    element=info.parts.front();
                    if (!catalog.sortable(element))
                        fail(first.span,"aggregate requires scalar or ordered value elements");
                }
                lo = {Op::Int,Type::Int,at,"0"};
                hi = edge(first,"c:len");
            } else {
                expect(first, Type::Array);
                if (arrays.at(first.id).size() != 1) fail(at,"aggregate expects one axis");
                coord = arrays.at(first.id)[0];
                lo = edge(first, "lo");
                hi = edge(first, "end");
            }
            if (first.op != Op::Var) fail(first.span, "bind the collection to a name before iterating");
            if (slice) {
                lo = expr(range.args[1]);
                hi = expr(range.args[2]);
                expect(lo, Type::Int);
                expect(hi, Type::Int);
                if (first.type == Type::Array && arrays.at(first.id)[0] >= 0) {
                    for (const auto &p : {lo,hi})
                        if (p.coordinate >= 0) requireCoordinate(p,arrays.at(first.id)[0]);
                }
            }
        } else {
            hi = expr(x.args[1]);
            expect(lo, Type::Int);
            expect(hi, Type::Int);
            if (source == "..=") hi = edge(hi, "closed_end");
        }
        scopes.emplace_back();
        int index = indexed ? declare(x.special[2], Type::Int, false, coord) : -1;
        int id = declare(binder, element, false, elements ? -1 : coord);
        auto predicate = expr(x.args[x.args.size()-2]);
        auto value = expr(x.args.back());
        scopes.pop_back();
        expect(predicate, Type::Bool);
        const bool materialize=op=="collect" || op=="distinct";
        const bool copyValue=materialize && value.type!=Type::Bool && catalog.sortable(value.type);
        const bool number=numeric_type::integer(value.type) || numeric_type::fp(value.type);
        if (!copyValue && !number) expect(value, Type::Int);
        Type output = quantifier ? Type::Bool : value.type;
        if (materialize) {
            const string kind = op == "collect" ? "Vector" : "Set";
            if (catalog.record(kind) || records.contains(kind))
                fail(at, "a user struct shadows the required " + kind + " container");
            output = catalog.resolve(kind+"<"+catalog.name(value.type,at)+">",at);
        }
        Expr result{Op::Builtin,output,at,"fold:"+op,id,false,
                    {std::move(lo),std::move(hi),std::move(predicate),std::move(value)}};
        result.foldIndex = index;
        if (elements) result.args.push_back(std::move(first));
        return result;
    }
    Expr expr(const ast::Expr &x, bool effect = false, bool transfer = false) {
        using ast::Form;
        const auto &token = x.token;
        const auto &s = token.text;
        Span at = token.span;
        if (x.form==Form::Apply && s.starts_with("$closure$"))
            return makeClosure(x,transfer);
        if (x.form==Form::MoveCapture)
            fail(at,"move capture requires a local function binding");
        if (x.form==Form::BorrowCapture) {
            auto value=expr(x.args.at(0));
            if (value.op!=Op::Var || catalog.slice(value.type))
                fail(at,"ref capture requires a stable variable");
            value.place=false;
            return value;
        }
        if (x.form == Form::Capture) {
            auto value=expr(x.args.at(0));
            own(value);
            return value;
        }
        if (x.form == Form::Aggregate) return aggregate(x);
        if (x.form == Form::Group)
            return expr(x.args.front(),effect,transfer);
        if (x.form == Form::Name) {
            auto sym = lookup(s);
            if (!sym)
                fail(at, "unknown variable '" + s + "'");
            if (sym->moved) fail(at,"use of moved variable '"+s+"'");
            return {Op::Var, sym->type, at, s, sym->id, sym->mut, {}, sym->coordinate};
        }
        if (x.form == Form::Text)
            return {Op::Builtin, Type::String, at, "text:" + s.substr(1, s.size()-2)};
        if (x.form == Form::Number) {
            try {
                return {Op::Int, Type::Int, at, std::to_string(std::stoll(s))};
            } catch (const std::out_of_range &) {
                fail(at, "integer literal outside int64 range");
            }
        }
        if (x.form == Form::Boolean)
            return {Op::Bool, Type::Bool, at, s};
        if (x.form == Form::Unary && s == "-" && x.args[0].form == Form::Number) {
            const auto &raw = x.args[0].token.text;
            auto first = raw.find_first_not_of('0');
            if (first != string::npos && raw.compare(first, string::npos, "9223372036854775808") == 0)
                return {Op::Int, Type::Int, at, "-9223372036854775808"};
        }
        vector<Expr> a;
        for (const auto &arg : x.args)
            a.push_back(expr(arg));
        if (x.form == Form::Chain) {
            string ops = "chain";
            for (size_t i=0; i<x.special.size(); ++i) {
                Type t=numeric_type::is(a.front().type)?a.front().type:Type::Int;
                expect(a[i],t);
                expect(a[i+1],t);
                if (a[i].coordinate >= 0 && a[i+1].coordinate >= 0)
                    requireCoordinate(a[i+1],a[i].coordinate);
                ops += " " + x.special[i].text;
            }
            return {Op::Builtin,Type::Bool,at,ops,-1,false,std::move(a)};
        }
        if (x.form==Form::Apply && !a.empty() && a.front().type==Type::Collection &&
            plans->spec(plans->binding(a.front().id).owner).observation) {
            auto call=apply(token,std::move(a));
            if (call.type==Type::Void && !effect) fail(at,"void call requires its own statement");
            return call;
        }
        if (x.form == Form::Apply && s == "when" && !signatures.contains(s) && !records.contains(s)) {
            if (a.size()!=3) fail(at,"when expects a condition and two values");
            expect(a[0],Type::Bool);
            expect(a[2],a[1].type);
            if (!isScalar(a[1].type) && !numeric_type::is(a[1].type)) fail(at,"when expects scalar branches");
            if (a[1].coordinate != a[2].coordinate) fail(at,"when branches have different domains");
            auto ty = a[1].type;
            int coordinate = a[1].coordinate;
            return {Op::Builtin,ty,at,"when",-1,false,std::move(a),coordinate};
        }
        if (x.form == Form::Apply) {
            if (!signatures.contains(s) && !records.contains(s) && !catalog.accepts(s) &&
                !(templates && templates->generic(s))) {
                auto callee=lookup(s);
                if (callee && composite::is(callee->type) && catalog.types.at(callee->type).kind=="Closure") {
                    if (callee->moved) fail(at,"use of moved variable '"+s+"'");
                    a.insert(a.begin(),Expr{Op::Var,callee->type,at,s,callee->id});
                    return invokeClosure(at,std::move(a),effect);
                }
            }
            if (s.starts_with("$case$") || s.starts_with("$payload$")) {
                const bool tag=s.starts_with("$case$");
                auto i=catalog.caseIndex(a[0].type,s.substr(tag ? 6 : 9),at);
                const auto ty=tag ? Type::Bool : catalog.types.at(a[0].type).parts.at(i);
                return {Op::Builtin,ty,at,tag?"c:case":"c:payload",i,false,std::move(a)};
            }
            if (catalog.variant(s)) {
                vector<string> fields;
                for (const auto &arg:a) fields.push_back(catalog.name(arg.type,arg.span));
                auto [ty,index]=catalog.constructCase(s,fields,at);
                auto tuple=catalog.types.at(ty).parts.at(index);
                Expr value{Op::Bool,Type::Bool,at,"false"};
                if (!a.empty()) {
                    const auto &parts=catalog.types.at(tuple).parts;
                    if (parts.size()!=a.size()) fail(at,"invalid enum payload");
                    for (std::size_t i=0;i<parts.size();++i) matching(a[i],parts[i]);
                    value={Op::Builtin,tuple,at,"c:record",-1,false,std::move(a)};
                }
                return {Op::Builtin,ty,at,"c:tag",index,false,{std::move(value)}};
            }
            if (auto it=records.find(s); it != records.end()) {
                if (int(a.size()) != width(it->second)) fail(at,"wrong field count for " + s);
                for (auto &field : a) expect(field,Type::Int);
                return {Op::Builtin,it->second,at,"record",-1,false,std::move(a)};
            }
            if (templates && templates->generic(s)) {
                vector<string> names;
                for (auto &arg:a)
                    names.push_back(arg.type==Type::Array ? "int[]" : catalog.name(arg.type,arg.span));
                vector<ast::Function> instances;
                Token callee=token;
                callee.text=templates->infer(token,names,instances);
                for (auto &instance:instances) {
                    signature(instance);
                    deferred.push_back(std::move(instance));
                }
                auto call=apply(callee,std::move(a));
                if (call.type==Type::Void && !effect)
                    fail(at,"void call requires its own statement");
                return call;
            }
            if (!signatures.contains(s)) {
                auto target=numeric_type::find(s);
                if (s=="int") target=Type::Int;
                if (target) {
                    if (a.size()!=1 || !(a[0].type==Type::String || a[0].type==Type::Int ||
                        a[0].type==Type::Real || numeric_type::is(a[0].type)))
                        fail(at,"numeric conversion expects one number or token");
                    return {Op::Builtin,*target,at,"ncast",-1,false,std::move(a)};
                }
                if (!a.empty() && numeric_type::integer(a[0].type) && (s=="shl" || s=="shr" ||
                    s=="bit_and" || s=="bit_or" || s=="bit_xor" || s=="bit_not")) {
                    auto t=a[0].type;
                    if (a.size()!=(s=="bit_not"?1u:2u)) fail(at,"wrong bit operation arity");
                    if (a.size()==2) expect(a[1],s=="shl" || s=="shr"?Type::Int:t);
                    return {Op::Builtin,t,at,"num:"+s,-1,false,std::move(a)};
                }
                if (catalog.accepts(s)) return constructor(token,std::move(a));
                if (!a.empty() && composite::is(a.front().type))
                    return collection(token,std::move(a),effect);
                if (s.find('<')!=string::npos) fail(at,"function is not generic");
            }
            if (s=="len" && a.size()==1 && isRows(a[0].type))
                return {Op::Builtin, Type::Int, at, "len", -1, false, std::move(a)};
            auto call = apply(token, std::move(a));
            if (call.type == Type::Void && !effect)
                fail(at, "void call requires its own statement");
            return call;
        }
        if (x.form == Form::Field) {
            if (composite::is(a[0].type)) return member(token,std::move(a));
            if (!isRecord(a[0].type) || !fields.at(a[0].type).contains(s))
                fail(at,"unknown struct field '" + s + "'");
            return {Op::Builtin,Type::Int,at,"field",fields.at(a[0].type).at(s),a[0].place,std::move(a)};
        }
        if (x.form == Form::Index) {
            if (composite::is(a[0].type)) return subscript(at,std::move(a));
            if (isRows(a[0].type)) {
                if (a.size()!=2) fail(at,"struct array expects one index");
                expect(a[1],Type::Int);
                return {Op::Index,Type(int(a[0].type)-1),at,"[]",-1,a[0].place,std::move(a)};
            }
            if (a[0].type == Type::Strings) {
                if (a.size() != 2) fail(at, "string array expects one index");
                expect(a[1], Type::Int);
                return {Op::Index, Type::String, at, "[]", -1, a[0].place, std::move(a)};
            }
            expect(a[0], Type::Array);
            const auto &axes = arrays.at(a[0].id);
            if (a.size() != axes.size() + 1)
                fail(at, "expected " + std::to_string(axes.size()) + " indices");
            for (std::size_t k = 0; k < axes.size(); ++k)
                requireCoordinate(a[k + 1], axes[k]);
            return {Op::Index, Type::Int, at, vectors.contains(a[0].id) ? "vector_index" : "[]",
                    -1, a[0].place, std::move(a)};
        }
        if (x.form == Form::Unary) {
            Type ty = (s == "!" || s == "not") ? Type::Bool : Type::Int;
            if (s=="-" && numeric_type::is(a[0].type) && a[0].type!=Type::Char) ty=a[0].type;
            expect(a[0], ty);
            return {Op::Unary, ty, at, s, -1, false, std::move(a)};
        }
        int p = ast::prec(s);
        if (a[0].coordinate >= 0 && a[1].coordinate >= 0)
            requireCoordinate(a[1], a[0].coordinate);
        if (numeric_type::is(a[0].type) && p>=3) {
            Type t=a[0].type;
            expect(a[1],t);
            if ((p>=5 && t==Type::Char) || (s=="%" && numeric_type::fp(t))) fail(at,"invalid numeric operator");
            return {Op::Binary,p<5?Type::Bool:t,at,s,-1,false,std::move(a)};
        }
        if (a[0].type == Type::Real && a[1].type == Type::Real && p >= 3 && s != "%")
            return {Op::Binary, p < 5 ? Type::Bool : Type::Real, at, s, -1, false, std::move(a)};
        if (a[0].type == Type::String && a[1].type == Type::String && (p == 3 || p == 4 || s == "+"))
            return {Op::Binary, s == "+" ? Type::String : Type::Bool, at, s, -1, false, std::move(a)};
        if (p == 3) {
            if (a[0].type != a[1].type || !isScalar(a[0].type))
                fail(at, "equality requires matching scalar types");
        } else {
            Type required = p <= 2 ? Type::Bool : Type::Int;
            expect(a[0], required);
            expect(a[1], required);
        }
        return {Op::Binary, p >= 5 ? Type::Int : Type::Bool, at, s, -1, false, std::move(a)};
    }

    // Normalize each dimension to two half-open bounds. Preserve nominal
    // identity separately so a later lowering cannot infer it from sizes.
    static void resolveAxes(const ast::Stmt &x, Stmt &s) {
        auto raw = std::move(s.args);
        s.args.clear();
        std::size_t i = 0;
        for (auto shape : x.dimensions) {
            auto first = std::move(raw.at(i++));
            int id = -1;
            if (shape == ast::Shape::Size && first.type == Type::Domain) {
                id = first.id;
                s.args.push_back(edge(first, "lo"));
                s.args.push_back(edge(first, "end"));
            } else {
                expect(first, Type::Int);
                if (shape == ast::Shape::Size) {
                    s.args.push_back({Op::Int, Type::Int, first.span, "0"});
                    s.args.push_back(std::move(first));
                } else {
                    auto last = std::move(raw.at(i++));
                    expect(last, Type::Int);
                    s.args.push_back(std::move(first));
                    s.args.push_back(shape == ast::Shape::Closed ? edge(last, "closed_end")
                                                                 : std::move(last));
                }
            }
            s.axes.push_back(id);
        }
        if (x.kind == ast::Kind::Structure && i < raw.size())
            s.args.push_back(std::move(raw.at(i)));
        if (x.kind == ast::Kind::Decl) {
            expect(raw.at(i), Type::Int);
            s.args.push_back(std::move(raw.at(i)));
        }
        s.shape = ast::Shape::HalfOpen;
    }

    std::set<string> contractNames;
    std::set<int> mergeChecks;

    int checkedContracts = 0;
    std::map<int,Span> diagnosticCalls;
    void observable(const Expr &e, bool predicate) {
        if (e.op == Op::Call) {
            if (!predicate) fail(e.span,"observe the result of a function via a local variable");
            diagnosticCalls.emplace(e.id,e.span);
        }
        if (e.op==Op::Builtin && (e.text=="eof" || e.text.starts_with("c:")))
            fail(e.span,"diagnostic requires a read-only value");
        for (const auto &arg : e.args) observable(arg,predicate);
    }
    void checkPredicates(const Program &p) const {
        std::set<int> visited;
        for (const auto &[root,span] : diagnosticCalls) {
            for (auto ty : p.functions.at(root).types)
                if (ty==Type::MutView || composite::is(ty))
                    fail(span,"diagnostic cannot borrow mutable state; use a local variable");
            std::set<int> pending{root};
            while (!pending.empty()) {
                const auto id=*pending.begin();
                pending.erase(pending.begin());
                if (!visited.insert(id).second) continue;
                const auto &fn=p.functions.at(id);
                if (fn.external) fail(span,"observe the result of external code via a local variable");
                auto visit = [&](const auto &self,const Expr &e) -> void {
                    if (e.op==Op::Builtin && e.text=="eof") fail(span,"diagnostic cannot inspect the input stream");
                    for (const auto &a:e.args) self(self,a);
                };
                auto scan = [&](const auto &self,const Block &b) -> void {
                    for (const auto &s:b) {
                        for (const auto &e:s.args) visit(visit,e);
                        self(self,s.body); self(self,s.other);
                    }
                };
                scan(scan,fn.body);
                checkMerge(fn.body,pending);
            }
        }
    }
    void diagnostic(const ast::Stmt &x, Stmt &s, bool prefix) {
        const auto &name = x.names.front();
        const auto &op = x.head.text;
        const auto &a = s.args;
        if (name.text.size() > 64)
            fail(name.span, "diagnostic name exceeds 64 bytes");
        s.label = name.text;
        s.op = op;
        for (const auto &e : a)
            observable(e, op=="contract" || op=="assume");
        auto count = [&](size_t n) {
            if (a.size() != n)
                fail(s.span, op + " expects " + std::to_string(n) + " expressions");
        };
        auto array = [&](const Expr &e) {
            expect(e, Type::Array);
            if (arrays.at(e.id).size() != 1)
                fail(e.span, op + " requires a one-dimensional array");
        };
        if (x.kind == ast::Kind::Trace) {
            s.kind = Kind::Trace;
            count(2);
            expect(a[0], Type::Int);
            if (!isScalar(a[1].type))
                fail(a[1].span, "expected scalar trace value");
            return;
        }
        s.kind = Kind::Contract;
        s.id = op == "assume" ? -1 : checkedContracts++;
        if (!contractNames.insert(name.text).second)
            fail(name.span, "duplicate contract ID '" + name.text + "'");
        if (contractNames.size() > 4096)
            fail(name.span, "too many contracts");
        if (!prefix && (op == "invariant" || op == "ensures" || op == "decreases"))
            fail(s.span, op + " must appear at the beginning of a loop");
        if (op == "monoid") {
            count(2);
            const auto it = signatures.find(x.merge->text);
            if (it == signatures.end() || it->second.external || it->second.result != Type::Int ||
                it->second.types != vector<Type>{Type::Int, Type::Int})
                fail(x.merge->span, "expected ez merge function (int, int) -> int");
            mergeChecks.insert(s.merge = it->second.id);
            expect(a[0], Type::Int);
            array(a[1]);
        } else if (op == "sorted" || op == "monotone" || op == "nonnegative" || op == "topological") {
            count(op == "topological" ? 3 : 1);
            for (const auto &e : a)
                array(e);
        } else if (op == "decreases") {
            count(1);
            expect(a[0], Type::Int);
        } else {
            expect(a[0], Type::Bool);
            if (a.size() > 9)
                fail(s.span, "at most eight witness values");
            for (size_t i = 1; i < a.size(); ++i)
                if (!isScalar(a[i].type))
                    fail(a[i].span, "expected a scalar witness");
        }
    }

    static void checkMerge(const Block &body, std::set<int> &pending) {
        auto calls = [&](const auto &self, const Expr &e) -> void {
            if (e.op == Op::Call)
                pending.insert(e.id);
            for (const auto &arg : e.args)
                self(self, arg);
        };
        for (const auto &s : body) {
            if (s.kind == Kind::Trace || s.kind == Kind::Contract)
                fail(s.span, "monoid test cannot invoke other diagnostics");
            if (s.merge >= 0)
                pending.insert(s.merge);
            for (const auto &a : s.args)
                calls(calls, a);
            checkMerge(s.body, pending);
            checkMerge(s.other, pending);
        }
    }
  public:
    static bool same(const Expr &x, const Expr &y) {
        if (x.op != y.op || x.text != y.text || x.id != y.id || x.args.size() != y.args.size())
            return false;
        for (size_t i = 0; i < x.args.size(); ++i)
            if (!same(x.args[i], y.args[i])) return false;
        return true;
    }
  private:
    // A self read must be a direct load from a strictly earlier coordinate.
    // Reject whole-array reads (including views), which would hide dependencies.
    static void dependencies(const Expr &e, int id, const Expr *prior, const Expr *second = nullptr,
                             int row = -1) {
        if (e.op == Op::Index && e.args[0].op==Op::Var && e.args[0].id == id) {
            if (row >= 0 ? !rowLag(e.args[1], row)
                         : !prior || (!same(e.args[1], *prior) && (!second || !same(e.args[1], *second))))
                fail(e.span, "cyclic or unproven DP dependency");
            for (size_t k = 2; k < e.args.size(); ++k)
                dependencies(e.args[k], id, prior, second, row);
            return;
        }
        if (e.op == Op::Var && e.id == id)
            fail(e.span, "DP state must be read at an earlier coordinate");
        for (const auto &a : e.args) dependencies(a, id, prior, second, row);
    }
    // Only a predecessor vertex or a strictly shorter interval is available.
    // Do not allow a call, fold, view or container to hide reads or side effects.
    static void scheduledReads(const Expr &e, const Stmt &s, bool step) {
        if (e.type != Type::Int && e.type != Type::Bool)
            fail(e.span, "scheduled DP expects scalar expressions and indexed int arrays");
        if (e.op == Op::Index) {
            const auto &base = e.args[0];
            if (e.text != "[]" || base.op != Op::Var || base.type != Type::Array)
                fail(e.span, "scheduled DP expects plain indexed int arrays");
            if (base.id == s.id) {
                const auto &d = *s.dp;
                auto is = [](const Expr &x, int id) { return x.op == Op::Var && x.id == id; };
                const auto &i = e.args[1];
                bool ok = is(i, d.column);
                if (s.op == "subsets") {
                    const auto &args = i.args;
                    ok = i.op == Op::Binary && i.text == "-" && is(args[0], d.row) &&
                         args[1].op == Op::Builtin && args[1].text == "shl" &&
                         args[1].args[0].op == Op::Int && args[1].args[0].text == "1" &&
                         is(args[1].args[1], d.column);
                } else if (s.op == "interval") {
                    const auto &j = e.args[2];
                    ok = (is(i, d.row) && is(j, d.choice)) ||
                         (i.op == Op::Binary && i.text == "+" && is(i.args[0], d.choice) &&
                          i.args[1].op == Op::Int && i.args[1].text == "1" && is(j, d.column));
                }
                if (!step || !ok) fail(e.span, "cyclic or unproven scheduled DP dependency");
            }
            for (size_t k = 1; k < e.args.size(); ++k) scheduledReads(e.args[k], s, step);
            return;
        }
        if (e.op == Op::Call || (e.op == Op::Builtin && e.text != "min" && e.text != "max" &&
                                e.text != "abs" && e.text != "when" && e.text != "shl" &&
                                e.text != "popcount" && e.text != "bit_and" && !e.text.starts_with("chain ")))
            fail(e.span, "scheduled DP expects pure scalar operations");
        for (const auto &a : e.args) scheduledReads(a, s, step);
    }
    Stmt recurrence(const ast::Stmt &x) {
        const auto at = x.head.span;
        const bool rows = x.type == "rows";
        const auto &names = x.names;
        for (size_t i = 0; i < names.size(); ++i)
            for (size_t j = 0; j < i; ++j)
                if (names[i].text == names[j].text)
                    fail(names[i].span, "duplicate DP binding");
        Stmt s{Kind::DP, at};
        s.op = x.type;
        s.axes.assign(rows ? 2 : 1, -1);
        size_t k = 0;
        auto next = [&]() { return expr(x.args.at(k++)); };
        if (x.type == "dag" || x.type == "tree" || x.type == "interval" || x.type == "subsets") {
            const bool interval = x.type == "interval", subset = x.type == "subsets";
            s.label = x.reduction;
            s.axes.assign(interval ? 2 : 1, -1);
            s.args.push_back(next());
            expect(s.args[0], Type::Int);
            if (!interval && !subset) {
                for (int side = 0; side < 2; ++side) {
                    auto a = next();
                    if (a.type != Type::Array || a.op != Op::Var || vectors.contains(a.id) ||
                        !arrays.contains(a.id) || arrays.at(a.id) != vector<int>{-1})
                        fail(a.span, "DP edges must be plain one-dimensional int arrays");
                    s.args.push_back(a);
                }
            }
            s.id = declare(names[0], Type::Array, false);
            arrays.emplace(s.id, s.axes);
            scopes.emplace_back();
            auto bind = [&](int index) { return declare(names[index], Type::Int, false); };
            int row = bind(1), col = interval ? bind(2) : -1;
            auto base = next();
            if (!interval) col = bind(2);
            int inner = subset ? -1 : bind(3);
            auto term = next();
            scopes.pop_back();
            s.dp = Recurrence{names[0].text, x.strategy, row, col, inner};
            expect(base, Type::Int);
            expect(term, Type::Int);
            scheduledReads(base, s, false);
            scheduledReads(term, s, true);
            s.args.insert(s.args.end(), {base, term});
            return s;
        }
        if (x.type == "series") {
            auto length = next();
            expect(length, Type::Int);
            s.id = declare(names[0], Type::Array, false);
            arrays.emplace(s.id, s.axes);
            scopes.emplace_back();
            int i = declare(names[1], Type::Int, false);
            Expr row{Op::Var, Type::Int, at, names[1].text, i};
            Expr previous{Op::Binary, Type::Int, at, "-", -1, false,
                          {row, {Op::Int, Type::Int, at, "1"}}};
            Expr second = previous;
            second.args[1].text = "2";
            auto first = next(), other = next(), step = next();
            for (const auto *term : {&first, &other, &step})
                expect(*term, Type::Int);
            dependencies(first, s.id, nullptr);
            dependencies(other, s.id, nullptr);
            dependencies(step, s.id, &previous, &second);
            scopes.pop_back();
            s.args = {length, first, other, step};
            s.dp = Recurrence{names[0].text, x.strategy, i, -1, -1};
            return s;
        }
        if (x.shape == ast::Shape::Indices) {
            auto a = next();
            expect(a, Type::Array);
            const auto &axes = arrays.at(a.id);
            if (axes.size() != 1 || axes[0] != -1)
                fail(a.span, "DP indices require a plain one-dimensional array");
            s.args = {edge(a, "lo"), edge(a, "end")};
        } else {
            auto a = next(), b = next();
            expect(a, Type::Int);
            expect(b, Type::Int);
            s.args = {a, x.shape == ast::Shape::Closed ? edge(b, "closed_end") : b};
        }
        s.id = declare(names[0], Type::Array, false);
        arrays.emplace(s.id, s.axes);
        scopes.emplace_back();
        int i = declare(names[1], Type::Int, false);
        int j = declare(names[2], Type::Int, false);
        if (rows) {
            auto base = next(), step = next();
            expect(base, Type::Int);
            expect(step, Type::Int);
            dependencies(base, s.id, nullptr);
            dependencies(step, s.id, nullptr, nullptr, i);
            s.args.insert(s.args.end(), {base, step});
        } else {
            Expr row{Op::Var, Type::Int, at, names[1].text, i};
            Expr previous{Op::Var, Type::Int, at, names[2].text, j};
            auto candidate = next(), lo = next(), hi = next(), condition = next();
            expect(candidate, Type::Int);
            expect(condition, Type::Bool);
            if (!same(lo, s.args[0]) || !same(hi, row))
                fail(hi.span, "DP candidates must cover the strict prefix from the same lower bound");
            dependencies(condition, s.id, &previous);
            dependencies(candidate, s.id, &previous);
            scopes.back().erase(names[2].text);
            auto empty = next();
            expect(empty, Type::Int);
            dependencies(empty, s.id, nullptr);
            s.args.insert(s.args.end(), {condition, candidate, empty});
        }
        scopes.pop_back();
        int choice = -1;
        if (names.size() == 4) {
            choice = declare(names[3], Type::Array, false);
            arrays.emplace(choice, s.axes);
        }
        s.dp = Recurrence{names[0].text, x.strategy, i, j, choice};
        return s;
    }

    // Reuse a lexical symbol, never the address of a temporary or vector element.
    // A transfer consumes its source name but retains the original storage ID.
    void captureAlias(const ast::Stmt &decl) {
        const auto &init=decl.args.front();
        const auto &source=init.args.at(0);
        auto value=expr(source);
        const auto at=source.token.span;
        if (value.op!=Op::Var || catalog.slice(value.type))
            fail(at,"ref and move capture require a stable variable");
        matching(value,declaredType(decl.type,at));
        bool move=init.form==ast::Form::MoveCapture;
        auto &scope=scopes.back();
        if (move) moveLocal(source.token,value);
        const auto &name=decl.names.front();
        if (!scope.emplace(name.text,Symbol{value.type,value.id,false,value.coordinate,false,!move}).second)
            fail(name.span,"duplicate capture binding");
    }

    Block block(const ast::Block &input, bool loopPrefix = false) {
        Block out;
        for (const auto &x : input) {
            using A = ast::Kind;
            const auto at = x.head.span;
            const auto &op = x.head.text;
            const bool clause = x.kind == A::Contract &&
                                (op == "invariant" || op == "ensures" || op == "decreases");
            if (!clause)
                loopPrefix = false;
            if (x.kind==A::Decl && x.args.size()==1 &&
                (x.args[0].form==ast::Form::BorrowCapture || x.args[0].form==ast::Form::MoveCapture)) {
                captureAlias(x);
                continue;
            }
            Stmt s{Kind::Let, at};
            s.shape = x.shape;
            if (hasSpec && x.kind == A::Read)
                fail(at, "cannot mix problem and read");
            if (returnType && (x.kind == A::Read || x.kind == A::Print))
                fail(at, "I/O is not allowed in a function");
            if (!returnType && x.kind == A::Return)
                fail(at, "return outside a function");
            if (x.kind == A::Read && x.shape == ast::Shape::None) {
                for (const auto &n : x.names) {
                    out.push_back({Kind::Read, n.span, declare(n, numeric_type::find(x.type).value_or(x.type.empty() ? Type::Int : Type::String)), x.type});
                    out.back().label=n.text;
                }
                continue;
            }
            // Only a bare identifier on the left of '=' can introduce a binding.
            if (x.kind == A::Store && op == "=" && x.args[0].form == ast::Form::Name) {
                const auto &name = x.args[0].token;
                if (plans && !returnType && plans->declarations.contains(name.span.line)) {
                    auto &i=plans->declarations.at(name.span.line);
                    if (i.name.text!=name.text || lookup(name.text) || ast::reserved(name.text))
                        fail(name.span,"invalid or duplicate collection binding");
                    plans->spec(i.owner);
                    auto input=expr(x.args[1]);
                    expect(input,Type::Array);
                    auto axes=arrays.at(input.id);
                    if (axes.size()!=1) fail(input.span,"expected one-dimensional collection state");
                    i.symbol=s.id=declare(name,Type::Collection,false);
                    arrays.emplace(s.id,axes);
                    s.op="collection";
                    s.args.push_back(std::move(input));
                    out.push_back(std::move(s));
                    continue;
                }
                if (!lookup(name.text)) {
                    if (ast::reserved(name.text))
                        fail(name.span, "expected a variable name, got '" + name.text + "'");
                    const auto &rhs=x.args[1];
                    if (rhs.form==ast::Form::Apply && rhs.token.text=="vector" &&
                        !signatures.contains("vector") && !records.contains("vector")) {
                        if (!rhs.args.empty()) fail(rhs.token.span,"vector expects no arguments");
                        s.id = declare(name,Type::Array);
                        s.shape = ast::Shape::Size;
                        s.axes = {-1};
                        s.op = "vector";
                        s.args = {{Op::Int,Type::Int,at,"0"},{Op::Int,Type::Int,at,"0"}};
                        arrays.emplace(s.id,s.axes);
                        vectors.insert(s.id);
                        out.push_back(std::move(s));
                        continue;
                    }
                    auto init = expr(x.args[1],false,true);
                    own(init);
                    if (init.type==Type::Snapshot && init.op==Op::Builtin && init.text=="snapshot") {
                        s.id=declare(name,Type::Snapshot,false);
                        versions.emplace(s.id,init.args[0].id);
                        s.args.push_back(std::move(init));
                        out.push_back(std::move(s));
                        continue;
                    }
                    if (isStructure(init.type))
                        fail(init.span, "cannot copy a data structure");
                    if (init.type == Type::Domain)
                        fail(init.span, "cannot copy a domain");
                    if (isRows(init.type) || init.type == Type::Array || init.type == Type::Strings)
                        fail(init.span, "array copy not supported");
                    s.id = declare(name, init.type, true, init.coordinate);
                    s.args.push_back(std::move(init));
                    out.push_back(std::move(s));
                    continue;
                }
            }
            if (x.kind == A::DP) {
                out.push_back(recurrence(x));
                continue;
            }
            for (const auto &arg : x.args)
                s.args.push_back(expr(arg, x.kind == A::Effect,
                                     x.kind==A::Return || (x.kind==A::Decl && x.shape==ast::Shape::None)));
            auto &a = s.args;
            switch (x.kind) {
            case A::DP:
                throw std::logic_error("expected scoped DP bindings");
            case A::Structure: {
                resolveAxes(x, s);
                s.kind = Kind::Structure;
                s.op = x.type;
                auto ty = x.type == "dsu" ? Type::DSU : x.type == "fenwick" ? Type::Fenwick : Type::SegTree;
                if (x.merge) {
                    auto it = signatures.find(x.merge->text);
                    if (it == signatures.end() || it->second.external || it->second.result != Type::Int ||
                        it->second.types != vector<Type>{Type::Int, Type::Int})
                        fail(x.merge->span, "expected ez merge function (int, int) -> int");
                    s.merge = it->second.id;
                    const auto &id = *x.identity;
                    bool negative = id.form == ast::Form::Unary && id.token.text == "-" &&
                                    id.args.front().form == ast::Form::Number;
                    if (id.form != ast::Form::Number && !negative)
                        fail(id.token.span, "expected integer literal for identity");
                    auto value = expr(id);
                    // INT64_MIN is already a single literal in HIR.
                    s.identity =
                        value.op == Op::Int ? std::stoll(value.text) : -std::stoll(value.args.front().text);
                }
                if (a.size() == 3) {
                    const auto &initial = a.at(2);
                    expect(initial, Type::Array);
                    const auto &source = arrays.at(initial.id);
                    if (source.size() != 1)
                        fail(initial.span, "initial values require a one-dimensional array");
                    if (source.front() >= 0 && s.axes.front() >= 0 && source.front() != s.axes.front())
                        fail(initial.span, "mismatched initial array domain");
                }
                s.id = declare(x.names.front(), ty, false);
                arrays.emplace(s.id, s.axes);
                break;
            }
            case A::Effect:
                expect(a[0], Type::Void);
                s.kind = Kind::Effect;
                break;
            case A::Domain:
                for (auto &v : a)
                    expect(v, Type::Int);
                s.kind = Kind::Domain;
                s.id = declare(x.names.front(), Type::Domain, false);
                domains.emplace(s.id, x.names.front());
                break;
            case A::Decl:
            case A::Read: {
                Type ty = Type::Array;
                if (x.shape == ast::Shape::None) {
                    if (x.type=="$pattern" || x.type.starts_with("$subject$")) {
                        ty=a.front().type;
                        if (x.type!="$pattern" && (!composite::is(ty) ||
                            type_syntax::base(catalog.name(ty,at))!=x.type.substr(9)))
                            fail(at,"match subject does not have type "+x.type.substr(9));
                    } else if (x.type.starts_with("$item$")) ty=declaredType(x.type.substr(6),at);
                    else ty = declaredType(x.type,at);
                    matching(a.front(), ty);
                    own(a.front());
                } else if ((catalog.accepts(x.type) || numeric_type::find(x.type)) && !records.contains(x.type)) {
                    if (x.shape!=ast::Shape::Size || x.dimensions.size()!=1 || x.kind!=A::Decl)
                        fail(at,"typed arrays require one zero-based size and initializer");
                    Token array{"Array<"+x.type+">",at,TokenKind::Name};
                    auto init=constructor(array,std::move(a));
                    ty=init.type;
                    s.shape=ast::Shape::None;
                    a={std::move(init)};
                } else if (auto it=records.find(x.type); it!=records.end()) {
                    if (x.shape != ast::Shape::Size || x.dimensions.size()!=1 || x.kind != A::Decl)
                        fail(at,"struct arrays require one zero-based size and initializer");
                    expect(a[0],Type::Int);
                    expect(a.at(1),it->second);
                    ty = Type(int(it->second)+1);
                    s.axes = {-1};
                    s.op = "rows";
                } else if (x.type == "string") {
                    if (x.shape != ast::Shape::Size || x.dimensions.size() != 1)
                        fail(at, "string arrays require one zero-based size");
                    expect(a[0], Type::Int);
                    if (x.kind == A::Decl) expect(a.at(1), Type::String);
                    ty = Type::Strings;
                    s.axes = {-1};
                    s.op = "strings";
                } else {
                    if (!x.type.empty() && x.type!="int") fail(at,"unknown array element type");
                    resolveAxes(x, s);
                }
                s.kind = x.kind == A::Read ? Kind::Read : Kind::Let;
                s.id = declare(x.names.front(), ty, x.type!="$pattern" && !x.type.starts_with("$item$"));
                if (ty == Type::Array)
                    arrays.emplace(s.id, s.axes);
                break;
            }
            case A::Print:
                s.kind = Kind::Print;
                if (op == "write") s.op = "write";
                else if (op != "print") {
                    s.op = op;
                    const size_t count = op.ends_with("sphinx") ? 3 : op == "query cf1167b" ? 2 : 6;
                    if (a.size() != count)
                        fail(at, op + " expects " + std::to_string(count) + " integers");
                    for (const auto &v : a)
                        expect(v, Type::Int);
                }
                for (auto &v : a)
                    if (isRecord(v.type) || isRows(v.type) || isStructure(v.type) || composite::is(v.type))
                        fail(v.span, "cannot print a data structure");
                    else if (v.type == Type::Domain)
                        fail(v.span, "cannot print a domain");
                    else if (v.type == Type::Array || v.type == Type::Strings)
                        fail(v.span, "print array elements using a loop");
                break;
            case A::Trace:
            case A::Contract:
                diagnostic(x, s, loopPrefix);
                break;
            case A::Assert:
                s.kind = Kind::Assert;
                expect(a[0], Type::Bool);
                break;
            case A::If:
            case A::While:
            case A::For:
            case A::Repeat: {
                bool loop = x.kind != A::If;
                int coordinate = -1;
                if (x.kind == A::If || x.kind == A::While) {
                    s.kind = loop ? Kind::While : Kind::If;
                    expect(a[0], Type::Bool);
                } else {
                    s.kind = x.kind == A::For ? Kind::For : Kind::Repeat;
                    if (s.kind == Kind::For) s.op = x.strategy;
                    if (x.shape == ast::Shape::Size) {
                        expect(a[0], Type::Domain);
                        auto d = a[0];
                        coordinate = d.id;
                        a = {edge(d, "lo"), edge(d, "end")};
                        s.shape = ast::Shape::HalfOpen;
                    } else if (x.shape == ast::Shape::Indices) {
                        if (x.type=="$each" && (a[0].type==Type::Collection || a[0].type==Type::String)) {
                            auto hi=apply({"len",at,TokenKind::Name},{a[0]});
                            a={{Op::Int,Type::Int,at,"0"},std::move(hi)};
                            s.shape=ast::Shape::HalfOpen;
                        } else if (composite::is(a[0].type)) {
                            if (!composite::sequence(catalog.types.at(a[0].type).kind))
                                fail(a[0].span,"indices requires an indexed container");
                            auto hi=Expr{Op::Builtin,Type::Int,at,"c:len",-1,false,{a[0]}};
                            a={{Op::Int,Type::Int,at,"0"},std::move(hi)};
                            s.shape=ast::Shape::HalfOpen;
                        } else {
                        expect(a[0], Type::Array);
                        const auto &axes = arrays.at(a[0].id);
                        if (axes.size() != 1)
                            fail(a[0].span, "indices requires a one-dimensional array");
                        coordinate = axes[0];
                        }
                    } else
                        for (auto &arg : a)
                            expect(arg, Type::Int);
                }
                scopes.emplace_back();
                if (s.kind == Kind::For)
                    s.id = declare(x.names[0], Type::Int, false, coordinate);
                if (s.kind == Kind::Repeat)
                    s.id = ++uid;
                if (loop)
                    ++loops;
                s.body = block(x.body, loop);
                if (loop)
                    --loops;
                scopes.pop_back();
                if (!x.other.empty()) {
                    scopes.emplace_back();
                    s.other = block(x.other);
                    scopes.pop_back();
                }
                break;
            }
            case A::Break:
            case A::Continue:
                if (!loops)
                    fail(at, op + " outside a loop");
                s.kind = x.kind == A::Break ? Kind::Break : Kind::Continue;
                break;
            case A::Return:
                s.kind = Kind::Return;
                matching(a[0], *returnType);
                own(a[0]);
                break;
            case A::Parallel: {
                std::set<int> targets;
                const size_t n=a.size()/2;
                for (size_t i=0; i<n; ++i) {
                    auto &dst=a[i];
                    if (!isScalar(dst.type) || !dst.place || dst.op!=Op::Var || !targets.insert(dst.id).second)
                        fail(dst.span,"parallel assignment needs distinct mutable scalar names");
                    expect(a[n+i],dst.type);
                    if (dst.coordinate>=0) requireCoordinate(a[n+i],dst.coordinate);
                    int id=++uid;
                    out.push_back({Kind::Let,at,id,"",ast::Shape::None,{a[n+i]}});
                    a[n+i]={Op::Var,dst.type,at,"",id};
                }
                for (size_t i=0;i<n;++i)
                    out.push_back({Kind::Store,at,-1,"=",ast::Shape::None,{a[i],a[n+i]}});
                continue;
            }
            case A::Scope: {
                s.kind=Kind::Scope;
                s.op=op;
                if (op=="custom_rollback") {
                    auto state=a[0].type;
                    if (!composite::is(state) || a[0].op!=Op::Var || !a[0].place || catalog.slice(state))
                        fail(at,"rollback needs a mutable named container or record");
                    if (a[1].op!=Op::Call || a[1].type!=Type::Int || a[1].args.size()!=1 ||
                        a[1].args[0].op!=Op::Var || a[1].args[0].id!=a[0].id)
                        fail(at,"checkpoint must be an ez function (State) -> int");
                    auto it=signatures.find(x.merge->text);
                    if (it==signatures.end() || it->second.external || it->second.result!=Type::Void ||
                        it->second.types.size()!=2 || !composite::mut(it->second.types[0]) ||
                        composite::value(it->second.types[0])!=state || it->second.types[1]!=Type::Int)
                        fail(x.merge->span,"restore must be an ez function (mut State, int) -> void");
                    s.merge=it->second.id;
                    s.label="checkpoint_"+std::to_string(a[0].id);
                } else if (op=="rollback") {
                    expect(a[0],Type::DSU);
                    if (a[0].op!=Op::Var) fail(at,"rollback expects a DSU name");
                    s.label="checkpoint_"+std::to_string(a[0].id);
                } else {
                    const bool slot = a[0].op==Op::Index && a[0].text=="[]" && a[0].args.size()==2 &&
                                      a[0].args[0].type==Type::Array;
                    if (!isScalar(a[0].type) || !a[0].place || (!slot && a[0].op!=Op::Var))
                        fail(at,"with requires a mutable scalar or a fixed one-dimensional integer cell");
                    expect(a[1],a[0].type);
                    if (a[0].coordinate>=0) requireCoordinate(a[1],a[0].coordinate);
                    s.label="restore_"+std::to_string(slot?a[0].args[0].id:a[0].id);
                }
                scopes.emplace_back();
                s.body=block(x.body);
                scopes.pop_back();
                break;
            }
            case A::Store:
                if (!a[0].place || isRows(a[0].type) || a[0].type == Type::Array || a[0].type == Type::Strings)
                    fail(a[0].span, "expected mutable scalar target");
                if (op != "=" && (!numeric_type::is(a[0].type) || a[0].type==Type::Char ||
                    (numeric_type::fp(a[0].type) && op=="%="))) expect(a[0],Type::Int);
                if (a[0].coordinate >= 0) {
                    if (op != "=")
                        fail(at, "arithmetic cannot preserve a nominal coordinate");
                    requireCoordinate(a[1], a[0].coordinate);
                }
                matching(a[1], a[0].type);
                own(a[1]);
                s.kind = Kind::Store;
                s.op = op;
                break;
            }
            out.push_back(std::move(s));
        }
        return out;
    }

    static bool returns(const Block &b) {
        for (const auto &s : b) {
            if (s.kind == Kind::Return)
                return true;
            if (s.kind == Kind::Scope && returns(s.body)) return true;
            if (s.kind == Kind::If && returns(s.body) && returns(s.other))
                return true;
        }
        return false;
    }

  public:
    Program analyze(const ast::Program &p, ast::Specializer *instances=nullptr, algorithm::Program *algorithmPlans=nullptr) {
        plans=algorithmPlans;
        templates=instances;
        catalog.registerTraits(p);
        Program result;
        for (const auto &r : p.records) {
            auto t = recordType(records.size(),r.fields.size());
            if (r.name.text=="string" || r.name.text=="void" || r.name.text=="real" ||
                r.name.text=="dsu" || r.name.text=="fenwick" || r.name.text=="segtree")
                fail(r.name.span,"duplicate or reserved struct name");
            catalog.add(r,t);
            if (catalog.record(r.name.text)) continue;
            if (!records.emplace(r.name.text,t).second)
                fail(r.name.span,"duplicate or reserved struct name");
            for (size_t i=0; i<r.fields.size(); ++i) fields[t][r.fields[i].text]=int(i);
        }
        for (const auto &r:p.records)
            if (catalog.record(r.name.text) && !catalog.generic(r.name.text))
                catalog.resolve(r.name.text,r.name.span);
        for (const auto &impl:p.impls) declaredType(impl.type.text,impl.type.span);
        // Declare every signature before traversing any body, including main.
        for (const auto &f:p.functions) signature(f);
        auto analyzeFunction = [&](const ast::Function &f) {
            const auto &sig = signatures.at(f.name.text);
            Function fn{sig.id, f.name, sig.result, sig.types, {}, {}};
            scopes.emplace_back();
            returnType = fn.result;
            for (std::size_t i = 0; i < f.params.size(); ++i) {
                const auto type = sig.types[i];
                const bool view = !f.external && isView(type);
                int id = declare(f.params[i].name, view ? Type::Array : composite::value(type),
                                 (view && type == Type::MutView) || composite::mut(type));
                if (view)
                    arrays[id] = {-1};
                parameterIds.insert(id);
                fn.params.push_back(id);
            }
            fn.external = f.external;
            fn.body = block(f.body);
            if (!f.external && sig.result != Type::Void && !returns(fn.body))
                fail(f.name.span, "not all paths return a value in '" + f.name.text + "'");
            scopes.pop_back();
            returnType.reset();
            result.functions.push_back(std::move(fn));
        };
        for (const auto &f:p.functions) analyzeFunction(f);
        if (p.problem) {
            hasSpec = true;
            result.spec = schema::resolve(*p.problem);
            for (auto &f : result.spec->fields) {
                f.symbol = declare(f.name, f.axes.empty() ? Type::Int : Type::Array);
                if (!f.axes.empty())
                    arrays[f.symbol] = vector<int>(f.axes.size(), -1);
            }
        }
        result.main = block(p.main);
        // Main's locals and ProblemSpec fields must not be captured by
        // inferred instances whose bodies are type-checked after main.
        scopes.front().clear();
        while (!deferred.empty()) {
            analyzeFunction(deferred.front());
            deferred.pop_front();
        }
        result.composites=std::move(catalog.types);
        result.lastSymbol = uid;
        checkPredicates(result);
        std::set<int> seen;
        while (!mergeChecks.empty()) {
            int id = *mergeChecks.begin();
            mergeChecks.erase(mergeChecks.begin());
            if (!seen.insert(id).second)
                continue;
            const auto &fn = result.functions.at(id);
            if (fn.external)
                fail(fn.name.span, "monoid test cannot call external code");
            checkMerge(fn.body, mergeChecks);
        }
        return result;
    }
};
} // namespace hir
