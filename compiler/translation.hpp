#pragma once
#include "cpp_source.hpp"
#include "pipeline.hpp"
#include "ez2cpp.hpp"

namespace driver {
namespace fs = std::filesystem;

// C++ definitions accompany a translation. They are never treated as ez
// instructions or analyzed by the optimizer.
struct Translation {
    interop::Source source;
    ir::Program program;
    bool debug;

    Translation(const std::string &raw, const fs::path &origin, bool checked, bool optimize, bool trace = false, bool reference = false)
        : source(interop::extract(raw, origin)), debug(checked) {
        std::istringstream input(source.ez);
        program = compile_ir(input, debug, optimize, trace, origin, &source.dependencies, reference);
    }
    bool mixed() const {
        return !source.cpp.empty() || std::any_of(program.functions.begin(), program.functions.end(),
                                                  [](const auto &f) { return f.external; });
    }
    std::string cpp(bool profile = false, bool columns = false) const {
        return backend::CppEmitter().generate(program, debug, source.cpp, profile, columns);
    }
};

inline void protect(const interop::Source &source, const fs::path &output) {
    if (output.empty() || !fs::exists(output))
        return;
    for (const auto &path : source.dependencies)
        if (fs::equivalent(output, path))
            throw Error("cannot overwrite a C++ header: " + path.string());
}
} // namespace driver
