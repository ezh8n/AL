// ICPC World Finals 2023, A. Any three of the five question rows are
// independent. The two weighted sums locate a single incorrect answer.
#include <array>
#include <iostream>

int main() {
    constexpr std::array questions{"1 0 0", "0 1 0", "0 0 1", "1 1 1", "1 2 3"};
    std::array<int, 5> r{};
    for (int i = 0; i < 5; ++i) {
        std::cout << questions[i] << std::endl;
        if (!(std::cin >> r[i]) || r[i] < 0 || r[i] > 100000)
            return 1;
    }

    const int d = r[3] - r[0] - r[1] - r[2];
    const int e = r[4] - r[0] - 2 * r[1] - 3 * r[2];
    // If either sum agrees, all three direct answers are correct. Otherwise
    // d is the correction, and the affected coordinate has weight e/d.
    if (d != 0 && e != 0) {
        int i = 0;
        while (i < 3 && e != (i + 1) * d)
            ++i;
        if (i == 3 || r[i] + d < 0)
            return 1;
        r[i] += d;
    }
    std::cout << r[0] << ' ' << r[1] << ' ' << r[2] << std::endl;
}
