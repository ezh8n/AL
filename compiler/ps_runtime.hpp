#pragma once
#include <set>
#include <string>

namespace backend {
// Called inside the generated namespace al, after I, die and any required
// arithmetic helpers. No data structure means no shared storage code either.
inline std::string psRuntime(const std::set<std::string> &used) {
    const bool dsu=used.contains("DSU"), bit=used.contains("Fenwick"), seg=used.contains("SegTree");
    if (!dsu && !bit && !seg) return {};
    std::string code=R"AL(struct PSStorage {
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
)AL";
    if (dsu) code+=R"AL(struct DSU : private PSStorage {
    DSU(I a, I b, int line) : PSStorage(a,b,line) { allocate(count(),-1,line); }
private:
    // Parents are physical indices. Only roots hold negative sizes.
    I root(I x, int line) {
        I i=static_cast<I>(point(x,line)), r=i;
        while (v[r]>=0) r=v[r];
        while (i!=r) { I p=v[i]; v[i]=r; i=p; }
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
        v[a]+=v[b];
        v[b]=a;
        return true;
    }
};
)AL";
    if (bit) code+=R"AL(struct Fenwick : private PSStorage {
    Fenwick(I a, I b, int line) : PSStorage(a,b,line) { allocate(count()+1,0,line); }
    Fenwick(I a, I b, int line, const std::vector<I> &initial) : PSStorage(a,b,line) {
        if (initial.size()!=count()) die(line,"initial length mismatch");
        allocate(count()+1,0,line);
        for (std::size_t i=1; i<v.size(); ++i) {
            v[i]=al::add(v[i],initial[i-1],line);
            const auto p=i+(i & -i);
            if (p<v.size()) v[p]=al::add(v[p],v[i],line);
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
            v[i]=al::add(v[i],delta,line);
    }
    I prefix(I end, int line) const {
        range(lo,end,line);
        I sum=0;
        for (auto i=static_cast<std::size_t>(end-lo); i; i&=i-1)
            sum=al::add(sum,v[i],line);
        return sum;
    }
    I query(I a, I b, int line) const {
        range(a,b,line);
        if (a==b) return 0;
        I left=prefix(a,line);
        return al::sub(prefix(b,line),left,line);
    }
};
)AL";
    return code;
}
} // namespace backend
