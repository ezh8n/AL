// Small-input oracle. The public guarantee concerns only the final sum.
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    int n, m, k;
    std::cin >> n >> m >> k;
    std::vector<std::int64_t> a(n);
    for (auto& x : a) std::cin >> x;
    for (int j = m+k; j; --j) {
        int op, l;
        std::int64_t x;
        std::cin >> op >> l >> x;
        if (op == 1) a[l-1] = x;
        else {
            __int128 s = 0;
            for (int i = l-1; i < x; ++i) s += a[i];
            std::cout << static_cast<std::int64_t>(s) << '\n';
        }
    }
}
