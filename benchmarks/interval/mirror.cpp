// Same state order, mirrored table and per-interval product as policy.ez.
// Positive matrix dimensions <= 500 and n <= 500 keep every candidate in int64.
#include <algorithm>
#include <iostream>
#include <limits>
#include <vector>

using I = long long;

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    I n;
    std::cin >> n;
    const I m = n + 1;
    std::vector<I> dim(m);
    for (I i = 0; i < n; ++i) std::cin >> dim[i] >> dim[i+1];
    const auto v = dim;
    std::vector<I> t(m*m);
    for (I width = 2; width < m; ++width) {
        for (I l = 0; l < m-width; ++l) {
            I r = l+width, param = v[l]*v[r];
            I best = std::numeric_limits<I>::max();
            for (I k = l+1; k < r; ++k)
                best = std::min(best, t[l*m+k]+t[r*m+k]+param*v[k]);
            t[l*m+r] = t[r*m+l] = best;
        }
    }
    std::cout << t[m-1] << '\n';
}
