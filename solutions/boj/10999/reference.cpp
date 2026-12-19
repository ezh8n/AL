// Independent push-down lazy segment tree. All sums are in Z/(2^64).
#include <bit>
#include <cstdint>
#include <iostream>
#include <vector>
using U = std::uint64_t;
using I = std::int64_t;

struct Tree {
    std::vector<U> sum, delta;
    explicit Tree(int n) : sum(4*n+4), delta(4*n+4) {}

    void build(int p, int l, int r, const std::vector<I>& input) {
        if (l == r) {
            sum[p] = static_cast<U>(input[l-1]);
            return;
        }
        int mid = (l+r)/2;
        build(p*2, l, mid, input);
        build(p*2+1, mid+1, r, input);
        sum[p] = sum[p*2] + sum[p*2+1];
    }
    void apply(int p, int len, U x) {
        sum[p] += x * len;
        delta[p] += x;
    }
    void push(int p, int l, int r, int mid) {
        if (delta[p] == 0) return;
        apply(p*2, mid-l+1, delta[p]);
        apply(p*2+1, r-mid, delta[p]);
        delta[p] = 0;
    }
    void add(int p, int l, int r, int a, int b, U x) {
        if (a <= l && r <= b) {
            apply(p, r-l+1, x);
            return;
        }
        int mid = (l+r)/2;
        push(p, l, r, mid);
        if (a <= mid) add(p*2, l, mid, a, b, x);
        if (b > mid) add(p*2+1, mid+1, r, a, b, x);
        sum[p] = sum[p*2] + sum[p*2+1];
    }
    U query(int p, int l, int r, int a, int b) {
        if (a <= l && r <= b) return sum[p];
        int mid = (l+r)/2;
        push(p, l, r, mid);
        U result = 0;
        if (a <= mid) result += query(p*2, l, mid, a, b);
        if (b > mid) result += query(p*2+1, mid+1, r, a, b);
        return result;
    }
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n, m, k;
    if (!(std::cin >> n >> m >> k)) return 1;
    std::vector<I> input(n);
    for (auto& x : input) std::cin >> x;
    Tree t(n);
    t.build(1, 1, n, input);
    for (int i = 0; i < m+k; ++i) {
        int op, l, r;
        std::cin >> op >> l >> r;
        if (op == 1) {
            I x;
            std::cin >> x;
            t.add(1, 1, n, l, r, static_cast<U>(x));
        } else {
            std::cout << std::bit_cast<I>(t.query(1, 1, n, l, r)) << '\n';
        }
    }
}
