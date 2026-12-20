#pragma once
#include "source.hpp"
#include "algorithm.hpp"
#include <string>
#include <vector>

#include "types.hpp"
#include "composite.hpp"
#include "problem.hpp"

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
    int coordinate = -1;
    int foldIndex = -1; // Optional logical index of an element reduction.
};
enum class Kind {
    Domain,
    Read,
    FinishInput,
    Let,
    Array,
    ReadArray,
    Print,
    Assert,
    Contract,
    Trace,
    If,
    While,
    For,
    Break,
    Continue,
    Store,
    Structure,
    Effect,
    Scope,
    Return
};
struct Stmt {
    Kind kind;
    Span span;
    int id = -1;
    std::string op{};
    std::vector<Expr> args{};
    std::vector<Stmt> body{}, other{};
    int field = -1;
    int valueRule = -1;
    bool closed = false;
    std::vector<int> axes{};
    int merge = -1;
    std::int64_t identity = 0;
    std::string label{};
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
    bool external = false;
};
struct Contract {
    std::string id, kind;
    Span span;
    bool proven;
};
struct Decision {
    std::string name, requested, selected, reason;
    Span span;
    // The complete row loop and its allocation are explicit in this IR.
    int rowArray = -1;
};
struct AggregateDecision {
    std::string operation, requested, selected, reason, time, space;
    Span span;
};
struct Program {
    std::vector<Function> functions;
    Block main;
    std::optional<problem::ProblemSpec> spec{};
    std::vector<Contract> contracts{};
    bool trace = false;
    std::vector<Decision> decisions{};
    std::vector<AggregateDecision> aggregates{};
    std::vector<Span> fusions{};
    std::vector<std::pair<Span,std::string>> adapters{};
    std::vector<std::pair<std::string,Span>> assumed{};
    composite::Table composites{};
    algorithm::Program plans{};
    std::vector<std::pair<Span,Span>> ordered{};
    std::map<int,Type> storage{}; // immutable, checked ProblemSpec inputs only
};
} // namespace ir
