#include <fstream>
#include <iostream>
#include <string>
#include <vector>

// A witness for the maximum nonempty interval sum is a 1-based pair (l,r).
// Different witnesses may have the same objective. The oracle gives the optimum.
int main(int argc, char **argv) {
    if (argc != 4) return 2;
    std::ifstream input(argv[1]), answer(argv[2]), reference(argv[3]);
    int n, l, r;
    long long best;
    std::string extra;
    if (!answer || !(input >> n) || n < 1 || n > 1000 || !(reference >> best) || (reference >> extra))
        return 2;
    std::vector<long long> a(n);
    for (auto &x : a)
        if (!(input >> x) || x < -1000000000LL || x > 1000000000LL) return 2;
    if (input >> extra) return 2;
    if (!(answer >> l >> r) || l < 1 || l > r || r > n || (answer >> extra)) {
        std::cout << "invalid-interval\n";
        return 1;
    }
    long long sum = 0;
    for (int i = l - 1; i < r; ++i) sum += a[i];
    if (sum != best) {
        std::cout << "suboptimal\n" << sum << " versus " << best << '\n';
        return 1;
    }
}
