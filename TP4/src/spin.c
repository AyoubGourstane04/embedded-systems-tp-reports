#define _GNU_SOURCE
#include "timing.h"

int main(void) {
    int64_t wall = get_ns(CLOCK_MONOTONIC);
    int64_t cpu = get_ns(CLOCK_THREAD_CPUTIME_ID);
    while (get_ns(CLOCK_MONOTONIC)-wall < INT64_C(4000000000)) { }
    int64_t usage = get_ns(CLOCK_THREAD_CPUTIME_ID)-cpu;
    int64_t elapsed = get_ns(CLOCK_MONOTONIC)-wall;
    printf("temps_mural_s=%.3f temps_cpu_s=%.3f part_cpu_pct=%.2f\n",
           elapsed/1e9,usage/1e9,100.0*usage/elapsed);
    return 0;
}
