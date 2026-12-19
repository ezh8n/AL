// Usage: tolerance INPUT ACTUAL EXPECTED. Exactly two finite decimal values.
// Compare the decimal tokens exactly, including differences equal to 1e-6.
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct Decimal {
    std::string digits;
    int exponent = 0;
    int sign = 1;
};

static bool parse(const std::string &token, Decimal &value) {
    // Reject non-numbers, NaN, infinity and values outside finite host range.
    std::istringstream stream(token);
    long double number;
    if (!(stream >> number) || !stream.eof() || !std::isfinite(number)) return false;
    auto e = token.find_first_of("Ee");
    if (e != std::string::npos) {
        std::istringstream power(token.substr(e+1));
        if (!(power >> value.exponent) || value.exponent < -10000 || value.exponent > 10000)
            return false;
    }
    value.sign = token[0] == '-' ? -1 : 1;
    std::size_t i = token[0] == '-' || token[0] == '+';
    bool fraction = false;
    for (; i < token.size() && i != e; ++i) {
        if (token[i] == '.') fraction = true;
        else {
            value.digits += token[i];
            if (fraction) --value.exponent;
        }
    }
    return !value.digits.empty();
}

static bool readPair(std::istream &in, std::array<Decimal, 2> &values) {
    std::string token;
    for (auto &v : values)
        if (!(in >> token) || !parse(token, v)) return false;
    return !(in >> token) && !in.bad();
}

static bool within(const Decimal &a, const Decimal &b) {
    int unit = std::min({a.exponent, b.exponent, -6});
    std::vector<int> diff(-6 - unit + 1);
    auto add = [&](const Decimal &v, int sign) {
        std::size_t offset = v.exponent - unit;
        diff.resize(std::max(diff.size(), offset + v.digits.size() + 1));
        for (auto it = v.digits.rbegin(); it != v.digits.rend(); ++it)
            diff[offset++] += sign * v.sign * (*it - '0');
    };
    add(a, 1);
    add(b, -1);
    // |a-b| <= 10^-6 iff neither signed difference exceeds the threshold.
    for (int sign : {1, -1}) {
        int carry = 0;
        bool nonzero = false;
        for (int i = 0; i < int(diff.size()); ++i) {
            int digit = sign * diff[i] + carry - (i == -6-unit);
            carry = digit < 0 ? (digit - 9) / 10 : digit / 10;
            nonzero |= digit != carry * 10;
        }
        if (carry > 0 || (carry == 0 && nonzero)) return false;
    }
    return true;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    std::ifstream input(argv[1]), actual(argv[2]), expected(argv[3]);
    std::array<Decimal, 2> a, b;
    if (!input || !actual || !readPair(expected, b)) return 2;
    if (!readPair(actual, a)) {
        std::cout << "invalid-pair\n";
        return 1;
    }
    for (int i = 0; i < 2; ++i)
        if (!within(a[i], b[i])) {
            std::cout << "absolute-error-" << i+1 << '\n';
            return 1;
        }
    return 0;
}
