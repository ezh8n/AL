#pragma once
#include "algorithm.hpp"
#include "operation_cpp.hpp"

namespace algorithm {
// A plan is fully static. Emit just the representation and operations for
// this binding. All arithmetic on sums is in Z/(2^64), including -INT64_MIN.
inline string emit(const Specification &s, const Instance &i) {
    auto name="Collection"+std::to_string(i.symbol);
    const auto &plan=i.selected;
    if (plan=="Direct" && s.observation) return body::emitDirect(name,s);
    bool point=s.queryKind()=="get", minimum=s.queryKind()=="min";
    bool add=s.updateKind()=="add", set=s.updateKind()=="set";
    string fields, init, helpers, update, query;
    if (s.versions) {
        if (plan=="PersistentTree") {
            fields="struct Node { U left, right, total; };\n    std::deque<Node> pool;\n    U root;";
            init="root=n?build(src,0,n):0;";
            helpers=R"ez(    U save(Node v) { pool.push_back(v); return pool.size()-1; }
    U build(const Arr &a,U lo,U hi) {
        if (hi-lo==1) return save({0,0,U(a.v[lo])});
        U m=(lo+hi)/2;
        U l=build(a,lo,m), r=build(a,m,hi);
        return save({l,r,pool[l].total+pool[r].total});
    }
    U write(U v,U lo,U hi,U j,U x) {
        if (hi-lo==1) return save({0,0,x});
        U m=(lo+hi)/2;
        Node copy=pool[v];
        if (j<m) copy.left=write(copy.left,lo,m,j,x);
        else copy.right=write(copy.right,m,hi,j,x);
        copy.total=pool[copy.left].total+pool[copy.right].total;
        return save(copy);
    }
    U read(U v,U a,U b,U l,U r) const {
        if (r<=a || b<=l) return 0;
        if (l<=a && b<=r) return pool[v].total;
        U m=(a+b)/2;
        return read(pool[v].left,a,m,l,r)+read(pool[v].right,m,b,l,r);
    }
)ez";
            update="root=write(root,0,n,l,U(x));";
        } else {
            fields="struct Edit { U parent, pos, value; };\n    std::deque<Edit> edits;\n    std::vector<I> initial;\n    U root=0;";
            init="initial=src.v;";
            helpers=R"ez(    U read(U v,U,U,U l,U r) const {
        U total=0;
        for (;l<r;++l) {
            U k=v;
            while (k && edits[k-1].pos!=l) k=edits[k-1].parent;
            total+=k?edits[k-1].value:U(initial[l]);
        }
        return total;
    }
)ez";
            update="edits.push_back({root,l,U(x)}); root=edits.size();";
        }
        helpers+=R"ez(    U snapshot(int) const { return root; }
    void restore(U version,int) { root=version; }
    I sum_at(U version,I first,I last,int line) const {
        if (first<lo || last>hi || first>last) die(line,"invalid collection range");
        return I(read(version,0,n,U(first)-U(lo),U(last)-U(lo)));
    }
)ez";
        query="return I(read(root,0,n,l,r));";
    } else if (plan=="Direct") {
        fields="std::vector<U> a;";
        init="a.assign(src.v.begin(),src.v.end());";
        if (add) update="for (; l<r; ++l) a[l] += U(x);";
        if (set) update="a[l]=U(x);";
        if (point) query="return I(a[l]);";
        else if (minimum) query="I best=I(a[l]); while (++l<r) if (I(a[l])<best) best=I(a[l]); return best;";
        else query="U total=0; for (; l<r; ++l) total+=a[l]; return I(total);";
    } else if (plan=="PrefixSum") {
        fields="std::vector<U> prefix;";
        init="prefix.resize(n+1); for (U k=0;k<n;++k) prefix[k+1]=prefix[k]+U(src.v[k]);";
        query="return I(prefix[r]-prefix[l]);";
    } else if (plan=="SparseTable") {
        fields="std::vector<std::vector<I>> table;";
        init=R"ez(table.push_back(src.v);
        for (U w=2;w<=n;w*=2) {
            table.emplace_back(n-w+1);
            auto &prev=table[table.size()-2];
            for (U j=0;j+w<=n;++j) table.back()[j]=std::min(prev[j],prev[j+w/2]);
        })ez";
        query="auto k=std::bit_width(r-l)-1; return std::min(table[k][l],table[k][r-(U(1)<<k)]);";
    } else if (plan=="SegmentTree") {
        fields="std::vector<U> tree;";
        init=R"ez(tree.resize(2*n);
        for (U k=0;k<n;++k) tree[n+k]=U(src.v[k]);
        for (U k=n;k>1;) { --k; tree[k]=join(tree[2*k],tree[2*k+1]); })ez";
        helpers=minimum?"    static U join(U a,U b){ return I(a)<I(b)?a:b; }\n":
                        "    static U join(U a,U b){ return a+b; }\n";
        update=R"ez(tree[l+=n]=U(x);
        while (l>1) { l/=2; tree[l]=join(tree[2*l],tree[2*l+1]); })ez";
        query=minimum?"U total=U(9223372036854775807LL);":"U total=0;";
        query+=R"ez(
        for (l+=n,r+=n;l<r;l/=2,r/=2) {
            if (l&1) total=join(total,tree[l++]);
            if (r&1) total=join(total,tree[--r]);
        }
        return I(total);)ez";
    } else if (plan=="LazySegmentTree") {
        fields="std::vector<U> tree, lazy;";
        init="tree.resize(4*n+1); lazy.resize(4*n+1); if (n) build(src,1,0,n);";
        helpers=R"ez(    void build(const Arr &src,U v,U a,U b) {
        if (b-a==1) { tree[v]=U(src.v[a]); return; }
        U m=(a+b)/2;
        build(src,2*v,a,m); build(src,2*v+1,m,b);
        tree[v]=tree[2*v]+tree[2*v+1];
    }
    void increase(U v,U a,U b,U l,U r,U x) {
        tree[v]+=(r-l)*x;
        if (a==l && b==r) { lazy[v]+=x; return; }
        U m=(a+b)/2;
        if (l<m) increase(v*2,a,m,l,std::min(m,r),x);
        if (m<r) increase(v*2+1,m,b,std::max(m,l),r,x);
    }
    U total(U v,U a,U b,U l,U r) const {
        if (a==l && b==r) return tree[v];
        U m=(a+b)/2, value=(r-l)*lazy[v];
        if (l<m) value+=total(v*2,a,m,l,std::min(m,r));
        if (m<r) value+=total(v*2+1,m,b,std::max(l,m),r);
        return value;
    }
)ez";
        update="if (l<r) increase(1,0,n,l,r,U(x));";
        query="return l==r?0:I(total(1,0,n,l,r));";
    } else if (plan=="Fenwick" || plan=="TwoFenwick") {
        bool two=plan=="TwoFenwick";
        fields=two?"std::vector<U> bit, weighted;":"std::vector<U> bit;";
        helpers=R"ez(    static void build(std::vector<U> &t) {
        for (U j=1;j<t.size();++j) {
            U k=j+(j&-j);
            if (k<t.size()) t[k]+=t[j];
        }
    }
    static void inc(std::vector<U> &t,U j,U x) {
        for (++j;j<t.size();j+=j&-j) t[j]+=x;
    }
    static U read(const std::vector<U> &t,U j) {
        U ans=0;
        while (j) { ans+=t[j]; j&=j-1; }
        return ans;
    }
)ez";
        init="bit.resize(n+1);";
        if (two) init+=" weighted.resize(n+1);";
        init+="\n        for (U j=0;j<n;++j) {\n            bit[j+1]=U(src.v[j])";
        init+=add?"-(j?U(src.v[j-1]):0);":";";
        if (two) init+="\n            weighted[j+1]=j*bit[j+1];";
        init+="\n        }\n        build(bit);";
        if (two) init+=" build(weighted);";
        if (set) update="inc(bit,l,U(x)-(read(bit,l+1)-read(bit,l)));";
        else update="inc(bit,l,U(x)); inc(bit,r,-U(x));";
        if (two) {
            update+="\n        inc(weighted,l,l*U(x)); inc(weighted,r,-r*U(x));";
            helpers+="    U prefix(U j) const { return j*read(bit,j)-read(weighted,j); }\n";
            query="return I(prefix(r)-prefix(l));";
        } else query=point?"return I(read(bit,l+1));":"return I(read(bit,r)-read(bit,l));";
    } else throw std::logic_error("missing backend for strategy");

    const string range=R"ez(        if (first<lo || last>hi || first>last) die(line,"invalid collection range");
        U l=U(first)-U(lo), r=U(last)-U(lo);
)ez";
    const string index=R"ez(        if (first<lo || first>=hi) die(line,"collection index out of bounds");
        U l=U(first)-U(lo);
)ez";
    string code="// "+plan+"\nstruct "+name+" {\n    using U=std::uint64_t;\n    I lo,hi;\n    U n;\n    "+fields+
        "\n    explicit "+name+"(const Arr &src): lo(src.lo),hi(src.hi),n(src.v.size()) {\n        "+
        init+"\n    }\n"+helpers;
    if (set || add) code+="    void "+s.updateKind()+"(I first,"+(add?"I last,":"")+
        "I x,int line) {\n"+(add?range:index)+"        "+update+"\n    }\n";
    code+="    I "+s.queryKind()+"(I first,"+(point?"":"I last,")+"int line) const {\n"+(point?index:range);
    if (minimum) code+="        if (l==r) die(line,\"empty minimum\");\n";
    return code+"        "+query+"\n    }\n};\n";
}
inline string cpp(const Program &p) {
    if (p.declarations.empty()) return {};
    string result="#include <algorithm>\n";
    for (const auto &[_,i]:p.declarations)
        if (i.selected=="SparseTable") { result+="#include <bit>\n"; break; }
    for (const auto &[_,i]:p.declarations)
        if (p.spec(i.owner).versions) { result+="#include <deque>\n"; break; }
    result+="namespace ez {\n";
    for (const auto &[_,i]:p.declarations) result+=emit(p.spec(i.owner),i);
    return result+"}\n";
}
} // namespace algorithm
