#include "../compiler/protocol.hpp"
#include <climits>
#include <iostream>
#include <set>

using protocol::Config;
using protocol::Machine;

static void require(bool ok, int line) {
    if (!ok)
        throw std::runtime_error("protocol check failed at line " + std::to_string(line));
}
#define CHECK(expr) require((expr), __LINE__)

static void ended(Machine &m, int count, const std::string &status) {
    CHECK(m.done && m.queries == count && m.verdict == status && !m.reason.empty());
    const auto previous = m.reason;
    m.finish();
    CHECK(m.done && m.queries == count && m.verdict == status && m.reason == previous);
}

static void invalid(Config cfg) {
    try {
        protocol::prepare(cfg);
    } catch (const std::runtime_error &) {
        Machine bad(cfg);
        ended(bad, 0, "JUDGE_ERROR");
        CHECK(bad.accept("1 2 3\n").empty());
        ended(bad, 0, "JUDGE_ERROR");
        return;
    }
    CHECK(false);
}

static void settings() {
    Config a{"cf1167b", 42}, b{"sphinx", 42};
    protocol::prepare(a);
    protocol::prepare(b);
    CHECK(a.hidden == std::vector<int>({16, 8, 42, 15, 23, 4}));
    CHECK(b.hidden == std::vector<int>({536, 1694, 702}));
    for (int seed = 0; seed < 100; ++seed) {
        Config random{"sphinx", std::uint64_t(seed)};
        protocol::prepare(random);
        CHECK(random.hidden.size() == 3);
        for (int leg : random.hidden)
            CHECK(0 <= leg && leg <= 3333);
        const auto old = random.hidden;
        ++random.seed;
        protocol::prepare(random);
        CHECK(random.hidden == old);
    }
    invalid({"unused"});
    invalid({"cf1167b", 0, {4, 8, 15, 16, 23}});
    invalid({"cf1167b", 0, {4, 8, 15, 16, 23, 42, 99}});
    invalid({"cf1167b", 0, {4, 8, 15, 16, 23, 23}});
    invalid({"cf1167b", 0, {}, 1});
    invalid({"sphinx", 0, {0, 0}});
    invalid({"sphinx", 0, {0, 1, -1}});
    invalid({"sphinx", 0, {}, -1});
    invalid({"sphinx", 0, {}, 6});
    invalid({"sphinx", 0, {}, 0, 1});
    invalid({"sphinx", 0, {}, 1, -1});
    invalid({"sphinx", 0, {}, 5, 100001});
}

static void lost() {
    Config cfg{"cf1167b", 0, {4, 8, 15, 16, 23, 42}};
    auto &a = cfg.hidden;
    std::set<std::array<int, 4>> signatures;
    do {
        Machine m(cfg);
        std::array<int, 4> signature{};
        for (int i = 0; i < 4; ++i) {
            auto query = "? " + std::to_string(i + 1) + " " + std::to_string(i + 2) + "\n";
            signature[i] = a[i] * a[i + 1];
            CHECK(m.accept(query) == std::to_string(signature[i]) + "\n");
            CHECK(!m.done && m.verdict.empty() && m.queries == i + 1);
        }
        CHECK(signatures.insert(signature).second);
        std::string answer = "!";
        for (int x : a)
            answer += " " + std::to_string(x);
        CHECK(m.accept(answer + "\r\n").empty());
        ended(m, 4, "AC");
    } while (std::next_permutation(a.begin(), a.end()));
    CHECK(signatures.size() == 720);

    Machine limit(cfg);
    for (int i = 0; i < 4; ++i)
        CHECK(limit.accept("? 6 6\r\n") == "1764\n");
    CHECK(limit.accept("? 1 1\n") == "0\n");
    ended(limit, 4, "PROTOCOL_ERROR");
    const auto message = limit.reason;
    CHECK(limit.accept("! 4 8 15 16 23 42\n").empty());
    ended(limit, 4, "PROTOCOL_ERROR");
    CHECK(limit.reason != message && limit.reason.find("zero") != std::string::npos);
    for (auto question : {"? 0 2\n", "? 1 7\n", "? 4\n", "? 2 3.0\n", "? 1 2 x\n",
                          "? 99999999999999999999 2\n", "? -1 2\n", "? 3 4 5 6 7 8 9\n"}) {
        Machine m(cfg);
        CHECK(m.accept(question) == "0\n");
        ended(m, 0, "PROTOCOL_ERROR");
    }
    Machine early(cfg);
    CHECK(early.accept("! 4 8 15 16 23 42\n").empty());
    ended(early, 0, "AC");
    CHECK(early.accept("? 1 1\n").empty());
    ended(early, 0, "PROTOCOL_ERROR");
    Machine wrong(cfg);
    CHECK(wrong.accept("! 8 4 15 16 23 42\n").empty());
    ended(wrong, 0, "WA");
    Machine eof(cfg);
    CHECK(eof.accept("? 1 1\n") == "16\n");
    eof.finish();
    ended(eof, 1, "PROTOCOL_ERROR");
    for (auto bad : {"! 4 8 15 16 23 42 1\n", "! 4 8 15 16 23\n", "! 4 8 15 16 23 42",
                     "! 4 8 15 16 23 42\n\n", "! 4 8 15 16 23 42\r\r\n"}) {
        Machine m(cfg);
        CHECK(m.accept(bad).empty());
        ended(m, 0, "PROTOCOL_ERROR");
    }
}

static void sphinx() {
    int runs = 0;
    for (int x = 0; x < 4; ++x)
        for (int y = 0; y < 4; ++y)
            for (int z = 0; z < 4; ++z)
                for (int lie = 0; lie <= 5; ++lie) {
                    Machine m({"sphinx", 0, {x, y, z}, lie, lie ? 100000 : 0});
                    const int truth[] = {x, y, z, x + y + z, x + 2 * y + 3 * z};
                    const char *q[] = {"1 0 0\n", "0 1 0\n", "0 0 1\n", "1 1 1\n", "1 2 3\n"};
                    for (int i = 0; i < 5; ++i) {
                        const int expected = lie == i + 1 ? 100000 : truth[i];
                        CHECK(m.accept(q[i]) == std::to_string(expected) + "\n");
                        CHECK(!m.done && m.queries == i + 1);
                    }
                    CHECK(m.accept(std::to_string(x) + " " + std::to_string(y) + " " +
                                   std::to_string(z) + "\r\n").empty());
                    ended(m, 5, "AC");
                    ++runs;
                }
    CHECK(runs == 384);

    Config cfg{"sphinx", 0, {0, 42, 2024}, 1, 2023};
    Machine sample(cfg);
    CHECK(sample.accept("4 4 4\n") == "2023\n");
    CHECK(sample.accept("1 0 0\n") == "0\n");
    CHECK(sample.accept("0 1 0\n") == "42\n");
    CHECK(sample.accept("0 0 1\n") == "2024\n");
    CHECK(sample.accept("0 0 0\r\n") == "0\n");
    for (auto guess : {"-1 42 2024\n", "! 0 42 2024\n", "0 42\n", "0 42 2024 junk\n"}) {
        auto m = sample;
        CHECK(m.accept(guess).empty());
        ended(m, 5, "PROTOCOL_ERROR");
    }
    auto wrong = sample;
    CHECK(wrong.accept("0 42 999999999999999999999\n").empty());
    ended(wrong, 5, "WA");
    auto eof = sample;
    eof.finish();
    ended(eof, 5, "PROTOCOL_ERROR");
    CHECK(sample.accept("0 42 2024\n").empty());
    ended(sample, 5, "AC");
    CHECK(sample.accept("0 0 0\n").empty());
    ended(sample, 5, "PROTOCOL_ERROR");

    for (auto bad : {"", "\n", "0 1 2", "? 0 1 2\n", "1 2\n", "0 0 0 1\n", "-1 0 0\n",
                     "0 0 11\n", "1a 0 0\n", "0 0 0\r0\n", "0 0 0\n1 2 3\n"}) {
        Machine m(cfg);
        CHECK(m.accept(bad).empty());
        ended(m, 0, "PROTOCOL_ERROR");
    }
    Machine nul(cfg);
    CHECK(nul.accept(std::string("1 2 3\0\n", 7)).empty());
    ended(nul, 0, "PROTOCOL_ERROR");
    Machine same({"sphinx", 0, {1, 2, 3}, 2, 6});
    CHECK(same.accept("0 0 1\n") == "3\n");
    CHECK(same.accept("1 1 1\n").empty());
    ended(same, 1, "JUDGE_ERROR");
    Machine large({"sphinx", 0, {INT_MAX, INT_MAX, INT_MAX}});
    CHECK(large.accept("10 10 10\n").empty());
    ended(large, 0, "JUDGE_ERROR");
    Machine edge({"sphinx", 0, {10000, 1, 0}, 2, 0});
    CHECK(edge.accept("10 0 0\n") == "100000\n");
    CHECK(edge.accept("10 1 0\n") == "0\n");
    edge.finish();
    ended(edge, 2, "PROTOCOL_ERROR");
}

int main() {
    settings();
    lost();
    sphinx();
    std::cout << "PASS: protocol states, 720 distinct CF signatures, 384 sphinx strategies, invalid records\n";
}
