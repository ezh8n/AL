#pragma once

enum class Type { Int, Bool, String, Strings, Real, Array, Domain, View, MutView, Void, Snapshot, Collection, DSU, Fenwick, SegTree,
                  I8, I16, I32, I64, I128, U8, U16, U32, U64, U128, F32, F64, Char };
#include "numbers.hpp"

inline bool isScalar(Type t) {
    return t == Type::Int || t == Type::Bool;
}
inline bool isView(Type t) {
    return t == Type::View || t == Type::MutView;
}

inline bool isStructure(Type t) {
    return t == Type::Snapshot || t == Type::Collection || t == Type::DSU || t == Type::Fenwick || t == Type::SegTree;
}

// Above the builtin range each nominal integer record has a stable tag
// inside this compilation unit. Low bits carry field count and array flag.
inline Type recordType(unsigned id, unsigned width) {
    return Type((id+1)*256 + width*2);
}
inline bool isRecord(Type t) { return int(t) >= 256 && !(int(t)&1); }
inline bool isRows(Type t) { return int(t) >= 256 && (int(t)&1); }
inline int width(Type t) { return (int(t)%256)/2; }
