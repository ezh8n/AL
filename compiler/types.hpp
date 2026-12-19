#pragma once

enum class Type { Int, Bool, String, Strings, Real, Array, Domain, View, MutView, Void, DSU, Fenwick, SegTree };

inline bool isScalar(Type t) {
    return t == Type::Int || t == Type::Bool;
}
inline bool isView(Type t) {
    return t == Type::View || t == Type::MutView;
}

inline bool isStructure(Type t) {
    return t == Type::DSU || t == Type::Fenwick || t == Type::SegTree;
}
