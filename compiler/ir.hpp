#pragma once
#include "source.hpp"
#include <string>
#include <vector>

#include "types.hpp"

namespace ir {
enum class Op { Int, Bool, Var, Index, Unary, Binary, Builtin, Call };
struct Expr {
    Op op;
    Type type;
    Span span;
    std::string text;
    int id = -1;
    std::vector<Expr> args{};
    // Proof witness: the induction variable bound to this array's exact domain.
    int domainIndex = -1;
};
enum class Kind {
    Read,
    Let,
    Array,
    ReadArray,
    Print,
    Assert,
    If,
    While,
    For,
    Break,
    Continue,
    Store,
    Return
};
struct Stmt {
    Kind kind;
    Span span;
    int id = -1;
    std::string op{};
    std::vector<Expr> args{};
    std::vector<Stmt> body{}, other{};
};
using Block = std::vector<Stmt>;
struct Function {
    int id;
    std::string name;
    Span span;
    Type result;
    std::vector<Type> types;
    std::vector<int> params;
    Block body;
};
struct Program {
    std::vector<Function> functions;
    Block main;
};
} // namespace ir
