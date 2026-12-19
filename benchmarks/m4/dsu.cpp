#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

using I = std::int64_t;

struct DSU {
    std::vector<I> p;
    explicit DSU(I n) : p(n, -1) {}
    I root(I x) {
        I r = x;
        while (p[r] >= 0)
            r = p[r];
        while (x != r) {
            I next = p[x];
            p[x] = r;
            x = next;
        }
        return r;
    }
    void unite(I a, I b) {
        a = root(a);
        b = root(b);
        if (a == b)
            return;
        if (p[a] > p[b])
            std::swap(a, b);
        p[a] += p[b];
        p[b] = a;
    }
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n, q, state;
    std::cin >> n >> q >> state;
    DSU d(n);
    for (I i = 0; i < q; ++i) {
        state = state * 48271 % 2147483647;
        I x = state % n;
        state = state * 48271 % 2147483647;
        I y = state % n;
        if (i % 2 == 0)
            d.unite(x, y);
        else
            std::cout << (d.root(x) == d.root(y)) << '\n';
    }
}
