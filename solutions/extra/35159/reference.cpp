// BOJ 35159. Each K crosses the non-K prefix. The extreme C's take opposite sides.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <string>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::string s;
    if (!(std::cin >> s)) return 1;
    using I = std::int64_t;
    I cs = 0, ps = 0;
    for (char x : s) {
        cs += x == 'C';
        ps += x == 'P';
    }
    if (cs < 2 || !ps || cs + ps == static_cast<I>(s.size())) {
        std::cout << -1 << '\n';
        return 0;
    }

    I answer = 0, c = 0, p = 0;
    for (char x : s) {
        if (x == 'K') answer += c + p;
        if (x == 'C') {
            const I left = p, right = ps - p;
            if (!c) answer += left;
            else if (c + 1 == cs) answer += right;
            else answer += std::min(left, right);
            ++c;
        }
        if (x == 'P') ++p;
    }
    std::cout << answer << '\n';
}
