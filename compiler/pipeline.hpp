#pragma once
#include "specialize.hpp"
#include "choices.hpp"
#include "streams.hpp"
#include "modules.hpp"
#include "ir.hpp"
#include "analysis.hpp"
#include "sema.hpp"
#include "dp.hpp"
#include "folds.hpp"
#include "refinements.hpp"

namespace lowering {
inline ir::Expr lower(const hir::Expr &x) {
    ir::Op op;
    switch (x.op) {
    case hir::Op::Int:
        op = ir::Op::Int;
        break;
    case hir::Op::Bool:
        op = ir::Op::Bool;
        break;
    case hir::Op::Var:
        op = ir::Op::Var;
        break;
    case hir::Op::Index:
        op = ir::Op::Index;
        break;
    case hir::Op::Unary:
        op = ir::Op::Unary;
        break;
    case hir::Op::Binary:
        op = ir::Op::Binary;
        break;
    case hir::Op::Call:
        op = ir::Op::Call;
        break;
    case hir::Op::Builtin:
        op = ir::Op::Builtin;
        break;
    default:
        throw std::logic_error("unknown HIR expression");
    }
    auto text = x.text;
    if (op == ir::Op::Unary && text == "not")
        text = "!";
    if (op == ir::Op::Binary && text == "and")
        text = "&&";
    if (op == ir::Op::Binary && text == "or")
        text = "||";
    ir::Expr result{op, x.type, x.span, text, x.id};
    result.coordinate = x.coordinate;
    result.foldIndex = x.foldIndex;
    for (const auto &arg : x.args)
        result.args.push_back(lower(arg));
    return result;
}

inline ir::Expr bound(std::string op, const ir::Expr &arg) {
    return {ir::Op::Builtin, Type::Int, arg.span, op, -1, {arg}};
}
inline ir::Block lower(const hir::Block &block, bool debug, bool trace = false) {
    ir::Block result;
    for (const auto &s : block) {
        using H = hir::Kind;
        using K = ir::Kind;
        if (s.kind == H::Contract && s.op == "assume") continue;
        if (((s.kind == H::Assert || s.kind == H::Contract) && !debug) || (s.kind == H::Trace && !trace))
            continue;
        ir::Stmt r{K::Let, s.span, s.id, s.op};
        const bool array = s.shape != ast::Shape::None;
        r.axes = s.axes;
        switch (s.kind) {
        case H::Scope:
            r.kind = K::Scope;
            r.merge = s.merge;
            r.label = s.label;
            break;
        case H::DP:
            throw std::logic_error("unexpanded recurrence");
        case H::Structure:
            r.kind = K::Structure;
            r.merge = s.merge;
            r.identity = s.identity;
            break;
        case H::Effect:
            r.kind = K::Effect;
            break;
        case H::Domain:
            r.kind = K::Domain;
            break;
        case H::Read:
            r.kind = array ? K::ReadArray : K::Read;
            r.label = s.label;
            break;
        case H::Let:
            r.kind = array ? K::Array : K::Let;
            break;
        case H::Print:
            r.kind = K::Print;
            break;
        case H::Trace:
        case H::Contract:
            r.kind = s.kind == H::Trace ? K::Trace : K::Contract;
            r.label = s.label;
            r.merge = s.merge;
            break;
        case H::Assert:
            r.kind = K::Assert;
            break;
        case H::If:
            r.kind = K::If;
            break;
        case H::While:
            r.kind = K::While;
            break;
        case H::For:
        case H::Repeat:
            r.kind = K::For;
            break;
        case H::Break:
            r.kind = K::Break;
            break;
        case H::Continue:
            r.kind = K::Continue;
            break;
        case H::Return:
            r.kind = K::Return;
            break;
        case H::Store:
            r.kind = K::Store;
            break;
        }
        // The IR has only half-open domains and one counted loop.
        if (s.shape == ast::Shape::Size || s.kind == H::Repeat)
            r.args.push_back({ir::Op::Int, Type::Int, s.span, "0"});
        if (s.shape == ast::Shape::Indices) {
            const auto &a = lower(s.args[0]);
            r.args = {bound("lo", a), bound("end", a)};
        } else {
            for (auto &e : s.args)
                r.args.push_back(lower(e));
            if (s.shape == ast::Shape::Closed)
                r.args[1] = bound("closed_end", r.args[1]);
        }
        r.body = lower(s.body, debug, trace);
        r.other = lower(s.other, debug, trace);
        result.push_back(std::move(r));
    }
    return result;
}
inline ir::Expr boundary(const problem::Expr &e, const problem::ProblemSpec &p) {
    if (e.op == "int")
        return {ir::Op::Int, Type::Int, e.span, std::to_string(e.value)};
    if (e.op == "field") {
        const auto &ref = p.fields.at(e.field);
        return {ir::Op::Var, Type::Int, e.span, ref.name.text, ref.symbol};
    }
    return {ir::Op::Binary, Type::Int, e.span, e.op, -1, {boundary(e.args[0], p), boundary(e.args[1], p)}};
}
inline ir::Block inputs(const problem::ProblemSpec &p) {
    ir::Block block;
    for (const auto &f : p.fields) {
        ir::Stmt s{f.axes.empty() ? ir::Kind::Read : ir::Kind::ReadArray, f.name.span, f.symbol};
        s.field = f.id;
        s.label = f.name.text;
        s.axes.assign(f.axes.size(), -1);
        for (const auto &axis : f.axes) {
            s.args.push_back(boundary(axis.lo, p));
            auto end = boundary(axis.hi, p);
            s.args.push_back(axis.closed ? bound("closed_end", end) : end);
        }
        if (f.values) {
            s.valueRule = f.values->rule;
            s.closed = f.values->closed;
            s.args.push_back(boundary(f.values->lo, p));
            s.args.push_back(boundary(f.values->hi, p));
        }
        block.push_back(std::move(s));
    }
    block.push_back({ir::Kind::FinishInput, p.fields.back().name.span});
    return block;
}
} // namespace lowering

inline ir::Program compile_ir(std::istream &input, bool debug, bool optimize, bool trace = false,
                              const std::filesystem::path &origin = {},
                              std::vector<std::filesystem::path> *dependencies = nullptr, bool reference = false) {
    auto lines = lex(input);
    auto plans = algorithm::parse(lines);
    auto ast = modules::Loader(origin, dependencies).read(lines);
    ast::Streams().run(ast);
    ast::Choices().run(ast);
    ast::Specializer templates;
    templates.run(ast);
    auto typed = hir::Analyzer().analyze(ast,&templates,&plans);
    ir::Program program;
    for (const auto &f:typed.functions) refinement::block(f.body,program);
    refinement::block(typed.main,program);
    plans.select(reference);
    program.plans=std::move(plans);
    program.composites = std::move(typed.composites);
    program.trace = trace;
    auto assumptions = [&](const auto &self, const hir::Block &b) -> void {
        for (const auto &s : b) {
            if (s.kind==hir::Kind::Contract && s.op=="assume")
                program.assumed.emplace_back(s.label,s.span);
            self(self,s.body);
            self(self,s.other);
        }
    };
    assumptions(assumptions,typed.main);
    for (const auto &f : typed.functions) assumptions(assumptions,f.body);
    dp::Planner planner{typed, program.decisions, reference};
    for (auto &f : typed.functions)
        planner.run(f.body);
    planner.run(typed.main);
    for (const auto &f : typed.functions)
        program.functions.push_back({f.id, f.name.text, f.name.span, f.result, f.types, f.params,
                                     lowering::lower(f.body, debug, trace), f.external});
    program.main = lowering::lower(typed.main, debug, trace);
    if (typed.spec) {
        program.spec = std::move(typed.spec);
        auto inputs = lowering::inputs(*program.spec);
        program.main.insert(program.main.begin(), std::make_move_iterator(inputs.begin()),
                            std::make_move_iterator(inputs.end()));
    }
    if (debug)
        analysis::contracts(program);
    analysis::run(program, optimize, optimize && !debug && !trace && !reference);
    if (optimize && !debug && !trace && !reference && program.spec) analysis::selectStorage(program);
    folds::Planner reductions{program,planner.last,reference};
    for (auto &f : program.functions) reductions.run(f.body);
    reductions.run(program.main);
    return program;
}
