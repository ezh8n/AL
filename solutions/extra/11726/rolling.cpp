#include <cstdint>
#include <iostream>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n;
    if (!(std::cin >> n)) return 1;
    std::int64_t a = 1, b = 1;
    for (int i = 2; i <= n; ++i) {
        const auto next = (a+b) % 10007;
        a = b;
        b = next;
    }
    std::cout << b << '\n';
}
