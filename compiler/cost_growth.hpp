// Each dimension is max(1, |input|). Powers dominate logarithms only
// along the SAME dimension. Keep incomparable terms, e.g. N^2 and N*M.
using Degree = std::pair<unsigned,unsigned>;
using Term = std::map<unsigned,Degree>;
inline string symbol(unsigned i) {
    static constexpr char names[]="NMKQ";
    return i<4 ? string(1,names[i]) : "N"+to_string(i+1);
}
inline bool covers(const Term &a,const Term &b) {
    for (const auto &[axis,degree]:b) {
        const auto pos=a.find(axis);
        if (pos==a.end() || pos->second<degree) return false;
    }
    return true;
}

struct Amount {
    // Empty terms means constant when resolved. A numeric ceiling may
    // overflow independently of the asymptotic growth proof.
    Bound upper=0;
    bool resolved=true;
    std::vector<Term> terms{};
    static constexpr unsigned axisLimit=16, termLimit=32, degreeLimit=10000;
    static Amount unknown(Bound bound={}) { return {bound,false}; }
    static Amount number(U n) { return {n}; }
    static Amount input(unsigned axis,Bound bound) {
        if (axis>=axisLimit) return unknown(bound);
        return {bound,true,{Term{{axis,{1,0}}}}};
    }
    bool known() const { return resolved; }
    void include(Term t) {
        if (!resolved || t.empty()) return;
        for (auto &old:terms) if (covers(old,t)) return;
        std::erase_if(terms,[&](const auto &old){ return covers(t,old); });
        if (terms.size()==termLimit) {
            resolved=false;
            terms.clear();
        } else terms.push_back(std::move(t));
    }
    // Existing goals describe N alone. An independent M cannot be
    // collapsed to N even if their declared numerical maxima agree.
    int goalIndex() const {
        if (!known()) return -1;
        if (terms.empty()) return 0;
        const auto &t=terms.front();
        if (terms.size()!=1 || t.size()!=1 || t.begin()->first!=0) return -1;
        const auto [power,logs]=t.begin()->second;
        if (!power) return std::min(2u,logs);
        if (power==1) return 2+std::min(2u,logs);
        return power==2 && !logs ? 4 : 5;
    }
    string growth() const {
        if (!known()) return "UNKNOWN";
        if (terms.empty()) return "O(1)";
        string sum;
        auto ordered=terms;
        std::sort(ordered.begin(),ordered.end());
        for (auto &t:ordered) {
            string product;
            for (auto &[axis,d]:t) if (d.first) {
                if (!product.empty()) product+="*";
                product+=symbol(axis);
                if (d.first>1) product+="^"+to_string(d.first);
            }
            for (auto &[axis,d]:t) if (d.second) {
                if (!product.empty()) product+=" ";
                product+="log";
                if (d.second>1) product+="^"+to_string(d.second);
                product+=" "+symbol(axis);
            }
            if (!sum.empty()) sum+=" + ";
            sum+=product;
        }
        return "O("+sum+")";
    }
    string json() const {
        return "{\"growth\":"+quote(growth())+",\"upper\":"+(upper?to_string(*upper):"null")+"}";
    }
};

inline Amount join(Amount a,const Amount &b) {
    Bound upper=a.upper && b.upper ? Bound{std::max(*a.upper,*b.upper)} : Bound{};
    if (!a.known() || !b.known()) return Amount::unknown(upper);
    a.upper=upper;
    for (auto &t:b.terms) a.include(t);
    return a;
}
inline Amount operator+(const Amount &a,const Amount &b) {
    auto r=join(a,b);
    r.upper=cost::plus(a.upper,b.upper);
    return r;
}
inline Amount operator*(const Amount &a,const Amount &b) {
    const auto bound=cost::times(a.upper,b.upper);
    if (bound==0) return {};
    if (!a.known() || !b.known()) return Amount::unknown(bound);
    if (a.terms.empty() || b.terms.empty()) {
        auto r=a.terms.empty()?b:a;
        r.upper=bound;
        return r;
    }
    Amount r{bound};
    for (auto &x:a.terms) for (auto &y:b.terms) {
        Term product=x;
        for (auto &[axis,d]:y) {
            auto &p=product[axis];
            p.first+=d.first;
            p.second+=d.second;
            if (std::max(p.first,p.second)>Amount::degreeLimit) return Amount::unknown(bound);
        }
        r.include(std::move(product));
        if (!r.known()) return r;
    }
    return r;
}
inline Amount bits(const Amount &a) {
    // log of a sum or product is bounded by the sum of input logs.
    Bound bound=a.upper ? Bound{std::bit_width(*a.upper)} : Bound{};
    if (!a.known()) return Amount::unknown(bound);
    Amount r{bound};
    for (auto &t:a.terms) for (auto &factor:t)
        r.include(Term{{factor.first,{0,1}}});
    return r;
}
