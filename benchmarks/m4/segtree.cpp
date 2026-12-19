#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

using I = std::int64_t;

struct SegTree {
    I base = 1;
    std::vector<I> tree;
    explicit SegTree(I n) {
        while (base < n)
            base *= 2;
        tree.assign(2 * base, 0);
    }
    void set(I x, I value) {
        I i = base + x;
        tree[i] = value;
        while (i > 1) {
            i /= 2;
            tree[i] = tree[2 * i] + tree[2 * i + 1];
        }
    }
    I query(I l, I r) const {
        I result = 0;
        for (l += base, r += base; l < r; l /= 2, r /= 2) {
            if (l & 1)
                result += tree[l++];
            if (r & 1)
                result += tree[--r];
        }
        return result;
    }
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n, q, state;
    std::cin >> n >> q >> state;
    SegTree t(n);
    for (I i = 0; i < q; ++i) {
        state = state * 48271 % 2147483647;
        I x = state % n;
        state = state * 48271 % 2147483647;
        if (i % 2 == 0)
            t.set(x, state % 2001 - 1000);
        else {
            I y = state % (n + 1);
            std::cout << t.query(std::min(x,y), std::max(x,y)) << '\n';
        }
    }
}
