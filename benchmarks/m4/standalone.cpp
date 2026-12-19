#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    using I = std::int64_t;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n;
    std::cin >> n;
    std::vector<I> a(n);
    for (I &x : a)
        std::cin >> x;
    std::sort(a.begin(), a.end());
    I weighted = 0;
    for (I i = 0; i < n; ++i)
        weighted += (i + 1) * a[i];
    std::cout << weighted << '\n';
}
