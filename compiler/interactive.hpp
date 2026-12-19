#pragma once
#include "jobs.hpp"
#include "duplex.hpp"
#include "protocol.hpp"
#include <thread>

namespace interactive {
using namespace jobs;
using protocol::Config;
using runner::Duplex;
using runner::Message;

// Launch the current compiler's local judge. Never obtain a command from a recording.
inline string self(const char *path) {
#ifdef _WIN32
    (void)path;
    std::wstring name(32768, L'\0');
    DWORD n = GetModuleFileNameW(nullptr, name.data(), DWORD(name.size()));
    if (!n || n >= name.size()) throw Error("cannot find ezc executable");
    name.resize(n);
    return fs::path(name).string();
#else
    if (fs::exists("/proc/self/exe")) return fs::canonical("/proc/self/exe").string();
    return fs::path(path).has_parent_path() ? fs::canonical(path).string() :
           runner::detail::executable(path).string();
#endif
}
inline Config strategy(const jobs::Config &args) {
    Config c;
    c.name = args.get("--protocol");
    c.seed = args.number("--seed", 1, 0, UINT64_MAX);
    if (args.has("--hidden")) {
        string raw = args.get("--hidden");
        if (raw.empty() || raw.back() == ',') throw Error("invalid hidden values");
        std::istringstream fields(raw);
        string token;
        while (std::getline(fields, token, ',')) {
            int n;
            auto last = token.data() + token.size();
            auto parsed = std::from_chars(token.data(), last, n);
            if (parsed.ec != std::errc{} || parsed.ptr != last || c.hidden.size() >= 6)
                throw Error("invalid hidden values");
            c.hidden.push_back(n);
        }
    }
    if (args.has("--lie-at") != args.has("--lie-value"))
        throw Error("specify both --lie-at and --lie-value");
    c.lieAt = int(args.number("--lie-at", 0, 1, 5));
    c.lieValue = int(args.number("--lie-value", 0, 0, 100000));
    protocol::prepare(c);
    return c;
}

struct Plan {
    Config config;
    uint64_t delay = 0;
    string header() const {
        const auto &c = config;
        string s = "EZDIALOG 1 " + c.name + " " + to_string(c.seed) + " " + to_string(c.lieAt) +
                   " " + to_string(c.lieValue) + " " + to_string(delay);
        for (int x : c.hidden) s += " " + to_string(x);
        return s + "\n";
    }
    void parse(std::istream &in) {
        auto &c = config;
        string magic;
        int version;
        if (!(in >> magic >> version >> c.name >> c.seed >> c.lieAt >> c.lieValue >> delay) ||
            magic != "EZDIALOG" || version != 1 || delay > 60000)
            throw Error("invalid dialogue header");
        c.hidden.resize(c.name == "cf1167b" ? 6 : 3);
        for (int &x : c.hidden)
            if (!(in >> x)) throw Error("missing hidden state");
        protocol::prepare(c);
    }
};

// Counted binary payloads preserve CRLF, non-UTF8 and partial output.
// The display JSON is never used as replay input.
struct Recording {
    Plan plan;
    Duplex wire;
    runner::Limits limits;
    uint64_t idle = 0;
    string verdict;
    static constexpr size_t maxBytes = 4 * 1024 * 1024;

    string encode() const {
        std::ostringstream out;
        out << plan.header() << "SESSION " << verdict << ' ' << wire.status << ' ' << wire.truncated
            << ' ' << idle << ' ' << limits.timeMs << ' ' << limits.memoryBytes << ' ' << limits.outputBytes;
        for (auto *r : {&wire.solution, &wire.judge})
            out << ' ' << r->status << ' ' << r->exitCode << ' ' << r->wallUs << ' ' << r->peakBytes;
        out << ' ' << wire.messages.size() << '\n';
        int turn = 0;
        for (const auto &m : wire.messages) {
            if (!m.fromJudge) ++turn;
            out << (m.fromJudge ? 'J' : 'S') << ' ' << turn << ' ' << m.atUs << ' ' << m.deliveryUs
                << ' ' << m.delivered << ' ' << m.bytes.size() << '\n' << m.bytes << '\n';
        }
        return out.str() + "END\n";
    }
    void decode(const fs::path &file) {
        if (!fs::is_regular_file(file) || fs::file_size(file) > maxBytes)
            throw Error("expected a local dialogue record up to 4 MiB");
        auto raw = read(file);
        std::istringstream in(raw);
        plan.parse(in);
        if (!raw.ends_with("\nEND\n"))
            throw Failure("INCOMPLETE", "replay", "missing end of dialogue record");
        string tag;
        if (!(in >> tag >> verdict >> wire.status >> wire.truncated >> idle >>
              limits.timeMs >> limits.memoryBytes >> limits.outputBytes) || tag != "SESSION")
            throw Error("invalid session metadata");
        for (auto *r : {&wire.solution, &wire.judge})
            if (!(in >> r->status >> r->exitCode >> r->wallUs >> r->peakBytes))
                throw Error("invalid child metadata");
        size_t count;
        if (!(in >> count) || count > 4096) throw Error("invalid message count");
        uint64_t last = 0;
        for (size_t i = 0; i < count; ++i) {
            Message m{};
            size_t turn, n;
            if (!(in >> tag >> turn >> m.atUs >> m.deliveryUs >> m.delivered >> n) ||
                n == 0 || n > raw.size() || in.get() != '\n' || m.atUs < last)
                throw Error("invalid dialogue frame");
            m.fromJudge = tag == "J";
            last = m.atUs;
            m.bytes.resize(n);
            if (!in.read(m.bytes.data(), n) || in.get() != '\n' ||
                m.bytes.find('\n') < n - 1)
                throw Error("invalid dialogue payload");
            wire.messages.push_back(std::move(m));
        }
        if (encode() != raw) throw Error("noncanonical dialogue record");
        if (wire.truncated || wire.status != "OK" || verdict == "INCOMPLETE")
            throw Failure("INCOMPLETE", "replay", "the recorded run did not finish");
        if (wire.judge.exitCode != 0 || wire.judge.status != "OK" ||
            wire.solution.status != (wire.solution.exitCode == 0 ? "OK" : "RE"))
            throw Error("contradictory process status in dialogue record");
        if (verdict == "AC" && std::any_of(wire.messages.begin(), wire.messages.end(),
                                           [](const auto &m) { return !m.delivered; }))
            throw Error("accepted dialogue contains undelivered messages");
        // Validate all replies before starting any program. A supplied file
        // cannot feed arbitrary bytes to a solution.
        protocol::Machine state(plan.config);
        string reply;
        for (const auto &m : wire.messages) {
            if (m.fromJudge) {
                if (reply.empty() || reply != m.bytes)
                    throw Error("recorded reply is inconsistent with strategy");
                reply.clear();
            } else {
                if (!reply.empty())
                    throw Failure("INCOMPLETE", "replay", "overlapping requests cannot be replayed");
                reply = state.accept(m.bytes);
            }
        }
        state.finish();
        if (!reply.empty()) throw Failure("INCOMPLETE", "replay", "missing recorded reply");
        if (verdict != (wire.solution.exitCode && state.verdict != "JUDGE_ERROR" ? "RE" : state.verdict))
            throw Error("inconsistent recorded verdict");
    }
};

// The protocol process owns neither user paths nor an executable command.
inline int child(const string &file) {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    Plan plan;
    std::ifstream in(file, std::ios::binary);
    plan.parse(in);
    in >> std::ws;
    Recording saved;
    const bool replay = !in.eof();
    if (replay) saved.decode(file);
    size_t next = 0;
    protocol::Machine state(plan.config);
    string line;
    while ((replay || !state.done) && std::getline(std::cin, line)) {
        if (!std::cin.eof()) line += '\n';
        string reply;
        if (replay) {
            auto &messages = saved.wire.messages;
            if (next == messages.size() || messages[next++].bytes != line) break;
            if (next < messages.size() && messages[next].fromJudge) reply = messages[next++].bytes;
        } else
            reply = state.accept(line);
        if (!reply.empty()) {
            if (plan.delay) std::this_thread::sleep_for(std::chrono::milliseconds(plan.delay));
            if (!(std::cout << reply << std::flush)) return 3;
        }
        if (replay && next == saved.wire.messages.size()) break;
    }
    return 0;
}

// Independently audit the wire order. A syntactically correct transcript
// cannot excuse a burst, a missing answer, or traffic after the final line.
struct Outcome {
    string verdict, reason;
    int queries = 0;
    int turn = 0;
    string expected, actual;

    void compare(const Recording &saved, const Duplex &current) {
        size_t n = 0;
        int round = 0;
        const bool complete = current.status == "OK" && current.solution.status == "OK" &&
                              current.judge.status == "OK" && !current.truncated;
        auto &original = saved.wire.messages;
        for (const auto &m : current.messages) {
            if (m.fromJudge) continue;
            ++round;
            while (n < original.size() && original[n].fromJudge) ++n;
            if (n == original.size() || m.bytes != original[n].bytes) {
                // A forced stop mid-line is not evidence of a different complete message.
                if (!complete && !m.bytes.ends_with('\n')) return;
                turn = round;
                if (n < original.size()) expected = original[n].bytes;
                actual = m.bytes;
                break;
            }
            ++n;
        }
        while (n < original.size() && original[n].fromJudge) ++n;
        if (!turn && n < original.size() && complete) {
            turn = round + 1;
            expected = original[n].bytes;
        }
        if (turn && current.status != "CANCELLED") {
            verdict = "MISMATCH";
            reason = "first different solution line at turn " + to_string(turn);
        }
    }
    void inspect(const Config &config, const Duplex &d) {
        protocol::Machine machine(config);
        string pending;
        for (const auto &m : d.messages) {
            if (m.fromJudge) {
                if (pending.empty() || m.bytes != pending) {
                    verdict = "JUDGE_ERROR";
                    reason = "unexpected judge response";
                    break;
                }
                pending.clear();
            } else {
                if (!pending.empty()) {
                    verdict = "PROTOCOL_ERROR";
                    reason = "output before judge reply";
                    break;
                }
                pending = machine.accept(m.bytes);
                queries = machine.queries;
            }
        }
        machine.finish();
        if (d.status != "OK") {
            verdict = d.status;
            reason = d.reason + " (" + d.status + ")";
        } else if (d.truncated) {
            verdict = "INCOMPLETE";
            reason = "message limit exceeded";
        } else if (d.judge.exitCode != 0 || machine.verdict == "JUDGE_ERROR") {
            verdict = "JUDGE_ERROR";
            reason = machine.verdict == "JUDGE_ERROR" ? machine.reason : "judge process failed";
        } else if (verdict.empty()) {
            verdict = machine.verdict;
            reason = machine.reason;
            if (verdict == "AC" && (!pending.empty() ||
                std::any_of(d.messages.begin(), d.messages.end(), [](const auto &m) { return !m.delivered; }))) {
                verdict = "INCOMPLETE";
                reason = "incomplete delivery";
            } else if (d.solution.exitCode != 0) {
                verdict = "RE";
                reason = "solution process failed";
            }
        }
    }
};
inline string childJson(const runner::Result &r) {
    return "{\"status\":" + quote(r.status) + ",\"exit\":" + to_string(r.exitCode) +
           ",\"wall_us\":" + to_string(r.wallUs) + ",\"peak_bytes\":" + to_string(r.peakBytes) + "}";
}
inline string json(const Plan &p, const Duplex &d, const Outcome &o) {
    const auto &c = p.config;
    string hidden;
    for (int x : c.hidden) hidden += (hidden.empty() ? "" : ",") + to_string(x);
    string messages;
    int turn = 0;
    for (const auto &m : d.messages) {
        if (!m.fromJudge) ++turn;
        if (!messages.empty()) messages += ',';
        messages += "{\"turn\":" + to_string(turn) +
                    ",\"from\":" + quote(m.fromJudge ? "judge" : "solution") +
                    ",\"text\":" + quote(m.bytes) + ",\"bytes\":" + to_string(m.bytes.size()) +
                    ",\"at_us\":" + to_string(m.atUs) + ",\"delivery_us\":" + to_string(m.deliveryUs) +
                    ",\"delivered\":" + (m.delivered ? "true}" : "false}");
    }
    return ",\"interaction\":{\"version\":1,\"protocol\":" + quote(c.name) +
           ",\"limit\":" + (c.name == "cf1167b" ? "4" : "5") + ",\"queries\":" + to_string(o.queries) +
           ",\"reason\":" + quote(o.reason) + ",\"seed\":" + to_string(c.seed) +
           ",\"hidden\":[" + hidden + "],\"lie_at\":" + to_string(c.lieAt) +
           ",\"lie_value\":" + to_string(c.lieValue) + ",\"delay_ms\":" + to_string(p.delay) +
           ",\"turn\":" + to_string(o.turn) + ",\"expected\":" + quote(o.expected) +
           ",\"actual\":" + quote(o.actual) + ",\"solution\":" + childJson(d.solution) +
           ",\"judge_stderr\":" + quote(d.judge.err) + ",\"judge\":" + childJson(d.judge) + ",\"truncated\":" + (d.truncated ? "true" : "false") +
           ",\"messages\":[" + messages + "]}";
}

inline void run(const jobs::Config &args, Builds &builds, Report &report, const string &exe) {
    const auto idle = args.number("--idle-ms", 1000, 1, 60000);
    Recording saved;
    const bool replay = args.has("--replay");
    if (replay) {
        for (auto k : {"--protocol", "--seed", "--hidden", "--delay-ms", "--lie-at", "--lie-value",
                       "--record", "--sweep"})
            if (args.has(k)) throw Error(string("--replay conflicts with ") + k);
        saved.decode(args.get("--replay"));
    }
    if (args.has("--record") && (args.has("--sweep") || fs::exists(args.get("--record"))))
        throw Error("--record requires a new path and a single run");
    Plan p = replay ? saved.plan : Plan{strategy(args), args.number("--delay-ms", 0, 0, 60000)};
    const bool sweep = args.has("--sweep");
    if (sweep && (args.has("--hidden") || args.has("--lie-at")))
        throw Error("--sweep defines its own hidden states and lies");
    auto &bot = builds.build(args.source, "candidate");
    report.limits = args.limits(bot.spec ? &*bot.spec : nullptr);
    auto file = builds.work.dir / "judge.plan";
    auto trial = [&]() {
        write(file, replay ? saved.encode() : p.header());
        auto d = runner::duplex({bot.exe.string()}, {exe, "--ez-interactor", file.string()},
                                report.limits, idle);
        Outcome outcome;
        outcome.inspect(p.config, d);
        if (replay) outcome.compare(saved, d);
        if (args.has("--record")) {
            auto data = Recording{p, d, report.limits, idle, outcome.verdict}.encode();
            if (data.size() > Recording::maxBytes) throw Error("dialogue record exceeds 4 MiB");
            auto tmp = builds.work.dir / "finished.record";
            write(tmp, data);
            fs::copy_file(tmp, args.get("--record"));
        }
        ++report.cases;
        report.verdict = outcome.verdict;
        report.message = outcome.reason;
        report.peak = std::max({report.peak, d.solution.peakBytes, d.judge.peakBytes});
        report.extra = json(p, d, outcome);
        report.result = std::move(d.solution);
        if (outcome.verdict == "JUDGE_ERROR") report.role = "judge";
        return outcome.verdict == "AC";
    };
    auto &c = p.config;
    if (!sweep) {
        trial();
    } else if (c.name == "cf1167b") {
        std::sort(c.hidden.begin(), c.hidden.end());
        do {
            if (!trial()) return;
        } while (std::next_permutation(c.hidden.begin(), c.hidden.end()));
    } else {
        for (int i = 0; i < 64; ++i) {
            c.hidden = {i / 16, (i / 4) % 4, i % 4};
            for (int lie = 0; lie <= 5; ++lie) {
                c.lieAt = lie;
                c.lieValue = lie ? 100000 : 0;
                if (!trial()) return;
            }
        }
    }
}
} // namespace interactive
