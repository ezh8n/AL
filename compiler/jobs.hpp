#pragma once
#include "translation.hpp"
#include "runner.hpp"
#include "toolchain.hpp"
#include "trace.hpp"
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
#include <charconv>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>

namespace jobs {
namespace fs = std::filesystem;
using std::string;
using std::to_string;
using std::vector;

inline constexpr char version[] = "0.9.0";

// JSON is a display channel. The case files always contain the original bytes.
inline string quote(const string &s) {
    string out = "\"";
    constexpr char hex[] = "0123456789abcdef";
    for (size_t i = 0; i < s.size();) {
        unsigned char c = s[i++];
        if (c == '"' || c == '\\') {
            out += '\\';
            out += c;
        } else if (c < 32) {
            out += "\\u00";
            out += hex[c >> 4];
            out += hex[c & 15];
        } else if (c < 128)
            out += c;
        else {
            size_t n = c < 0xc2 || c > 0xf4 ? 0 : c < 0xe0 ? 1 : c < 0xf0 ? 2 : 3;
            bool valid = n && n <= s.size() - i;
            for (size_t j = 0; valid && j < n; ++j)
                valid = (s[i + j] & 0xc0) == 0x80;
            if (valid) {
                unsigned char b = s[i];
                valid = !(c == 0xe0 && b < 0xa0) && !(c == 0xed && b >= 0xa0) && !(c == 0xf0 && b < 0x90) &&
                        !(c == 0xf4 && b >= 0x90);
            }
            if (valid) {
                out.append(s, i - 1, n + 1);
                i += n;
            } else
                out += "\\ufffd";
        }
    }
    return out + '"';
}

inline string list(const vector<string> &values) {
    string out = "[";
    for (const auto &x : values) {
        if (out.size() > 1)
            out += ',';
        out += quote(x);
    }
    return out + ']';
}

inline string read(const fs::path &path) {
    std::ifstream file(path, std::ios::binary);
    if (!file || !fs::is_regular_file(path))
        throw Error("cannot read " + path.string());
    string bytes{std::istreambuf_iterator<char>(file), {}};
    if (file.bad())
        throw Error("read failed: " + path.string());
    return bytes;
}
inline void write(const fs::path &path, const string &bytes) {
    std::ofstream file(path, std::ios::binary);
    file << bytes;
    file.close();
    if (!file)
        throw Error("cannot write " + path.string());
}

inline fs::path uniqueDir(const fs::path &base) {
    auto stamp = std::chrono::steady_clock::now().time_since_epoch().count();
    for (int i = 0; i < 100; ++i) {
        auto dir = base / ("ezc-" + to_string(stamp) + "-" + to_string(i));
        if (fs::create_directory(dir))
            return dir;
    }
    throw Error("cannot create job directory");
}

struct Workspace {
    fs::path dir = uniqueDir(fs::temp_directory_path());
    Workspace() = default;
    Workspace(const Workspace &) = delete;
    ~Workspace() {
        std::error_code ec;
        fs::remove_all(dir, ec);
    }
};

inline bool sameFile(const fs::path &a, const fs::path &b) {
    return fs::weakly_canonical(fs::absolute(a)) == fs::weakly_canonical(fs::absolute(b)) ||
           (fs::exists(a) && fs::exists(b) && fs::equivalent(a, b));
}

inline bool compilerOutputConflict(const fs::path &output, const string &requested, const fs::path &input) {
    if (!requested.empty() && sameFile(output, requested))
        return true;
    auto choice = toolchain::resolve(requested, fs::absolute(input).parent_path());
    return (!choice.path.empty() && sameFile(output, choice.path)) ||
           (!choice.bundle.empty() && sameFile(output, choice.bundle));
}

inline int doctor(int argc, char **argv) {
    bool json = false, versionOK = false, compiled = false, ok = false;
    string requested, compiler, message;
    toolchain::Selection selected;
    try {
        for (int i = 2; i < argc; ++i) {
            string option = argv[i];
            if (option == "--json" && !json)
                json = true;
            else if (option == "--cxx" && requested.empty() && i + 1 < argc && argv[i + 1][0] &&
                     string(argv[i + 1]).rfind("--", 0) != 0)
                requested = argv[++i];
            else
                throw Error("usage: ezc doctor [--json] [--cxx PATH]");
        }
        selected = toolchain::resolve(requested);
        if (!selected.error.empty())
            throw Error(selected.error);
        runner::installCancellation();
        Workspace work;
        auto run = [&](const vector<string> &args, uint64_t ms, const string &stage) {
            auto result = runner::run(args, "", {ms, 0, 65536}, work.dir);
            if (result.status != "OK")
                throw Error(stage + " failed: " + toolchain::failure(result) + ". " + selected.repair());
            return result.out;
        };
        auto text = run({selected.path.string(), "--version"}, 15000, "Version query");
        compiler = text.substr(0, text.find_first_of("\r\n"));
        if (compiler.empty())
            throw Error("Missing compiler version. " + selected.repair());
        versionOK = true;
        auto source = work.dir / "probe.cpp", exe = work.dir / "probe.exe";
        write(source, toolchain::probe);
        auto command = selected.command(false);
        command.insert(command.end(), {source.string(), "-o", exe.string()});
        run(command, 120000, "C++20, std::span, __int128 and linking");
        if (!fs::is_regular_file(exe))
            throw Error("The compiler produced no executable. " + selected.repair());
        compiled = true;
        if (run({exe.string()}, 15000, "Runtime") != "15")
            throw Error("Unexpected runtime output. " + selected.repair());
        ok = true;
        message = "C++20, std::span, __int128, link and run passed.";
    } catch (const std::exception &e) {
        message = e.what();
    }
    if (json) {
        std::cout << std::boolalpha << "{\"ok\":" << ok << ",\"source\":" << quote(selected.source)
                  << ",\"path\":" << quote(selected.path.string()) << ",\"version\":" << quote(compiler)
                  << ",\"bundled_path\":" << quote(selected.bundle.string()) << ",\"message\":" << quote(message)
                  << ",\"checks\":{\"version\":" << versionOK << ",\"cpp20\":" << compiled
                  << ",\"int128\":" << compiled << ",\"run\":" << ok << "}}\n";
    } else {
        std::cout << selected.source << ": " << selected.path.string() << '\n';
        if (versionOK)
            std::cout << compiler << '\n';
        std::cout << (ok ? "OK: " : "ERROR: ") << message << '\n';
    }
    return ok && std::cout.flush() ? 0 : 2;
}

inline bool isCpp(const fs::path &path) {
    const auto ext = path.extension();
    return ext == ".cpp" || ext == ".cc" || ext == ".cxx";
}

// A retired source must never fall through to the prebuilt program path.
// Check both the command line spelling and the destination of a symlink.
inline void requireProgram(const fs::path &file, bool allowBinary, bool schema = false) {
    auto check = [&](const fs::path &p) {
        auto ext = p.extension();
        if (ext == ".al" || ext == ".AL" || ext == ".Al" || ext == ".aL")
            throw Error("unsupported .al source, expected .ez");
        if (schema && ext != ".ez")
            throw Error("--schema requires a .ez source");
        if (!allowBinary && ext != ".ez" && !isCpp(p))
            throw Error("expected a .ez or C++ source");
    };
    check(file);
    check(fs::canonical(file));
}

struct Config {
    string cmd, source;
    std::map<string, string> opt;
    vector<string> argv;
    bool has(const string &key) const {
        return opt.count(key) != 0;
    }
    string get(const string &key, const string &fallback = "") const {
        return has(key) ? opt.at(key) : fallback;
    }
    uint64_t number(const string &key, uint64_t fallback, uint64_t min, uint64_t max) const {
        if (!has(key))
            return fallback;
        auto &s = opt.at(key);
        uint64_t n = 0;
        auto r = std::from_chars(s.data(), s.data() + s.size(), n);
        if (r.ec != std::errc{} || r.ptr != s.data() + s.size() || n < min || n > max)
            throw Error("invalid number for " + key);
        return n;
    }
    uint64_t traceLimit() const {
        return number("--trace-limit", 10000, 0, 100000);
    }
    runner::Limits limits(const problem::ProblemSpec *spec) const {
        runner::Limits l;
        if (spec && spec->timeNs)
            l.timeMs = 1 + (spec->timeNs - 1) / 1000000;
        if (spec && spec->memoryBytes)
            l.memoryBytes = spec->memoryBytes;
        l.timeMs = number("--time-ms", l.timeMs, 1, UINT32_MAX);
        if (has("--memory-mib"))
            l.memoryBytes = number("--memory-mib", 0, 1, UINT64_MAX >> 20) << 20;
        l.outputBytes = number("--output-bytes", l.outputBytes, 1, SIZE_MAX);
        return l;
    }
    void parse(int argc, char **args) {
        argv.assign(args + 1, args + argc);
        cmd = args[1];
        const bool shrinking = cmd=="shrink";
        if (shrinking) cmd="verify";
        if (argc < 3)
            throw Error("missing program for " + cmd);
        source = args[2];
        std::set<string> flags = {"--release", "--debug", "--opt", "--json"};
        std::set<string> values = {"--cxx", "--export-cpp"};
        if (cmd == "interact") {
            flags.insert("--sweep");
            values.erase("--export-cpp");
            values.insert({"--record", "--replay", "--protocol", "--seed", "--hidden", "--lie-at", "--lie-value",
                           "--time-ms", "--memory-mib", "--output-bytes", "--delay-ms", "--idle-ms"});
        } else if (cmd == "profile") {
            flags = {"--static", "--opt", "--json"};
            values = {"--cxx", "--input", "--time-ms", "--memory-mib", "--output-bytes"};
        } else if (cmd == "trace") {
            flags = {"--opt", "--json"};
            values = {"--cxx", "--trace-limit", "--input", "--time-ms", "--memory-mib", "--output-bytes"};
        } else if (cmd == "build")
            values.insert("-o");
        else {
            flags.insert("--exact");
            values.insert({"--time-ms", "--memory-mib", "--output-bytes", "--input", "--expected"});
        }
        if (cmd == "verify" || cmd == "stress" || cmd == "replay") {
            flags.insert("--reference");
            values.insert({"--against", "--schema", "--checker"});
            values.erase("--export-cpp");
            if (cmd == "replay") {
                values.erase("--input");
                values.insert("--case");
            } else
                values.insert({"--out", "--shrink", "--budget"});
            if (cmd == "stress") {
                values.erase("--input");
                values.erase("--expected");
                values.insert({"--seed", "--trials"});
                flags.insert("--boundary");
            }
        }
        for (int i = 3; i < argc; ++i) {
            string k = args[i];
            if (has(k))
                throw Error("duplicate option: " + k);
            if (flags.count(k))
                opt[k] = "1";
            else if (values.count(k) && i + 1 < argc && args[i + 1][0])
                opt[k] = args[++i];
            else
                throw Error("unknown option or missing value: " + k);
        }
        if (shrinking && !has("--shrink")) opt["--shrink"]="array";
        if ((cmd=="verify" || cmd=="stress" || cmd=="replay") && !has("--reference") &&
            !has("--against") && !has("--expected") && !has("--checker") &&
            fs::path(source).extension()==".ez" && fs::is_regular_file(source) && fs::canonical(source).extension()==".ez") {
            driver::Translation unit(read(source),fs::canonical(source),false,false);
            const auto &plans=unit.program.plans;
            if (!plans.declarations.empty() && std::all_of(plans.declarations.begin(),plans.declarations.end(),
                [&](const auto &entry){return plans.spec(entry.second.owner).verify;}))
                opt["--reference"]="1";
        }
        if (has("--reference")) {
            if (has("--against") || has("--expected") || fs::canonical(source).extension()!=".ez")
                throw Error("use --reference on ez without --expected or --against");
            opt["--against"]=source;
        }
        if (has("--debug") && has("--release"))
            throw Error("conflicting profiles");
        if ((cmd == "verify" || cmd == "stress" || cmd == "replay") &&
            ((has("--against") && has("--expected")) ||
             (!has("--against") && !has("--expected") && !has("--checker"))))
            throw Error("use --against or --expected, or a standalone --checker");
        if (has("--checker") && has("--exact"))
            throw Error("--checker conflicts with --exact");
        if (has("--exact") && !has("--expected") && !has("--against"))
            throw Error("--exact requires --expected or --against");
        if (cmd == "replay") {
            if (!has("--case"))
                throw Error("replay requires --case");
            auto schema = fs::path(get("--case")) / "schema.ez";
            if (!has("--schema") && fs::exists(schema))
                opt["--schema"] = schema.string();
        }
        if (cmd == "profile") {
            if (has("--static") && has("--input"))
                throw Error("static profile takes no input");
            if (fs::path(source).extension() != ".ez" || fs::canonical(source).extension() != ".ez")
                throw Error("profile requires a .ez source");
        }
        if (cmd == "trace") {
            traceLimit();
            if (fs::path(source).extension() != ".ez" || fs::canonical(source).extension() != ".ez")
                throw Error("trace requires a .ez source");
        }
        requireProgram(source, cmd != "build" && cmd != "trace" && !has("--export-cpp"));
        for (const auto *role : {"--against", "--checker"})
            if (has(role))
                requireProgram(get(role), true);
        if (has("--schema"))
            requireProgram(get("--schema"), false, true);
        if (has("--out") && fs::exists(get("--out")))
            throw Error("--out must be a new directory");
        if (has("--budget") && !has("--shrink"))
            throw Error("--budget requires --shrink");
        if (has("--shrink") && has("--expected"))
            throw Error("cannot shrink fixed answers");
        number("--budget", 0, 0, SIZE_MAX);
        number("--trials", 100, 1, SIZE_MAX - 1);
        number("--seed", 1, 0, UINT64_MAX);
        limits(nullptr);
        if (cmd == "build" && !has("-o")) {
            auto path = fs::path(source);
#ifdef _WIN32
            path.replace_extension(".exe");
#else
            path.replace_extension();
#endif
            opt["-o"] = path.string();
        }
        for (string key : {"--export-cpp", "-o"})
            if (has(key)) {
                if (compilerOutputConflict(get(key), get("--cxx"), source))
                    throw Error("output and compiler paths must differ");
                vector<string> inputs = {source, get("--input"), get("--expected")};
                if (key == "-o")
                    inputs.push_back(get("--export-cpp"));
                for (const auto &in : inputs)
                    if (!in.empty() && sameFile(in, get(key)))
                        throw Error("input and output paths must differ");
            }
    }
};

struct Failure : Error {
    string verdict, role;
    Failure(string v, string who, const string &message) : Error(message), verdict(v), role(who) {}
};

struct Program {
    fs::path path, exe;
    string source;
    vector<string> command;
    std::optional<problem::ProblemSpec> spec;
    bool prebuilt = false;
    vector<fs::path> headers;
    string schemaSource, submission;
    cost::Totals upper;
    vector<string> assumptions;
    vector<ir::Decision> decisions;
    string strategy;
};

// GCC and Clang escape make prerequisites, including spaces, # and $.
// Use the real preprocessor's selected files even for conditional includes.
inline vector<fs::path> dependencies(const fs::path &dep, const fs::path &main) {
    const auto data = read(dep);
    const auto colon = data.find(':');
    if (colon == string::npos)
        throw Error("invalid C++ dependency output");
    vector<fs::path> result;
    string word;
    auto flush = [&]() {
        if (word.empty())
            return;
        fs::path path(word);
        word.clear();
        if (!path.is_absolute())
            path = dep.parent_path() / path;
        if (fs::is_regular_file(path) && !fs::equivalent(path, main))
            result.push_back(fs::canonical(path));
    };
    for (size_t i = colon + 1; i < data.size(); ++i) {
        char c = data[i];
        if (c == '\\' && i + 1 < data.size()) {
            char b = data[i + 1];
            if (b == '\r' || b == '\n') {
                flush();
                ++i;
                continue;
            }
            if (b == ' ' || b == '\t' || b == '#') {
                word += b;
                ++i;
                continue;
            }
        }
        if (c == '$' && i + 1 < data.size() && data[i + 1] == '$')
            ++i;
        if (c == ' ' || c == '\t' || c == '\r' || c == '\n')
            flush();
        else
            word += c;
    }
    flush();
    return result;
}

struct Builds {
    const Config &cfg;
    Workspace work;
    std::map<fs::path, Program> cache, references;
    std::optional<toolchain::Selection> selection;
    string compilerVersion;
    size_t count = 0;
    explicit Builds(const Config &config) : cfg(config) {}
    const toolchain::Selection &compiler(const fs::path &project) {
        // Static analysis and prebuilt programs do not require a toolchain.
        if (!selection)
            selection = toolchain::resolve(cfg.get("--cxx"), project);
        if (!selection->error.empty())
            throw Failure("TOOL_ERROR", "compiler", selection->error);
        return *selection;
    }
    runner::Result tool(const vector<string> &argv) {
        auto r = runner::run(argv, "", {120000, 0, 4194304}, work.dir);
        if (r.status == "CANCELLED")
            throw Failure("CANCELLED", "compiler", "cancelled");
        if (r.status != "OK" && r.status != "RE")
            throw Failure("TOOL_ERROR", "compiler", argv[0] + " " + r.status + ": " + r.err);
        return r;
    }
    Program &build(const string &file, const string &role) {
        auto path = fs::canonical(file);
        const bool reference = role=="oracle" && (cfg.has("--reference") || cfg.cmd=="compare");
        auto [it, added] = (reference?references:cache).try_emplace(path);
        Program &p = it->second;
        if (!added)
            return p;
        p.path = path;
        auto stem = work.dir / role;
        p.exe = stem.string() + ".exe";
        const auto ext = path.extension();
        if (ext != ".ez" && !isCpp(path)) {
            if (cfg.cmd == "build" || (role == "candidate" && cfg.has("--export-cpp")) ||
                !fs::is_regular_file(path))
                throw Error("expected an ez or C++ source");
            p.exe = path;
            p.prebuilt = true;
            return p;
        }
        p.source = read(path);
        string code = p.source;
        bool debug = cfg.has("--debug");
        if (ext == ".ez") {
            try {
                const bool trace = cfg.cmd == "trace";
                driver::Translation unit(p.source, path, debug || trace, cfg.has("--opt"), trace, reference);
                if (cfg.cmd=="compare") {
                    auto append=[&](const string &s) {
                        if (!p.strategy.empty()) p.strategy+=", ";
                        p.strategy+=s;
                    };
                    for (auto &[_,i]: unit.program.plans.declarations) append(i.selected);
                    for (auto &d:unit.program.decisions) append(d.selected);
                    for (auto &d:unit.program.aggregates) append(d.selected);
                    if (p.strategy.empty()) p.strategy=reference?"reference":"source";
                }
                driver::protect(unit.source, cfg.get("-o"));
                driver::protect(unit.source, cfg.get("--export-cpp"));
                if (cfg.cmd == "profile") {
                    cost::Analysis analysis(unit.program);
                    p.upper = analysis.run();
                    p.decisions = unit.program.decisions;
                    p.assumptions.assign(analysis.assumptions.begin(), analysis.assumptions.end());
                    if (cfg.has("--static"))
                        return p;
                }
                code = unit.cpp(cfg.cmd == "profile", cfg.cmd == "run" || cfg.cmd == "trace");
                if (unit.mixed()) {
                    p.submission = code;
                    p.schemaSource = std::move(unit.source.ez);
                }
                p.headers = std::move(unit.source.dependencies);
                p.spec = std::move(unit.program.spec);
            } catch (const Error &e) {
                throw Failure(role == "candidate" ? "CE" : "TOOL_ERROR", role, e.what());
            }
        } else if (role == "candidate" && cfg.has("--export-cpp")) {
            interop::Source source;
            try {
                source = interop::bundle(p.source, path);
            } catch (const Error &e) {
                throw Failure("CE", role, e.what());
            }
            driver::protect(source, cfg.get("-o"));
            driver::protect(source, cfg.get("--export-cpp"));
            code = std::move(source.cpp);
            p.headers = std::move(source.dependencies);
        }
        auto cpp = stem.string() + ".cpp";
        write(cpp, code);
        const auto &selected = compiler(path.parent_path());
        if (compilerVersion.empty()) {
            auto r = tool({selected.path.string(), "--version"});
            if (r.status != "OK" || r.out.empty())
                throw Failure("TOOL_ERROR", "compiler", "cannot query " + selected.path.string() + ": " +
                              toolchain::failure(r) + ". " + selected.repair());
            compilerVersion = r.out.substr(0, r.out.find_first_of("\r\n"));
        }
        p.command = selected.command(debug);
        bool native = ext != ".ez" && !(role == "candidate" && cfg.has("--export-cpp"));
        auto dep = stem.string() + ".d";
        if (native)
            p.command.insert(p.command.end(),
                             {"-iquote", path.parent_path().string(), "-MMD", "-MF", dep, "-MT", "ezc"});
        p.command.insert(p.command.end(), {cpp, "-o", p.exe.string()});
        ++count;
        auto r = tool(p.command);
        if (r.status != "OK" || !fs::is_regular_file(p.exe))
            throw Failure(role == "candidate" && r.status == "RE" ? "CE" : "TOOL_ERROR", role,
                          r.err + r.out);
        if (native) {
            p.headers = dependencies(dep, cpp);
            if (cfg.has("-o"))
                for (const auto &header : p.headers)
                    if (sameFile(header, cfg.get("-o")))
                        throw Error("cannot overwrite a C++ header");
        }
        if (role == "candidate" && cfg.has("--export-cpp"))
            write(cfg.get("--export-cpp"), code);
        return p;
    }
};

// A syntax check has no executable artifact and never runs user main().
inline void checkCpp(const string &code, const string &cxx, const fs::path &includes = {},
                     bool link = false, bool debug = false, const fs::path &project = {}) {
    runner::installCancellation();
    Config config;
    config.opt["--cxx"] = cxx;
    Builds build(config);
    auto file = build.work.dir / "check.cpp";
    write(file, code);
    vector<string> argv = build.compiler(project.empty() ? includes : project).command(debug);
    if (link)
        argv.insert(argv.end(), {"-o", (build.work.dir / "check.exe").string()});
    else
        argv.push_back("-fsyntax-only");
    if (!includes.empty())
        argv.insert(argv.end(), {"-iquote", includes.string()});
    argv.push_back(file.string());
    auto r = build.tool(argv);
    if (r.status != "OK")
        throw Error("C++20 check failed: " + r.err + r.out);
}

inline bool tokensEqual(const string &a, const string &b) {
    size_t i = 0, j = 0;
    auto token = [](const string &s, size_t &at) {
        auto ws = [](char c) { return c == ' ' || (c >= '\t' && c <= '\r'); };
        while (at < s.size() && ws(s[at]))
            ++at;
        auto start = at;
        while (at < s.size() && !ws(s[at]))
            ++at;
        return std::string_view(s).substr(start, at - start);
    };
    while (true) {
        auto x = token(a, i), y = token(b, j);
        if (x != y)
            return false;
        if (x.empty())
            return true;
    }
}

struct Report {
    string verdict = "OK", role = "candidate", message;
    runner::Result result{};
    runner::Limits limits{};
    size_t cases = 0, builds = 0;
    uint64_t peak = 0;
    string extra;
    string json() const {
        return "{\"ezc\":" + quote(version) + ",\"verdict\":" + quote(verdict) +
               ",\"role\":" + quote(role) + ",\"stdout\":" + quote(result.out) +
               ",\"stderr\":" + quote(result.err + message) +
               ",\"exit_code\":" + to_string(result.exitCode) + ",\"wall_us\":" + to_string(result.wallUs) +
               ",\"peak_bytes\":" + to_string(result.peakBytes) +
               ",\"max_child_bytes\":" + to_string(peak) + ",\"cases\":" + to_string(cases) +
               ",\"builds\":" + to_string(builds) + ",\"time_ms\":" + to_string(limits.timeMs) +
               ",\"memory_bytes\":" + to_string(limits.memoryBytes) +
               ",\"output_bytes\":" + to_string(limits.outputBytes) + extra + "}";
    }
    int finish(bool jsonMode, bool plain) const {
        if (jsonMode)
            std::cout << json() << '\n';
        else {
            if (plain)
                std::cout << result.out;
            std::cerr << result.err << message;
            if (!plain || verdict != "OK")
                std::cerr << "\n" << role << " " << verdict << " (" << cases << " cases)\n";
        }
        if (!std::cout.flush())
            return 2;
        if (verdict == "OK" || verdict == "AC")
            return 0;
        if (verdict == "CANCELLED")
            return 130;
        return verdict == "TOOL_ERROR" ? 2 : 1;
    }
};

inline string caseInput(const Config &cfg) {
    if (cfg.has("--input"))
        return read(cfg.get("--input"));
    string data{std::istreambuf_iterator<char>(std::cin), {}};
    if (std::cin.bad())
        throw Error("stdin read failed");
    return data;
}

inline string decisionsJson(const vector<ir::Decision> &decisions) {
    string out = "[";
    for (const auto &d : decisions) {
        if (out.size() > 1) out += ',';
        out += "{\"name\":" + quote(d.name) + ",\"line\":" + to_string(d.span.line) +
               ",\"requested\":" + quote(d.requested) + ",\"selected\":" + quote(d.selected) +
               ",\"reason\":" + quote(d.reason) + "}";
    }
    return out + "]";
}
inline string profileJson(const Program &p, const cost::Totals &actual) {
    auto value = [](cost::Bound n) { return n ? to_string(*n) : "null"; };
    string json = ",\"profile\":{\"version\":1,\"assumptions\":" + list(p.assumptions) +
                  ",\"dp\":" + decisionsJson(p.decisions) + ",\"metrics\":[";
    for (int i = 0; i < cost::Count; ++i) {
        if (i) json += ',';
        json += "{\"name\":" + quote(cost::names[i]) + ",\"upper\":" + value(p.upper.data[i]) +
                ",\"actual\":" + value(actual.data[i]) + ",\"measurement\":" +
                quote(actual.data[i]?"RUNTIME_MEASURED":"UNKNOWN") + "}";
    }
    return json + "]}";
}

inline void execute(const Config &cfg, Builds &builds, Report &report) {
    const bool trace = cfg.cmd == "trace";
    const string runId = trace ? quote(builds.work.dir.filename().string()) : "";
    if (trace)
        report.extra = ",\"trace\":" + tracing::Log(cfg.traceLimit()).json(runId, false);
    auto &candidate = builds.build(cfg.source, "candidate");
    report.limits = cfg.limits(candidate.spec ? &*candidate.spec : nullptr);
    const string metadata =
        ",\"compiler\":" + quote(builds.compilerVersion) + ",\"command\":" + list(candidate.command);
    report.extra += metadata;
    if (cfg.has("--static")) {
        report.extra += profileJson(candidate, cost::Totals(std::nullopt));
        return;
    }
    if (cfg.cmd == "build") {
        fs::copy_file(candidate.exe, cfg.get("-o"), fs::copy_options::overwrite_existing);
        return;
    }
    auto &r = report.result;
    vector<string> argv{candidate.exe.string()};
    if (trace)
        argv.insert(argv.end(), {"trace.log", to_string(cfg.traceLimit())});
    r = runner::run(argv, caseInput(cfg), report.limits, builds.work.dir);
    report.peak = r.peakBytes;
    report.cases = 1;
    report.verdict = r.status;
    if (cfg.cmd == "profile") {
        cost::Totals actual(std::nullopt);
        if (r.status == "OK")
            actual = cost::read(builds.work.dir / "cost.log");
        report.extra += profileJson(candidate, actual);
        return;
    }
    if (trace) {
        tracing::Log log(cfg.traceLimit());
        const bool closed = log.read(builds.work.dir / "trace.log");
        if (!closed && r.status == "OK") {
            report.verdict = "TOOL_ERROR";
            report.role = "trace";
            report.message = "missing, incomplete or invalid trace records";
        }
        report.extra = metadata + ",\"trace\":" + log.json(runId, closed && r.status == "OK");
        return;
    }
    if (r.status == "OK" && cfg.has("--expected")) {
        auto ref = read(cfg.get("--expected"));
        report.verdict = (cfg.has("--exact") ? r.out == ref : tokensEqual(r.out, ref)) ? "AC" : "WA";
    }
}

} // namespace jobs
