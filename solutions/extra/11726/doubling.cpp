#include <cstdint>
#include <iostream>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::int64_t n;
    if (!(std::cin >> n)) return 1;
    constexpr std::int64_t m = 10007;
    ++n;
    std::int64_t x = 0, y = 1, bit = 1;
    while (bit <= n/2) bit *= 2;
    for (; bit; bit /= 2) {
        auto u = x*((2*y+m-x)%m)%m;
        auto v = (x*x+y*y)%m;
        if (n & bit) {
            x = v;
            y = (u+v)%m;
        } else {
            x = u;
            y = v;
        }
    }
    std::cout << x << '\n';
}
