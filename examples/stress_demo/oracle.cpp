#include <iostream>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <limits>

// Independent O(n^2) oracle for the small signed arrays from generator.py.
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n;
    if (!(std::cin >> n) || n <= 0 || n > 1000) return 2;
    std::vector<std::int64_t> a(n);
    for (auto& x : a) {
        if (!(std::cin >> x) || x < -1000000000LL || x > 1000000000LL) return 2;
    }
    auto best = std::numeric_limits<std::int64_t>::min();
    for (int i = 0; i < n; ++i) {
        std::int64_t sum = 0;
        for (int j = i; j < n; ++j) {
            sum += a[j];
            best = std::max(best, sum);
        }
    }
    std::cout << best << '\n';
}
