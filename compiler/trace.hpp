#pragma once
#include <charconv>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <string>
#include <string_view>
#include <tuple>
#include <vector>

namespace backend {
// Only emitted for the trace profile, after ez_contract::summary.
inline std::string tracePrelude() {
    return R"EZTRACE(
#include <charconv>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string_view>
namespace ez_trace {
inline std::ofstream out;
inline unsigned count = 0, limit = 0;
inline bool truncated = false, finished = false;
inline void close_log() {
    ez_contract::summary(out);
    out << (finished ? "F\n" : "X\n");
    out.close();
    if (!out) std::cerr << "ez trace write failed\n";
}
inline void start(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: instrumented TRACE_FILE LIMIT\n";
        std::exit(2);
    }
    std::string_view s(argv[2]);
    auto end = s.data() + s.size();
    auto parsed = std::from_chars(s.data(), end, limit);
    if (parsed.ec != std::errc{} || parsed.ptr != end || limit > 100000) {
        std::cerr << "invalid trace limit\n";
        std::exit(2);
    }
    out.open(argv[1], std::ios::binary | std::ios::out);
    if (!out || std::atexit(close_log) != 0) {
        std::cerr << "cannot start ez trace\n";
        std::exit(2);
    }
    out << "EZTRACE 1\n" << std::flush;
}
inline bool enabled() {
    if (count < limit) return true;
    if (!truncated) {
        truncated = true;
        out << "L\n" << std::flush;
    }
    return false;
}
inline void event(bool observe, const char* name, int line, int column,
                  std::int64_t key, std::int64_t value) {
    // A nested call in a key or value expression can consume the last slot.
    if (!enabled()) return;
    ++count;
    out << (observe ? "O " : "T ") << name << ' ' << line << ' ' << column << ' '
        << key << ' ' << value << '\n' << std::flush;
}
inline void finish() { finished = true; }
} // namespace ez_trace
)EZTRACE";
}
} // namespace backend

namespace tracing {
using std::string;
using std::string_view;
using std::to_string;

inline bool identifier(string_view s) {
    auto letter = [](char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '_'; };
    if (s.empty() || s.size() > 64 || !letter(s.front()))
        return false;
    for (char c : s)
        if (!letter(c) && !(c >= '0' && c <= '9'))
            return false;
    return true;
}

template <typename T> inline bool number(string_view s, T &value) {
    const auto end = s.data() + s.size();
    auto r = std::from_chars(s.data(), end, value);
    return r.ec == std::errc{} && r.ptr == end && to_string(value) == s;
}

// Never splice raw child records into JSON. Each complete LF-terminated record
// is checked before it can affect the prefix, sequence numbers or prior values.
class Log {
    using I = std::int64_t;
    using Fields = std::vector<string_view>;
    std::map<std::tuple<bool, string, I>, I> last;
    std::set<string> contracts;
    string events, summaries, evidenceKinds;
    std::uint64_t limit, count = 0;
    bool header = false, truncated = false, ended = false, normal = false;

    bool event(const Fields &f) {
        std::uint32_t line, col;
        I key, value;
        if (f.size() != 6 || !identifier(f[1]) || !number(f[2], line) || !line ||
            !number(f[3], col) || !col || !number(f[4], key) || !number(f[5], value) ||
            count >= limit || !contracts.empty())
            return false;
        const bool observe = f[0] == "O";
        const string name(f[1]);
        auto [it, first] = last.try_emplace(std::make_tuple(observe, name, observe ? 0 : key), value);
        if (count)
            events += ',';
        events += "{\"seq\":" + to_string(count++) + ",\"kind\":\"" + (observe ? "observe" : "track") +
                  "\",\"line\":" + to_string(line) + ",\"column\":" + to_string(col) +
                  ",\"object\":\"" + name + "\",\"key\":" + to_string(key) +
                  ",\"before\":" + (first ? "null" : to_string(it->second)) +
                  ",\"after\":" + to_string(value) + "}";
        it->second = value;
        return true;
    }
    bool contract(const Fields &f) {
        std::uint32_t line, col;
        std::uint64_t checks;
        if (f.size() < 9 || f.size() > 17 || !identifier(f[1]) || !identifier(f[2]) ||
            !number(f[3], line) || !line || !number(f[4], col) || !col || !number(f[8], checks) ||
            contracts.size() >= 4096 || (f[5] != "proven" && f[5] != "unknown") ||
            (f[6] != "runtime" && f[6] != "finite") ||
            (f[7] != "passed" && f[7] != "failed" && f[7] != "not_run") ||
            (f[7] == "not_run") != (checks == 0) || (f[7] == "not_run" && f.size() != 9))
            return false;
        string values;
        for (std::size_t i = 9; i < f.size(); ++i) {
            I x;
            if (!number(f[i], x))
                return false;
            if (i != 9)
                values += ',';
            values += to_string(x);
        }
        if (!contracts.emplace(f[1]).second)
            return false;
        if (!evidenceKinds.empty()) evidenceKinds+=",";
        evidenceKinds+="\""+string(f[1])+"\":\""+(checks==0?"UNKNOWN":f[6]=="finite"?"TEST_EVIDENCE":"RUNTIME_VALIDATION")+"\"";
        if (!summaries.empty())
            summaries += ',';
        summaries += "{\"id\":\"" + string(f[1]) + "\",\"kind\":\"" + string(f[2]) +
                     "\",\"line\":" + to_string(line) + ",\"column\":" + to_string(col) +
                     ",\"static_status\":\"" + string(f[5]) + "\",\"evidence\":\"" + string(f[6]) +
                     "\",\"status\":\"" + string(f[7]) + "\",\"checks\":" + to_string(checks) +
                     ",\"values\":[" + values + "]}";
        return true;
    }
    bool record(string_view line) {
        if (!header) {
            header = line == "EZTRACE 1";
            return header;
        }
        if (ended)
            return false;
        if (line == "F" || line == "X") {
            ended = true;
            normal = line == "F";
            return true;
        }
        if (line == "L") {
            if (truncated || count != limit || !contracts.empty())
                return false;
            truncated = true;
            return true;
        }
        Fields fields;
        for (;;) {
            auto n = line.find(' ');
            auto token = line.substr(0, n);
            if (token.empty() || fields.size() >= 17)
                return false;
            fields.push_back(token);
            if (n == string_view::npos)
                break;
            line.remove_prefix(n + 1);
        }
        if (fields[0] == "C")
            return contract(fields);
        return (fields[0] == "T" || fields[0] == "O") && event(fields);
    }

  public:
    explicit Log(std::uint64_t cap) : limit(cap) {}

    bool read(const std::filesystem::path &path) {
        std::error_code ec;
        if (!std::filesystem::is_regular_file(path, ec))
            return false;
        std::ifstream in(path, std::ios::binary);
        char buffer[4097];
        while (in.getline(buffer, sizeof buffer)) {
            // gcount includes the newline except at a torn final record.
            if (in.eof() || !record({buffer, static_cast<std::size_t>(in.gcount() - 1)}))
                return false;
        }
        return in.eof() && !in.bad() && ended && normal;
    }

    string json(const string &quotedRunId, bool success) const {
        return "{\"version\":1,\"run_id\":" + quotedRunId + ",\"events\":[" + events +
               "],\"truncated\":" + (truncated ? "true" : "false") +
               ",\"complete\":" + (success && !truncated ? "true" : "false") +
               ",\"limit\":" + to_string(limit) + ",\"contracts\":[" + summaries + "],\"evidence_kinds\":{" + evidenceKinds + "}}";
    }
};
} // namespace tracing
