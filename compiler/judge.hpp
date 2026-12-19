#pragma once
#include "jobs.hpp"
#include "generate.hpp"

namespace jobs {
struct Trial {
    runner::Result actual{}, reference{}, checker{};
    string verdict, property;
};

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
    size_t trials;
    Judge(const Config &c, Builds &b, Report &r)
        : cfg(c), builds(b), report(r), candidate(b.build(c.source, "candidate")),
          seed(c.number("--seed", 1, 0, UINT64_MAX)), trials(c.number("--trials", 100, 1, SIZE_MAX - 1)) {
        if (cfg.has("--against"))
            oracle = &builds.build(cfg.get("--against"), "oracle");
        if (cfg.has("--checker"))
            checker = &builds.build(cfg.get("--checker"), "checker");
        if (cfg.has("--expected"))
            expected = read(cfg.get("--expected"));
        if (cfg.has("--schema")) {
            schemaText = read(cfg.get("--schema"));
            std::istringstream src(schemaText);
            external = compile_ir(src, false, false).spec;
            if (!external)
                throw Error("--schema requires a problem block");
            spec = &*external;
        } else if (candidate.spec) {
            spec = &*candidate.spec;
            schemaText = candidate.source;
        }
        if (cfg.cmd == "stress" && !spec)
            throw Error("stress requires a problem block or --schema");
        report.limits = cfg.limits(candidate.spec ? &*candidate.spec : spec);
        report.extra =
            ",\"compiler\":" + quote(builds.compilerVersion) + ",\"seed\":" + to_string(seed) +
            ",\"generator\":\"splitmix64-v1\",\"boundary\":" + (cfg.has("--boundary") ? "true" : "false");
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
        if (spec)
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

    bool check(const string &input) {
        auto t = judge(input);
        ++report.cases;
        report.verdict = t.verdict;
        report.result = t.actual;
        if (t.verdict == "AC")
            return true;
        report.message = "case " + to_string(report.cases) + " failed " + t.property;
        report.extra += ",\"property\":" + quote(t.property) + ",\"reason\":" + quote(t.checker.out);
        report.extra += ",\"input\":" + quote(input) + ",\"expected\":" + quote(t.reference.out);
        return false;
    }
    void execute() {
        if (cfg.cmd == "verify") {
            check(caseInput(cfg));
            return;
        }
        try {
            problem::generateCases(*spec, seed, trials, cfg.has("--boundary"),
                                   [&](const string &input) { return check(input); });
        } catch (const Failure &) {
            throw;
        } catch (const Error &e) {
            throw Failure("TOOL_ERROR", "generator", e.what());
        }
    }
};
inline int cli(int argc, char **argv) {
    runner::installCancellation();
    Config cfg;
    Report report;
    bool jsonMode = false;
    for (int i = 3; i < argc; ++i)
        jsonMode |= string(argv[i]) == "--json";
    try {
        cfg.parse(argc, argv);
        Builds builds(cfg);
        try {
            if (cfg.cmd == "verify" || cfg.cmd == "stress")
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
