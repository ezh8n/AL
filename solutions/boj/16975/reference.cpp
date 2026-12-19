// Small-input oracle without a difference tree.
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    int n, m;
    std::cin >> n;
    std::vector<std::int64_t> a(n);
    for (auto& x : a) std::cin >> x;
    std::cin >> m;
    while (m--) {
        int op, l, r, x;
        std::cin >> op >> l;
        if (op == 1) {
            std::cin >> r >> x;
            for (int i = l-1; i < r; ++i) a[i] += x;
        } else {
            std::cout << a[l-1] << '\n';
        }
    }
}
