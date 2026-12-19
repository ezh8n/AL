// BOJ 12865. Handwritten C++20 baseline for the capacity-descending 0/1 DP.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    using I = std::int64_t;
    I n, capacity;
    std::cin >> n >> capacity;
    std::vector<I> best(capacity + 1);
    for (I i = 0; i < n; ++i) {
        I weight, value;
        std::cin >> weight >> value;
        for (I c = capacity; c >= weight; --c) {
            best[c] = std::max(best[c], best[c - weight] + value);
        }
    }
    std::cout << best.back() << '\n';
}
