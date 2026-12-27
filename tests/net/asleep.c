// A computer that sleeps while the lid is closed: tools/two.py stops the program, and when it goes on, its clock has stood still as well, the way Linux does it (CLOCK_MONOTONIC does not count sleep).
// Loaded with LD_PRELOAD into the copies of a scene with "asleep" in it. The file BF_SLEPT holds one double: how many seconds this copy has slept so far.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#define REAL(f) ((__typeof__(&f))dlsym(RTLD_NEXT, #f))
static const volatile double* slept;
__attribute__((constructor)) static void find(void) { const char* f = getenv("BF_SLEPT"); const int k = f ? open(f, O_RDONLY | O_CLOEXEC) : -1; if (k < 0) return; void* p = mmap(NULL, sizeof(double), PROT_READ, MAP_SHARED, k, 0); if (p != MAP_FAILED) slept = p; close(k); }
static struct timespec moved(struct timespec t, double by) { long long n = t.tv_sec * 1000000000ll + t.tv_nsec + (long long)(by * 1e9); if (n < 0) n = 0; t.tv_sec = n / 1000000000ll; t.tv_nsec = n % 1000000000ll; return t; }
int clock_gettime(clockid_t c, struct timespec* t) { static __typeof__(&clock_gettime) real; if (!real) real = REAL(clock_gettime); const int r = real(c, t); if (!r && slept && c == CLOCK_MONOTONIC) *t = moved(*t, -*slept); return r; }
// Whoever waits until a certain time of this clock hands it to the system, which knows nothing of all this.
int pthread_cond_clockwait(pthread_cond_t* v, pthread_mutex_t* m, clockid_t c, const struct timespec* t) { static __typeof__(&pthread_cond_clockwait) real; if (!real) real = REAL(pthread_cond_clockwait); const struct timespec u = slept && c == CLOCK_MONOTONIC ? moved(*t, *slept) : *t; return real(v, m, c, &u); }
int clock_nanosleep(clockid_t c, int how, const struct timespec* t, struct timespec* left) { static __typeof__(&clock_nanosleep) real; if (!real) real = REAL(clock_nanosleep); const struct timespec u = slept && c == CLOCK_MONOTONIC && how & TIMER_ABSTIME ? moved(*t, *slept) : *t; return real(c, how, &u, left); }
