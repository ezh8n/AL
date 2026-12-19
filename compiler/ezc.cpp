#include "pipeline.hpp"
#include "generate.hpp"
#include <charconv>
#include "ez2cpp.hpp"
#include "judge.hpp"
#include "explain.hpp"
#include "local_checks.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
using namespace std;

namespace fs = std::filesystem;

struct Options {
    string input, output;
    bool check = false;
    bool optimize = false, explain = false;
    bool analysis = false, json = false, reference = false;
    bool debug = false, contracts = false, trace = false, release = false;
    bool validate = false, stats = false;
    size_t count = 1;
    bool generate = false, boundary = false;
    uint64_t seed = 1;
    string cxx{};
};

uint64_t number(string_view arg, const string &flag) {
    uint64_t n = 0;
    auto r = from_chars(arg.data(), arg.data() + arg.size(), n);
    if (r.ec != errc{} || r.ptr != arg.data() + arg.size())
        throw Error("invalid number for " + flag);
    return n;
}
Options parse_options(int argc, char **argv) {
    if (argc < 3)
        throw Error("usage: ezc doctor [--json] [--cxx PATH] | ezc analyze|explain|plan FILE [--json] | ezc check FILE [--contracts|--explain] | ezc emit FILE [-o FILE] [--debug|--release|--trace] [--opt] | ezc "
                    "export FILE --target cpp | ezc validate FILE [--count N] [--stats] | ezc generate "
                    "FILE [--count N] [--seed S] [--boundary] | ezc build FILE [-o PROGRAM] | ezc run FILE "
                    "| ezc shrink FILE --shrink SHAPE | ezc compare FILE [--input PATH] [--json] | ezc verify FILE | ezc stress FILE | ezc replay FILE | ezc trace FILE [--trace-limit N] | ezc profile FILE [--static|--input FILE]"
                    " | ezc interact FILE (--protocol cf1167b|sphinx [--sweep|--record FILE] | --replay FILE)");
    const string cmd = argv[1];
    bool analysis=cmd=="analyze" || cmd=="explain" || cmd=="plan";
    if (!analysis && cmd != "check" && cmd != "emit" && cmd != "export" && cmd != "validate" && cmd != "generate")
        throw Error("unknown command: " + cmd);
    Options options{argv[2], "", analysis || cmd == "check", false};
    options.explain = options.analysis = analysis;
    options.validate = cmd == "validate";
    options.generate = cmd == "generate";
    for (int i = 3; i < argc; ++i) {
        const string arg = argv[i];
        if (options.validate || options.generate) {
            if (options.generate && arg == "--boundary")
                options.boundary = true;
            else if (options.generate && arg == "--seed" && i + 1 < argc)
                options.seed = number(argv[++i], arg);
            else if (options.validate && arg == "--stats")
                options.stats = true;
            else if (arg == "--count" && i + 1 < argc) {
                auto n = number(argv[++i], arg);
                if (!n || n >= numeric_limits<size_t>::max())
                    throw Error("invalid case count");
                options.count = static_cast<size_t>(n);
            } else
                throw Error("unknown option: " + arg);
            continue;
        }
        if ((cmd=="emit" || cmd=="export" || options.check) && arg=="--strategy") {
            if (++i >= argc || string(argv[i])!="reference") throw Error("expected --strategy reference");
            options.reference=true;
        } else if (analysis && arg=="--json") options.json=true;
        else if (arg == "--cxx" && i + 1 < argc && argv[i + 1][0])
            options.cxx = argv[++i];
        else if (arg == "--opt")
            options.optimize = true;
        else if (arg == "--target" && cmd == "export" && i + 1 < argc) {
            if (string(argv[++i]) != "cpp")
                throw Error("unsupported target: " + string(argv[i]));
        } else if (options.check && arg == "--explain")
            options.explain = true;
        else if (options.check && arg == "--contracts")
            options.contracts = true;
        else if (cmd == "emit" && arg == "--trace")
            options.trace = true;
        else if (arg == "--debug")
            options.debug = true;
        else if (arg == "--release") {
            options.release = true;
            options.debug = false;
        } else if (arg == "-o" && i + 1 < argc) {
            if (options.check)
                throw Error("check does not accept -o");
            options.output = argv[++i];
            if (options.output.empty())
                throw Error("empty output path");
        } else
            throw Error("unknown option: " + arg);
    }
    if (options.explain && options.contracts)
        throw Error("choose --contracts or --explain");
    if (options.trace || options.contracts) {
        if (options.release)
            throw Error("diagnostic output cannot be combined with --release");
        options.debug = true;
    }
    return options;
}

void write_cpp(const Options &options, const string &code, bool verbatim = false) {
    if (options.output.empty()) {
#ifdef _WIN32
        if (verbatim && !_isatty(_fileno(stdout)))
            _setmode(_fileno(stdout), _O_BINARY);
#endif
        cout << code << flush;
        if (!cout)
            throw Error("write failed: stdout");
        return;
    }
    // Check file identity before opening anything for writing. A normalized
    // path alone cannot distinguish a separate file from a second hard link.
    const fs::path dest(options.output);
    if (fs::exists(dest) && fs::equivalent(options.input, dest))
        throw Error("input and output paths must differ");
    ofstream file(dest, verbatim ? ios::binary | ios::out : ios::out);
    if (!file)
        throw Error("cannot write " + options.output);
    file << code;
    file.close();
    if (!file)
        throw Error("write failed: " + options.output);
}

int main(int argc, char **argv) {
    try {
        if (argc>=2 && (std::string(argv[1])=="benchmark" || std::string(argv[1])=="compare" || std::string(argv[1])=="test"))
            return local_checks::cli(argc,argv);
        if (argc >= 2 && string(argv[1]) == "doctor")
            return jobs::doctor(argc, argv);
        if (argc == 3 && string(argv[1]) == "--ez-interactor")
            return interactive::child(argv[2]);
        if (argc == 2 && string(argv[1]) == "--version") {
            cout << "ezc " << jobs::version << "\n";
            return 0;
        }
        if (argc >= 2 &&
            (string(argv[1]) == "build" || string(argv[1]) == "run" || string(argv[1]) == "verify" ||
             string(argv[1]) == "interact" || string(argv[1]) == "profile" ||
             string(argv[1]) == "shrink" || string(argv[1]) == "stress" || string(argv[1]) == "trace" || string(argv[1]) == "replay"))
            return jobs::cli(argc, argv);
        const auto options = parse_options(argc, argv);
        jobs::requireProgram(options.input, false);
        if (!options.output.empty() && jobs::compilerOutputConflict(options.output, options.cxx, options.input))
            throw Error("output and compiler paths must differ");
        if ((options.trace || options.contracts || options.explain) && jobs::isCpp(options.input))
            throw Error("diagnostic output requires an ez source");
        if (options.check && jobs::isCpp(options.input)) {
            jobs::checkCpp(jobs::read(options.input), options.cxx,
                           fs::canonical(options.input).parent_path(), false, options.debug);
            return 0;
        }
        if (jobs::isCpp(options.input)) {
            if (options.generate || options.validate)
                throw Error("command requires an ez problem block");
            auto source = interop::bundle(jobs::read(options.input), fs::canonical(options.input));
            driver::protect(source, options.output);
            jobs::checkCpp(source.cpp, options.cxx, {}, true, options.debug,
                           fs::canonical(options.input).parent_path());
            write_cpp(options, source.cpp, true);
            return 0;
        }
        auto raw = jobs::read(options.input);
        driver::Translation unit(raw, fs::canonical(options.input), options.debug, options.optimize, options.trace, options.reference);
        auto &program = unit.program;
        if (options.validate || options.generate) {
            if (!program.spec)
                throw Error("command requires a problem block");
            ios::sync_with_stdio(false);
            cin.tie(nullptr);
            if (options.generate)
                problem::generate(*program.spec, cout, options.seed, options.count, options.boundary);
            else
                problem::validate(*program.spec, cin, cout, options.count, options.stats);
            if (!cout.flush())
                throw Error("write failed: stdout");
            return 0;
        }
        if (!options.check || unit.mixed()) {
            driver::protect(unit.source, options.output);
            auto code = unit.cpp();
            if (unit.mixed())
                jobs::checkCpp(code, options.cxx, {}, !options.check, options.debug,
                               fs::canonical(options.input).parent_path());
            if (!options.check)
                write_cpp(options, code, unit.mixed());
        }
        if (options.explain)
            cout << report::explain(program, !options.analysis || options.json);
        if (options.contracts) {
            cout << "{\"contracts\":[";
            bool first = true;
            for (const auto &c : program.contracts) {
                if (!first)
                    cout << ',';
                first = false;
                cout << "{\"id\":" << jobs::quote(c.id) << ",\"kind\":" << jobs::quote(c.kind)
                     << ",\"line\":" << c.span.line << ",\"column\":" << c.span.column
                     << ",\"static_status\":\"" << (c.proven ? "proven" : "unknown")
                     << "\",\"evidence_kind\":\"" << (c.proven?"STATIC_PROOF":"UNKNOWN")
                     << "\",\"status\":\"not_run\",\"checks\":0}";
            }
            for (const auto &[id,span]: program.assumed) {
                if (!first) cout << ',';
                first=false;
                cout << "{\"id\":" << jobs::quote(id) << ",\"kind\":\"assume\",\"line\":" << span.line
                     << ",\"column\":" << span.column
                     << ",\"static_status\":\"assumed\",\"evidence_kind\":\"USER_ASSUMPTION\",\"status\":\"not_run\",\"checks\":0}";
            }
            cout << "]}\n";
        }
        return 0;
    } catch (const exception &e) {
        cerr << e.what() << '\n';
        return 1;
    }
}
