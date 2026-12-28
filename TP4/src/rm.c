#define _GNU_SOURCE
#include "timing.h"
#include <pthread.h>
#include <sys/mman.h>

enum { MAX_JOBS = 751 };
static struct task {
    const char *name;
    int c_ms, t_ms, priority;
    int cycles, misses;
    int64_t max_ns;
    int64_t response[MAX_JOBS];
} tasks[] = { {"tau1",10,40,3,0,0,0,{0}}, {"tau2",20,60,2,0,0,0,{0}},
              {"tau3",30,120,1,0,0,0,{0}} };
static int64_t start, end;

static void *run_task(void *data) {
    struct task *task = data;
    check_code(pthread_setname_np(pthread_self(), task->name), "pthread_setname_np");
    const int64_t period = (int64_t)task->t_ms * 1000000;
    for (int64_t release = start; release < end; release += period) {
        wait_until(release);
        consume_cpu((int64_t)task->c_ms * 1000000);
        int64_t response = get_ns(CLOCK_MONOTONIC) - release;
        if (response > task->max_ns) task->max_ns = response;
        if (response > period) ++task->misses;
        task->response[task->cycles++] = response;
    }
    return NULL;
}

int main(int argc, char **argv) {
    if (argc > 5) return 2;
    const char *mode = argc > 1 ? argv[1] : "A";
    int cpu = argc > 2 ? (int)parse_long(argv[2], 0, CPU_SETSIZE-1) : 4;
    long duration = argc > 3 ? parse_long(argv[3], 1, 30) : 30;
    const char *path = argc > 4 ? argv[4] : "rm.csv";
    int n = 3;
    if (!strcmp(mode,"B")) {
        tasks[0].c_ms=20; tasks[0].t_ms=50;
        tasks[1].c_ms=40; tasks[1].t_ms=70;
        n=2;
    } else if (!strcmp(mode,"inverse")) {
        tasks[0].priority=1; tasks[2].priority=3;
    } else if (strcmp(mode,"A")) return 2;

    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu,&set);
    pthread_t th[3];
    int locked = mlockall(MCL_CURRENT | MCL_FUTURE) == 0;
    if (!locked) perror("mlockall");
    start = get_ns(CLOCK_MONOTONIC) + 400000000;
    end = start + duration * INT64_C(1000000000);
    printf("ensemble=%s cpu=%d fenetre_s=%ld mlock=%s\n",mode,cpu,duration,locked?"ok":"failed");
    fflush(stdout);
    for (int i = 0; i < n; ++i) {
        struct sched_param sp = { .sched_priority = tasks[i].priority };
        pthread_attr_t attr;
        check_code(pthread_attr_init(&attr),"pthread_attr_init");
        check_code(pthread_attr_setstacksize(&attr,256U*1024U),"pthread_attr_setstacksize");
        check_code(pthread_attr_setinheritsched(&attr,PTHREAD_EXPLICIT_SCHED),"pthread_attr_setinheritsched");
        check_code(pthread_attr_setschedpolicy(&attr,SCHED_FIFO),"pthread_attr_setschedpolicy");
        check_code(pthread_attr_setschedparam(&attr,&sp),"pthread_attr_setschedparam");
        check_code(pthread_attr_setaffinity_np(&attr,sizeof set,&set),"pthread_attr_setaffinity_np");
        check_code(pthread_create(&th[i],&attr,run_task,&tasks[i]),"pthread_create");
        check_code(pthread_attr_destroy(&attr),"pthread_attr_destroy");
    }
    for (int i = 0; i < n; ++i) check_code(pthread_join(th[i],NULL),"pthread_join");
    if (locked && munlockall()) fail("munlockall");
    FILE *csv = fopen(path,"w");
    if (!csv) fail("fopen");
    fprintf(csv,"tache,priorite,wcet_ms,periode_ms,cycle,reponse_ns,manquee\n");
    for (int i = 0; i < n; ++i) {
        const struct task *t = &tasks[i];
        printf("%s prio=%d C=%d T=%d cycles=%d Rmax_ms=%.3f manquees=%d\n",
               t->name,t->priority,t->c_ms,t->t_ms,t->cycles,t->max_ns/1e6,t->misses);
        for (int j = 0; j < t->cycles; ++j)
            fprintf(csv,"%s,%d,%d,%d,%d,%" PRId64 ",%d\n", t->name,t->priority,
                    t->c_ms,t->t_ms,j+1,t->response[j],t->response[j]>(int64_t)t->t_ms*1000000);
    }
    if (fclose(csv)) fail("fclose");
    return 0;
}
