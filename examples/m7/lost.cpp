// Codeforces 1167B, Lost Numbers. Each adjacent product identifies an
// unordered pair. Overlapping pairs fix the first five positions.
#include <algorithm>
#include <array>
#include <iostream>

int main() {
    std::array<int, 4> products{};
    for (int i = 0; i < 4; ++i) {
        std::cout << "? " << i + 1 << ' ' << i + 2 << std::endl;
        if (!(std::cin >> products[i]) || products[i] == 0)
            return 0;
    }
    std::array<int, 6> a{4, 8, 15, 16, 23, 42};
    do {
        bool match = true;
        for (int i = 0; i < 4; ++i)
            if (a[i] * a[i + 1] != products[i])
                match = false;
        if (match) {
            std::cout << '!';
            for (int x : a)
                std::cout << ' ' << x;
            std::cout << std::endl;
            return 0;
        }
    } while (std::next_permutation(a.begin(), a.end()));
    return 1;
}
