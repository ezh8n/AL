#pragma once
#include "types.hpp"

namespace numeric_type {
struct Support {
    bool active=false, text=false, arithmetic=false, output=false, shifts=false;
    std::string prelude() const {
        if (!active) return {};
        std::string src=R"ez(#include <cmath>
#include <limits>
namespace ez {
using UWide=unsigned __int128;
template<class T> using Limits=std::numeric_limits<T>;
template<class T,class S> T convert(S n,int line) {
    if constexpr(!Limits<T>::is_integer) {
        if(static_cast<long double>(n)>Limits<T>::max() || static_cast<long double>(n)<-Limits<T>::max())
            die(line,"floating overflow");
    } else if constexpr(!Limits<S>::is_integer) {
        long double v=std::trunc(static_cast<long double>(n));
        long double end=std::ldexp(1.0L,Limits<T>::digits);
        if(!std::isfinite(v) || v>=end || v<(Limits<T>::is_signed?-end:0))
            die(line,"integer conversion overflow");
    } else if constexpr(Limits<S>::is_signed) {
        if(n<0 ? (!Limits<T>::is_signed || n<static_cast<__int128>(Limits<T>::min()))
               : UWide(n)>UWide(Limits<T>::max())) die(line,"integer conversion overflow");
    } else if(UWide(n)>UWide(Limits<T>::max())) die(line,"integer conversion overflow");
    return static_cast<T>(n);
}
)ez";
        if (text) src+=R"ez(}
#include <charconv>
#include <string_view>
namespace ez {
template<class T> T parse_number(std::string_view s,int l) {
    if(s.empty()) die(l,"empty number");
    if constexpr(!Limits<T>::is_integer) {
        T x{};
        auto r=std::from_chars(s.data(),s.data()+s.size(),x);
        if(r.ec!=std::errc{} || r.ptr!=s.data()+s.size() || !std::isfinite(x)) die(l,"invalid float");
        return x;
    } else {
        bool neg=s.front()=='-';
        if(neg || s.front()=='+') s.remove_prefix(1);
        if(s.empty() || (neg && !Limits<T>::is_signed)) die(l,"invalid integer");
        UWide cap=UWide(Limits<T>::max())+neg, v=0;
        for(char c:s) {
            if(c<'0'||c>'9') die(l,"invalid integer");
            unsigned d=c-'0';
            if(v>(cap-d)/10) die(l,"integer input overflow");
            v=v*10+d;
        }
        return static_cast<T>(neg?UWide(0)-v:v);
    }
}
inline unsigned char parse_char(std::string_view s,int l) {
    if(s.size()!=1) die(l,"char needs one byte");
    return static_cast<unsigned char>(s[0]);
}
)ez";
        if (arithmetic) src+=R"ez(template<char op,class T> T calculate(T a,T b,int l) {
    if constexpr(Limits<T>::is_integer) {
        T result{};
        if constexpr(op=='/' || op=='%') {
            if(!b) die(l,"division by zero");
            if constexpr(Limits<T>::is_signed)
                if(a==Limits<T>::min() && b==-1) die(l,"integer overflow");
            if constexpr(op=='/') return T(a/b);
            else return T(a%b);
        } else {
            bool overflow=op=='+'?__builtin_add_overflow(a,b,&result):
                          op=='-'?__builtin_sub_overflow(a,b,&result):
                                  __builtin_mul_overflow(a,b,&result);
            if(overflow) die(l,"integer overflow");
            return result;
        }
    } else {
        if(op=='/' && b==0) die(l,"division by zero");
        T x=op=='+'?a+b:op=='-'?a-b:op=='*'?a*b:a/b;
        if(!std::isfinite(x)) die(l,"floating overflow");
        return x;
    }
}
)ez";
        if (shifts) src+=R"ez(template<class T> T shift(T a,I b,bool left,int l) {
    constexpr int w=sizeof(T)*8;
    if(b<0 || b>=w) die(l,"invalid shift");
    UWide mask=~UWide(0)>>(128-w);
    UWide bits=UWide(a)&mask;
    return static_cast<T>(left?bits<<b:bits>>b);
}
)ez";
        if (output) src+=R"ez(template<class T> struct Decimal { T n; };
template<class T> std::ostream& operator<<(std::ostream& os,Decimal<T> x) {
    char buf[40], *end=buf+40, *p=end;
    UWide n=UWide(x.n);
    bool neg=Limits<T>::is_signed && x.n<0;
    if(neg) n=0-n;
    do { *--p=char('0'+n%10); n/=10; } while(n);
    if(neg) *--p='-';
    return os.write(p,end-p);
}
)ez";
        return src+"}\n";
    }
};
}
