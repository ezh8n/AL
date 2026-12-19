#include "../compiler/runner.hpp"
#include <iostream>
#include <iterator>
#include <thread>

namespace fs = std::filesystem;
using namespace std::chrono_literals;

// The test executable also acts as a family of tiny trusted solvers.
static int helper(const fs::path &self, int argc, char **argv) {
    const std::string mode = argv[1];
    if (mode == "echo") {
        if (argc != 6 || std::string(argv[2]) != "a b" || std::string(argv[3]) != "" ||
            std::string(argv[4]) != "quote\"slash\\" || std::string(argv[5]) != "$a & x | ;")
            return 10;
        if (!fs::exists("cwd marker")) return 11;
        std::cout << std::cin.rdbuf();
        std::cerr << "stderr";
        return 0;
    }
    if (mode == "error") return 127;
    if (mode == "sleep") {
        std::this_thread::sleep_for(4s);
        return 0;
    }
    if (mode == "mixed") {
        std::cout << "abcd";
        std::cerr << "efghi";
        return 0;
    }
    if (mode == "flood") {
        std::string block(8192, 'x');
        for (;;) std::cerr.write(block.data(), block.size());
    }
    if (mode == "memory") {
        std::vector<unsigned char> pages(48 * 1024 * 1024);
        volatile unsigned char *touch = pages.data();
        for (std::size_t i = 0; i < pages.size(); i += 4096) touch[i] = 1;
        std::this_thread::sleep_for(500ms);
        return touch[0] == 1 ? 0 : 12;
    }
    if (mode == "tree" || mode == "return") {
#ifdef _WIN32
        STARTUPINFOW si{};
        si.cb = sizeof si;
        PROCESS_INFORMATION pi{};
        std::wstring cmd = L"helper grandchild";
        if (!CreateProcessW(self.c_str(), cmd.data(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW,
                            nullptr, nullptr, &si, &pi)) return 20;
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
#else
        pid_t pid = fork();
        if (pid < 0) return 20;
        if (!pid) {
            execl(self.c_str(), self.c_str(), "grandchild", static_cast<char *>(nullptr));
            _exit(21);
        }
#endif
        while (!fs::exists("started")) std::this_thread::sleep_for(1ms);
        std::cout << "ready" << std::flush;
        if (mode == "tree") std::this_thread::sleep_for(4s);
        return 0;
    }
    if (mode == "grandchild") {
        std::ofstream("started") << '1';
        std::this_thread::sleep_for(1200ms);
        std::ofstream("survived") << '1';
        return 0;
    }
    return 42;
}

static void check(bool ok, const std::string &message) {
    if (!ok) throw std::runtime_error(message);
}

int main(int argc, char **argv) {
    try {
        auto self = fs::absolute(argv[0]);
        if (argc > 1) return helper(self, argc, argv);
        runner::installCancellation();
        auto nonce = std::chrono::steady_clock::now().time_since_epoch().count();
        auto dir = fs::temp_directory_path() / ("ez runner " + std::to_string(nonce));
        check(fs::create_directory(dir), "temporary directory");
        struct Cleanup {
            fs::path dir;
            ~Cleanup() {
                std::error_code ec;
                fs::remove_all(dir, ec);
            }
        } cleanup{dir};
        std::ofstream(dir / "cwd marker") << '1';
        int jobs = 0;
        auto run = [&](std::vector<std::string> command, const std::string &want,
                       runner::Limits limits = {}, const std::string &input = "") {
            auto r = runner::run(command, input, limits, dir);
            ++jobs;
            check(r.status == want, command.back() + " expected " + want + ", got " + r.status +
                  ", exit " + std::to_string(r.exitCode) + ", peak " + std::to_string(r.peakBytes) +
                  ", stderr " + r.err.substr(0, 160));
            if (want != "TOOL_ERROR")
                check(r.out.size() + r.err.size() <= limits.outputBytes, "combined output cap");
            return r;
        };
        auto task = [&](const std::string &mode) {
            return std::vector<std::string>{self.string(), mode};
        };
        auto echo = task("echo");
        echo.insert(echo.end(), {"a b", "", "quote\"slash\\", "$a & x | ;"});
        std::string input(200000, 'a');
        input[7] = '\0';
        auto e = run(echo, "OK", {}, input);
        check(e.out == input && e.err == "stderr" && e.exitCode == 0 && e.wallUs > 0, "I/O");
        check(run(task("error"), "RE").exitCode == 127, "preserve exit code");
        run({(dir / "no executable").string()}, "TOOL_ERROR");
        run({"g++", "--version"}, "OK", {10000});
        run(task("sleep"), "TLE", {100});
        run(task("mixed"), "OK", {2000, 0, 9});
        run(task("mixed"), "OLE", {2000, 0, 8});
        run(task("flood"), "OLE", {2000, 0, 70000});
        constexpr std::uint64_t limit = 24 * 1024 * 1024;
        auto mem = run(task("memory"), "MLE", {3000, limit});
        check(mem.peakBytes > limit, "MLE needs measured evidence");
        for (const auto &mode : {"tree", "return"}) {
            bool timeout = std::string(mode) == "tree";
            auto result = run(task(mode), timeout ? "TLE" : "OK", {timeout ? 650u : 2500u});
            check(result.out == "ready" && fs::exists(dir / "started"), "grandchild did not start");
            std::this_thread::sleep_for(1300ms);
            check(!fs::exists(dir / "survived"), "grandchild survived group cleanup");
            fs::remove(dir / "started");
        }
        std::jthread cancel([] {
            std::this_thread::sleep_for(100ms);
            std::raise(SIGINT);
        });
        run(task("sleep"), "CANCELLED");
        cancel.join();
        check(runner::cancelled(), "interruption not recorded");
        run(task("mixed"), "CANCELLED");
        runner::installCancellation();
        run(task("mixed"), "OK");
        std::cout << "PASS: " << jobs << " runner jobs, memory peak " << mem.peakBytes
                  << " bytes, child and descendant cleanup, cancellation\n";
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
