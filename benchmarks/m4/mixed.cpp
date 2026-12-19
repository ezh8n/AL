#include <algorithm>
#include <cstdint>
#include <iostream>
#include <span>
#include <vector>

using I = std::int64_t;

I lookup(std::span<const I> values, I lo, I key) {
    auto first = values.begin();
    return lo + (std::lower_bound(first, values.end(), key) - first);
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n, q, state;
    std::cin >> n >> q >> state;
    std::vector<I> a(n);
    for (I &x : a)
        std::cin >> x;
    for (I i = 0; i < q; ++i) {
        state = state * 48271 % 2147483647;
        I key = state % 2000001 - 1000000;
        std::cout << lookup(a, 1, key) << '\n';
    }
}
