#include "common.h"
#include <string.h>

int main(int argc, char **argv) {
    int duplex = argc == 2 && !strcmp(argv[1], "duplex");
    if (argc > 2 || (argc == 2 && !duplex)) return 2;

    int request[2], response[2];
    check(pipe(request), "pipe");
    if (duplex) check(pipe(response), "pipe");
    pid_t pid = fork();
    check((int)pid, "fork");
    if (pid == 0) {
        close_fd(request[1]);
        if (duplex) close_fd(response[0]);
        uppercase_stream(request[0], duplex ? response[1] : STDOUT_FILENO);
        const char eof[] = "fils: read = 0 (EOF)\n";
        write_all(STDERR_FILENO, eof, sizeof eof - 1);
        close_fd(request[0]);
        if (duplex) close_fd(response[1]);
        _exit(0);
    }

    close_fd(request[0]);
    if (duplex) close_fd(response[1]);
    /* The entire batch is smaller than PIPE_BUF. Close it before reading replies. */
    for (int i = 0; i < 5; ++i) {
        char message[32];
        int len = snprintf(message, sizeof message, "message %d\n", i);
        write_all(request[1], message, (size_t)len);
    }
    close_fd(request[1]);
    if (duplex) {
        char buf[64];
        ssize_t n;
        while ((n = read_retry(response[0], buf, sizeof buf)) > 0)
            write_all(STDOUT_FILENO, buf, (size_t)n);
        if (n < 0) fail("read");
        close_fd(response[0]);
    }
    require_success(pid);
    return 0;
}
