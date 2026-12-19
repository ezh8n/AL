#include "../compiler/duplex.hpp"
#include <iostream>
#include <iterator>
#include <thread>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace fs = std::filesystem;
using namespace std::chrono_literals;
using std::string;

static void check(bool ok, const string &label) {
    if (!ok) throw std::runtime_error(label);
}

// This executable doubles as both peers. Byte mode keeps CR, LF and NUL
// observable without CRT translations in these fixtures.
static int helper(int argc, char **argv) {
#ifdef _WIN32
    for (int fd : {0, 1, 2}) _setmode(fd, _O_BINARY);
#endif
    const string mode = argv[1];
    string s;
    if (mode == "judge") {
        std::cerr << "judge diagnostic";
        std::cout << "ready\r\n" << std::flush;
        if (!std::getline(std::cin, s) || s != string("a\0b", 3)) return 9;
        std::cout << "answer\n" << std::flush;
        return 0;
    }
    if (mode == "solver") {
        if (!std::getline(std::cin, s) || s != "ready\r") return 8;
        std::cerr << "solver diagnostic";
        std::cout << string("a\0b\n", 4) << std::flush;
        return std::getline(std::cin, s) && s == "answer" ? 0 : 7;
    }
    if (mode == "large") {
        std::cout << string(512 * 1024, 'x') << std::endl;
        std::cerr << string(128 * 1024, 'e');
        return std::getline(std::cin, s) && s == string(512 * 1024, 'x') ? 0 : 1;
    }
    if (mode == "burst") {
        for (int round = 0; round < 32; ++round) {
            std::cout << "one\ntwo\n" << std::flush;
            if (!std::getline(std::cin, s) || s != "one" || !std::getline(std::cin, s) || s != "two")
                return 1;
        }
        return 0;
    }
    if (mode == "reply") {
        while (std::getline(std::cin, s)) std::cout << s << std::endl;
        return 0;
    }
    if (mode == "partial") {
        std::cout << "unfinished";
        return 0;
    }
    if (mode == "expect-partial") {
        s.assign(std::istreambuf_iterator<char>(std::cin), {});
        return s == "unfinished" ? 0 : 1;
    }
    if (mode == "many") {
        for (int i = 0; i < 5000; ++i) std::cout << i << '\n';
        return 0;
    }
    if (mode == "consume") {
        for (int i = 0; i < 5000; ++i)
            if (!std::getline(std::cin, s) || s != std::to_string(i)) return 1;
        return std::cin.get() == EOF ? 0 : 2;
    }
    if (mode == "exit") return 7;
    if (mode == "eof") return std::cin.get() == EOF ? 0 : 1;
    if (mode == "noise") {
        for (;;) {
            std::cout << 'x' << std::flush;
            std::cerr << 'e';
            std::this_thread::sleep_for(5ms);
        }
    }
    if (mode == "flood") {
        string line(16383, 'x');
        for (;;) std::cout << line << std::endl;
    }
    if (mode == "memory") {
        std::vector<unsigned char> allocation(48 * 1024 * 1024);
        volatile auto *bytes = allocation.data();
        for (std::size_t i = 0; i < allocation.size(); i += 4096) bytes[i] = 1;
        std::this_thread::sleep_for(1s);
        return bytes[0] == 1 ? 0 : 2;
    }
    if (mode == "sleep") {
        std::this_thread::sleep_for(5s);
        return 0;
    }
    if (mode == "descendant" && argc == 3) {
        std::ofstream(fs::path(argv[2]) / "ready") << "1";
        std::this_thread::sleep_for(900ms);
        std::ofstream(fs::path(argv[2]) / "escaped") << "1";
        return 0;
    }
    if (mode == "tree" && argc == 3) {
#ifdef _WIN32
        STARTUPINFOW si{};
        si.cb = sizeof si;
        PROCESS_INFORMATION pi{};
        auto cmd = L"child descendant " + runner::detail::quote(argv[2]);
        if (!CreateProcessW(fs::path(argv[0]).c_str(), cmd.data(), nullptr, nullptr,
                            FALSE, CREATE_NO_WINDOW, nullptr, nullptr, &si, &pi)) return 3;
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
#else
        pid_t pid = fork();
        if (pid < 0) return 3;
        if (!pid) {
            execl(argv[0], argv[0], "descendant", argv[2], static_cast<char *>(nullptr));
            _exit(4);
        }
#endif
        while (!fs::exists(fs::path(argv[2]) / "ready")) std::this_thread::sleep_for(1ms);
        return 0;
    }
    return 99;
}

int main(int argc, char **argv) {
    try {
        if (argc > 1) return helper(argc, argv);
        auto exe = fs::absolute(argv[0]).string();
        runner::installCancellation();
        int count = 0;
        auto run = [&](string left, string right, string want, runner::Limits limits = {6000},
                       std::uint64_t idle = 3000) {
            ++count;
            auto d = runner::duplex({exe, left}, {exe, right}, limits, idle);
            auto desc = left + "/" + right + ": " + d.status + " " + d.reason +
                        " " + d.solution.status + " " + d.judge.status;
            check(d.status == want, desc);
            for (auto *result : {&d.solution, &d.judge}) {
                check(result->out.size() + result->err.size() <= limits.outputBytes, desc + " cap");
                if (want == "OK" && right != "exit") check(result->exitCode == 0, desc + " exit");
            }
            std::uint64_t arrival = 0;
            for (const auto &msg : d.messages) {
                check(msg.atUs >= arrival && !msg.bytes.empty(), desc + " order");
                arrival = msg.atUs;
                if (msg.delivered) check(msg.bytes.back() == '\n', desc + " fragment");
            }
            return d;
        };
        auto pair = run("solver", "judge", "OK");
        check(pair.messages.size() == 3 && !pair.truncated, "three messages");
        check(pair.solution.err == "solver diagnostic" && pair.judge.err == "judge diagnostic", "stderr");
        check(pair.messages[0].bytes == "ready\r\n" && pair.messages[1].bytes == string("a\0b\n", 4),
              "raw bytes");
        for (int i = 0; i < 3; ++i)
            check(pair.messages[i].delivered && pair.messages[i].fromJudge == (i != 1), "delivery");
        auto both = run("large", "large", "OK");
        check(both.messages.size() == 2 && both.messages[0].delivered && both.messages[1].delivered &&
              both.solution.err.size() == 131072 && both.judge.err.size() == 131072, "simultaneous flood");
        auto burst = run("burst", "reply", "OK");
        check(burst.messages.size() == 128, "burst size");
        for (std::size_t i = 0; i < burst.messages.size(); ++i)
            check(burst.messages[i].fromJudge == (i % 4 >= 2), "two queries before response");
        auto eof = run("partial", "expect-partial", "OK");
        check(eof.messages.size() == 1 && !eof.messages[0].delivered &&
              eof.messages[0].bytes == "unfinished", "partial EOF");
        auto many = run("many", "consume", "OK");
        check(many.truncated && many.messages.size() == 4096 && many.messages.back().bytes == "4095\n",
              "metadata cap does not stop the relay");
        auto rejected = run("eof", "exit", "OK");
        check(rejected.solution.exitCode == 0 && rejected.judge.exitCode == 7 &&
              rejected.judge.status == "RE", "preserve judge status");
        auto idle = run("noise", "sleep", "IDLE", {3000}, 400);
        check(idle.messages.size() == 1 && !idle.messages[0].delivered && !idle.solution.err.empty(),
              "stderr and partial bytes must not reset idle");
        run("sleep", "sleep", "TLE", {200}, 2000);
        auto large = run("sleep", "flood", "OLE", {3000, 0, 131073});
        check(large.reason == "judge" && large.judge.out.size() == 131073 && large.truncated, "judge OLE");
        auto memory = run("memory", "sleep", "MLE", {4000, 24 * 1024 * 1024});
        check(memory.reason == "solution" && memory.solution.peakBytes > 24 * 1024 * 1024, "solver MLE");

        auto dir = fs::temp_directory_path() / ("ez duplex " + std::to_string(
                       std::chrono::steady_clock::now().time_since_epoch().count()));
        check(fs::create_directory(dir), "fresh fixture");
        struct Cleanup {
            fs::path path;
            ~Cleanup() { std::error_code ec; fs::remove_all(path, ec); }
        } cleanup{dir};
        auto missing = runner::duplex({exe, "sleep"}, {(dir / "missing").string()}, {}, 1000);
        check(missing.status == "TOOL_ERROR", "launch failure");
        auto tree = runner::duplex({exe, "tree", dir.string()}, {exe, "eof"}, {5000}, 3000);
        check(tree.status == "OK" && tree.solution.exitCode == 0 && fs::exists(dir / "ready"), "tree");
        std::this_thread::sleep_for(1000ms);
        check(!fs::exists(dir / "escaped"), "descendant cleanup");
        std::jthread interrupt([] {
            std::this_thread::sleep_for(200ms);
            std::raise(SIGINT);
        });
        run("sleep", "sleep", "CANCELLED");
        std::cout << "PASS: " << count + 2 << " duplex sessions, simultaneous I/O, EOF, bursts, limits,"
                  << " cancellation and descendants\n";
    } catch (const std::exception &e) {
        std::cerr << "FAIL: " << e.what() << '\n';
        return 1;
    }
}
