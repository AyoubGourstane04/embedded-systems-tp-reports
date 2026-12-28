#include "common.h"
#include <stdatomic.h>

#define NB_THREADS 4
#define NB_ITER 1000000L
#if defined(USE_ATOMIC)
static atomic_long compteur;
#elif defined(USE_MUTEX)
static long compteur;
static pthread_mutex_t verrou = PTHREAD_MUTEX_INITIALIZER;
#else
/* Version volontairement incorrecte pour observer la course de données. */
static volatile long compteur;
#endif

static void *travail(void *arg) {
    (void)arg;
    for (long i = 0; i < NB_ITER; ++i) {
#if defined(USE_MUTEX)
        verify_thread(pthread_mutex_lock(&verrou), "mutex_lock");
        ++compteur;
        verify_thread(pthread_mutex_unlock(&verrou), "mutex_unlock");
#elif defined(USE_ATOMIC)
        atomic_fetch_add(&compteur, 1);
#else
        ++compteur;
#endif
    }
    return NULL;
}

int main(void) {
    pthread_t th[NB_THREADS];
    double start = now_ms();
    for (int i = 0; i < NB_THREADS; ++i)
        verify_thread(pthread_create(&th[i], NULL, travail, NULL), "pthread_create");
    for (int i = 0; i < NB_THREADS; ++i)
        verify_thread(pthread_join(th[i], NULL), "pthread_join");
    double elapsed = now_ms() - start;
#if defined(USE_ATOMIC)
    long obtenu = atomic_load(&compteur);
#else
    long obtenu = compteur;
#endif
    printf("attendu=%ld obtenu=%ld temps_ms=%.6f\n",
           NB_THREADS * NB_ITER, obtenu, elapsed);
    return 0;
}
