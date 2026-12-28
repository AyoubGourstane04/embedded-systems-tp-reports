#define _GNU_SOURCE
#include "timing.h"
#include <pthread.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    struct etat { pthread_mutex_t verrou; int valeur; };
    struct etat *s=mmap(NULL,sizeof *s,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
    if (s==MAP_FAILED) fail("mmap");
    pthread_mutexattr_t a;
    check_code(pthread_mutexattr_init(&a),"mutexattr_init");
    check_code(pthread_mutexattr_setpshared(&a,PTHREAD_PROCESS_SHARED),"pshared");
    check_code(pthread_mutexattr_setrobust(&a,PTHREAD_MUTEX_ROBUST),"robust");
    check_code(pthread_mutex_init(&s->verrou,&a),"mutex_init");
    check_code(pthread_mutexattr_destroy(&a),"mutexattr_destroy");
    pid_t id=fork();
    if(id<0) fail("fork");
    if(!id) {
        if(pthread_mutex_lock(&s->verrou)) _exit(2);
        s->valeur=-1;
        _exit(0); /* interruption voulue avant validation de l'etat */
    }
    int st;
    if(waitpid(id,&st,0)<0) fail("waitpid");
    if(!WIFEXITED(st)||WEXITSTATUS(st)!=0) return 1;
    int rc=pthread_mutex_lock(&s->verrou);
    printf("pthread_mutex_lock -> %d (%s), etat partiel=%d\n",rc,strerror(rc),s->valeur);
    if (rc!=EOWNERDEAD) return 1;
    s->valeur=0;
    check_code(pthread_mutex_consistent(&s->verrou),"mutex_consistent");
    check_code(pthread_mutex_unlock(&s->verrou),"mutex_unlock");
    check_code(pthread_mutex_lock(&s->verrou),"mutex_lock verification");
    printf("Etat repare=%d, verrou reutilisable.\n",s->valeur);
    check_code(pthread_mutex_unlock(&s->verrou),"mutex_unlock");
    check_code(pthread_mutex_destroy(&s->verrou),"mutex_destroy");
    if(munmap(s,sizeof *s)) fail("munmap");
    return 0;
}
