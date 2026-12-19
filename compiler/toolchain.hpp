#pragma once

// Shared by check/export, native jobs and doctor. Studio delegates discovery to
// this CLI. No shell, project configuration or changes to the user's PATH.
#include "runner.hpp"
#include <algorithm>
#include <filesystem>
#include <string>
#include <vector>

namespace toolchain {
namespace fs = std::filesystem;
using std::string;

inline fs::path bundledPath() {
#ifdef _WIN32
    std::wstring file(32768, L'\0');
    DWORD n = GetModuleFileNameW(nullptr, file.data(), static_cast<DWORD>(file.size()));
    if (!n || n == file.size())
        throw std::runtime_error("cannot locate ezc.exe");
    file.resize(n);
    return fs::path(file).parent_path() / "toolchain" / "bin" / "clang++.exe";
#else
    return {};
#endif
}

inline bool available(const fs::path &path) {
    std::error_code ec;
    if (!fs::is_regular_file(path, ec))
        return false;
#ifdef _WIN32
    return true;
#else
    return access(path.c_str(), X_OK) == 0;
#endif
}

// PATH entries may be absolute aliases for the project or a subdirectory.
// Test resolved ancestors, including case-insensitive Windows identities.
inline bool inProject(const fs::path &file, const fs::path &project) {
    std::error_code ec;
    if (project.empty() || project == project.root_path())
        return false;
    auto directory = fs::canonical(file, ec).parent_path();
    if (ec)
        return true;
    while (directory != directory.root_path()) {
        if (fs::equivalent(directory, project, ec))
            return true;
        directory = directory.parent_path();
    }
    return false;
}

inline fs::path find(fs::path name, const fs::path &project) {
#ifdef _WIN32
    if (!name.has_extension())
        name += ".exe";
    std::wstring path(32768, L'\0');
    DWORD n = GetEnvironmentVariableW(L"PATH", path.data(), static_cast<DWORD>(path.size()));
    if (n >= path.size())
        throw std::runtime_error("PATH too long");
    path.resize(n);
    constexpr wchar_t split = L';';
#else
    string path = std::getenv("PATH") ? std::getenv("PATH") : "";
    constexpr char split = ':';
#endif
    const auto cwd = fs::current_path();
    for (size_t start = 0; start < path.size();) {
        auto end = path.find(split, start);
        auto part = path.substr(start, end - start);
#ifdef _WIN32
        if (part.size() >= 2 && part.front() == '"' && part.back() == '"')
            part = part.substr(1, part.size() - 2);
#endif
        fs::path dir(part);
        if (dir.is_absolute()) {
            auto file = dir / name;
            if (available(file) && !inProject(file, cwd) && !inProject(file, project))
                return file;
        }
        if (end == string::npos)
            break;
        start = end + 1;
    }
    return {};
}

struct Selection {
    string source = "none";
    fs::path path;
    fs::path bundle = bundledPath();
    string error;
    bool packaged = false;

    string repair() const {
        if (packaged)
            return "Restore the complete toolchain with Full Setup or extract Full Portable again.";
        if (source == "explicit")
            return "Check the selected compiler or reset it to automatic (omit --cxx).";
        return "Use the Full distribution or select a C++20 compiler with --cxx PATH.";
    }
    std::vector<string> command(bool debug) const {
        std::vector<string> args{path.string(), "-std=c++20", debug ? "-O0" : "-O2"};
        if (packaged)
            args.emplace_back("-static");
        return args;
    }
};

inline Selection resolve(const string &requested, const fs::path &project = {}) {
    Selection s;
    std::error_code ec;
    if (!requested.empty()) {
        s.source = "explicit";
        fs::path name(requested);
        if (name.has_parent_path() || name.has_root_name()) {
            s.path = fs::absolute(name);
#ifdef _WIN32
            if (!s.path.has_extension() && !available(s.path))
                s.path += ".exe";
#endif
        } else
            s.path = find(name, project);
        if (s.path.empty() || !available(s.path)) {
            s.error = "Compiler not found: " + requested + ". " + s.repair();
            return s;
        }
        s.packaged = !s.bundle.empty() && fs::equivalent(s.path, s.bundle, ec);
    } else if (!s.bundle.empty()) {
        auto root = s.bundle.parent_path().parent_path();
        if (fs::exists(root) || fs::exists(root.parent_path() / "toolchain.version")) {
            s.source = "bundled";
            s.path = s.bundle;
            s.packaged = true;
        }
    }
    if (s.packaged) {
        // Baseline files for the pinned x86_64 LLVM-MinGW bundle. A real
        // compile/link/run in doctor checks the rest, including DLL loading.
        auto root = s.bundle.parent_path().parent_path();
        for (const auto *file : {"bin/clang++.exe", "bin/clang-23.exe", "bin/ld.lld.exe",
                                 "bin/libLLVM-23.dll", "bin/libclang-cpp.dll", "bin/libc++.dll",
                                 "bin/libunwind.dll", "include/c++/v1/span",
                                 "x86_64-w64-mingw32/lib/libc++.a", "x86_64-w64-mingw32/lib/libunwind.a",
                                 "x86_64-w64-mingw32/lib/crt2.o"}) {
            if (!fs::is_regular_file(root / file, ec) || !fs::file_size(root / file, ec) || ec) {
                s.error = "Missing or damaged toolchain file: " + string(file) + ". " + s.repair();
                break;
            }
        }
    } else if (requested.empty()) {
        for (const auto *name : {"g++", "clang++"}) {
            s.path = find(name, project);
            if (!s.path.empty()) {
                s.source = "system";
                break;
            }
        }
        if (s.path.empty())
            s.error = "No C++ compiler found. " + s.repair();
    }
    return s;
}

inline string failure(const runner::Result &r) {
#ifdef _WIN32
    switch (static_cast<DWORD>(r.exitCode)) {
    case 0xc0000135: return "missing DLL";
    case 0xc000007b: return "invalid executable or incompatible DLL";
    case 0xc0000139: return "missing DLL entry point";
    case 0xc0000142: return "DLL initialization failed";
    }
#endif
    return r.status + " (exit " + std::to_string(r.exitCode) + ") " + r.err + r.out;
}

// Exercise standard headers, language, extension, linker, runtime and I/O.
inline constexpr char probe[] = R"cpp(#include <cstdint>
#include <iostream>
#include <span>
#include <vector>
static_assert(__cplusplus >= 202002L);
static_assert(sizeof(__int128) == 16);
int main() {
    std::vector<std::int64_t> a{1, 2, 3, 4, 5};
    __int128 x = 0;
    for (auto i : std::span(a)) x += (static_cast<__int128>(i) << 64);
    std::cout << static_cast<std::int64_t>(x >> 64);
}
)cpp";
} // namespace toolchain
