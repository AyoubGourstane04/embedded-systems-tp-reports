#define _GNU_SOURCE
#include "shm_common.h"
#include <limits.h>
#include <signal.h>

_Static_assert(sizeof(echantillon)<=PIPE_BUF,"ecriture FIFO atomique");

static anneau *preparer_anneau(const char *name) {
    int fd=shm_open(name,O_CREAT|O_EXCL|O_RDWR,0600);
    if (fd<0) fail("shm_open create");
    if (ftruncate(fd,sizeof(anneau))) fail("ftruncate");
    anneau *r=mapper(fd);
    pthread_mutexattr_t ma;
    pthread_condattr_t ca;
    check_code(pthread_mutexattr_init(&ma),"mutexattr_init");
    check_code(pthread_mutexattr_setpshared(&ma,PTHREAD_PROCESS_SHARED),"mutex pshared");
    check_code(pthread_mutexattr_setprotocol(&ma,PTHREAD_PRIO_INHERIT),"mutex inherit");
    check_code(pthread_mutex_init(&r->m,&ma),"mutex_init");
    check_code(pthread_mutexattr_destroy(&ma),"mutexattr_destroy");
    check_code(pthread_condattr_init(&ca),"condattr_init");
    check_code(pthread_condattr_setpshared(&ca,PTHREAD_PROCESS_SHARED),"cond pshared");
    check_code(pthread_condattr_setclock(&ca,CLOCK_MONOTONIC),"cond clock");
    check_code(pthread_cond_init(&r->non_vide,&ca),"cond_init");
    check_code(pthread_condattr_destroy(&ca),"condattr_destroy");
    return r;
}

static int deposer(anneau *r,echantillon e) {
    check_code(pthread_mutex_lock(&r->m),"mutex_lock");
    int place=r->nb<TAILLE_RING;
    if (place) {
        r->buf[r->queue]=e;
        r->queue=(r->queue+1)%TAILLE_RING;
        ++r->nb;
        check_code(pthread_cond_signal(&r->non_vide),"cond_signal");
    }
    check_code(pthread_mutex_unlock(&r->m),"mutex_unlock");
    return place;
}

static int ecrire_echantillon(int fd,echantillon e) {
    ssize_t n;
    do n=write(fd,&e,sizeof e); while (n<0 && errno==EINTR);
    if (n<0 && errno==EAGAIN) return 0;
    if (n!=(ssize_t)sizeof e) {
        if (n>=0) errno=EIO;
        fail("write echantillon");
    }
    return 1;
}

int main(int argc,char **argv) {
    if (argc>3) return 2;
    const char *mode=argc>1?argv[1]:"shm";
    int pipe=!strcmp(mode,"pipe");
    if (!pipe && strcmp(mode,"shm")) return 2;
    const char *name=argc>2?argv[2]:SHM_NOM;
    anneau *r=NULL;
    int fd=-1;
    if (pipe) {
        if (argc!=3) return 2;
        if (mkfifo(name,0600)) fail("mkfifo");
        puts("pret: fifo cree");
        if (fflush(stdout)) fail("fflush");
        fd=open(name,O_WRONLY);
        if (fd<0) fail("open fifo");
        if (fcntl(fd,F_SETFL,O_NONBLOCK)) fail("fcntl nonblock");
        if (signal(SIGPIPE,SIG_IGN)==SIG_ERR) fail("signal");
    } else {
        r=preparer_anneau(name);
        puts("pret: anneau initialise");
        if (fflush(stdout)) fail("fflush");
    }

    demarrer_rt(70);
    int64_t prochain=get_ns(CLOCK_MONOTONIC)+INT64_C(200000000);
    unsigned pertes=0;
    for (uint32_t i=0;i<NB_ECH;++i) {
        prochain+=PERIOD_NS;
        wait_until(prochain);
        echantillon e={get_ns(CLOCK_MONOTONIC),i,0};
        pertes+=!(pipe?ecrire_echantillon(fd,e):deposer(r,e));
    }
    if (pipe) {
        if(close(fd)) fail("close fifo");
    } else {
        check_code(pthread_mutex_lock(&r->m),"mutex_lock fin");
        r->fin=1;
        check_code(pthread_cond_broadcast(&r->non_vide),"cond_broadcast fin");
        check_code(pthread_mutex_unlock(&r->m),"mutex_unlock fin");
        if(munmap(r,sizeof *r)) fail("munmap");
    }
    arreter_rt();
    printf("producteur mode=%s emplacements=%u fifo=70 perdus=%u envoyes=%u\n",
           mode,NB_ECH,pertes,NB_ECH-pertes);
    return 0;
}
