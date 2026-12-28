#include "common.h"
#include <inttypes.h>
#include <stdint.h>

#define N_DEFAUT 65536
#define ITER 200

struct segment {
    double *a, *b;
    size_t debut, fin;
    pthread_barrier_t *barriere;
};

static void synchroniser(pthread_barrier_t *barriere) {
    int result = pthread_barrier_wait(barriere);
    if (result != PTHREAD_BARRIER_SERIAL_THREAD)
        verify_thread(result, "pthread_barrier_wait");
}

static void *worker(void *arg) {
    struct segment *s = arg;
    double *src = s->a, *dst = s->b;
    for (int it = 0; it < ITER; ++it) {
        for (size_t i = s->debut; i < s->fin; ++i)
            dst[i] = 0.25 * src[i-1] + 0.5 * src[i] + 0.25 * src[i+1];
        synchroniser(s->barriere);
        double *tmp = src;
        src = dst;
        dst = tmp;
#ifdef DOUBLE_BARRIERE
        synchroniser(s->barriere);
#endif
    }
    return NULL;
}

int main(int argc, char **argv) {
    if (argc > 3) return 2;
    int threads = argc > 1 ? (int)number(argv[1], 1, 64) : 1;
    size_t n = argc > 2 ? (size_t)number(argv[2], threads + 2, 4194304) : N_DEFAUT;
    double *a = calloc(n, sizeof *a), *b = calloc(n, sizeof *b);
    if (!a || !b) { perror("calloc"); free(a); free(b); return 1; }
    a[0] = b[0] = 100.0;
    /* Initialise both arrays outside the timed loop, including for the large case. */
    for (size_t i = 1; i < n; ++i) a[i] = b[i] = 0.0;

    pthread_t th[64];
    struct segment segments[64];
    pthread_barrier_t barriere;
    verify_thread(pthread_barrier_init(&barriere, NULL, (unsigned)threads), "barrier_init");
    double start = now_ms();
    for (int i = 0; i < threads; ++i) {
        segments[i] = (struct segment){
            a, b, 1 + (size_t)i * (n-2) / (unsigned)threads,
            1 + (size_t)(i+1) * (n-2) / (unsigned)threads, &barriere
        };
        verify_thread(pthread_create(&th[i], NULL, worker, &segments[i]), "pthread_create");
    }
    for (int i = 0; i < threads; ++i)
        verify_thread(pthread_join(th[i], NULL), "pthread_join");
    double elapsed = now_ms() - start;
    verify_thread(pthread_barrier_destroy(&barriere), "barrier_destroy");

    double *reponse = ITER % 2 ? b : a;
    double sum = 0.0;
    uint64_t hash = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < n; ++i) {
        uint64_t bits;
        memcpy(&bits, &reponse[i], sizeof bits);
        sum += reponse[i];
        for (unsigned j = 0; j < 8; ++j) {
            hash ^= (bits >> (j*8)) & UINT64_C(255);
            hash *= UINT64_C(1099511628211);
        }
    }
    printf("threads=%d N=%zu somme=%.6f empreinte=%016" PRIx64 " temps_ms=%.6f\n",
           threads, n, sum, hash, elapsed);
    free(a);
    free(b);
    return 0;
}
