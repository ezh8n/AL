#pragma once
#include <optional>
#include <string>

// Built-in tags live below the range used for nominal records.
namespace numeric_type {
inline bool is(Type t) { return t>=Type::I8 && t<=Type::Char; }
inline bool integer(Type t) { return t>=Type::I8 && t<=Type::U128; }
inline bool fp(Type t) { return t==Type::F32 || t==Type::F64; }
inline std::string name(Type t) {
    static constexpr const char* names[] = {"i8","i16","i32","i64","i128","u8","u16","u32","u64","u128","f32","f64","char"};
    return names[int(t)-int(Type::I8)];
}
inline std::optional<Type> find(const std::string &s) {
    for (int i=int(Type::I8); i<=int(Type::Char); ++i)
        if (name(Type(i))==s) return Type(i);
    return {};
}
inline std::string cpp(Type t) {
    if (t==Type::I128) return "__int128";
    if (t==Type::U128) return "unsigned __int128";
    if (fp(t)) return t==Type::F32 ? "float" : "double";
    if (t==Type::Char) return "unsigned char";
    return (t>=Type::U8 ? "std::uint" : "std::int")+name(t).substr(1)+"_t";
}
}
