#define _GNU_SOURCE
#include "shm_common.h"
#include <poll.h>

static struct mesure { echantillon e; int64_t recue_ns; } releves[NB_ECH];

static int retirer(anneau *r,echantillon *e) {
    int64_t dns=get_ns(CLOCK_MONOTONIC)+INT64_C(2000000000);
    struct timespec deadline={dns/1000000000,dns%1000000000};
    check_code(pthread_mutex_lock(&r->m),"mutex_lock");
    while (!r->nb && !r->fin) {
        int rc=pthread_cond_timedwait(&r->non_vide,&r->m,&deadline);
        if (rc==ETIMEDOUT && !r->nb && !r->fin) {
            check_code(pthread_mutex_unlock(&r->m),"mutex_unlock timeout");
            return -1;
        }
        if (rc!=ETIMEDOUT) check_code(rc,"cond_timedwait");
    }
    int more=r->nb!=0;
    if (more) {
        *e=r->buf[r->tete];
        r->tete=(r->tete+1)%TAILLE_RING;
        --r->nb;
    }
    check_code(pthread_mutex_unlock(&r->m),"mutex_unlock");
    return more;
}

static int lire_echantillon(int fd,echantillon *e) {
    size_t total=0;
    int64_t end=get_ns(CLOCK_MONOTONIC)+INT64_C(2000000000);
    while(total<sizeof *e) {
        int64_t reste=end-get_ns(CLOCK_MONOTONIC);
        if (reste<=0) return -1;
        struct pollfd pollfd={.fd=fd,.events=POLLIN};
        int rc=poll(&pollfd,1,(int)((reste+999999)/1000000));
        if (rc<0 && errno==EINTR) continue;
        if (rc<0) fail("poll");
        if (!rc) return -1;
        ssize_t n=read(fd,(char *)e+total,sizeof *e-total);
        if (n<0 && errno==EINTR) continue;
        if (n<0) fail("read");
        if (!n) {
            if (total) { errno=EIO; fail("echantillon incomplet"); }
            return 0;
        }
        total+=(size_t)n;
    }
    return 1;
}

int main(int argc,char **argv) {
    if (argc>4) return 2;
    const char *mode=argc>1?argv[1]:"shm";
    int pipe=!strcmp(mode,"pipe");
    if (!pipe && strcmp(mode,"shm")) return 2;
    const char *name=argc>2?argv[2]:SHM_NOM;
    const char *file=argc>3?argv[3]:"latence_ipc.csv";
    anneau *r=NULL;
    int fd=-1;
    if (pipe) {
        if (argc<3) return 2;
        fd=open(name,O_RDONLY);
        if (fd<0) fail("open fifo");
    } else {
        fd=shm_open(name,O_RDWR,0600);
        if (fd<0) fail("shm_open");
        r=mapper(fd);
    }

    demarrer_rt(60);
    uint32_t recus=0;
    int rc=1;
    for (;recus<NB_ECH;++recus) {
        echantillon e;
        rc=pipe?lire_echantillon(fd,&e):retirer(r,&e);
        if (rc<=0) break;
        releves[recus]=(struct mesure){e,get_ns(CLOCK_MONOTONIC)};
    }
    arreter_rt();
    if (pipe) {
        if(close(fd)) fail("close fifo");
    } else {
        if(munmap(r,sizeof *r)) fail("munmap");
        if(shm_unlink(name)) fail("shm_unlink");
    }
    if (!recus) { fputs("aucun echantillon\n",stderr); return 1; }
    FILE *csv=fopen(file,"w");
    if(!csv) fail("fopen");
    fputs("numero,emis_ns,recu_ns,latence_ns\n",csv);
    int64_t min=INT64_MAX,max=0;
    long double sum=0;
    uint32_t prochain=0,pertes=0;
    for (uint32_t i=0;i<recus;++i) {
        struct mesure m=releves[i];
        if (m.e.numero<prochain || m.e.numero>=NB_ECH || m.recue_ns<m.e.emis_ns) {
            fputs("sequence invalide\n",stderr);
            return 1;
        }
        pertes+=m.e.numero-prochain;
        prochain=m.e.numero+1;
        int64_t lag=m.recue_ns-m.e.emis_ns;
        if(lag<min) min=lag;
        if(lag>max) max=lag;
        sum+=lag;
        fprintf(csv,"%u,%" PRId64 ",%" PRId64 ",%" PRId64 "\n",m.e.numero,m.e.emis_ns,m.recue_ns,lag);
    }
    if(fclose(csv)) fail("fclose");
    pertes+=NB_ECH-prochain;
    printf("consommateur mode=%s fifo=60 recus=%u perdus=%u delai_expire=%d "
           "min_us=%.3f moy_us=%.3Lf max_us=%.3f gigue_us=%.3f\n",
           mode,recus,pertes,rc<0,min/1e3,sum/recus/1e3L,max/1e3,(max-min)/1e3);
    return rc<0?1:0;
}
