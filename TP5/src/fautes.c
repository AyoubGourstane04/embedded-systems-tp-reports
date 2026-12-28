#define _GNU_SOURCE
#include "timing.h"
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>

#define SIZE (32UL*1024*1024)
struct snapshot { int64_t time; long minflt,majflt; };

static struct snapshot capture(void) {
    struct rusage r;
    if (getrusage(RUSAGE_SELF,&r)) fail("getrusage");
    return (struct snapshot){get_ns(CLOCK_MONOTONIC),r.ru_minflt,r.ru_majflt};
}
static void report(const char *name, struct snapshot a,struct snapshot b) {
    printf("%s,%.6f,%ld,%ld\n",name,(b.time-a.time)/1e6,b.minflt-a.minflt,b.majflt-a.majflt);
}
static void parcourir(volatile unsigned char *p,size_t n,size_t page) {
    for (size_t k=0;k<n;k+=page) ++p[k];
}
__attribute__((noinline,noipa))
static void prefault_pile(size_t page) {
    volatile unsigned char pile[64*1024];
    for(size_t i=0;i<sizeof pile;i+=page) pile[i]=1;
    pile[sizeof pile-1]=1;
}
__attribute__((noinline,noipa))
static unsigned recursif(unsigned depth) {
    volatile unsigned char frame[4096];
    frame[0]=(unsigned char)depth;
    frame[sizeof frame-1]=1;
    unsigned subtotal=depth?recursif(depth-1):0;
    return subtotal+frame[0]+frame[sizeof frame-1];
}

int main(int argc,char **argv) {
    if (argc>3) return 2;
    int enabled=argc>1?(int)parse_long(argv[1],0,1):0;
    int pile=argc>2 && !strcmp(argv[2],"pile");
    if (argc>2 && !pile) return 2;
    long page=sysconf(_SC_PAGESIZE);
    if (page<1) fail("sysconf");
    struct rlimit lim;
    if (getrlimit(RLIMIT_MEMLOCK,&lim)) fail("getrlimit");
    fprintf(stderr,"page=%ld memlock_soft=%ju memlock_hard=%ju mode=%s option=%d\n",
            page,(uintmax_t)lim.rlim_cur,(uintmax_t)lim.rlim_max,pile?"pile":"allocation",enabled);
    struct snapshot a=capture();
    if (pile) {
        if (enabled) prefault_pile((size_t)page);
        struct snapshot b=capture();
        unsigned value=recursif(11);
        struct snapshot c=capture();
        report("preparation",a,b);
        report("recursion",b,c);
        return value==78?0:1;
    }
    if (enabled && mlockall(MCL_CURRENT|MCL_FUTURE)) fail("mlockall");
    struct snapshot b=capture();
    unsigned char *p=malloc(SIZE);
    if (!p) fail("malloc");
    struct snapshot c=capture();
    parcourir(p,SIZE,(size_t)page);
    struct snapshot d=capture();
    parcourir(p,SIZE,(size_t)page);
    struct snapshot e=capture();

    if (enabled && munlockall()) fail("munlockall");
    report("verrouillage",a,b);
    report("allocation",b,c);
    report("premier_parcours",c,d);
    report("second_parcours",d,e);
    free(p);
    return 0;
}
