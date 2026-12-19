#pragma once
#include "source.hpp"
#include <string>
#include <vector>

enum class Type { Int, Bool, Array };

namespace ir {
enum class Op { Int, Bool, Var, Index, Unary, Binary, Builtin };
struct Expr {
    Op op;
    Type type;
    Span span;
    std::string text;
    int id = -1;
    std::vector<Expr> args{};
};
enum class Kind { Read, Let, Array, ReadArray, Print, Assert, If, While, For, Break, Continue, Store };
struct Stmt {
    Kind kind;
    Span span;
    int id = -1;
    std::string op{};
    std::vector<Expr> args{};
    std::vector<Stmt> body{}, other{};
};
using Block = std::vector<Stmt>;
struct Program {
    Block main;
};
} // namespace ir
