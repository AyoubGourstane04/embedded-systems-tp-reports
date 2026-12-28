#define _GNU_SOURCE
#include "common.h"
#include <sched.h>
#include <sys/socket.h>

enum { N = 100000 };
static int parent_cpu = -1, child_cpu = -1;

static int parse_cpu(const char *text) {
    char *end;
    long cpu = strtol(text, &end, 10);
    if (end == text || *end || cpu < 0 || cpu >= CPU_SETSIZE) {
        fputs("numero de CPU invalide\n", stderr);
        exit(2);
    }
    return (int)cpu;
}

static void pin(int cpu) {
    if (cpu < 0) return;
    cpu_set_t mask;
    CPU_ZERO(&mask);
    CPU_SET(cpu, &mask);
    check(sched_setaffinity(0, sizeof mask, &mask), "sched_setaffinity");
}

static void close_pair(int in, int out) {
    close_fd(in);
    if (in != out) close_fd(out);
}

static unsigned char read_byte(int fd) {
    unsigned char byte;
    ssize_t n = read_retry(fd, &byte, 1);
    if (n < 0) fail("read");
    if (n != 1) {
        fputs("EOF avant la fin des echanges\n", stderr);
        exit(1);
    }
    return byte;
}

static double round_trip(int parent_r, int parent_w, int child_r, int child_w) {
    pid_t pid = fork();
    check((int)pid, "fork");
    if (pid == 0) {
        close_pair(parent_r, parent_w);
        pin(child_cpu);
        write_all(child_w, "R", 1);
        for (int i = 0; i < N; ++i) {
            unsigned char byte = read_byte(child_r);
            write_all(child_w, &byte, 1);
        }
        close_pair(child_r, child_w);
        _exit(0);
    }
    close_pair(child_r, child_w);

    if (read_byte(parent_r) != 'R') {
        fputs("signal de depart invalide\n", stderr);
        exit(1);
    }
    double start = now_us();
    for (int i = 0; i < N; ++i) {
        unsigned char byte = (unsigned char)i;
        write_all(parent_w, &byte, 1);
        if (read_byte(parent_r) != byte) {
            fputs("reponse differente de l’octet envoye\n", stderr);
            exit(1);
        }
    }
    double elapsed = now_us() - start;
    close_pair(parent_r, parent_w);
    require_success(pid);
    return elapsed / N;
}

int main(int argc, char **argv) {
    if (argc != 1 && argc != 3) return 2;
    if (argc == 3) {
        parent_cpu = parse_cpu(argv[1]);
        child_cpu = parse_cpu(argv[2]);
        pin(parent_cpu);
    }
    if (signal(SIGPIPE, SIG_IGN) == SIG_ERR) fail("signal");
    int p2f[2], f2p[2], sv[2];
    check(pipe(p2f), "pipe");
    check(pipe(f2p), "pipe");
    printf("pipes: %.3f us / aller-retour\n",
           round_trip(f2p[0], p2f[1], p2f[0], f2p[1]));
    check(socketpair(AF_UNIX, SOCK_STREAM, 0, sv), "socketpair");
    printf("socketpair: %.3f us / aller-retour\n",
           round_trip(sv[0], sv[0], sv[1], sv[1]));
    return 0;
}
