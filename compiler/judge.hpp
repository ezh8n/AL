#pragma once
#include "cases.hpp"
#include "shrink.hpp"
#include "generate.hpp"
#include "interactive.hpp"

namespace jobs {
// One invocation owns its build cache and its generation stream. Tool failures
// never enter the set of candidate counterexamples.
struct Judge {
    const Config &cfg;
    Builds &builds;
    Report &report;
    Program &candidate;
    Program *oracle = nullptr, *checker = nullptr;
    std::optional<problem::ProblemSpec> external;
    const problem::ProblemSpec *spec = nullptr;
    string schemaText, expected;
    uint64_t seed;
    size_t trials, budget;
    string shape;
    Judge(const Config &c, Builds &b, Report &r)
        : cfg(c), builds(b), report(r), candidate(b.build(c.source, "candidate")),
          seed(c.number("--seed", 1, 0, UINT64_MAX)), trials(c.number("--trials", 100, 1, SIZE_MAX - 1)) {
        budget = cfg.number("--budget", 200, 0, SIZE_MAX);
        shape = cfg.get("--shrink");
        if (cfg.has("--against"))
            oracle = &builds.build(cfg.get("--against"), "oracle");
        if (cfg.has("--checker"))
            checker = &builds.build(cfg.get("--checker"), "checker");
        if (cfg.has("--expected"))
            expected = read(cfg.get("--expected"));
        if (cfg.has("--schema")) {
            schemaText = read(cfg.get("--schema"));
            driver::Translation schema(schemaText, fs::canonical(cfg.get("--schema")), false, false);
            schemaText = std::move(schema.source.ez);
            external = std::move(schema.program.spec);
            if (!external)
                throw Error("--schema requires a problem block");
            spec = &*external;
        } else if (candidate.spec) {
            spec = &*candidate.spec;
            schemaText = candidate.schemaSource.empty() ? candidate.source : candidate.schemaSource;
        }
        if ((cfg.cmd == "stress" || !shape.empty()) && !spec)
            throw Error("generation and shrinking require a problem block or --schema");
        report.limits = cfg.limits(candidate.spec ? &*candidate.spec : spec);
        report.extra =
            ",\"compiler\":" + quote(builds.compilerVersion) + ",\"seed\":" + to_string(seed) +
            ",\"generator\":\"splitmix64-v1\",\"boundary\":" + (cfg.has("--boundary") ? "true" : "false");
    }

    vector<string> sharedHeaders() const {
        vector<string> shared;
        if (oracle)
            for (const auto &h : candidate.headers)
                for (const auto &other : oracle->headers)
                    if (fs::equivalent(h, other)) {
                        shared.push_back(interop::detail::utf8(h));
                        break;
                    }
        return shared;
    }

    void validate(const string &input) const {
        auto check = [&](const problem::ProblemSpec &s, const string &role) {
            std::istringstream stream(input);
            std::ostringstream unused;
            try {
                problem::validate(s, stream, unused, 1, false);
            } catch (const Error &e) {
                throw Failure("TOOL_ERROR", role, e.what());
            }
        };
        if (!shape.empty()) {
            try {
                shrink::validate(*spec, shape, input);
            } catch (const Error &e) {
                throw Failure("TOOL_ERROR", "structure", e.what());
            }
        } else if (spec)
            check(*spec, "schema");
        if (external && candidate.spec)
            check(*candidate.spec, "candidate schema");
        if (oracle && oracle->spec)
            check(*oracle->spec, "oracle schema");
    }

    runner::Result run(const vector<string> &args, const string &input, const string &role) {
        auto r = runner::run(args, input, report.limits, builds.work.dir);
        report.peak = std::max(report.peak, r.peakBytes);
        if (r.status == "CANCELLED")
            throw Failure("CANCELLED", role, "cancelled");
        if (r.status == "TOOL_ERROR")
            throw Failure("TOOL_ERROR", role, r.err);
        return r;
    }

    void custom(const string &input, Trial &t) {
        // Each file carries raw bytes including NULs. The checker does not share
        // stdin with the candidate and receives no stale answer from a prior run.
        auto path = [&](const string &name, const string &bytes) {
            auto p = builds.work.dir / name;
            write(p, bytes);
            return p.string();
        };
        vector<string> args = {checker->exe.string(), path("input.in", input),
                               path("actual.txt", t.actual.out)};
        if (oracle || cfg.has("--expected"))
            args.push_back(path("expected.txt", t.reference.out));
        t.checker = run(args, "", "checker");
        auto &r = t.checker;
        if (r.status == "OK")
            t.verdict = "AC";
        else if (r.status == "RE" && r.exitCode == 1)
            t.verdict = "WA";
        else
            throw Failure("TOOL_ERROR", "checker",
                          r.status + " (" + to_string(r.exitCode) + "): " + r.err + r.out);
        t.property = r.out.substr(0, r.out.find_first_of("\r\n"));
        if (t.property.empty())
            t.property = "checker";
    }

    Trial judge(const string &input) {
        validate(input);
        Trial t;
        if (oracle) {
            t.reference = run({oracle->exe.string()}, input, "oracle");
            if (t.reference.status != "OK")
                throw Failure("TOOL_ERROR", "oracle", t.reference.status + ": " + t.reference.err);
        } else
            t.reference.out = expected;
        t.actual = run({candidate.exe.string()}, input, "candidate");
        if (t.actual.status != "OK") {
            t.verdict = t.actual.status;
            return t;
        }
        if (checker) {
            custom(input, t);
            return t;
        }
        bool exact = cfg.has("--exact");
        t.property = exact ? "bytes" : "tokens";
        t.verdict = (exact ? t.actual.out == t.reference.out : tokensEqual(t.actual.out, t.reference.out))
                        ? "AC"
                        : "WA";
        return t;
    }

    Reduction reduce(const string &input, const Trial &t) {
        Reduction red(input, t);
        if (shape.empty())
            return red;
        if (t.verdict != "WA") {
            red.reason = "only deterministic WA is reduced";
            return red;
        }
        if (!budget) {
            red.reason = "budget";
            return red;
        }
        auto reproduce = [&](const string &bytes) {
            ++red.calls;
            auto result = judge(bytes);
            red.checks.push_back(result.verdict + " " + result.property.substr(0, 160));
            return result;
        };
        if (!t.same(reproduce(input))) {
            red.reason = "unstable original";
            return red;
        }
        // Reserve at most two trial evaluations per proposal. Never accept a
        // change until both runs agree with the original failure signature.
        auto limit = (budget - red.calls) / 2;
        auto reduced = shrink::reduce(*spec, shape, input, limit, [&](const string &bytes) {
            if (runner::cancelled())
                throw Failure("CANCELLED", "shrink", "cancelled");
            try {
                validate(bytes);
            } catch (const Failure &e) {
                red.checks.push_back("rejected by " + e.role);
                return false;
            }
            auto first = reproduce(bytes);
            if (!t.same(first))
                return false;
            auto second = reproduce(bytes);
            if (!t.same(second))
                return false;
            red.final = std::move(second);
            return true;
        });
        red.input = std::move(reduced.input);
        red.history = std::move(reduced.history);
        red.reason = reduced.calls == limit ? "budget" : "no more accepted changes";
        return red;
    }

    void replay() {
        Record record(cfg);
        shape = record.shape;
        if (!shape.empty() && !spec)
            throw Error("missing schema for saved structure");
        auto before = judge(record.original);
        auto after = judge(record.reduced);
        report.cases = 2;
        report.extra += ",\"original\":" + trialJson(before) + ",\"reduced_result\":" + trialJson(after);
        const auto &result = before.verdict == "AC" ? after : before;
        report.verdict = result.verdict;
        report.result = result.actual;
        report.message += "original " + before.verdict + ", reduced " + after.verdict;
    }

    bool check(const string &input) {
        auto t = judge(input);
        ++report.cases;
        report.verdict = t.verdict;
        report.result = t.actual;
        if (t.verdict == "AC")
            return true;
        report.message += "case " + to_string(report.cases) + " failed " + t.property;
        report.extra += ",\"property\":" + quote(t.property) + ",\"reason\":" + quote(t.checker.out);
        report.extra += ",\"input\":" + quote(input) + ",\"expected\":" + quote(t.reference.out);
        report.builds = builds.count;
        auto red = reduce(input, t);
        saveFailure(cfg, builds, report, schemaText, input, t, red, budget);
        return false;
    }
    void execute() {
        auto shared = sharedHeaders();
        report.extra += ",\"shared_headers\":" + list(shared);
        if (!shared.empty())
            report.message = "shared local header: " + shared.front() + "\n";
        if (cfg.cmd == "replay") {
            replay();
            return;
        }
        if (cfg.cmd == "verify") {
            check(caseInput(cfg));
            return;
        }
        try {
            problem::generateCases(*spec, seed, trials, cfg.has("--boundary"), [&](const string &input) {
#ifdef _WIN32
                // Match ezc generate's native text-mode CRLF on Windows.
                return check(input.substr(0, input.size() - 1) + "\r\n");
#else
                return check(input);
#endif
            });
        } catch (const Failure &) {
            throw;
        } catch (const Error &e) {
            throw Failure("TOOL_ERROR", "generator", e.what());
        }
    }
};
inline int cli(int argc, char **argv) {
#ifdef _WIN32
    // The child already emitted the platform line endings. Preserve them,
    // including bytes after Ctrl+Z, on redirected streams.
    if (!_isatty(_fileno(stdin)))
        _setmode(_fileno(stdin), _O_BINARY);
    if (!_isatty(_fileno(stdout)))
        _setmode(_fileno(stdout), _O_BINARY);
    if (!_isatty(_fileno(stderr)))
        _setmode(_fileno(stderr), _O_BINARY);
#endif
    runner::installCancellation();
    Config cfg;
    Report report;
    bool jsonMode = argc >= 2 && (string(argv[1]) == "trace" || string(argv[1]) == "profile" ||
                                  string(argv[1]) == "interact");
    for (int i = 3; i < argc; ++i)
        jsonMode |= string(argv[i]) == "--json";
    try {
        cfg.parse(argc, argv);
        Builds builds(cfg);
        try {
            if (cfg.cmd == "interact")
                interactive::run(cfg, builds, report, interactive::self(argv[0]));
            else if (cfg.cmd == "verify" || cfg.cmd == "stress" || cfg.cmd == "replay")
                Judge(cfg, builds, report).execute();
            else
                execute(cfg, builds, report);
        } catch (...) {
            report.builds = builds.count;
            throw;
        }
        report.builds = builds.count;
    } catch (const Failure &e) {
        report.verdict = e.verdict;
        report.role = e.role;
        report.message = e.what();
    } catch (const std::exception &e) {
        report.verdict = runner::cancelled() ? "CANCELLED" : "TOOL_ERROR";
        report.role = "request";
        report.message = e.what();
    }
    return report.finish(jsonMode, cfg.cmd == "run");
}
} // namespace jobs
