#include <cstdint>
#include <iostream>
#include <vector>

using I = std::int64_t;

struct Fenwick {
    std::vector<I> bit;
    explicit Fenwick(I n) : bit(n + 1, 0) {}
    void add(I x, I value) {
        for (I i = x + 1; i < static_cast<I>(bit.size()); i += i & -i)
            bit[i] += value;
    }
    I prefix(I r) const {
        I result = 0;
        for (; r > 0; r -= r & -r)
            result += bit[r];
        return result;
    }
};

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n, q, state;
    std::cin >> n >> q >> state;
    Fenwick f(n);
    for (I i = 0; i < q; ++i) {
        state = state * 48271 % 2147483647;
        I x = state % n;
        state = state * 48271 % 2147483647;
        if (i % 2 == 0)
            f.add(x, state % 2001 - 1000);
        else
            std::cout << f.prefix(state % (n + 1)) << '\n';
    }
}
