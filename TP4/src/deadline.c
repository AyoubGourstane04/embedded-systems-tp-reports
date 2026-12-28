#define _GNU_SOURCE
#include "timing.h"
#include <sys/syscall.h>
#include <unistd.h>

#ifndef SCHED_DEADLINE
#define SCHED_DEADLINE 6
#endif
struct attr_dl {
    uint32_t size, sched_policy;
    uint64_t sched_flags;
    int32_t sched_nice;
    uint32_t sched_priority;
    uint64_t sched_runtime, sched_deadline, sched_period;
};

enum { N = 1000 };
static struct observation { int64_t start, finish; } jobs[N];

int main(int argc, char **argv) {
    if (argc > 6) return 2;
    long runtime = argc > 1 ? parse_long(argv[1],1,100000) : 2000;
    long deadline = argc > 2 ? parse_long(argv[2],1,100000) : 8000;
    long period = argc > 3 ? parse_long(argv[3],1,100000) : 10000;
    long percent = argc > 4 ? parse_long(argv[4],1,150) : 75;
    const char *path = argc > 5 ? argv[5] : "deadline.csv";

    struct attr_dl attr = {
        .size = sizeof attr,
        .sched_policy = SCHED_DEADLINE,
        .sched_runtime = (uint64_t)runtime*1000,
        .sched_deadline = (uint64_t)deadline*1000,
        .sched_period = (uint64_t)period*1000
    };
    if (syscall(SYS_sched_setattr,0,&attr,0) < 0) {
        int saved = errno;
        fprintf(stderr,"sched_setattr: errno=%d (%s) R=%ld D=%ld P=%ld us\n",
                saved,strerror(saved),runtime,deadline,period);
        return saved <= 125 ? saved : 1;
    }
    printf("admis pid=%ld policy=%d runtime_us=%ld deadline_us=%ld periode_us=%ld travail_pct=%ld\n",
           (long)getpid(),sched_getscheduler(0),runtime,deadline,period,percent);
    if (fflush(stdout)) fail("fflush");

    if (!strcmp(path,"hold")) {
        wait_until(get_ns(CLOCK_MONOTONIC) + INT64_C(5000000000));
        set_policy(SCHED_OTHER,0);
        return 0;
    }

    for (int i = 0; i < N; ++i) {
        jobs[i].start = get_ns(CLOCK_MONOTONIC);
        consume_cpu((int64_t)runtime*1000*percent/100);
        jobs[i].finish = get_ns(CLOCK_MONOTONIC);
        if (sched_yield()) fail("sched_yield");
    }
    set_policy(SCHED_OTHER,0);

    FILE *csv = fopen(path,"w");
    if (!csv) fail("fopen");
    fprintf(csv,"cycle,debut_ns,fin_ns,periode_observee_ns\n");
    int64_t min=INT64_MAX,max=0;
    long double sum=0;
    int tardy=0;
    for (int i = 0; i < N; ++i) {
        int64_t interval = i ? jobs[i].start-jobs[i-1].start : 0;
        if (i) {
            if (interval<min) min=interval;
            if (interval>max) max=interval;
            sum+=interval;
        }
        tardy += jobs[i].finish-jobs[i].start > (int64_t)deadline*1000;
        fprintf(csv,"%d,%" PRId64 ",%" PRId64 ",%" PRId64 "\n",
                i+1,jobs[i].start,jobs[i].finish,interval);
    }
    if (fclose(csv)) fail("fclose");
    printf("periodes=%d min_us=%.3f moy_us=%.3Lf max_us=%.3f gigue_us=%.3f duree_sup_D=%d\n",
           N-1,min/1e3,sum/(N-1)/1e3L,max/1e3,(max-min)/1e3,tardy);
    return 0;
}
