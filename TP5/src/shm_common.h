#ifndef TP5_SHM_COMMON_H
#define TP5_SHM_COMMON_H
#include "timing.h"
#include <fcntl.h>
#include <pthread.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#define SHM_NOM "/tp5_anneau"
#define TAILLE_RING 64
#define NB_ECH 5000
#define PERIOD_NS INT64_C(1000000)

typedef struct {
    int64_t emis_ns;
    uint32_t numero;
    uint32_t reserve;
} echantillon;

typedef struct {
    pthread_mutex_t m;
    pthread_cond_t non_vide;
    unsigned tete, queue, nb, fin;
    echantillon buf[TAILLE_RING];
} anneau;

static inline anneau *mapper(int fd) {
    void *p=mmap(NULL,sizeof(anneau),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    if (p==MAP_FAILED) fail("mmap");
    if (close(fd)) fail("close");
    return p;
}

static inline void demarrer_rt(int priority) {
    if (mlockall(MCL_CURRENT|MCL_FUTURE)) fail("mlockall");
    set_policy(SCHED_FIFO,priority);
}

static inline void arreter_rt(void) {
    set_policy(SCHED_OTHER,0);
    if (munlockall()) fail("munlockall");
}
#endif
