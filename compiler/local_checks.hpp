#pragma once
#include "jobs.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <iomanip>

// Local, single-build jobs. All artifacts live in the ordinary jobs::Workspace.
// A failed or unchecked run must never acquire an AC verdict by repetition.
namespace local_checks {
namespace fs = std::filesystem;
using std::string;
using std::to_string;
using std::vector;

inline void parse(jobs::Config &cfg, int argc, char **argv) {
    cfg.cmd = argv[1];
    const bool compare=cfg.cmd=="compare";
    const bool bench = cfg.cmd == "benchmark";
    int i = 2;
    if (i < argc && argv[i][0] != '-')
        cfg.source = argv[i++];
    if (cfg.source.empty() && (bench || compare || i == 3))
        throw Error("expected a .ez source");
    for (; i < argc; ++i) {
        string key = argv[i];
        if (cfg.has(key))
            throw Error("duplicate option: " + key);
        if (key == "--json" || key == "--opt" || key == "--exact" || key == "--release" ||
            (!bench && key == "--debug"))
            cfg.opt[key] = "1";
        else if (key == "--cxx" || key == "--time-ms" || key == "--memory-mib" ||
                 key == "--output-bytes" || key == "--input" || key == "--expected" ||
                 (bench && (key == "--warmup" || key == "--repeat"))) {
            if (++i >= argc || !argv[i][0] || string(argv[i]).starts_with("--"))
                throw Error("missing value: " + key);
            cfg.opt[key] = argv[i];
        } else
            throw Error("unknown option: " + key);
    }
    if (compare && (cfg.has("--expected") || cfg.has("--exact")))
        throw Error("compare uses the embedded reference and exact output");
    if (cfg.has("--debug") && cfg.has("--release"))
        throw Error("conflicting profiles");
    if (cfg.source.empty()) {
        if (cfg.has("--input") || cfg.has("--expected") || cfg.has("--exact"))
            throw Error("built-in tests take no sample options");
    } else {
        if (!compare && (!bench || cfg.has("--exact")) && !cfg.has("--expected"))
            throw Error("supply --expected FILE for test or --exact");
        const fs::path path(cfg.source);
        if (path.extension() != ".ez" || !fs::is_regular_file(path) || fs::canonical(path).extension() != ".ez")
            throw Error("expected a regular .ez source");
    }
    for (const auto *key : {"--input", "--expected"})
        if (cfg.has(key) && !fs::is_regular_file(cfg.get(key)))
            throw Error(string("expected a regular file for ") + key);
    cfg.limits(nullptr);
}

// A real source, using the same translation and native compiler as a user file.
inline constexpr char selfTest[] = R"ez(read s: string
pairs = 0
for i in 0..<len(s):
    a = count(j in 0..<i where byte(s,j) == 65)
    if byte(s,i) == 66:
        pairs += a
print pairs
)ez";

inline string input(const jobs::Config &cfg) {
    if (!cfg.has("--input")) {
#ifdef _WIN32
        if (_isatty(_fileno(stdin))) return {};
        _setmode(_fileno(stdin), _O_BINARY);
#else
        if (isatty(STDIN_FILENO)) return {};
#endif
    }
    return jobs::caseInput(cfg);
}

inline double median(vector<double> &values) {
    std::sort(values.begin(), values.end());
    size_t n = values.size();
    return (values[(n - 1) / 2] + values[n / 2]) / 2;
}

struct Measurements {
    vector<double> times;
    uint64_t peak = 0;
    std::ostringstream samples;

    void add(const runner::Result &r) {
        if (!times.empty()) samples << ',';
        samples << "{\"wall_us\":" << r.wallUs << ",\"peak_bytes\":" << r.peakBytes << '}';
        times.push_back(static_cast<double>(r.wallUs));
        peak = std::max(peak, r.peakBytes);
    }

    string finish(size_t warmup, size_t repeat, bool checked, string &summary) {
        const bool complete = times.size() == repeat;
        std::ostringstream data;
        data << std::boolalpha << std::setprecision(16)
             << ",\"benchmark\":{\"version\":1,\"warmup\":" << warmup << ",\"repeat\":" << repeat
             << ",\"checked\":" << checked << ",\"complete\":" << complete << ",\"samples\":[" << samples.str() << ']';
        if (complete) {
            const double center = median(times);
            for (auto &x : times)
                x = std::abs(x - center);
            const double mad = median(times);
            data << ",\"median_us\":" << center << ",\"mad_us\":" << mad << ",\"peak_bytes\":" << peak;
            std::ostringstream line;
            line << std::setprecision(16) << repeat << " measured, " << warmup << " warmup, median " << center
                 << " us, MAD " << mad << " us, peak " << peak << " bytes";
            summary = line.str();
        } else {
            data << ",\"median_us\":null,\"mad_us\":null,\"peak_bytes\":null";
        }
        return data.str() + "}";
    }
};

inline string compare(const jobs::Config &cfg, jobs::Builds &builds, jobs::Report &report) {
    const auto bytes=input(cfg);
    const auto &fast=builds.build(cfg.source,"candidate");
    const auto &base=builds.build(cfg.source,"oracle");
    if (base.source!=fast.source) throw Error("source changed during comparison");
    report.limits=cfg.limits(fast.spec?&*fast.spec:nullptr);
    auto run=[&](const jobs::Program &p,const string &key) {
        auto r=runner::run({p.exe.string()},bytes,report.limits,builds.work.dir);
        report.peak=std::max(report.peak,r.peakBytes);
        report.extra+=",\""+key+"\":{\"strategy\":"+jobs::quote(p.strategy)+
            ",\"status\":"+jobs::quote(r.status)+",\"stdout\":"+jobs::quote(r.out)+
            ",\"stderr\":"+jobs::quote(r.err)+",\"wall_us\":"+to_string(r.wallUs)+
            ",\"peak_bytes\":"+to_string(r.peakBytes)+"}";
        return r;
    };
    auto ref=run(base,"reference");
    if (ref.status=="CANCELLED") throw jobs::Failure("CANCELLED","oracle","comparison cancelled");
    auto &r=report.result;
    r=run(fast,"selected");
    report.cases=1;
    if (ref.status!="OK") {
        report.verdict=ref.status;
        report.role="oracle";
        report.message="reference failed: "+ref.err;
    } else if (r.status!="OK") report.verdict=r.status;
    else if (r.out!=ref.out) {
        report.verdict="WA";
        auto first=std::mismatch(ref.out.begin(),ref.out.end(),r.out.begin(),r.out.end());
        auto offset=to_string(first.first-ref.out.begin());
        report.extra+=",\"first_difference_byte\":"+offset;
        report.message="first output difference at byte "+offset;
    } else report.verdict="AC";
    return base.strategy+" "+to_string(ref.wallUs)+" us / "+fast.strategy+" "+to_string(r.wallUs)+" us";
}

inline string execute(const jobs::Config &cfg, jobs::Builds &builds, jobs::Report &report) {
    const bool bench = cfg.cmd == "benchmark", self = cfg.source.empty();
    const bool checked = self || cfg.has("--expected");
    const size_t warmup = bench ? cfg.number("--warmup", 1, 0, 100) : 0;
    const size_t repeat = bench ? cfg.number("--repeat", 5, 1, 1000) : 1;
    struct Sample { string bytes, expected; };
    vector<Sample> cases;
    string file = cfg.source;
    if (self) {
        file = (builds.work.dir / "pairs.ez").string();
        jobs::write(file, selfTest);
        cases = {{"AB\n", "1"}, {"BBBAAA\n", "0"}, {"AABAB\n", "5"}};
    } else {
        cases.push_back({input(cfg), checked ? jobs::read(cfg.get("--expected")) : ""});
    }

    using Clock = std::chrono::steady_clock;
    auto start = Clock::now();
    const auto &program = builds.build(file, "candidate");
    auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(Clock::now() - start).count();
    if (program.prebuilt)
        throw Error("expected a .ez source");
    report.limits = cfg.limits(program.spec ? &*program.spec : nullptr);
    report.extra = ",\"compiler\":" + jobs::quote(builds.compilerVersion) +
                   ",\"profile\":" + jobs::quote(cfg.has("--debug") ? "debug" : "release") +
                   ",\"build_us\":" + to_string(elapsed);

    Measurements measurements;
    size_t passed = 0;
    const size_t total = bench ? warmup + repeat : cases.size();
    for (size_t i = 0; i < total; ++i) {
        const auto &sample = cases[bench ? 0 : i];
        auto &r = report.result;
        r = runner::run({program.exe.string()}, sample.bytes, report.limits, builds.work.dir);
        report.peak = std::max(report.peak, r.peakBytes);
        ++report.cases;
        report.verdict = r.status;
        if (r.status != "OK")
            break;
        if (checked) {
            bool ok = cfg.has("--exact") ? r.out == sample.expected : jobs::tokensEqual(r.out, sample.expected);
            report.verdict = ok ? "AC" : "WA";
            if (!ok)
                break;
        }
        ++passed;
        if (bench && i >= warmup)
            measurements.add(r);
    }
    string summary;
    if (bench) {
        report.extra += measurements.finish(warmup, repeat, checked, summary);
    } else {
        report.extra += ",\"test\":{\"version\":1,\"mode\":" + jobs::quote(self ? "self" : "sample") +
                        ",\"planned\":" + to_string(total) + ",\"passed\":" + to_string(passed) + "}";
        summary = to_string(passed) + "/" + to_string(total) + " tests passed";
    }
    return summary;
}

inline int cli(int argc, char **argv) {
    jobs::Config cfg;
    jobs::Report report;
    string summary;
    bool json = false;
    for (int i = 2; i < argc; ++i)
        json |= string(argv[i]) == "--json";
    try {
        runner::installCancellation();
        parse(cfg, argc, argv);
        jobs::Builds builds(cfg);
        try {
            summary = cfg.cmd=="compare" ? compare(cfg,builds,report) : local_checks::execute(cfg, builds, report);
        } catch (...) {
            report.builds = builds.count;
            throw;
        }
        report.builds = builds.count;
    } catch (const jobs::Failure &e) {
        report.verdict = e.verdict;
        report.role = e.role;
        report.message = e.what();
    } catch (const std::exception &e) {
        report.verdict = runner::cancelled() ? "CANCELLED" : "TOOL_ERROR";
        report.role = "request";
        report.message = e.what();
    }
    if (json || (report.verdict != "OK" && report.verdict != "AC"))
        return report.finish(json, false);
    std::cout << report.verdict << "  " << summary << '\n';
    return std::cout.flush() ? 0 : 2;
}
} // namespace local_checks
