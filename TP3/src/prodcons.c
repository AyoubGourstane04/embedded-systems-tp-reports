#include "common.h"
#include <stdint.h>

#define NB_PROD 2
#define NB_CONS 2
#define PAR_PROD 50000
#define N_MAX 1024

enum mode { DEUX_CONDITIONS, ATTENTE_IF, UNIQUE_SIGNAL, UNIQUE_BROADCAST };

static struct {
    int buf[N_MAX], in, out, count, fin, n;
    int reveils_invalides;
    enum mode variante;
    pthread_mutex_t m;
    pthread_cond_t pas_plein, pas_vide;
} T = {
    .m = PTHREAD_MUTEX_INITIALIZER,
    .pas_plein = PTHREAD_COND_INITIALIZER,
    .pas_vide = PTHREAD_COND_INITIALIZER
};

struct resultat {
    long long somme;
    long compte;
};

static pthread_cond_t *condition_non_vide(void) {
    if (T.variante == UNIQUE_SIGNAL || T.variante == UNIQUE_BROADCAST)
        return &T.pas_plein;
    return &T.pas_vide;
}

static void notifier(pthread_cond_t *condition) {
    if (T.variante == UNIQUE_BROADCAST)
        verify_thread(pthread_cond_broadcast(condition), "cond_broadcast");
    else
        verify_thread(pthread_cond_signal(condition), "cond_signal");
}

static void deposer(int v) {
    verify_thread(pthread_mutex_lock(&T.m), "mutex_lock");
    while (T.count == T.n)
        verify_thread(pthread_cond_wait(&T.pas_plein, &T.m), "cond_wait plein");
    T.buf[T.in] = v;
    T.in = (T.in + 1) % T.n;
    ++T.count;
    notifier(condition_non_vide());
    verify_thread(pthread_mutex_unlock(&T.m), "mutex_unlock");
}

static int retirer(int *v) {
    verify_thread(pthread_mutex_lock(&T.m), "mutex_lock");
    pthread_cond_t *condition = condition_non_vide();
    if (T.variante == ATTENTE_IF) {
        if (!T.count && !T.fin)
            verify_thread(pthread_cond_wait(condition, &T.m), "cond_wait vide");
        if (!T.count && !T.fin) ++T.reveils_invalides;
    } else {
        while (!T.count && !T.fin)
            verify_thread(pthread_cond_wait(condition, &T.m), "cond_wait vide");
    }
    if (!T.count) {
        verify_thread(pthread_mutex_unlock(&T.m), "mutex_unlock");
        return 0;
    }
    *v = T.buf[T.out];
    T.out = (T.out + 1) % T.n;
    --T.count;
    notifier(&T.pas_plein);
    verify_thread(pthread_mutex_unlock(&T.m), "mutex_unlock");
    return 1;
}

static void *producteur(void *arg) {
    (void)arg;
    for (int i = 1; i <= PAR_PROD; ++i) deposer(i);
    return NULL;
}

static void *consommateur(void *arg) {
    struct resultat *r = arg;
    int v;
    while (retirer(&v)) {
        r->somme += v;
        ++r->compte;
    }
    return NULL;
}

int main(int argc, char **argv) {
    if (argc > 3) return 2;
    T.n = argc > 1 ? (int)number(argv[1], 1, N_MAX) : 8;
    const char *name = argc > 2 ? argv[2] : "normal";
    if (!strcmp(name, "normal")) T.variante = DEUX_CONDITIONS;
    else if (!strcmp(name, "if")) T.variante = ATTENTE_IF;
    else if (!strcmp(name, "signal")) T.variante = UNIQUE_SIGNAL;
    else if (!strcmp(name, "broadcast")) T.variante = UNIQUE_BROADCAST;
    else return 2;

    pthread_t p[NB_PROD], c[NB_CONS];
    struct resultat parts[NB_CONS] = {{0}};
    double start = now_ms();
    for (int i = 0; i < NB_CONS; ++i)
        verify_thread(pthread_create(&c[i], NULL, consommateur, &parts[i]), "pthread_create");
    for (int i = 0; i < NB_PROD; ++i)
        verify_thread(pthread_create(&p[i], NULL, producteur, NULL), "pthread_create");
    for (int i = 0; i < NB_PROD; ++i)
        verify_thread(pthread_join(p[i], NULL), "pthread_join");
    verify_thread(pthread_mutex_lock(&T.m), "mutex_lock");
    T.fin = 1;
    verify_thread(pthread_cond_broadcast(condition_non_vide()), "cond_broadcast fin");
    verify_thread(pthread_mutex_unlock(&T.m), "mutex_unlock");
    for (int i = 0; i < NB_CONS; ++i)
        verify_thread(pthread_join(c[i], NULL), "pthread_join");
    double elapsed = now_ms() - start;
    long long total = 0;
    long count = 0;
    for (int i = 0; i < NB_CONS; ++i) {
        total += parts[i].somme;
        count += parts[i].compte;
    }
    long long attendu = (long long)NB_PROD * PAR_PROD * (PAR_PROD + 1LL) / 2;
    int correct = total == attendu && count == NB_PROD * PAR_PROD;
    printf("N=%d mode=%s elements=%ld somme=%lld attendu=%lld "
           "reveils_invalides=%d temps_ms=%.6f debit=%.3f resultat=%s\n",
           T.n, name, count, total, attendu, T.reveils_invalides,
           elapsed, count * 1000.0 / elapsed, correct ? "OK" : "ERREUR");
    return correct ? 0 : 1;
}
