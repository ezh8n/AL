// Two layouts of the ordered table. Define TWO_ROWS to rotate rows.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    using I = std::int64_t;
    I n, capacity;
    if (!(std::cin >> n >> capacity)) return 1;
    const I width = capacity+1;
#ifdef TWO_ROWS
    const I rows = 2;
#else
    const I rows = n+1;
#endif
    std::vector<I> table(width * rows);
    for (I i = 1; i <= n; ++i) {
        I weight, value;
        std::cin >> weight >> value;
        auto prev = table.data() + (i-1)%rows*width;
        auto cur = table.data() + i%rows*width;
        for (I j = 0; j <= capacity; ++j) {
            cur[j] = j >= weight ? std::max(prev[j], prev[j-weight]+value) : prev[j];
        }
    }
    std::cout << table[n%rows*width+capacity] << '\n';
}
