// Included inside backend::CppEmitter. Every runtime operation is selected
// from a closed set; ez identifiers and user type spellings are not emitted.
const composite::Table *layouts=nullptr;
std::set<string> headers;
bool structuralKeys=false;
#include "closure_cpp.hpp"
string compositeType(Type t) {
    const auto &info=layouts->at(composite::value(t));
    const auto &k=info.kind;
    if (k=="Closure") {
        if (inlineCallback(t)) return "ez_inline_callback<"+type(info.parts.back())+
            (info.parts.size()==1 ? "" : ", ")+closureSignature(info.parts)+">";
        headers.insert("functional");
        return "std::function<"+type(info.parts.back())+"("+closureSignature(info.parts)+")>";
    }
    if (k=="Fixed") {
        headers.insert("array");
        return "std::array<"+type(info.parts.front())+", "+to_string(info.extent)+">";
    }
    if (k=="Box") {
        boxTypes.insert(composite::value(t));
        return "ez_box<"+boxNode(t)+">";
    }
    string library;
    if (!info.fields.empty()) library="tuple";
    else if (k=="Optional") library="optional";
    else if (k=="Result" || k=="choice") library="variant";
    else if (k=="Slice") library="span";
    else if (k=="Map") library="map";
    else if (k=="Set") library="set";
    else if (k=="HashMap") library="unordered_map";
    else if (k=="HashSet") library="unordered_set";
    else if (k=="Multiset") library="multiset";
    else if (k=="Queue") library="queue";
    else if (k=="Deque") library="deque";
    else if (k=="PriorityQueue") library="priority_queue";
    else if (k=="Stack") library="stack";
    else library="vector";
    headers.insert(library=="multiset" ? "set" : library=="priority_queue" ? "queue" : library);
    string result="std::"+library+"<";
    if (k=="Slice") result+="const ";
    for (std::size_t i=0;i<info.parts.size();++i) {
        if (i) result+=", ";
        result+=type(info.parts[i]);
    }
    if (k=="HashMap" || k=="HashSet") {
        const Type key=info.parts.front();
        if (key==Type::I128 || key==Type::U128 || isRecord(key) || composite::is(key)) {
            structuralKeys=true;
            result+=", ez_key_hash";
        }
    }
    return result+">";
}
static bool stable(const ir::Expr &e) {
    if (e.op==ir::Op::Var) return true;
    if (e.op==ir::Op::Index || (e.op==ir::Op::Builtin && (e.text=="field" || e.text=="c:field" ||
        e.text=="c:unbox" || e.text=="c:unwrap" || e.text=="c:unwrap_err" ||
        e.text=="c:front" || e.text=="c:back" || e.text=="c:top")))
        return stable(e.args.front());
    return false;
}
string collectionExpr(const ir::Expr &e) {
    const auto &args=e.args;
    const string name=e.text.substr(2);
    const string line=to_string(e.span.line);
    if (name=="take" || name=="closure" || name=="invoke") return closureExpr(e);
    if (name=="case") return "("+expr(args[0])+".index() == "+to_string(e.id)+")";
    if (name=="payload") return "std::get<"+to_string(e.id)+">("+expr(args[0])+")";
    if (name=="none") return type(e.type)+"{}";
    if (name=="tag") {
        headers.insert("utility");
        const string tag=layouts->at(e.type).kind=="Optional" ? "std::in_place" :
            "std::in_place_index<"+to_string(e.id)+">";
        return type(e.type)+"{"+tag+", "+expr(args[0])+"}";
    }
    if (name=="field") {
        headers.insert("tuple");
        return "std::get<"+to_string(e.id)+">("+expr(args[0])+")";
    }
    if (name=="record") {
        string value=type(e.type)+"{";
        for (auto &arg:args) value+=expr(arg)+", ";
        return value+"}";
    }
    if (name=="new" && args.empty()) return type(e.type)+"{}";
    auto die=[&](const string &why) {
        return runtime.use("die")+"("+line+", \""+why+"\"); ";
    };
    auto call=[&](const string &body,bool allocation=false,bool borrow=false) {
        string ret=borrow ? "decltype(auto)" : type(e.type);
        string code="([&]() -> "+ret+" { ";
        if (!allocation) return code+body+" }())";
        headers.insert("exception");
        return code+"try { "+body+" } catch (const std::exception&) { "+die("container allocation failed")+"} }())";
    };
    if (name=="box") {
        auto ty=type(e.type);
        if (args.empty()) return ty+"{}";
        return call("return "+ty+"{new "+boxNode(e.type)+"{"+expr(args[0])+"}};",true);
    }
    if (name=="new") {
        const string container=type(e.type);
        string body="auto n = "+expr(args[0])+"; ";
        if (args.size()>1) body+=type(args[1].type)+" initial = "+expr(args[1])+"; ";
        body+="if (n < 0 || std::uint64_t(n) > "+container+"{}.max_size()) "+die("invalid container size");
        body+="return "+container+"(n"+(args.size()>1 ? ", initial" : "")+");";
        return call(body,true);
    }
    const auto &k=layouts->at(args[0].type).kind;
    const bool rooted=stable(args[0]);
    string body=string(rooted ? "auto&& c = " : "auto c = ")+expr(args[0])+"; ";
    if (k=="Box" && name!="clone") {
        if (name=="empty") return call(body+"return !c.ptr;");
        if (name=="swap_boxes")
            return call(body+"auto& other = "+expr(args[1])+"; c.ptr.swap(other.ptr);");
        if (name!="unbox") throw std::logic_error("unknown box operation");
        body+="if (!c.ptr) "+die("unbox of empty Box");
        if (rooted) return call(body+"return (c.get());",false,true);
        return call(body+"return std::move(c.get());");
    }
    for (std::size_t i=1;i<args.size();++i) {
        body+=type(args[i].type)+(i==1 ? " x = " : " y = ")+expr(args[i])+"; ";
    }
    if (name=="clone") return call(body+"return c;",true);
    if (composite::outcome(k)) {
        const bool optional=k=="Optional";
        const string good=optional?"c.has_value()":"c.index()==0";
        if (name=="is_some" || name=="is_ok") return call(body+"return "+good+";");
        if (name=="is_none") return call(body+"return !c.has_value();");
        if (name=="is_err") return call(body+"return c.index()==1;");
        // Select by alternative index even when the success/error types coincide.
        const bool error=name=="unwrap_err";
        string value=optional?"*c":error?"std::get<1>(c)":"std::get<0>(c)";
        if (name=="unwrap_or") return call(body+"return "+good+" ? "+value+" : x;");
        if (name!="unwrap" && !error) throw std::logic_error("unknown outcome operation");
        body+="if (!("+string(error?"c.index()==1":good)+")) "+
            die(optional?"unwrap of None":error?"unwrap_err of Ok":"unwrap of Err");
        if (rooted) return call(body+"return ("+value+");",false,true);
        headers.insert("utility");
        return call(body+"return std::move("+value+");");
    }
    if (name=="index") {
        if (composite::map(k)) {
            body+="auto it = c.find(x); if (it == c.end()) "+die("missing map key");
            body+="return (it->second);";
        } else {
            body+="if (x < 0 || std::uint64_t(x) >= c.size()) "+die("invalid container index");
            body+="return (c[std::size_t(x)]);";
        }
        // A projection into an rvalue must leave the lambda by value.
        return call(body,false,rooted);
    }
    if (name=="slice") {
        body+="if (x < 0 || y < x || std::uint64_t(y) > c.size()) "+die("invalid slice");
        return call(body+"return "+type(e.type)+"(c).subspan(x, y-x);");
    }
    if (name=="len" || name=="end") return call(body+"return ez::I(c.size());");
    if (name=="lo") return call(body+"(void)c; return 0;");
    if (name=="empty") return call(body+"return c.empty();");
    if (name=="contains") return call(body+"return c.contains(x);");
    if (name=="count") {
        if (k!="Bitset") return call(body+"return ez::I(c.count(x));");
        headers.insert("algorithm");
        return call(body+"return std::count(c.begin(), c.end(), true);");
    }
    if (name=="keys") {
        body+=type(e.type)+" result; result.reserve(c.size()); ";
        body+="for (const auto& key : c) result.push_back(";
        body+=composite::map(k) ? "key.first); " : "key); ";
        if (k=="HashMap" || k=="HashSet") {
            headers.insert("algorithm");
            body+="std::sort(result.begin(), result.end()); ";
        }
        return call(body+"return result;",true);
    }
    if (name=="reserve") {
        body+="if (x < 0 || std::uint64_t(x) > c.max_size()) "+die("invalid container size");
        return call(body+"c.reserve(x);",true);
    }
    if (name=="put") {
        headers.insert("utility");
        return call(body+"c.insert_or_assign(std::move(x), std::move(y));",true);
    }
    if (name=="erase") return call(body+"c.erase(x);");
    if (name=="insert" || name=="push" || name=="push_back" || name=="push_front") {
        headers.insert("utility");
        return call(body+"c."+name+"(std::move(x));",true);
    }
    if (name=="clear") {
        if (k=="Queue" || k=="PriorityQueue" || k=="Stack")
            return call(body+"c = "+type(args[0].type)+"{};",true);
        return call(body+"c.clear();");
    }
    if (name=="flip") return call(body+"c.flip();");
    if (name=="sort") {
        headers.insert("algorithm");
        return call(body+"std::sort(c.begin(), c.end());");
    }
    body+="if (c.empty()) "+die("empty container");
    if (name=="top" || name=="front" || name=="back") {
        if (rooted && composite::is(e.type)) return call(body+"return (c."+name+"());",false,true);
        return call(body+"return c."+name+"();",composite::is(e.type));
    }
    if (name=="pop" || name=="pop_front" || name=="pop_back")
        return call(body+"c."+name+"();");
    throw std::logic_error("unknown collection operation");
}
string compositeIncludes() const {
    string s;
    for (const auto &h:headers) s+="#include <"+h+">\n";
    // Standard hash specializations for extended integers and tuples are
    // not portable. Never specialize std, or hash padding/object addresses.
    if (structuralKeys) s+=R"ez(#include <cstddef>
#include <cstdint>
#include <functional>
#include <tuple>
#include <type_traits>
struct ez_key_hash {
    static void append(std::size_t& seed, std::size_t value) {
        seed ^= value + 0x9e3779b9U + (seed << 6) + (seed >> 2);
    }
    template<class T> std::size_t operator()(const T& key) const {
        if constexpr (std::is_same_v<T,__int128> || std::is_same_v<T,unsigned __int128>) {
            const auto bits = static_cast<unsigned __int128>(key);
            std::size_t seed = std::hash<std::uint64_t>{}(std::uint64_t(bits));
            append(seed, std::hash<std::uint64_t>{}(std::uint64_t(bits >> 64)));
            return seed;
        } else if constexpr (requires { std::tuple_size<T>::value; }) {
            std::size_t seed = 0;
            std::apply([&](const auto&... fields) { (append(seed, (*this)(fields)), ...); }, key);
            return seed;
        } else return std::hash<T>{}(key);
    }
};
)ez";
    return s;
}
