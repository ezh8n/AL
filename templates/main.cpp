#include <iostream>

int main() {
    int n;
    if (!(std::cin >> n))
        return 1;
    long long total = 0;
    for (int i = 0; i < n; ++i) {
        int x;
        if (!(std::cin >> x))
            return 1;
        total += x;
    }
    std::cout << total << '\n';
}
