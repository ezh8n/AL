#pragma once

#include "types.hpp"
#include <map>
#include <string>
#include <vector>

// Negative IDs keep the old plain-record and primitive encodings intact.
// The low bit distinguishes a signature-level mutable loan from its value.
namespace composite {
inline bool is(Type t) { return int(t)<=-10000; }
inline bool mut(Type t) { return is(t) && int(t)%2 != 0; }
inline Type value(Type t) { return mut(t) ? Type(int(t)+1) : t; }
inline Type loan(Type t) { return Type(int(t)-1); }

struct Info {
    std::string name, kind;
    std::vector<Type> parts{};
    std::vector<std::string> fields{};
    bool ordered = false;
    bool owns = true;
    unsigned extent = 0, cells = 0;
};
using Table = std::map<Type,Info>;
inline bool map(const std::string &k) { return k=="Map" || k=="HashMap"; }
inline bool set(const std::string &k) { return k=="Set" || k=="HashSet" || k=="Multiset"; }
inline bool outcome(const std::string &k) { return k=="Optional" || k=="Result"; }
inline bool sequence(const std::string &k) {
    return k=="Array" || k=="Fixed" || k=="Vector" || k=="Deque" || k=="Slice" || k=="Bitset";
}
inline bool builtin(const std::string &k) {
    return sequence(k) || map(k) || set(k) || outcome(k) || k=="Stack" || k=="Queue" ||
           k=="PriorityQueue" || k=="Pair" || k=="Tuple" || k=="Box" || k=="Closure";
}
} // namespace composite
