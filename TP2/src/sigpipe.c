#include "common.h"
#include <string.h>

int main(int argc, char **argv) {
    int ignore = argc == 2 && !strcmp(argv[1], "ignore");
    if (argc > 2 || (argc == 2 && !ignore)) return 2;
    if (signal(SIGPIPE, ignore ? SIG_IGN : SIG_DFL) == SIG_ERR) fail("signal");
    int fd[2];
    check(pipe(fd), "pipe");
    pid_t pid = fork();
    check((int)pid, "fork");
    if (pid == 0) {
        close_fd(fd[0]);
        close_fd(fd[1]);
        _exit(0);
    }
    close_fd(fd[0]);
    require_success(pid);
    if (write(fd[1], "x", 1) < 0) {
        if (errno != EPIPE) fail("write");
        perror("write (EPIPE)");
        close_fd(fd[1]);
        return 0;
    }
    close_fd(fd[1]);
    fputs("ecriture inattendue\n", stderr);
    return 1;
}
