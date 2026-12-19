#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::int64_t n;
    if (!(std::cin >> n) || n <= 0) return 2;
    std::vector<std::int64_t> a(n);
    for (auto& x : a) {
        if (!(std::cin >> x)) return 2;
    }
    auto best = a[0], s = a[0];
    for (std::int64_t i = 1; i < n; ++i) {
        s = std::max(a[i], s + a[i]);
        best = std::max(best, s);
    }
    std::cout << best << '\n';
}
