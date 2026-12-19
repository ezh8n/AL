// Small-input oracle with one bit per switch.
#include <algorithm>
#include <iostream>
#include <vector>

int main() {
    int n, m;
    std::cin >> n >> m;
    std::vector<bool> on(n);
    while (m--) {
        int op, l, r;
        std::cin >> op >> l >> r;
        if (op == 0) {
            for (int i = l-1; i < r; ++i) on[i].flip();
        } else {
            std::cout << std::count(on.begin()+l-1, on.begin()+r, true) << '\n';
        }
    }
}
