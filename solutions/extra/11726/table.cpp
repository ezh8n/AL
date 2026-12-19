#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int n;
    if (!(std::cin >> n)) return 1;
    std::vector<std::int64_t> f(n+1);
    f[0] = f[1] = 1;
    for (int i = 2; i <= n; ++i)
        f[i] = (f[i-1]+f[i-2]) % 10007;
    std::cout << f[n] << '\n';
}
