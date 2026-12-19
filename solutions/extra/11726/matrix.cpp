// Same 2-by-2 binary exponentiation as the matrix_power plan.
#include <cstdint>
#include <iostream>

using I = std::int64_t;
constexpr I mod = 10007;
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n;
    if (!(std::cin >> n)) return 1;
    I a = 1, b = 1, c = 1, d = 0, p = 1, q = 1;
    while (n) {
        if (n % 2) {
            I next = (a*p + b*q) % mod;
            q = (c*p + d*q) % mod;
            p = next;
        }
        I x = (a*a + b*c) % mod, y = (a*b + b*d) % mod;
        I z = (c*a + d*c) % mod;
        d = (c*b + d*d) % mod;
        a = x;
        b = y;
        c = z;
        n /= 2;
    }
    std::cout << q << '\n';
}
