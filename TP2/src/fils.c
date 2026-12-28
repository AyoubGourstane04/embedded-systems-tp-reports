#include "common.h"
#include <string.h>

int main(int argc, char **argv) {
    char *end;
    if (argc < 2 || argc > 3) {
        fputs("usage: fils N [normal|zombie|orphelin]\n", stderr);
        return 2;
    }
    long count = strtol(argv[1], &end, 10);
    const char *mode = argc == 3 ? argv[2] : "normal";
    int zombie = !strcmp(mode, "zombie");
    int orphan = !strcmp(mode, "orphelin");
    if (end == argv[1] || *end || count < 1 || count > 246 ||
        (!zombie && !orphan && strcmp(mode, "normal"))) {
        fputs("N doit etre compris entre 1 et 246, avec un mode valide\n", stderr);
        return 2;
    }
    printf("pere PID=%ld mode=%s\n", (long)getpid(), mode);
    check(fflush(stdout), "fflush");
    for (long i = 0; i < count; ++i) {
        pid_t pid = fork();
        check((int)pid, "fork");
        if (pid == 0) {
            printf("fils %ld PID=%ld PPID=%ld\n",
                   i, (long)getpid(), (long)getppid());
            check(fflush(stdout), "fflush");
            delay_seconds((unsigned)i + (orphan ? 4U : 0U));
            _exit((int)(10 + i));
        }
        printf("cree i=%ld PID=%ld\n", i, (long)pid);
        check(fflush(stdout), "fflush");
    }
    if (orphan) {
        delay_seconds(1);
        puts("pere sort avant ses fils");
        return 0;
    }
    if (zombie) delay_seconds(30);
    long reaped = 0;
    for (;;) {
        int status;
        pid_t pid = wait(&status);
        if (pid < 0 && errno == EINTR) continue;
        if (pid < 0 && errno == ECHILD) break;
        check((int)pid, "wait");
        ++reaped;
        if (WIFEXITED(status))
            printf("wait PID=%ld WIFEXITED=1 WEXITSTATUS=%d\n",
                   (long)pid, WEXITSTATUS(status));
        else if (WIFSIGNALED(status))
            printf("wait PID=%ld WIFSIGNALED=1 WTERMSIG=%d\n",
                   (long)pid, WTERMSIG(status));
    }
    return reaped == count ? 0 : 1;
}
