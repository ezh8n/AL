#pragma once
#include <set>
#include <string>

namespace backend {
// Called inside the generated namespace ez, after I, die and any required
// arithmetic helpers. No data structure means no shared storage code either.
inline std::string psRuntime(const std::set<std::string> &used) {
    const bool dsu=used.contains("DSU"), bit=used.contains("Fenwick"), seg=used.contains("SegTree");
    if (!dsu && !bit && !seg) return {};
    std::string code=R"ez(struct PSStorage {
    I lo, hi;
    std::vector<I> v;
    PSStorage(I a, I b, int line) : lo(a), hi(b) {
        if (hi<lo) die(line,"reversed domain");
        const __int128 n=static_cast<__int128>(hi)-lo;
        if (n>std::numeric_limits<I>::max() || n>v.max_size())
            die(line,"data structure too large");
    }
    PSStorage(const PSStorage &)=delete;
    PSStorage &operator=(const PSStorage &)=delete;
    std::size_t count() const { return static_cast<std::size_t>(hi-lo); }
    void allocate(std::size_t n, I fill, int line) {
        if (n>v.max_size()) die(line,"data structure too large");
        try { v.assign(n,fill); }
        catch (const std::exception &) { die(line,"data structure allocation failed"); }
    }
    std::size_t point(I x, int line) const {
        if (x<lo || x>=hi) die(line,"invalid index");
        return static_cast<std::size_t>(x-lo);
    }
    void range(I a, I b, int line) const {
        if (a<lo || a>b || b>hi) die(line,"invalid range");
    }
};
)ez";
    const bool rollback = used.contains("rollback");
    if (dsu) {
        code+=R"ez(struct DSU : private PSStorage {
    DSU(I a, I b, int line) : PSStorage(a,b,line) { allocate(count(),-1,line); }
private:
)ez";
        if (rollback) code+=R"ez(    struct Change { I a,b,left,right; };
    std::vector<Change> changes;
    std::size_t depth=0;
public:
    std::size_t checkpoint() { ++depth; return changes.size(); }
    std::size_t level() const { return depth; }
    void restore(std::size_t pos) {
        while(changes.size()>pos) {
            auto x=changes.back();
            changes.pop_back();
            v[x.a]=x.left;
            v[x.b]=x.right;
        }
        --depth;
    }
private:
)ez";
        code+=R"ez(    // Parents are physical indices. Only roots hold negative sizes.
    I root(I x, int line) {
        I i=static_cast<I>(point(x,line)), r=i;
        while (v[r]>=0) r=v[r];
)ez";
        if (rollback) code+="        if (depth) return r;\n";
        code+=R"ez(        while (i!=r) { I p=v[i]; v[i]=r; i=p; }
        return r;
    }
public:
    I find(I x, int line) { return lo+root(x,line); }
    I size(I x, int line) { return -v[root(x,line)]; }
    bool same(I x, I y, int line) {
        I a=root(x,line), b=root(y,line);
        return a==b;
    }
    bool unite(I x, I y, int line) {
        I a=root(x,line), b=root(y,line);
        if (a==b) return false;
        if (v[a]>v[b]) std::swap(a,b);
)ez";
        if (rollback) code+=R"ez(        if (depth) {
            try { changes.push_back({a,b,v[a],v[b]}); }
            catch (const std::exception&) { die(line,"rollback log allocation failed"); }
        }
)ez";
        code+=R"ez(        v[a]+=v[b];
        v[b]=a;
        return true;
    }
};
)ez";
    }
    if (bit) code+=R"ez(struct Fenwick : private PSStorage {
    Fenwick(I a, I b, int line) : PSStorage(a,b,line) { allocate(count()+1,0,line); }
    Fenwick(I a, I b, int line, const std::vector<I> &initial) : PSStorage(a,b,line) {
        if (initial.size()!=count()) die(line,"initial length mismatch");
        allocate(count()+1,0,line);
        for (std::size_t i=1; i<v.size(); ++i) {
            v[i]=ez::add(v[i],initial[i-1],line);
            const auto p=i+(i & -i);
            if (p<v.size()) v[p]=ez::add(v[p],v[i],line);
        }
    }
    void add(I pos, I delta, int line) {
        const auto first=point(pos,line)+1;
        // For even i, cancellation within the block can hide a point overflow.
        // Recover the new point in wide precision before changing any cells.
        if (!(first&1)) {
            __int128 value=static_cast<__int128>(v[first])+delta;
            const auto before=first&(first-1);
            for (auto i=first-1; i>before; i&=i-1) value-=v[i];
            if (value<std::numeric_limits<I>::min() || value>std::numeric_limits<I>::max())
                die(line,"integer overflow");
        }
        for (auto i=first; i<v.size(); i+=i & -i)
            v[i]=ez::add(v[i],delta,line);
    }
    I prefix(I end, int line) const {
        range(lo,end,line);
        I sum=0;
        for (auto i=static_cast<std::size_t>(end-lo); i; i&=i-1)
            sum=ez::add(sum,v[i],line);
        return sum;
    }
    I query(I a, I b, int line) const {
        range(a,b,line);
        if (a==b) return 0;
        I left=prefix(a,line);
        return ez::sub(prefix(b,line),left,line);
    }
};
)ez";
    if (seg) code+=R"ez(template<auto Merge, I Identity>
struct SegTree : private PSStorage {
private:
    std::size_t base=1;
    void build(int line) {
        while (base<count()) {
            if (base>v.max_size()/2) die(line,"data structure too large");
            base*=2;
        }
        if (base>v.max_size()/2) die(line,"data structure too large");
        allocate(2*base,Identity,line);
    }
    void pull(std::size_t p, int line) { v[p]=Merge(v[2*p],v[2*p+1],line); }
public:
    SegTree(I a, I b, int line) : PSStorage(a,b,line) { build(line); }
    SegTree(I a, I b, int line, const std::vector<I> &initial) : PSStorage(a,b,line) {
        if (initial.size()!=count()) die(line,"initial length mismatch");
        build(line);
        std::copy(initial.begin(),initial.end(),v.begin()+base);
        for (auto p=base; --p;) pull(p,line);
    }
    void set(I pos, I value, int line) {
        auto p=base+point(pos,line);
        v[p]=value;
        while ((p>>=1)!=0) pull(p,line);
    }
    I query(I a, I b, int line) const {
        range(a,b,line);
        if (a==b) return Identity;
        auto l=base+static_cast<std::size_t>(a-lo), r=base+static_cast<std::size_t>(b-lo);
        I left=Identity, right=Identity;
        while (l<r) {
            if (l&1) left=Merge(left,v[l++],line);
            if (r&1) right=Merge(v[--r],right,line);
            l>>=1;
            r>>=1;
        }
        return Merge(left,right,line);
    }
};
)ez";
    return code;
}
} // namespace backend
