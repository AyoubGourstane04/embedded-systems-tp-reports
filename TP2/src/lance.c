#include "common.h"

int main(void) {
    double start = now_us();
    pid_t pid = fork();
    check((int)pid, "fork");
    if (pid == 0) {
        execlp("ls", "ls", "-l", "/etc", (char *)NULL);
        perror("execlp");
        _exit(127);
    }
    int status = wait_child(pid);
    double ms = (now_us() - start) / 1e3;
    if (WIFEXITED(status)) {
        printf("duree = %.3f ms, code retour = %d\n", ms, WEXITSTATUS(status));
        return WEXITSTATUS(status);
    }
    printf("duree = %.3f ms, signal = %d\n", ms, WTERMSIG(status));
    return 128 + WTERMSIG(status);
}
