#ifndef TP4_TIMING_H
#define TP4_TIMING_H
#include <errno.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static inline void fail(const char *message) {
    perror(message);
    exit(EXIT_FAILURE);
}

static inline void check_code(int code, const char *what) {
    if (code) { errno = code; fail(what); }
}

static inline long parse_long(const char *value, long lo, long hi) {
    char *end;
    errno = 0;
    long n = strtol(value, &end, 10);
    if (errno || end == value || *end || n < lo || n > hi) {
        fprintf(stderr, "parametre invalide: %s\n", value);
        exit(2);
    }
    return n;
}

static inline int64_t get_ns(clockid_t clock) {
    struct timespec t;
    if (clock_gettime(clock, &t)) fail("clock_gettime");
    return (int64_t)t.tv_sec * INT64_C(1000000000) + t.tv_nsec;
}

static inline void wait_until(int64_t ns) {
    struct timespec t = { ns / INT64_C(1000000000), ns % INT64_C(1000000000) };
    int code;
    do code = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL);
    while (code == EINTR);
    check_code(code, "clock_nanosleep");
}

static inline void consume_cpu(int64_t ns) {
    int64_t start = get_ns(CLOCK_THREAD_CPUTIME_ID);
    while (get_ns(CLOCK_THREAD_CPUTIME_ID) - start < ns) { }
}

static inline void set_policy(int policy, int priority) {
    struct sched_param sp = { .sched_priority = priority };
    if (sched_setscheduler(0, policy, &sp)) fail("sched_setscheduler");
}
#endif
