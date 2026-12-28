#include "common.h"

#define TAILLE 1024
#define NB_THREADS 4
#define NB_OPS 200000

static int table[TAILLE];
#ifdef USE_RWLOCK
static pthread_rwlock_t verrou = PTHREAD_RWLOCK_INITIALIZER;
#else
static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER;
#endif

struct travail { unsigned graine; unsigned pct; unsigned writes; long long somme; };

static void *worker(void *arg) {
    struct travail *w = arg;
    unsigned seed = w->graine;
    for (int k = 0; k < NB_OPS; ++k) {
        unsigned idx = rand_r(&seed) % TAILLE;
        int lecture = (unsigned)rand_r(&seed) % 100 < w->pct;
#ifdef USE_RWLOCK
        verify_thread(lecture ? pthread_rwlock_rdlock(&verrou) :
                                pthread_rwlock_wrlock(&verrou), "rwlock");
#else
        verify_thread(pthread_mutex_lock(&verrou), "mutex_lock");
#endif
        if (lecture) w->somme += table[idx];
        else {
            ++table[idx];
            ++w->writes;
        }
#ifdef USE_RWLOCK
        verify_thread(pthread_rwlock_unlock(&verrou), "rwlock_unlock");
#else
        verify_thread(pthread_mutex_unlock(&verrou), "mutex_unlock");
#endif
    }
    return NULL;
}

int main(int argc, char **argv) {
    if (argc > 2) return 2;
    unsigned pct = argc == 2 ? (unsigned)number(argv[1], 0, 100) : 90;
    pthread_t th[NB_THREADS];
    struct travail w[NB_THREADS];
    double start = now_ms();
    for (unsigned i = 0; i < NB_THREADS; ++i) {
        w[i] = (struct travail){ .graine = i+1, .pct = pct };
        verify_thread(pthread_create(&th[i], NULL, worker, &w[i]), "pthread_create");
    }
    unsigned writes = 0, integral = 0;
    long long reads_sum = 0;
    for (int i = 0; i < NB_THREADS; ++i) {
        verify_thread(pthread_join(th[i], NULL), "pthread_join");
        writes += w[i].writes;
        reads_sum += w[i].somme;
    }
    double elapsed = now_ms() - start;
    for (int i = 0; i < TAILLE; ++i) integral += table[i];
    printf("lectures_pct=%u lectures=%u ecritures=%u table=%u somme_lue=%lld temps_ms=%.6f\n",
           pct, NB_THREADS*NB_OPS-writes, writes, integral, reads_sum, elapsed);
    return writes == integral ? 0 : 1;
}
