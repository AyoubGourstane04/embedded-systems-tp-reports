#define _GNU_SOURCE
#include "timing.h"
#include <limits.h>
#include <pthread.h>

#ifndef PROTO
#define PROTO 0
#endif
static pthread_mutex_t verrou;
static int64_t t0;
enum sujet { BAS, MOYEN, HAUT };
struct event { const char *nom; int64_t ns; int cpu; int rc; };
struct timeline { struct event e[4]; int n; };
static struct timeline traces[3];

static void mark(enum sujet k,const char *event,int rc) {
    struct timeline *t=&traces[k];
    t->e[t->n++] = (struct event){event,get_ns(CLOCK_MONOTONIC)-t0,sched_getcpu(),rc};
}
static void *bas(void *arg) {
    (void)arg;
    wait_until(t0);
    int rc=pthread_mutex_lock(&verrou);
    mark(BAS,"B_verrou",rc);
    if (rc) return NULL;
    consume_cpu(INT64_C(500000000));
    mark(BAS,"B_avant_liberation",0);
    check_code(pthread_mutex_unlock(&verrou),"B unlock");
    return NULL;
}
static void *moyen(void *arg) {
    (void)arg;
    wait_until(t0+200000000);
    mark(MOYEN,"M_debut",0);
    consume_cpu(INT64_C(2000000000));
    mark(MOYEN,"M_fin",0);
    return NULL;
}
static void *haut(void *arg) {
    (void)arg;
    wait_until(t0+100000000);
    mark(HAUT,"H_demande",0);
    int rc=pthread_mutex_lock(&verrou);
    mark(HAUT,rc?"H_refus":"H_acquisition",rc);
    if (!rc) check_code(pthread_mutex_unlock(&verrou),"H unlock");
    return NULL;
}
static void creer(pthread_t *id,void *(*worker)(void *),int cpu,int prio) {
    pthread_attr_t a;
    struct sched_param sp={.sched_priority=prio};
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu,&set);
    check_code(pthread_attr_init(&a),"pthread_attr_init");
    check_code(pthread_attr_setinheritsched(&a,PTHREAD_EXPLICIT_SCHED),"pthread_attr_setinheritsched");
    check_code(pthread_attr_setschedpolicy(&a,SCHED_FIFO),"pthread_attr_setschedpolicy");
    check_code(pthread_attr_setschedparam(&a,&sp),"pthread_attr_setschedparam");
    check_code(pthread_attr_setaffinity_np(&a,sizeof set,&set),"pthread_attr_setaffinity_np");
    check_code(pthread_create(id,&a,worker,NULL),"pthread_create FIFO");
    check_code(pthread_attr_destroy(&a),"pthread_attr_destroy");
}
static int order(const void *a,const void *b) {
    const struct event *l=a,*r=b;
    return (l->ns>r->ns)-(l->ns<r->ns);
}
int main(int argc,char **argv) {
    if (argc>5) return 2;
    int bh=argc>1?(int)parse_long(argv[1],0,CPU_SETSIZE-1):4;
    int mid=argc>2?(int)parse_long(argv[2],0,CPU_SETSIZE-1):bh;
    int ceiling=argc>3?(int)parse_long(argv[3],1,99):30;
    const char *path=argc>4?argv[4]:"inversion.csv";
    pthread_mutexattr_t attr;
    check_code(pthread_mutexattr_init(&attr),"pthread_mutexattr_init");
    int proto=PROTO==1?PTHREAD_PRIO_INHERIT:PROTO==2?PTHREAD_PRIO_PROTECT:PTHREAD_PRIO_NONE;
    check_code(pthread_mutexattr_setprotocol(&attr,proto),"pthread_mutexattr_setprotocol");
    if (PROTO==2)
        check_code(pthread_mutexattr_setprioceiling(&attr,ceiling),"pthread_mutexattr_setprioceiling");
    check_code(pthread_mutex_init(&verrou,&attr),"pthread_mutex_init");
    check_code(pthread_mutexattr_destroy(&attr),"pthread_mutexattr_destroy");
    pthread_t t[3];
    t0=get_ns(CLOCK_MONOTONIC)+250000000;
    creer(&t[0],bas,bh,10);
    creer(&t[1],moyen,mid,20);
    creer(&t[2],haut,bh,30);
    for (int i=0;i<3;++i) check_code(pthread_join(t[i],NULL),"pthread_join");
    check_code(pthread_mutex_destroy(&verrou),"pthread_mutex_destroy");
    struct event sorted[12];
    size_t n=0;
    for (int i=0;i<3;++i)
        for (int j=0;j<traces[i].n;++j)
            sorted[n++]=traces[i].e[j];
    qsort(sorted,n,sizeof sorted[0],order);
    FILE *csv=fopen(path,"w");
    if (!csv) fail("fopen");
    fputs("evenement,temps_ns,cpu,errno\n",csv);
    printf("PROTO=%d CPU_BH=%d CPU_M=%d plafond=%d\n",PROTO,bh,mid,ceiling);
    for (size_t i=0;i<n;++i) {
        const struct event *e=&sorted[i];
        fprintf(csv,"%s,%" PRId64 ",%d,%d\n",e->nom,e->ns,e->cpu,e->rc);
        printf("%8.3f ms CPU %d %-19s rc=%d\n",e->ns/1e6,e->cpu,e->nom,e->rc);
    }
    if(fclose(csv)) fail("fclose");
    int rc=traces[HAUT].e[1].rc;
    if (!rc) printf("attente_H_ms=%.6f\n",(traces[HAUT].e[1].ns-traces[HAUT].e[0].ns)/1e6);
    else printf("H refuse le verrou: errno=%d (%s)\n",rc,strerror(rc));
    return (PROTO==2 && ceiling<30) ? rc!=EINVAL : (rc!=0 || traces[BAS].e[0].rc!=0);
}
