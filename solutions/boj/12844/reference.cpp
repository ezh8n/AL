// Small-input oracle with scalar XOR.
#include <iostream>
#include <vector>

int main() {
    int n, m;
    std::cin >> n;
    std::vector<int> a(n);
    for (int& x : a) std::cin >> x;
    std::cin >> m;
    while (m--) {
        int op, l, r, x;
        std::cin >> op >> l >> r;
        if (op == 1) {
            std::cin >> x;
            for (int i = l; i <= r; ++i) a[i] ^= x;
        } else {
            int value = 0;
            for (int i = l; i <= r; ++i) value ^= a[i];
            std::cout << value << '\n';
        }
    }
}
