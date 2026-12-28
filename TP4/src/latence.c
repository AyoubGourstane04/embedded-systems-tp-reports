#define _GNU_SOURCE
#include "timing.h"
#include <sys/mman.h>
#include <unistd.h>

enum { N = 6000, BINS = 6 };
static int64_t lat_ns[N];

int main(int argc, char **argv) {
    if (argc > 6) return 2;
    long us = argc > 1 ? parse_long(argv[1], 1, 1000000) : 10000;
    const char *name = argc > 2 ? argv[2] : "other";
    int policy = !strcmp(name, "fifo") ? SCHED_FIFO : SCHED_OTHER;
    if (strcmp(name, "other") && strcmp(name, "fifo")) return 2;
    int priority = argc > 3 ? (int)parse_long(argv[3], 1, 99) : 80;
    const char *path = argc > 4 ? argv[4] : "latence.csv";
    const char *lock = argc > 5 ? argv[5] : "lock";
    if (strcmp(lock, "lock") && strcmp(lock, "nolock")) return 2;

    if (policy == SCHED_FIFO) set_policy(policy, priority);
    int locked = 0;
    if (!strcmp(lock, "lock")) {
        if (mlockall(MCL_CURRENT | MCL_FUTURE) == 0) locked = 1;
        else perror("mlockall");
    }
    printf("pid=%ld policy=%s prio=%d mlock=%s cpu=%d N=%d periode_us=%ld\n",
           (long)getpid(), name, policy == SCHED_FIFO ? priority : 0,
           locked ? "ok" : !strcmp(lock, "nolock") ? "off" : "failed",
           sched_getcpu(), N, us);
    if (fflush(stdout)) fail("fflush");
    int64_t next = get_ns(CLOCK_MONOTONIC);
    for (int i = 0; i < N; ++i) {
        next += (int64_t)us * 1000;
        wait_until(next);
        lat_ns[i] = get_ns(CLOCK_MONOTONIC) - next;
    }
    if (policy == SCHED_FIFO) set_policy(SCHED_OTHER, 0);
    if (locked && munlockall()) fail("munlockall");

    FILE *csv = fopen(path, "w");
    if (!csv) fail("fopen");
    fprintf(csv, "cycle,latence_ns\n");
    int64_t min = lat_ns[0], max = lat_ns[0];
    long double total = 0;
    int bins[BINS] = {0};
    for (int i = 0; i < N; ++i) {
        int64_t v = lat_ns[i];
        if (v < min) min = v;
        if (v > max) max = v;
        total += v;
        int bin = v < 50000 ? 0 : v < 100000 ? 1 : v < 200000 ? 2 :
                  v < 500000 ? 3 : v < 1000000 ? 4 : 5;
        ++bins[bin];
        fprintf(csv, "%d,%" PRId64 "\n", i+1, v);
    }
    if (fclose(csv)) fail("fclose");
    printf("min_us=%.3f moy_us=%.3Lf max_us=%.3f\n", min/1e3, total/N/1e3L,max/1e3);
    const char *labels[] = {"<50","50-<100","100-<200","200-<500","500-<1000",">=1000"};
    for (int i = 0; i < BINS; ++i) printf("  %-12s %4d\n", labels[i], bins[i]);
    return 0;
}
