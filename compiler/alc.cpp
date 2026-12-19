#include "pipeline.hpp"
#include "al2cpp.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
using namespace std;

namespace fs = std::filesystem;

struct Options {
    string input, output;
    bool check = false;
    bool optimize = false;
    bool debug = false;
};

Options parse_options(int argc, char **argv) {
    if (argc < 3)
        throw Error("usage: alc check FILE | alc emit FILE [-o FILE] [--debug|--release] [--opt] | alc "
                    "export FILE --target cpp");
    const string cmd = argv[1];
    if (cmd != "check" && cmd != "emit" && cmd != "export")
        throw Error("unknown command: " + cmd);
    Options options{argv[2], "", cmd == "check", false};
    for (int i = 3; i < argc; ++i) {
        const string arg = argv[i];
        if (arg == "--opt")
            options.optimize = true;
        else if (arg == "--target" && cmd == "export" && i + 1 < argc) {
            if (string(argv[++i]) != "cpp")
                throw Error("unsupported target: " + string(argv[i]));
        } else if (arg == "--debug")
            options.debug = true;
        else if (arg == "--release")
            options.debug = false;
        else if (arg == "-o" && i + 1 < argc) {
            if (options.check)
                throw Error("check does not accept -o");
            options.output = argv[++i];
            if (options.output.empty())
                throw Error("empty output path");
        } else
            throw Error("unknown option: " + arg);
    }
    return options;
}

void write_cpp(const Options &options, const string &code) {
    if (options.output.empty()) {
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
    ofstream file(dest);
    if (!file)
        throw Error("cannot write " + options.output);
    file << code;
    file.close();
    if (!file)
        throw Error("write failed: " + options.output);
}

int main(int argc, char **argv) {
    try {
        if (argc == 2 && string(argv[1]) == "--version") {
            cout << "alc " << backend::version << "\n";
            return 0;
        }
        const auto options = parse_options(argc, argv);
        ifstream input(options.input, ios::binary);
        if (!input)
            throw Error("cannot open " + options.input);
        auto program = compile_ir(input, options.debug, options.optimize);
        if (!options.check)
            write_cpp(options, backend::AL2CPP{}.generate(program, options.debug));
        return 0;
    } catch (const exception &e) {
        cerr << e.what() << '\n';
        return 1;
    }
}
