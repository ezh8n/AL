// Linux-only measurement of one trusted command. Use a small launcher so the
// Python driver's resident memory before exec does not set the child's peak.
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

static long long micros(timeval value) {
    return value.tv_sec * 1000000LL + value.tv_usec;
}

int main(int argc, char** argv) {
    if (argc < 2) return 2;
    using namespace std::chrono;
    const auto start = steady_clock::now();
    const auto child = fork();
    if (child < 0) return 2;
    if (child == 0) {
        execvp(argv[1], argv + 1);
        std::perror(argv[1]);
        _exit(127);
    }
    int status;
    rusage usage{};
    while (wait4(child, &status, 0, &usage) < 0) {
        if (errno != EINTR) return 2;
    }
    const auto elapsed = duration_cast<nanoseconds>(steady_clock::now() - start);
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) return 1;
    std::fprintf(stderr, "\n%lld %lld %lld %lld\n",
                 static_cast<long long>(elapsed.count()), micros(usage.ru_utime),
                 micros(usage.ru_stime), usage.ru_maxrss * 1024LL);
}
