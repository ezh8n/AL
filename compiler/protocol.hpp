#pragma once

#include <algorithm>
#include <array>
#include <charconv>
#include <cstdint>
#include <random>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

// In-process state only. The caller owns pipes, message framing, deadlines
// and transcripts. No clock, process state or locale affects a response.
namespace protocol {
struct Config {
    std::string name;
    std::uint64_t seed = 0;
    std::vector<int> hidden{};
    int lieAt = 0, lieValue = 0;
};

inline void prepare(Config &cfg) {
    std::mt19937_64 rng(cfg.seed);
    if (cfg.name == "cf1167b") {
        if (cfg.lieAt || cfg.lieValue)
            throw std::runtime_error("cf1167b does not support lies");
        const std::vector<int> numbers{4, 8, 15, 16, 23, 42};
        if (cfg.hidden.empty()) {
            // Spell out the draw order so libraries agree on seeded cases.
            cfg.hidden = numbers;
            for (std::size_t n = numbers.size(); n > 1; --n)
                std::swap(cfg.hidden[n - 1], cfg.hidden[rng() % n]);
        } else if (!std::is_permutation(numbers.begin(), numbers.end(),
                                        cfg.hidden.begin(), cfg.hidden.end())) {
            throw std::runtime_error("cf1167b requires a permutation of 4 8 15 16 23 42");
        }
    } else if (cfg.name == "sphinx") {
        if (cfg.lieAt < 0 || cfg.lieAt > 5 || cfg.lieValue < 0 || cfg.lieValue > 100000 ||
            (cfg.lieAt == 0 && cfg.lieValue != 0))
            throw std::runtime_error("sphinx requires no lie or one round 1..5 and a value 0..100000");
        // Generated instances allow even the question (10,10,10). Explicit
        // instances need only admit the actual sequence of replies.
        if (cfg.hidden.empty())
            for (int i = 0; i < 3; ++i)
                cfg.hidden.push_back(static_cast<int>(rng() % 3334));
        if (cfg.hidden.size() != 3 ||
            std::any_of(cfg.hidden.begin(), cfg.hidden.end(), [](int x) { return x < 0; }))
            throw std::runtime_error("sphinx requires three nonnegative hidden integers");
    } else {
        throw std::runtime_error("unknown protocol (expected cf1167b or sphinx)");
    }
}

struct Machine {
    int queries = 0;
    bool done = false;
    std::string verdict, reason;

    explicit Machine(Config config) : cfg(std::move(config)) {
        try {
            prepare(cfg);
        } catch (const std::runtime_error &e) {
            end("JUDGE_ERROR", e.what());
        }
    }

    std::string accept(const std::string &bytes) {
        if (done) {
            if (verdict != "JUDGE_ERROR")
                end("PROTOCOL_ERROR", sentZero ? "output after cf1167b zero reply" : "output after end");
            return {};
        }
        std::string_view line(bytes);
        if (!line.ends_with('\n'))
            return end("PROTOCOL_ERROR", "unterminated line");
        line.remove_suffix(1);
        if (line.ends_with('\r'))
            line.remove_suffix(1);
        if (line.find_first_of("\r\n") != line.npos)
            return end("PROTOCOL_ERROR", "expected one line");

        // Parse bounded token views. Never ignore trailing tokens, NUL or
        // garbage suffixes, even on an otherwise correct final answer.
        std::array<std::string_view, 7> fields{};
        std::size_t count = 0;
        for (;;) {
            const auto start = line.find_first_not_of(" \t");
            if (start == line.npos)
                break;
            if (count == fields.size()) {
                ++count;
                break;
            }
            line.remove_prefix(start);
            const auto split = line.find_first_of(" \t");
            fields[count++] = line.substr(0, split);
            if (split == line.npos)
                break;
            line.remove_prefix(split);
        }
        const bool lost = cfg.name == "cf1167b";
        if (lost && fields[0] != "!") {
            int i, j;
            if (queries >= 4)
                return zero("cf1167b query limit exceeded");
            if (count != 3 || fields[0] != "?" || !integer(fields[1], i) || !integer(fields[2], j))
                return zero("expected ? i j");
            if (i < 1 || i > 6 || j < 1 || j > 6)
                return zero("cf1167b index outside 1..6");
            ++queries;
            return std::to_string(cfg.hidden[i - 1] * cfg.hidden[j - 1]) + "\n";
        }
        if (!lost && queries < 5) {
            if (count != 3)
                return end("PROTOCOL_ERROR", "expected three sphinx coefficients");
            std::int64_t truth = 0;
            for (int i = 0; i < 3; ++i) {
                int a;
                if (!integer(fields[i], a) || a < 0 || a > 10)
                    return end("PROTOCOL_ERROR", "sphinx coefficient outside 0..10");
                truth += std::int64_t(a) * cfg.hidden[i];
            }
            const bool lie = queries + 1 == cfg.lieAt;
            if (lie && cfg.lieValue == truth)
                return end("JUDGE_ERROR", "sphinx lie equals the true answer");
            if (!lie && truth > 100000)
                return end("JUDGE_ERROR", "sphinx honest response exceeds 100000");
            ++queries;
            return std::to_string(lie ? cfg.lieValue : truth) + "\n";
        }

        const std::size_t offset = lost ? 1 : 0;
        if (count != offset + cfg.hidden.size())
            return end("PROTOCOL_ERROR", "wrong number of final answer fields");
        bool correct = true;
        for (std::size_t i = 0; i < cfg.hidden.size(); ++i) {
            auto word = fields[offset + i];
            if (word.find_first_not_of("0123456789") != word.npos)
                return end("PROTOCOL_ERROR", "expected a nonnegative final answer");
            // The sphinx reply bound does not apply to the contestant's
            // final guess. Compare decimal strings without narrowing it.
            while (word.size() > 1 && word.front() == '0')
                word.remove_prefix(1);
            if (word != std::to_string(cfg.hidden[i]))
                correct = false;
        }
        return correct ? end("AC", "correct final answer") : end("WA", "incorrect final answer");
    }

    void finish() {
        if (!done)
            end("PROTOCOL_ERROR", "end of output before final answer");
    }

  private:
    Config cfg;
    bool sentZero = false;

    static bool integer(std::string_view s, int &n) {
        const auto last = s.data() + s.size();
        const auto result = std::from_chars(s.data(), last, n);
        return result.ec == std::errc{} && result.ptr == last;
    }
    std::string end(const std::string &status, const std::string &message) {
        done = true;
        verdict = status;
        reason = message;
        return {};
    }
    std::string zero(const std::string &message) {
        sentZero = true;
        end("PROTOCOL_ERROR", message);
        return "0\n";
    }
};
} // namespace protocol
