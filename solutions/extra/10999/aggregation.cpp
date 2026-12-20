// Standalone generic C++20 control for the same padded layout and query order.
#include <algorithm>
#include <bit>
#include <cstdint>
#include <iostream>
#include <vector>

template<class T, class A, class Merge, class Apply, class Compose>
class LazyTree {
    int base;
    std::vector<T> nodes;
    std::vector<A> tags;
    Merge merge;
    Apply apply;
    Compose compose;

    void cover(int p, int width, A change) {
        nodes[p] = apply(nodes[p], change, width);
        if (width > 1) tags[p] = compose(tags[p], change);
    }
    void update(int p, int l, int r, int a, int b, A change) {
        if (a <= l && r <= b) {
            cover(p, r-l, change);
            return;
        }
        int mid = l+(r-l)/2;
        cover(2*p, mid-l, tags[p]);
        cover(2*p+1, r-mid, tags[p]);
        tags[p] = tags[0];
        if (a < mid) update(2*p, l, mid, a, b, change);
        if (mid < b) update(2*p+1, mid, r, a, b, change);
        nodes[p] = merge(nodes[2*p], nodes[2*p+1]);
    }
    T query(int p, int l, int r, int a, int b) const {
        if (a <= l && r <= b) return nodes[p];
        int mid = l+(r-l)/2;
        T part = nodes[0];
        if (b <= mid) part = query(2*p, l, mid, a, b);
        else if (a >= mid) part = query(2*p+1, mid, r, a, b);
        else {
            T left = query(2*p, l, mid, a, b);
            T right = query(2*p+1, mid, r, a, b);
            part = merge(left, right);
        }
        return apply(part, tags[p], std::min(b,r)-std::max(a,l));
    }
public:
    LazyTree(unsigned n, T identity, A idle, Merge m, Apply a, Compose c)
        : base(std::bit_ceil(n)), nodes(2*base, identity), tags(base, idle),
          merge(m), apply(a), compose(c) {}
    void seed(int i, T x) { nodes[base+i] = x; }
    void build() {
        for (int p=base-1; p>0; --p)
            nodes[p] = merge(nodes[2*p], nodes[2*p+1]);
    }
    void update(int l, int r, A change) {
        if (l < r) update(1, 0, base, l, r, change);
    }
    T query(int l, int r) const {
        return l < r ? query(1, 0, base, l, r) : nodes[0];
    }
};

int main() {
    using U = std::uint64_t;
    using I = std::int64_t;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n, m, k;
    if (!(std::cin >> n >> m >> k)) return 1;
    auto plus = [](U x, U y) { return x+y; };
    auto apply = [](U sum, U delta, int width) { return sum+delta*width; };
    LazyTree tree(n, U{}, U{}, plus, apply, plus);
    for (int i=0; i<n; ++i) {
        I x;
        std::cin >> x;
        tree.seed(i, static_cast<U>(x));
    }
    tree.build();
    for (int i=0; i<m+k; ++i) {
        int op, l, r;
        std::cin >> op >> l >> r;
        if (op == 1) {
            I delta;
            std::cin >> delta;
            tree.update(l-1, r, static_cast<U>(delta));
        } else {
            std::cout << std::bit_cast<I>(tree.query(l-1, r)) << '\n';
        }
    }
}
