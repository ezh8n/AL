#pragma once
#include "runner.hpp"
#include <deque>
#include <utility>

namespace runner {
struct Message {
    bool fromJudge;
    std::string bytes;
    std::uint64_t atUs, deliveryUs;
    bool delivered = false;
};
struct Duplex {
    Result solution, judge;
    std::vector<Message> messages;
    std::string status, reason;
    bool truncated = false;
};

namespace relay {
using detail::Clock;
using detail::error;
using detail::Pipe;
using std::string;
using std::uint64_t;
namespace fs = std::filesystem;

// The parent never waits on a blocking write. Each child sees ordinary
// blocking standard streams and has its own process group and resource budget.
struct Child {
    detail::Job job;
    bool exited = false, eof = false, errEof = false;
    explicit Child(Limits limits) : job{limits} {}
    Child(const Child &) = delete;

#ifdef _WIN32
    SECURITY_ATTRIBUTES sa{sizeof(sa), nullptr, TRUE};
    Pipe output{sa}, diagnostic{sa};
    detail::Handle group, process, input, ready;
    OVERLAPPED op{};
    // A pending write must own stable storage while more stdout arrives.
    string pending;

    void start(const std::vector<string> &args, const fs::path &cwd) {
        static std::atomic<unsigned> serial{0};
        auto name = L"\\\\.\\pipe\\ez-duplex-" + std::to_wstring(GetCurrentProcessId()) +
                    L"-" + std::to_wstring(++serial);
        input.value = CreateNamedPipeW(name.c_str(), PIPE_ACCESS_OUTBOUND | FILE_FLAG_OVERLAPPED |
                                       FILE_FLAG_FIRST_PIPE_INSTANCE, PIPE_TYPE_BYTE | PIPE_WAIT |
                                       PIPE_REJECT_REMOTE_CLIENTS, 1, 65536, 65536, 0, nullptr);
        if (input.value == INVALID_HANDLE_VALUE) error("create interactive stdin");
        detail::Handle reader(CreateFileW(name.c_str(), GENERIC_READ, 0, &sa, OPEN_EXISTING, 0, nullptr));
        if (reader.value == INVALID_HANDLE_VALUE) error("open interactive stdin");
        ready.value = CreateEventW(nullptr, TRUE, FALSE, nullptr);
        if (!ready.value) error("create write event");
        detail::startWindows(job, args, cwd, reader, output, diagnostic, group, process);
    }
    static bool broken(DWORD code) {
        return code == ERROR_BROKEN_PIPE || code == ERROR_NO_DATA || code == ERROR_PIPE_NOT_CONNECTED;
    }
    int receive(Pipe &pipe, char *data, int size) {
        DWORD available = 0, got = 0;
        if (!PeekNamedPipe(pipe.reader.value, nullptr, 0, nullptr, &available, nullptr)) {
            if (broken(GetLastError())) return -1;
            error("peek interactive output");
        }
        if (!available) return exited ? -1 : 0;
        if (!ReadFile(pipe.reader.value, data, std::min<DWORD>(size, available), &got, nullptr)) {
            if (broken(GetLastError())) return -1;
            error("read interactive output");
        }
        return got ? int(got) : -1;
    }
    void closeInput() {
        if (!pending.empty()) {
            CancelIoEx(input.value, &op);
            DWORD ignored;
            GetOverlappedResult(input.value, &op, &ignored, TRUE);
            pending.clear();
        }
        input.close();
    }
    std::size_t send(const char *bytes, std::size_t size) {
        if (!input.value) return 0;
        DWORD n = 0;
        if (!pending.empty()) {
            if (GetOverlappedResult(input.value, &op, &n, FALSE)) {
                pending.clear();
                return n;
            }
            if (GetLastError() == ERROR_IO_INCOMPLETE) return 0;
        } else {
            if (!size || exited) return 0;
            pending.assign(bytes, size);
            op = {};
            op.hEvent = ready.value;
            ResetEvent(ready.value);
            if (WriteFile(input.value, pending.data(), DWORD(size), &n, &op)) {
                pending.clear();
                return n;
            }
            if (GetLastError() == ERROR_IO_PENDING) return 0;
        }
        DWORD code = GetLastError();
        pending.clear();
        if (!broken(code))
            throw std::system_error(int(code), std::system_category(), "write interactive input");
        input.close();
        return 0;
    }
    void pollExit() {
        if (exited) return;
        DWORD state = WaitForSingleObject(process.value, 0);
        if (state == WAIT_FAILED) error("wait interactive child");
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION info{};
        if (!QueryInformationJobObject(group.value, JobObjectExtendedLimitInformation, &info,
                                       sizeof info, nullptr))
            error("query interactive job");
        job.result.peakBytes = info.PeakJobMemoryUsed;
        if (state == WAIT_OBJECT_0) {
            DWORD code;
            if (!GetExitCodeProcess(process.value, &code)) error("interactive exit code");
            job.result.exitCode = static_cast<int>(code);
            exited = true;
            if (!TerminateJobObject(group.value, 1)) error("clean up interactive job");
        }
        job.stop();
    }
    void terminate() {
        if (!exited && process.value) {
            TerminateJobObject(group.value, 1);
            WaitForSingleObject(process.value, INFINITE);
            exited = true;
            job.elapsed();
        }
        closeInput();
    }
#else
    Pipe output, diagnostic, input{false};
    pid_t pid = -1;
    void start(const std::vector<string> &args, const fs::path &cwd) {
        const auto exe = detail::executable(args.front());
        std::vector<char *> argv;
        for (const auto &s : args) argv.push_back(const_cast<char *>(s.c_str()));
        argv.push_back(nullptr);
        if (fcntl(input.fd[1], F_SETFL, O_NONBLOCK) < 0) error("interactive stdin flags");
        Pipe launch(false);
        job.start = Clock::now();
        pid = fork();
        if (pid < 0) error("fork interactive child");
        if (pid == 0) {
            if (setpgid(0, 0) == 0 && chdir(cwd.c_str()) == 0 &&
                dup2(input.fd[0], STDIN_FILENO) >= 0 && dup2(output.fd[1], STDOUT_FILENO) >= 0 &&
                dup2(diagnostic.fd[1], STDERR_FILENO) >= 0)
                execv(exe.c_str(), argv.data());
            const int saved = errno;
            const auto sent = write(launch.fd[1], &saved, sizeof saved);
            (void)sent;
            _exit(127);
        }
        close(input.fd[0]);
        input.fd[0] = -1;
        output.closeWriter();
        diagnostic.closeWriter();
        launch.closeWriter();
        int failure = 0;
        ssize_t n;
        do { n = read(launch.fd[0], &failure, sizeof failure); } while (n < 0 && errno == EINTR);
        if (n < 0) error("read interactive launch result");
        if (n > 0) throw std::system_error(failure, std::generic_category(), "launch interactive child");
    }
    int receive(Pipe &pipe, char *data, int size) {
        ssize_t n;
        do { n = read(pipe.fd[0], data, size); } while (n < 0 && errno == EINTR);
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return exited ? -1 : 0;
        if (n < 0) error("read interactive output");
        return n ? int(n) : -1;
    }
    void closeInput() { input.closeWriter(); }
    std::size_t send(const char *bytes, std::size_t size) {
        if (input.fd[1] < 0 || exited || !size) return 0;
        ssize_t n = write(input.fd[1], bytes, size);
        if (n >= 0) return std::size_t(n);
        if (errno == EPIPE) closeInput();
        else if (errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR)
            error("write interactive input");
        return 0;
    }
    void pollExit() {
        if (exited) return;
        int status = 0;
        rusage use{};
        pid_t done = wait4(pid, &status, WNOHANG, &use);
        if (done < 0 && errno != EINTR) error("wait interactive child");
        if (done == pid) {
            exited = true;
            kill(-pid, SIGKILL);
            job.result.exitCode = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
            job.result.peakBytes = std::max(job.result.peakBytes, uint64_t(use.ru_maxrss) * 1024);
        } else if (job.limits.memoryBytes) {
            job.result.peakBytes = std::max(job.result.peakBytes, detail::rss(pid));
        }
        job.stop();
    }
    void terminate() {
        if (!exited && pid > 0) {
            kill(-pid, SIGKILL);
            kill(pid, SIGKILL);
            int status;
            rusage use{};
            while (wait4(pid, &status, 0, &use) < 0 && errno == EINTR) {}
            job.result.peakBytes = std::max(job.result.peakBytes, uint64_t(use.ru_maxrss) * 1024);
            exited = true;
            job.elapsed();
        }
        closeInput();
    }
#endif
    ~Child() { terminate(); }
    bool finished() const { return exited && eof && errEof; }
};

#ifndef _WIN32
// Install only after exec so neither program inherits the parent's SIGPIPE policy.
struct IgnorePipe {
    struct sigaction saved{};
    IgnorePipe() {
        struct sigaction action{};
        action.sa_handler = SIG_IGN;
        sigemptyset(&action.sa_mask);
        if (sigaction(SIGPIPE, &action, &saved) < 0) error("ignore SIGPIPE");
    }
    ~IgnorePipe() { sigaction(SIGPIPE, &saved, nullptr); }
};
#endif

struct Session {
    Duplex &log;
    uint64_t idleMs;
    Clock::time_point start = Clock::now(), lastLine = start;
    bool lastJudge = false, missed = false;
    bool expired(Clock::time_point at) const {
        return idleMs && uint64_t(std::chrono::duration_cast<std::chrono::milliseconds>(
                   at - lastLine).count()) >= idleMs;
    }
    uint64_t now() const {
        return std::chrono::duration_cast<std::chrono::microseconds>(Clock::now() - start).count();
    }
};

struct Direction {
    Child &source, &peer;
    Session &session;
    bool fromJudge;
    // Byte offsets into source.job.result.out keep pending data bounded by
    // that child's output limit, even if the peer is not currently reading.
    std::size_t scanned = 0, framed = 0, written = 0;
    std::deque<std::pair<std::size_t, std::size_t>> receipts{};

    void record(std::size_t end, bool full) {
        auto &log = session.log;
        if (log.messages.size() < 4096) {
            if (full) receipts.emplace_back(end, log.messages.size());
            auto bytes = source.job.result.out.substr(framed, end - framed);
            log.messages.push_back({fromJudge, std::move(bytes), session.now(), 0});
        } else {
            log.truncated = true;
        }
        framed = end;
        session.lastJudge = fromJudge;
        if (full) {
            auto at = Clock::now();
            // A line first observed after the deadline cannot reset it.
            session.missed |= session.expired(at);
            session.lastLine = at;
        }
    }
    bool drain(bool stderrStream) {
        bool &eof = stderrStream ? source.errEof : source.eof;
        auto &pipe = stderrStream ? source.diagnostic : source.output;
        auto &job = source.job;
        string &data = stderrStream ? job.result.err : job.result.out;
        bool progress = false;
        char block[16384];
        // Bound the work per turn; continuous output cannot starve the other
        // stream, timeout checks or cancellation.
        for (int i = 0; i < 8 && !eof; ++i) {
            const int n = source.receive(pipe, block, sizeof block);
            if (n == 0) break;
            progress = true;
            if (n < 0) {
                eof = true;
                if (!stderrStream && framed < data.size()) record(data.size(), false);
                break;
            }
            job.append(data, block, std::size_t(n));
            if (!stderrStream) {
                for (auto pos = data.find('\n', scanned); pos != string::npos; pos = data.find('\n', pos + 1))
                    record(pos + 1, true);
                scanned = data.size();
            }
            if (job.result.status == "OLE") {
                session.log.truncated = true;
                break;
            }
        }
        return progress;
    }
    bool forward(bool submit = true) {
        auto &data = source.job.result.out;
        const auto size = submit ? std::min<std::size_t>(framed - written, 16384) : 0;
        const auto n = peer.send(data.data() + written, size);
        written += n;
        if (n) {
            auto at = session.now();
            while (!receipts.empty() && receipts.front().first <= written) {
                auto &msg = session.log.messages[receipts.front().second];
                msg.deliveryUs = at - msg.atUs;
                msg.delivered = true;
                receipts.pop_front();
            }
        }
        // EOF also releases a final unterminated fragment, never a complete turn.
        if (source.eof && written == framed) peer.closeInput();
        return n != 0;
    }
};

inline void start(Child &p, const std::vector<string> &cmd) {
    if (cmd.empty() || cmd.front().empty()) throw std::runtime_error("empty interactive executable");
    for (const auto &arg : cmd)
        if (arg.find('\0') != string::npos) throw std::runtime_error("NUL in interactive argument");
    const auto exe = fs::path(cmd.front());
    p.start(cmd, exe.is_absolute() ? exe.parent_path() : fs::current_path());
}

inline void execute(Duplex &log, const std::vector<string> &solutionCmd,
                    const std::vector<string> &judgeCmd, Limits limits, uint64_t idleMs) {
    Session session{log, idleMs};
    Child solution(limits), judge(limits);
    start(solution, solutionCmd);
    start(judge, judgeCmd);
    // Spawning a peer consumes wall time, but the pipe pair cannot yet
    // exchange messages. Start the independent idle deadline here.
    session.lastLine = Clock::now();
#ifndef _WIN32
    IgnorePipe ignore;
#endif
    Direction a{solution, judge, session, false}, b{judge, solution, session, true};
    for (;;) {
        solution.pollExit();
        judge.pollExit();
        bool progress = false;
#ifdef _WIN32
        // Reap overlapped completions before timestamping a possible response,
        // even when both direct children have already exited.
        progress |= a.forward(false);
        progress |= b.forward(false);
#endif
        // Preserve bursts. Read the last speaker again first, drain every
        // complete line already present and only then let either peer reply.
        auto &first = session.lastJudge ? b : a;
        auto &other = session.lastJudge ? a : b;
        progress |= first.drain(false);
        progress |= other.drain(false);
        progress |= a.drain(true);
        progress |= b.drain(true);
        if (cancelled()) {
            log.status = "CANCELLED";
            log.reason = "both";
        } else if (!solution.job.result.status.empty() || !judge.job.result.status.empty()) {
            bool solver = !solution.job.result.status.empty();
            log.status = solver ? solution.job.result.status : judge.job.result.status;
            log.reason = solver ? "solution" : "judge";
        } else if (session.missed || session.expired(Clock::now())) {
            log.status = "IDLE";
            log.reason = "both";
        } else if (solution.finished() && judge.finished()) {
            log.status = "OK";
        }
        if (!log.status.empty()) break;
        progress |= a.forward();
        progress |= b.forward();
        if (progress) continue;
#ifdef _WIN32
        if (Clock::now() - session.lastLine < std::chrono::microseconds(300))
            SwitchToThread();
        else
            Sleep(1);
#else
        pollfd fds[] = {
            {solution.eof ? -1 : solution.output.fd[0], POLLIN, 0},
            {judge.eof ? -1 : judge.output.fd[0], POLLIN, 0},
            {solution.errEof ? -1 : solution.diagnostic.fd[0], POLLIN, 0},
            {judge.errEof ? -1 : judge.diagnostic.fd[0], POLLIN, 0},
            {!judge.exited && a.framed > a.written ? judge.input.fd[1] : -1, POLLOUT, 0},
            {!solution.exited && b.framed > b.written ? solution.input.fd[1] : -1, POLLOUT, 0},
        };
        if (poll(fds, 6, 2) < 0 && errno != EINTR) error("poll interactive pipes");
#endif
    }
    for (auto *p : {&solution, &judge}) {
        auto &r = p->job.result;
        if (!p->exited) {
            if (r.status.empty()) r.status = log.reason == "both" ? log.status : "KILLED";
            p->terminate();
        }
    }
    // Collect buffered diagnostics on cancellation and limit violations too.
    for (auto *direction : {&a, &b}) {
        auto &p = direction->source;
        while (!p.finished() && p.job.result.status != "OLE") {
            direction->drain(false);
            direction->drain(true);
        }
        if (direction->framed < p.job.result.out.size())
            direction->record(p.job.result.out.size(), false);
        if (p.job.result.status.empty())
            p.job.result.status = p.job.result.exitCode ? "RE" : "OK";
    }
    log.solution = std::move(solution.job.result);
    log.judge = std::move(judge.job.result);
}
} // namespace relay

inline Duplex duplex(const std::vector<std::string> &solutionCmd,
                     const std::vector<std::string> &judgeCmd, Limits limits, std::uint64_t idleMs) {
    Duplex log;
    if (cancelled()) {
        log.status = log.solution.status = log.judge.status = "CANCELLED";
        log.reason = "both";
        return log;
    }
    try {
        relay::execute(log, solutionCmd, judgeCmd, limits, idleMs);
    } catch (const std::exception &e) {
        log.status = log.solution.status = log.judge.status = "TOOL_ERROR";
        log.reason = e.what();
    }
    return log;
}
} // namespace runner
