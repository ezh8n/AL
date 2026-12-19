// BOJ 10999. Linear Fenwick construction and 1-based inclusive updates.
// Store D[i] and (i-1)*D[i] in separate trees with modulo 2^64 arithmetic.
#include <bit>
#include <cstdint>
#include <iostream>
#include <vector>
using U = std::uint64_t;
using I = std::int64_t;
struct BIT {
    std::vector<U> t;
    explicit BIT(int n): t(n+1) {}
    void add(int i,U d) {
        for (; i<int(t.size()); i+=i&-i) t[i]+=d;
    }
    U get(int i) const {
        U ans=0;
        for (; i; i-=i&-i) ans+=t[i];
        return ans;
    }
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n,m,k;
    if (!(std::cin>>n>>m>>k)) return 1;
    std::vector<I> a(n+1);
    for (int i=1; i<=n; ++i) std::cin>>a[i];
    BIT d(n), w(n);
    for (int i=1; i<=n; ++i) {
        U dx=U(a[i])-U(a[i-1]);
        d.t[i]+=dx;
        w.t[i]+=(i-1)*dx;
        int parent=i+(i&-i);
        if (parent<=n) {
            d.t[parent]+=d.t[i];
            w.t[parent]+=w.t[i];
        }
    }
    auto change=[&](int p,U x) {
        d.add(p,x);
        w.add(p,(p-1)*x);
    };
    auto prefix=[&](int end) {return end*d.get(end)-w.get(end);};
    for (int i=0; i<m+k; ++i) {
        int op,l,r;
        std::cin>>op>>l>>r;
        if (op==1) {
            I x;
            std::cin>>x;
            change(l,U(x));
            change(r+1,-U(x));
        } else {
            std::cout<<std::bit_cast<I>(prefix(r)-prefix(l-1))<<'\n';
        }
    }
}
