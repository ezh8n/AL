#pragma once
#include "problem.hpp"
#include <cstddef>
#include <cstdint>
#include <istream>
#include <limits>
#include <ostream>
#include <string>
#include <vector>

namespace problem {
namespace io_detail {
struct Shape {
    I size;
    Bounds values;
};

// Only earlier scalar fields can affect the shape or admissible values.
inline Shape shape(const Field &field, const std::vector<I> &scalars) {
    const Bounds full{std::numeric_limits<I>::min(), std::numeric_limits<I>::max()};
    auto values = field.values ? limits(*field.values, scalars) : full;
    return {count(field, scalars), values};
}

inline bool space(int c) {
    return c == ' ' || (c >= '\t' && c <= '\r');
}

inline int first(std::istream &input) {
    int c;
    do {
        c = input.get();
    } while (space(c));
    if (input.bad() || (input.fail() && !input.eof()))
        throw Error("input read failed");
    return c;
}

// Consume one optional sign, decimal digits and the first delimiter. Keep
// the magnitude unsigned so the most negative int never needs negation.
inline I integer(std::istream &input) {
    int c = first(input);
    if (c == std::char_traits<char>::eof())
        throw Error("missing integer input");
    const bool negative = c == '-';
    if (negative || c == '+')
        c = input.get();
    if (c < '0' || c > '9')
        throw Error("expected integer input");
    const auto max = std::uint64_t(std::numeric_limits<I>::max()) + negative;
    std::uint64_t value = 0;
    do {
        const auto digit = unsigned(c - '0');
        if (value > (max - digit) / 10)
            throw Error("integer outside int64 range");
        value = value * 10 + digit;
        c = input.get();
    } while (c >= '0' && c <= '9');
    if (input.bad())
        throw Error("input read failed");
    if (c != std::char_traits<char>::eof() && !space(c))
        throw Error("expected integer input separated by whitespace");
    return static_cast<I>(negative ? 0 - value : value);
}
} // namespace io_detail

inline void validate(const ProblemSpec &spec, std::istream &input, std::ostream &out, std::size_t cases,
                     bool stats) {
    if (!cases)
        throw Error("case count must be positive");
    std::vector<I> scalars(spec.fields.size());
    for (std::size_t i = 0; i < cases; ++i) {
        const auto prefix = "case " + std::to_string(i + 1) + ": ";
        std::uint64_t tokens = 0, elements = 0;
        for (const auto &field : spec.fields) {
            I at = -1;
            try {
                const auto [size, bounds] = io_detail::shape(field, scalars);
                const auto n = std::uint64_t(size);
                constexpr auto max = std::numeric_limits<std::uint64_t>::max();
                if (n > max - tokens)
                    throw Error("token count overflow");
                tokens += n;
                if (!field.axes.empty()) {
                    if (n > max / sizeof(I) - elements)
                        throw Error("array byte count overflow");
                    elements += n;
                }
                for (at = 0; at < size; ++at) {
                    const I value = io_detail::integer(input);
                    if (value < bounds.lo || value > bounds.hi)
                        throw Error("value " + std::to_string(value) + " out of range [" +
                                    std::to_string(bounds.lo) + ", " + std::to_string(bounds.hi) + "]");
                    if (field.axes.empty())
                        scalars[field.id] = value;
                }
            } catch (const Error &e) {
                const auto pos = field.axes.empty() || at < 0 ? "" : " element " + std::to_string(at + 1);
                throw Error(prefix + "field " + field.name.text + pos + ": " + e.what());
            }
        }
        if (i + 1 == cases && io_detail::first(input) != std::char_traits<char>::eof())
            throw Error(prefix + "extra input after last field");
        if (stats) {
            out << "{\"case\":" << i + 1 << ",\"tokens\":" << tokens << ",\"array_elements\":" << elements
                << ",\"array_bytes\":" << elements * sizeof(I) << ",\"time_ns\":" << spec.timeNs
                << ",\"memory_bytes\":" << spec.memoryBytes << "}\n";
            if (!out)
                throw Error(prefix + "statistics write failed");
        }
    }
}
} // namespace problem
