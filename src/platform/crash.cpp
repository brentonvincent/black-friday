// Crash reports and program paths. The handler only uses calls that are safe inside a signal.
#include "platform/platform.h"
#include <atomic>
#include <csignal>
#include <ctime>
#include <execinfo.h>
#include <fcntl.h>
#include <pthread.h>
#include <thread>
#include <unistd.h>
namespace bf {
static char g_path[1024], g_version[64]; struct Note { char key[16], value[96]; }; static Note g_notes[8];

static void put(int fd, const char* s) { size_t n = std::strlen(s); while (n) { ssize_t k = write(fd, s, n); if (k <= 0) return; s += k; n -= (size_t)k; } }
static void put_num(int fd, unsigned long v, unsigned base) { char b[32]; int i = 31; b[i] = 0; do { b[--i] = "0123456789abcdef"[v % base]; v /= base; } while (v && i > 0); put(fd, b + i); }
static const char* sig_name(int s) { switch (s) { case SIGSEGV: return "memory access error (SIGSEGV)"; case SIGABRT: return "stopped by a failed check (SIGABRT)"; case SIGFPE: return "arithmetic error (SIGFPE)"; case SIGILL: return "illegal instruction (SIGILL)"; case SIGBUS: return "bus error (SIGBUS)"; } return "signal"; }
static void on_crash(int sig, siginfo_t* info, void*) {
    void* frames[64]; int n = backtrace(frames, 64); int fds[2] = {STDERR_FILENO, open(g_path, O_WRONLY | O_CREAT | O_TRUNC, 0644)};
    for (int fd : fds) {
        if (fd < 0) continue;
        put(fd, "Black Friday "); put(fd, g_version); put(fd, " crashed: "); put(fd, sig_name(sig)); put(fd, " at address 0x"); put_num(fd, (unsigned long)info->si_addr, 16); put(fd, "\ntime (unix) "); put_num(fd, (unsigned long)::time(nullptr), 10); put(fd, "\n");
        for (auto& k : g_notes) if (k.key[0]) { put(fd, k.key); put(fd, ": "); put(fd, k.value); put(fd, "\n"); }
        put(fd, "call stack:\n"); backtrace_symbols_fd(frames, n, fd);
    }
    if (fds[1] >= 0) { close(fds[1]); put(STDERR_FILENO, "saved to "); put(STDERR_FILENO, g_path); put(STDERR_FILENO, "\n"); }
    signal(sig, SIG_DFL); raise(sig);                       // let the system keep its own core dump as well
}
void plat_crash_log(const std::string& path, const std::string& version) {
    std::snprintf(g_path, sizeof g_path, "%s", path.c_str()); std::snprintf(g_version, sizeof g_version, "%s", version.c_str());
    void* warm[4]; backtrace(warm, 4);                      // loads the unwinder now; it must not be loaded inside the handler
    alignas(16) static char stack[64 * 1024]; stack_t ss{}; ss.ss_sp = stack; ss.ss_size = sizeof stack; sigaltstack(&ss, nullptr);
    struct sigaction sa{}; sa.sa_sigaction = on_crash; sa.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_RESETHAND; sigemptyset(&sa.sa_mask);
    for (int s : {SIGSEGV, SIGABRT, SIGFPE, SIGILL, SIGBUS}) sigaction(s, &sa, nullptr);
}
static std::atomic<u32> g_beat{0}; static std::atomic<const char*> g_doing{"starting"}; static pthread_t g_main;
static void on_stuck(int) { void* frames[64]; int n = backtrace(frames, 64); put(STDERR_FILENO, "call stack of the main thread:\n"); backtrace_symbols_fd(frames, n, STDERR_FILENO); _exit(4); }
void plat_alive(const char* doing) { g_doing.store(doing, std::memory_order_relaxed); g_beat.fetch_add(1, std::memory_order_relaxed); }
void plat_watchdog(int seconds) {
    if (seconds <= 0) return;
    g_main = pthread_self(); struct sigaction sa{}; sa.sa_handler = on_stuck; sigemptyset(&sa.sa_mask); sigaction(SIGUSR2, &sa, nullptr);
    std::thread([seconds] {
        u32 seen = g_beat; for (int quiet = 0; quiet < seconds;) { sleep(1); const u32 b = g_beat; quiet = b == seen ? quiet + 1 : 0; seen = b; }
        put(STDERR_FILENO, "nothing has moved for "); put_num(STDERR_FILENO, (unsigned long)seconds, 10); put(STDERR_FILENO, " s, giving up. It hangs in: "); put(STDERR_FILENO, g_doing.load()); put(STDERR_FILENO, "\n");
        pthread_kill(g_main, SIGUSR2); sleep(5); _exit(4);  // no logging here: the main thread may hold the lock of the log
    }).detach();
}
void plat_crash_note(const char* key, const char* value) {
    for (auto& k : g_notes) if (!k.key[0] || !std::strncmp(k.key, key, sizeof k.key - 1)) { std::snprintf(k.value, sizeof k.value, "%s", value); std::snprintf(k.key, sizeof k.key, "%s", key); return; }
}
std::string plat_exe_dir() {
    char b[4096]; ssize_t n = readlink("/proc/self/exe", b, sizeof b - 1); if (n <= 0) return "./";
    b[n] = 0; std::string s(b); return s.substr(0, s.find_last_of('/') + 1);
}
} // namespace bf
