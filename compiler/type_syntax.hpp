#pragma once
#include "source.hpp"
#include "types.hpp"
#include <map>
#include <charconv>
#include <cstdint>
#include <set>

namespace type_syntax {
using std::string;
using std::vector;
using Bindings = std::map<string,string>;

// The canonical spelling of a type is a tree of names with angle brackets.
// It is never passed to the C++ emitter as source.
inline string join(const string &name, const vector<string> &parts) {
    string out = name;
    for (std::size_t i = 0; i < parts.size(); ++i)
        out += (i ? "," : "<") + parts[i];
    return parts.empty() ? out : out + ">";
}
inline string base(const string &name) { return name.substr(0,name.find('<')); }
inline vector<string> parts(const string &name) {
    vector<string> result;
    auto start = name.find('<');
    if (start == string::npos) return result;
    int level = 0;
    for (auto i = ++start; i < name.size(); ++i) {
        if ((name[i] == ',' || name[i] == '>') && !level) {
            result.push_back(name.substr(start,i-start));
            start = i+1;
        } else if (name[i] == '<') ++level;
        else if (name[i] == '>') --level;
    }
    return result;
}

inline std::int64_t natural(const string &s,Span at) {
    std::int64_t value{};
    auto last=s.data()+s.size();
    const auto parsed=std::from_chars(s.data(),last,value);
    if (parsed.ec!=std::errc{} || parsed.ptr!=last || value<0 || std::to_string(value)!=s)
        fail(at,"expected a nonnegative const int argument");
    return value;
}

inline Token parse(Tokens &t, int depth=0) {
    auto head = t.next();
    if (depth && head.kind==TokenKind::Decimal) {
        natural(head.text,head.span);
        return head;
    }
    if (head.kind != TokenKind::Name) fail(head.span,"expected a type name");
    if (depth > 48) fail(head.span,"type nesting limit exceeded");
    if (t.eat("<")) {
        vector<string> arguments;
        do {
            arguments.push_back(parse(t,depth+1).text);
        } while (t.eat(","));
        t.need(">");
        head.text = join(head.text,arguments);
    }
    return head;
}

// "$" cannot be spelled by source identifiers. The final child is the result.
inline bool callback(const string &name) { return name.starts_with("$fn<"); }
inline Token parameter(Tokens &t, bool allowFunction=true) {
    if (allowFunction && t.at("fn") && t.here(1).text=="(") {
        auto start=t.next();
        t.need("(");
        vector<string> types;
        if (!t.eat(")")) {
            do { types.push_back(parameter(t,false).text); } while (t.eat(","));
            t.need(")");
        }
        t.need("->");
        types.push_back(parse(t).text);
        start.text=join("$fn",types);
        return start;
    }
    bool mut=t.eat("mut");
    auto ty=parse(t);
    if (t.at("[") && t.here(1).text=="]") {
        if (ty.text!="int") fail(ty.span,"only int views supported");
        t.next();
        t.next();
        ty.text="int[]";
    } else if (mut && (ty.text=="int" || ty.text=="bool"))
        fail(ty.span,"mut requires int[]");
    if (mut) ty.text="mut "+ty.text;
    return ty;
}

inline string substitute(const string &name, const Bindings &env, Span at) {
    if (env.empty()) return name;
    if (auto it=env.find(name); it!=env.end()) return it->second;
    if (name.starts_with("mut ")) return "mut " + substitute(name.substr(4),env,at);
    auto args = parts(name);
    if (args.empty()) return name;
    std::size_t length = name.size();
    for (auto &arg : args) {
        arg = substitute(arg,env,at);
        if ((length += arg.size()) > 65536) fail(at,"type expansion limit exceeded");
    }
    return join(base(name),args);
}

// Bounds use '+' between names. Constants are handled by the caller.
inline vector<string> bounds(const string &text) {
    vector<string> result;
    for (std::size_t start=0; start<text.size();) {
        auto end=text.find('+',start);
        result.push_back(text.substr(start,end-start));
        if (end==string::npos) break;
        start=end+1;
    }
    return result;
}
inline bool storageBound(const string &s) {
    return s=="Copy" || s=="Owned" || s=="Storable";
}
inline void constraint(const Token &param, const string &bound, const string &actual, Span at) {
    if (bound.empty()) return;
    auto num=numeric_type::find(actual);
    bool integer = actual == "int" || (num && numeric_type::integer(*num));
    bool ok = bound == "Integer" ? integer :
              bound == "Ordered" ? integer || num || actual == "string" :
              bound == "Scalar" && (integer || num || actual == "string" || actual == "bool");
    if (!ok) fail(at, "type argument " + actual + " does not satisfy " + param.text + ": " + bound);
}

inline void infer(const string &pattern, const string &actual, Bindings &env, Span at) {
    if (pattern.starts_with("mut ")) return infer(pattern.substr(4),actual,env,at);
    if (auto found = env.find(pattern); found != env.end()) {
        if (!found->second.empty() && found->second != actual)
            fail(at,"conflicting inference for " + pattern + ": " + found->second + " and " + actual);
        found->second = actual;
        return;
    }
    if (base(pattern) != base(actual)) return; // precise mismatch is reported by the type checker
    auto formal = parts(pattern), concrete = parts(actual);
    if (formal.size() != concrete.size()) return;
    for (std::size_t i=0; i<formal.size(); ++i) infer(formal[i],concrete[i],env,at);
}
} // namespace type_syntax
