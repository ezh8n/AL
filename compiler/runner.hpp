#pragma once

// Process runner for trusted, local batch jobs. An execution limit is not
// a sandbox. The interactive transport in duplex.hpp shares these OS helpers.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string>
#include <system_error>
#include <vector>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <poll.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

namespace runner {
struct Limits {
    std::uint64_t timeMs = 2000, memoryBytes = 0, outputBytes = 1048576;
};
struct Result {
    std::string status;
    int exitCode = -1;
    std::string out, err;
    std::uint64_t wallUs = 0, peakBytes = 0;
};

namespace detail {
inline std::atomic<bool> interrupted{false};
static_assert(std::atomic<bool>::is_always_lock_free);
inline void interrupt(int) { interrupted.store(true, std::memory_order_relaxed); }
#ifdef _WIN32
inline BOOL WINAPI handleConsole(DWORD event) {
    if (event != CTRL_C_EVENT && event != CTRL_BREAK_EVENT) return FALSE;
    interrupt(SIGINT);
    return TRUE;
}
#endif
} // namespace detail

inline bool cancelled() { return detail::interrupted.load(std::memory_order_relaxed); }
inline void installCancellation() {
    detail::interrupted = false;
    std::signal(SIGINT, detail::interrupt);
#ifdef _WIN32
    static const BOOL registered = SetConsoleCtrlHandler(detail::handleConsole, TRUE);
    if (!registered) throw std::runtime_error("cannot register console handler");
#else
    std::signal(SIGTERM, detail::interrupt);
#endif
}

namespace detail {
namespace fs = std::filesystem;
using Clock = std::chrono::steady_clock;

struct Job {
    Limits limits;
    Result result{};
    Clock::time_point start = Clock::now();

    void elapsed() {
        result.wallUs = std::chrono::duration_cast<std::chrono::microseconds>(Clock::now() - start).count();
    }
    void append(std::string &dest, const char *data, std::size_t n) {
        auto left = limits.outputBytes - result.out.size() - result.err.size();
        dest.append(data, static_cast<std::size_t>(std::min<std::uint64_t>(left, n)));
        if (n > left && result.status.empty()) result.status = "OLE";
    }
    bool stop() {
        elapsed();
        if (result.status.empty()) {
            if (cancelled()) result.status = "CANCELLED";
            else if (limits.memoryBytes && result.peakBytes > limits.memoryBytes) result.status = "MLE";
            else if (limits.timeMs && result.wallUs / 1000 >= limits.timeMs) result.status = "TLE";
        }
        return !result.status.empty();
    }
};

#ifdef _WIN32
[[noreturn]] inline void error(const char *where) {
    throw std::system_error(int(GetLastError()), std::system_category(), where);
}
struct Handle {
    HANDLE value = nullptr;
    Handle() = default;
    explicit Handle(HANDLE h) : value(h) {}
    Handle(const Handle &) = delete;
    void close() {
        if (value && value != INVALID_HANDLE_VALUE) CloseHandle(value);
        value = nullptr;
    }
    ~Handle() { close(); }
};

// Quote each argument for the Windows C runtime, including empty strings,
// embedded quotes and a trailing run of backslashes.
inline std::wstring quote(const std::string &arg) {
    std::wstring s = L"\"";
    std::size_t slashes = 0;
    for (wchar_t c : fs::path(arg).wstring()) {
        if (c == L'\\') {
            ++slashes;
            continue;
        }
        s.append(c == L'"' ? 2 * slashes + 1 : slashes, L'\\');
        s += c;
        slashes = 0;
    }
    s.append(2 * slashes, L'\\');
    return s + L'"';
}

struct Pipe {
    Handle reader, writer;
    explicit Pipe(SECURITY_ATTRIBUTES &sa) {
        if (!CreatePipe(&reader.value, &writer.value, &sa, 65536) ||
            !SetHandleInformation(reader.value, HANDLE_FLAG_INHERIT, 0))
            error("CreatePipe");
    }
    bool drain(Job &job, std::string &dest) {
        char buffer[16384];
        bool progress = false;
        // Bound each turn so a continuous producer cannot starve cancellation.
        for (int i = 0; i < 8 && job.result.status != "OLE"; ++i) {
            DWORD available = 0, got = 0;
            if (!PeekNamedPipe(reader.value, nullptr, 0, nullptr, &available, nullptr)) {
                if (GetLastError() == ERROR_BROKEN_PIPE) break;
                error("PeekNamedPipe");
            }
            if (!available) break;
            if (!ReadFile(reader.value, buffer, std::min<DWORD>(available, sizeof buffer), &got, nullptr))
                error("ReadFile");
            if (!got) break;
            job.append(dest, buffer, got);
            progress = true;
        }
        return progress;
    }
};

inline void prepareInput(Handle &file, SECURITY_ATTRIBUTES &sa, const std::string &input) {
    static std::atomic<unsigned> serial{0};
    for (unsigned i = 0; i != 100; ++i) {
        auto name = fs::temp_directory_path() /
                    ("ez-stdin-" + std::to_string(GetCurrentProcessId()) + "-" +
                     std::to_string(++serial) + ".tmp");
        file.value = CreateFileW(name.c_str(), GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ, &sa,
                                 CREATE_NEW, FILE_ATTRIBUTE_TEMPORARY | FILE_FLAG_DELETE_ON_CLOSE, nullptr);
        if (file.value != INVALID_HANDLE_VALUE) break;
        if (GetLastError() != ERROR_FILE_EXISTS) error("temporary input");
    }
    if (file.value == INVALID_HANDLE_VALUE) error("temporary input");
    for (std::size_t pos = 0; pos < input.size();) {
        DWORD written;
        DWORD n = static_cast<DWORD>(std::min<std::size_t>(input.size() - pos, 1 << 20));
        if (!WriteFile(file.value, input.data() + pos, n, &written, nullptr) || !written)
            error("write input");
        pos += written;
    }
    if (!SetFilePointerEx(file.value, {}, nullptr, FILE_BEGIN)) error("rewind input");
}

inline void startWindows(Job &job, const std::vector<std::string> &argv, const fs::path &cwd,
                         Handle &in, Pipe &out, Pipe &err, Handle &group, Handle &process) {
    std::wstring cmd;
    for (const auto &arg : argv) {
        if (!cmd.empty()) cmd += L' ';
        cmd += quote(arg);
    }
    group.value = CreateJobObjectW(nullptr, nullptr);
    if (!group.value) error("CreateJobObject");
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION info{};
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    if (!SetInformationJobObject(group.value, JobObjectExtendedLimitInformation, &info, sizeof info))
        error("configure job");

    // Restrict inherited handles to this job's standard streams.
    STARTUPINFOEXW si{};
    si.StartupInfo.cb = sizeof si;
    si.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
    si.StartupInfo.hStdInput = in.value;
    si.StartupInfo.hStdOutput = out.writer.value;
    si.StartupInfo.hStdError = err.writer.value;
    SIZE_T bytes = 0;
    InitializeProcThreadAttributeList(nullptr, 1, 0, &bytes);
    std::vector<unsigned char> storage(bytes);
    si.lpAttributeList = reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(storage.data());
    if (!InitializeProcThreadAttributeList(si.lpAttributeList, 1, 0, &bytes)) error("initialize handles");
    struct Attributes {
        LPPROC_THREAD_ATTRIBUTE_LIST ptr;
        ~Attributes() { DeleteProcThreadAttributeList(ptr); }
    } attrs{si.lpAttributeList};
    HANDLE inherited[] = {in.value, out.writer.value, err.writer.value};
    if (!UpdateProcThreadAttribute(si.lpAttributeList, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST, inherited,
                                   sizeof inherited, nullptr, nullptr))
        error("inherit handles");

    PROCESS_INFORMATION pi{};
    job.start = Clock::now();
    if (!CreateProcessW(nullptr, cmd.data(), nullptr, nullptr, TRUE,
                        EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW | CREATE_SUSPENDED,
                        nullptr, cwd.c_str(), &si.StartupInfo, &pi))
        error("CreateProcess");
    process.value = pi.hProcess;
    Handle thread(pi.hThread);
    out.writer.close();
    err.writer.close();
    in.close();
    if (!AssignProcessToJobObject(group.value, process.value)) {
        DWORD code = GetLastError();
        TerminateProcess(process.value, 1);
        WaitForSingleObject(process.value, INFINITE);
        throw std::system_error(int(code), std::system_category(), "assign job");
    }
    if (ResumeThread(thread.value) == DWORD(-1)) error("resume child");
}

inline void execute(Job &job, const std::vector<std::string> &argv, const std::string &input,
                    const fs::path &cwd) {
    SECURITY_ATTRIBUTES sa{sizeof(sa), nullptr, TRUE};
    Handle in, group, process;
    prepareInput(in, sa, input);
    Pipe out(sa), err(sa);
    startWindows(job, argv, cwd, in, out, err, group, process);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION info{};
    DWORD delay = 0;
    for (;;) {
        DWORD state = WaitForSingleObject(process.value, delay);
        if (state == WAIT_FAILED) error("wait child");
        bool progress = out.drain(job, job.result.out);
        progress |= err.drain(job, job.result.err);
        if (!QueryInformationJobObject(group.value, JobObjectExtendedLimitInformation, &info,
                                       sizeof info, nullptr))
            error("query job");
        job.result.peakBytes = info.PeakJobMemoryUsed;
        if (job.stop() || state == WAIT_OBJECT_0) break;
        delay = progress ? 0 : 1;
    }
    // Also terminate descendants that outlived a successful direct child.
    if (!TerminateJobObject(group.value, 1)) error("terminate job");
    if (WaitForSingleObject(process.value, INFINITE) != WAIT_OBJECT_0) error("reap child");
    DWORD code = 0;
    if (!GetExitCodeProcess(process.value, &code)) error("exit status");
    job.result.exitCode = static_cast<int>(code);
    out.drain(job, job.result.out);
    err.drain(job, job.result.err);
}
#else
[[noreturn]] inline void error(const char *where) {
    throw std::system_error(errno, std::generic_category(), where);
}
struct Pipe {
    int fd[2]{-1, -1};
    explicit Pipe(bool nonblocking = true) {
        if (pipe2(fd, O_CLOEXEC) < 0) error("pipe");
        if (nonblocking && fcntl(fd[0], F_SETFL, O_NONBLOCK) < 0) {
            int e = errno;
            close(fd[0]);
            close(fd[1]);
            throw std::system_error(e, std::generic_category(), "nonblocking pipe");
        }
    }
    Pipe(const Pipe &) = delete;
    void closeWriter() {
        if (fd[1] >= 0) close(fd[1]);
        fd[1] = -1;
    }
    ~Pipe() {
        close(fd[0]);
        closeWriter();
    }
    void drain(Job &job, std::string &dest) {
        char buffer[16384];
        for (int i = 0; i < 8 && job.result.status != "OLE"; ++i) {
            ssize_t n = read(fd[0], buffer, sizeof buffer);
            if (n == 0 || (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK))) break;
            if (n < 0 && errno == EINTR) continue;
            if (n < 0) error("read output");
            job.append(dest, buffer, static_cast<std::size_t>(n));
        }
    }
};

inline fs::path executable(const std::string &name) {
    if (fs::path(name).is_absolute()) return name;
    if (fs::path(name).has_parent_path()) throw std::runtime_error("expected absolute executable path");
    std::string path = std::getenv("PATH") ? std::getenv("PATH") : "";
    for (std::size_t begin = 0; begin < path.size();) {
        auto end = path.find(':', begin);
        auto dir = fs::path(path.substr(begin, end - begin));
        auto candidate = dir / name;
        if (dir.is_absolute() && access(candidate.c_str(), X_OK) == 0 && fs::is_regular_file(candidate))
            return candidate;
        if (end == std::string::npos) break;
        begin = end + 1;
    }
    throw std::runtime_error("executable not found: " + name);
}

inline std::uint64_t rss(pid_t pid) {
    std::ifstream stat("/proc/" + std::to_string(pid) + "/statm");
    std::uint64_t total, resident;
    if (!(stat >> total >> resident)) return 0;
    return resident * static_cast<std::uint64_t>(sysconf(_SC_PAGESIZE));
}

inline void execute(Job &job, const std::vector<std::string> &argv, const std::string &input,
                    const fs::path &cwd) {
    auto exe = executable(argv.front());
    std::vector<char *> args;
    for (const auto &arg : argv) args.push_back(const_cast<char *>(arg.c_str()));
    args.push_back(nullptr);
    struct Input {
        FILE *file = std::tmpfile();
        ~Input() { if (file) std::fclose(file); }
    } in;
    if (!in.file || std::fwrite(input.data(), 1, input.size(), in.file) != input.size() ||
        std::fseek(in.file, 0, SEEK_SET) != 0)
        error("prepare input");
    const int inputFd = fileno(in.file);
    Pipe out, err, launch(false);
    job.start = Clock::now();
    pid_t pid = fork();
    if (pid < 0) error("fork");
    if (pid == 0) {
        if (setpgid(0, 0) == 0 && chdir(cwd.c_str()) == 0 && dup2(inputFd, STDIN_FILENO) >= 0 &&
            dup2(out.fd[1], STDOUT_FILENO) >= 0 && dup2(err.fd[1], STDERR_FILENO) >= 0) {
            if (inputFd > STDERR_FILENO) close(inputFd);
            execv(exe.c_str(), args.data());
        }
        const int saved = errno;
        const auto sent = write(launch.fd[1], &saved, sizeof saved);
        (void)sent;
        _exit(127);
    }
    struct Group {
        pid_t pid;
        bool reaped = false;
        ~Group() {
            if (!reaped) {
                kill(-pid, SIGKILL);
                kill(pid, SIGKILL);
                while (waitpid(pid, nullptr, 0) < 0 && errno == EINTR) {}
            }
        }
    } child{pid};
    out.closeWriter();
    err.closeWriter();
    launch.closeWriter();
    int failure = 0;
    ssize_t n;
    do { n = read(launch.fd[0], &failure, sizeof failure); } while (n < 0 && errno == EINTR);
    if (n < 0) error("read launch result");
    if (n > 0) throw std::system_error(failure, std::generic_category(), "launch child");
    int status = 0;
    rusage usage{};
    pollfd streams[] = {{out.fd[0], POLLIN, 0}, {err.fd[0], POLLIN, 0}};
    bool stopping = false;
    for (;;) {
        auto done = wait4(pid, &status, stopping ? 0 : WNOHANG, &usage);
        if (done < 0 && errno == EINTR) continue;
        if (done < 0) error("wait4");
        if (done == pid) {
            child.reaped = true;
            kill(-pid, SIGKILL);
            break;
        }
        out.drain(job, job.result.out);
        err.drain(job, job.result.err);
        if (job.limits.memoryBytes)
            job.result.peakBytes = std::max(job.result.peakBytes, rss(pid));
        if (job.stop()) {
            kill(-pid, SIGKILL);
            kill(pid, SIGKILL);
            stopping = true;
            continue;
        }
        if (poll(streams, 2, 1) < 0 && errno != EINTR) error("poll");
    }
    job.result.peakBytes = std::max(job.result.peakBytes, std::uint64_t(usage.ru_maxrss) * 1024);
    job.result.exitCode = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
    out.drain(job, job.result.out);
    err.drain(job, job.result.err);
    job.stop();
}
#endif
} // namespace detail

inline Result run(const std::vector<std::string> &argv, const std::string &input, Limits limits,
                  const std::filesystem::path &cwd) {
    if (cancelled()) return {"CANCELLED", -1, {}, {}, 0, 0};
    detail::Job job{limits};
    try {
        if (argv.empty() || argv.front().empty()) throw std::runtime_error("empty executable");
        for (const auto &arg : argv)
            if (arg.find('\0') != std::string::npos) throw std::runtime_error("NUL in argument");
        detail::execute(job, argv, input, cwd);
        if (job.result.status.empty()) job.result.status = job.result.exitCode ? "RE" : "OK";
    } catch (const std::exception &e) {
        job.elapsed();
        job.result.status = "TOOL_ERROR";
        job.result.err = e.what();
    }
    return std::move(job.result);
}
} // namespace runner
