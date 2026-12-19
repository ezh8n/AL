// BOJ 10799. The parentheses form a valid arrangement.
#include <cstdint>
#include <iostream>
#include <string>

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::string s;
    if (!(std::cin >> s)) return 1;
    std::int64_t answer = 0, depth = 0;
    char prev = 0;
    for (char x : s) {
        if (x == '(') ++depth;
        else {
            --depth;
            answer += prev == '(' ? depth : 1;
        }
        prev = x;
    }
    std::cout << answer << '\n';
}
