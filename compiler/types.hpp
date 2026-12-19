#pragma once

enum class Type { Int, Bool, Array, Domain, View, MutView, Void };

inline bool isScalar(Type t) {
    return t == Type::Int || t == Type::Bool;
}
inline bool isView(Type t) {
    return t == Type::View || t == Type::MutView;
}
