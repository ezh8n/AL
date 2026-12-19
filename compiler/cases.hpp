#pragma once
#include "jobs.hpp"

namespace jobs {
struct Trial {
    runner::Result actual{}, reference{}, checker{};
    string verdict, property;
    bool same(const Trial &t) const {
        return verdict == t.verdict && property == t.property;
    }
};
struct Reduction {
    string input;
    Trial final;
    size_t calls = 0;
    string reason = "not requested";
    vector<string> history, checks;
    Reduction(const string &original, const Trial &first) : input(original), final(first) {}
};

inline string processJson(const runner::Result &r) {
    return "{\"status\":" + quote(r.status) + ",\"exit_code\":" + to_string(r.exitCode) +
           ",\"wall_us\":" + to_string(r.wallUs) + ",\"peak_bytes\":" + to_string(r.peakBytes) + "}";
}

inline string trialJson(const Trial &t) {
    return "{\"verdict\":" + quote(t.verdict) + ",\"property\":" + quote(t.property) +
           ",\"candidate\":" + processJson(t.actual) + ",\"oracle\":" + processJson(t.reference) +
           ",\"checker\":" + processJson(t.checker) + "}";
}

inline void saveOutput(const fs::path &dir, const Trial &t) {
    write(dir / "expected.txt", t.reference.out);
    write(dir / "actual.txt", t.actual.out);
    write(dir / "stderr.txt", t.actual.err);
    write(dir / "oracle.err", t.reference.err);
    write(dir / "checker.txt", t.checker.out);
    write(dir / "checker.err", t.checker.err);
}

inline string mode(const Config &cfg) {
    return string(cfg.has("--checker") ? "checker"
                  : cfg.has("--exact") ? "exact"
                                       : "tokens") +
           (cfg.has("--against")    ? "+oracle"
            : cfg.has("--expected") ? "+fixed"
                                    : "");
}

// A small, data-only index. None of the command strings in meta.json are
// parsed as options or used to start a process during replay.
struct Record {
    fs::path path;
    string shape, style, original, reduced;
    explicit Record(const Config &cfg) : path(cfg.get("--case")) {
        std::istringstream idx(read(path / "index.txt"));
        string magic, extra;
        if (!(idx >> magic >> style >> shape) || magic != "ALCASE-1" || (idx >> extra))
            throw Error("invalid or incomplete case index");
        if (shape == "-")
            shape.clear();
        if (style != mode(cfg))
            throw Error("replay requires original comparison mode " + style);
        original = read(path / "original.in");
        reduced = read(path / "reduced.in");
    }
};

inline void saveFailure(const Config &cfg, const Builds &b, Report &report, const string &schema,
                        const string &original, const Trial &first, const Reduction &red, size_t budget) {
    fs::path dir;
    if (cfg.has("--out")) {
        dir = cfg.get("--out");
        if (!fs::create_directories(dir))
            throw Error("case directory already exists");
    } else {
        fs::create_directories("counterexample");
        dir = uniqueDir("counterexample");
    }
    write(dir / "original.in", original);
    write(dir / "reduced.in", red.input);
    fs::create_directory(dir / "original");
    saveOutput(dir / "original", first);
    saveOutput(dir, red.final);
    if (!schema.empty())
        write(dir / "schema.al", schema);

    string sources = "[";
    size_t id = 0;
    for (const auto &[path, p] : b.cache) {
        if (id)
            sources += ',';
        string snapshot = "program-" + to_string(++id) + path.extension().string();
        if (!p.prebuilt)
            write(dir / snapshot, p.source);
        vector<string> headers;
        for (const auto &h : p.headers)
            headers.push_back(interop::detail::utf8(h));
        auto submission = "submission-" + to_string(id) + ".cpp";
        if (!p.submission.empty())
            write(dir / submission, p.submission);
        sources += "{\"path\":" + quote(path.string()) + ",\"headers\":" + list(headers) +
                   ",\"submission\":" + (p.submission.empty() ? "null" : quote(submission)) +
                   ",\"source\":" + (p.prebuilt ? "null" : quote(snapshot)) +
                   ",\"command\":" + list(p.command) + "}";
    }
    report.extra += ",\"directory\":" + quote(dir.string()) + ",\"shrink_calls\":" + to_string(red.calls) +
                    ",\"budget\":" + to_string(budget) + ",\"stop\":" + quote(red.reason) +
                    ",\"reduced\":" + quote(red.input) + ",\"final\":" + trialJson(red.final);
    report.message += "\nsaved " + dir.string();
    string meta = report.json();
    meta.pop_back();
    meta += ",\"format\":1,\"problem_spec\":1,\"mode\":" + quote(mode(cfg)) +
            ",\"profile\":" + quote(cfg.has("--debug") ? "debug" : "release") +
            ",\"arguments\":" + list(cfg.argv) + ",\"programs\":" + sources +
            "],\"original\":" + trialJson(first) + ",\"history\":" + list(red.history) +
            ",\"checks\":" + list(red.checks) + "}\n";
    write(dir / "meta.json", meta);
    // Last write commits the record. A partial directory is not replayable.
    write(dir / "index.txt", "ALCASE-1 " + mode(cfg) + " " + cfg.get("--shrink", "-") + "\n");
}
} // namespace jobs
