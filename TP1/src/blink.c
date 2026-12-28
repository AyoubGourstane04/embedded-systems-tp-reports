#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#ifndef PERIODE_NS
#define PERIODE_NS 500000000L
#endif
#ifndef N_CYCLES
#define N_CYCLES 200
#endif

static int64_t diff_ns(struct timespec a, struct timespec b) {
    return ((int64_t)b.tv_sec - a.tv_sec) * 1000000000LL
           + b.tv_nsec - a.tv_nsec;
}

static struct timespec now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) {
        perror("clock_gettime");
        exit(EXIT_FAILURE);
    }
    return t;
}

int main(int argc, char **argv) {
    const char *path = argc > 1 ? argv[1] : "/tmp/led";
    int64_t min = INT64_MAX, max = 0, sum = 0, samples[N_CYCLES];
    struct timespec start = now(), prev = start;
    for (int i = 0; i < N_CYCLES; ++i) {
        FILE *f = fopen(path, "w");
        if (!f) { perror("fopen"); return 1; }
        if (fputc(i % 2 ? '0' : '1', f) == EOF || fclose(f)) {
            perror("LED"); return 1;
        }
        struct timespec delay = {0, PERIODE_NS};
        while (nanosleep(&delay, &delay)) {
            if (errno != EINTR) { perror("nanosleep"); return 1; }
        }
        struct timespec t = now();
        int64_t p = samples[i] = diff_ns(prev, t);
        if (p < min) min = p;
        if (p > max) max = p;
        sum += p;
        prev = t;
    }
    int64_t drift = diff_ns(start, prev) - (int64_t)N_CYCLES * PERIODE_NS;
    printf("min=%.3f moy=%.3f max=%.3f gigue=%.3f derive=%.3f ms\n",
           min/1e6, sum/1e6/N_CYCLES, max/1e6, (max-min)/1e6, drift/1e6);
    if (argc > 2) {
        FILE *csv = fopen(argv[2], "w");
        if (!csv) { perror("csv"); return 1; }
        fprintf(csv, "cycle,period_ns\n");
        for (int i = 0; i < N_CYCLES; ++i)
            fprintf(csv, "%d,%lld\n", i+1, (long long)samples[i]);
        if (fclose(csv)) return 1;
    }
    return 0;
}
