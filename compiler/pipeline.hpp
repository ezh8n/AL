#pragma once
#include "ir.hpp"
#include "analysis.hpp"
#include "sema.hpp"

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
    for (const auto &arg : x.args)
        result.args.push_back(lower(arg));
    return result;
}

inline ir::Expr bound(std::string op, const ir::Expr &arg) {
    return {ir::Op::Builtin, Type::Int, arg.span, op, -1, {arg}};
}
inline ir::Block lower(const hir::Block &block, bool debug) {
    ir::Block result;
    for (const auto &s : block) {
        using H = hir::Kind;
        using K = ir::Kind;
        if (s.kind == H::Assert && !debug)
            continue;
        ir::Stmt r{K::Let, s.span, s.id, s.op};
        const bool array = s.shape != ast::Shape::None;
        switch (s.kind) {
        case H::Read:
            r.kind = array ? K::ReadArray : K::Read;
            break;
        case H::Let:
            r.kind = array ? K::Array : K::Let;
            break;
        case H::Print:
            r.kind = K::Print;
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
        r.body = lower(s.body, debug);
        r.other = lower(s.other, debug);
        result.push_back(std::move(r));
    }
    return result;
}
} // namespace lowering

inline ir::Program compile_ir(std::istream &input, bool debug, bool optimize) {
    auto lines = lex(input);
    auto ast = ast::Parser(lines).parse();
    auto typed = hir::Analyzer().analyze(ast);
    ir::Program program;
    for (const auto &f : typed.functions)
        program.functions.push_back(
            {f.id, f.name.text, f.name.span, f.result, f.types, f.params, lowering::lower(f.body, debug)});
    program.main = lowering::lower(typed.main, debug);
    analysis::run(program, optimize);
    return program;
}
