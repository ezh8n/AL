// Small-input oracle. Apply operations to individual elements in input order.
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    constexpr std::int64_t mod = 1000000007;
    int n, m;
    std::cin >> n;
    std::vector<std::int64_t> a(n);
    for (auto& x : a) std::cin >> x;
    std::cin >> m;
    while (m--) {
        int op, l, r, x = 0;
        std::cin >> op >> l >> r;
        if (op < 4) std::cin >> x;
        std::int64_t sum = 0;
        for (int i = l-1; i < r; ++i) {
            if (op == 1) a[i] = (a[i]+x)%mod;
            if (op == 2) a[i] = a[i]*x%mod;
            if (op == 3) a[i] = x;
            if (op == 4) sum += a[i];
        }
        if (op == 4) std::cout << sum%mod << '\n';
    }
}
