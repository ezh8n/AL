#pragma once
#include "problem_io.hpp"
#include <algorithm>
#include <sstream>

namespace problem {
namespace gen_detail {
constexpr std::uint64_t max_tokens = 1'000'000;
constexpr unsigned max_attempts = 64;

// SplitMix64. Unsigned wraparound and an explicit rejection rule keep the
// sequence independent of the standard library's distribution algorithms.
class Random {
    std::uint64_t state;

    std::uint64_t next() {
        std::uint64_t z = (state += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        return z ^ (z >> 31);
    }

  public:
    explicit Random(std::uint64_t seed) : state(seed) {}

    I sample(Bounds range) {
        const auto base = std::uint64_t(range.lo);
        const auto width = std::uint64_t(range.hi) - base + 1;
        if (!width) // Exactly 2^64 values.
            return static_cast<I>(next());
        const auto threshold = (0 - width) % width;
        std::uint64_t x;
        do {
            x = next();
        } while (x < threshold);
        return static_cast<I>(base + x % width);
    }
};

inline I edge(Bounds b, unsigned mode) {
    switch (mode) {
    case 0:
        return b.lo;
    case 1:
        return b.hi;
    case 2:
        return std::clamp(I{0}, b.lo, b.hi);
    case 3:
        return b.lo == b.hi ? b.lo : b.lo + 1;
    default:
        return b.lo == b.hi ? b.hi : b.hi - 1;
    }
}

// First five cases use the same edge for every token. The next twenty
// cycle through four nonzero strides, then use seeded edge combinations.
inline I choose(Random &random, Bounds b, bool boundary, std::size_t phase, std::uint64_t token) {
    if (!boundary)
        return random.sample(b);
    if (phase < 5)
        return edge(b, unsigned(phase));
    if (phase < 25)
        return edge(b, unsigned((phase + token * (phase / 5)) % 5));
    return edge(b, unsigned(random.sample({0, 4})));
}
} // namespace gen_detail

template <class Accept>
inline void generateCases(const ProblemSpec &spec, std::uint64_t seed, std::size_t cases, bool boundary,
                          Accept accept) {
    if (!cases)
        throw Error("case count must be positive");
    gen_detail::Random random(seed);
    std::vector<I> scalars(spec.fields.size());
    std::vector<io_detail::Shape> shapes(spec.fields.size());
    for (std::size_t i = 0; i < cases; ++i) {
        const auto prefix = "case " + std::to_string(i + 1) + ", seed " + std::to_string(seed) + ": ";
        for (unsigned attempt = 0; attempt < gen_detail::max_attempts; ++attempt) {
            const auto phase = std::min<std::size_t>(i, 25) + attempt;
            std::uint64_t tokens = 0;
            // Sample the scalars first. Failed shapes never allocate an array
            // or emit a partial case, even if the last field exceeds the cap.
            const Field *current = nullptr;
            try {
                for (const auto &field : spec.fields) {
                    current = &field;
                    const auto shape = io_detail::shape(field, scalars);
                    if (std::uint64_t(shape.size) > gen_detail::max_tokens - tokens)
                        throw Error("generation limit of 1000000 tokens per case exceeded");
                    shapes[field.id] = shape;
                    if (field.axes.empty())
                        scalars[field.id] =
                            gen_detail::choose(random, shape.values, boundary, phase, tokens);
                    tokens += std::uint64_t(shape.size);
                }
            } catch (const Error &e) {
                if (attempt + 1 == gen_detail::max_attempts)
                    throw Error(prefix + "generation failed after " + std::to_string(attempt + 1) +
                                " attempts at field " + current->name.text + ": " + e.what());
                continue;
            }
            std::ostringstream out;
            std::uint64_t token = 0;
            for (const auto &field : spec.fields) {
                const auto [size, values] = shapes[field.id];
                for (I j = 0; j < size; ++j, ++token) {
                    if (token)
                        out << ' ';
                    out << (field.axes.empty()
                                ? scalars[field.id]
                                : gen_detail::choose(random, values, boundary, phase, token));
                }
            }
            out << '\n';
            if (!out)
                throw Error(prefix + "generated input write failed");
            if (!accept(std::move(out).str()))
                return;
            break;
        }
    }
}
inline void generate(const ProblemSpec &spec, std::ostream &out, std::uint64_t seed, std::size_t cases,
                     bool boundary) {
    generateCases(spec, seed, cases, boundary, [&](const std::string &input) {
        if (!(out << input))
            throw Error("generated input write failed");
        return true;
    });
}
} // namespace problem
