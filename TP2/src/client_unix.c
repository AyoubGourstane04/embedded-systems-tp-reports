#include "unix_addr.h"

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3 || strlen(argv[1]) > 1024) {
        fputs("usage: client_unix MESSAGE [socket]\n", stderr);
        return 2;
    }
    struct sockaddr_un addr = unix_address(argc == 3 ? argv[2] : SOCKET_PATH);
    int fd = socket(AF_UNIX, SOCK_STREAM, 0);
    check(fd, "socket");
    check(connect(fd, (struct sockaddr *)&addr, sizeof addr), "connect");
    write_all(fd, argv[1], strlen(argv[1]));
    write_all(fd, "\n", 1);
    check(shutdown(fd, SHUT_WR), "shutdown");

    char buf[256];
    ssize_t n;
    while ((n = read_retry(fd, buf, sizeof buf)) > 0)
        write_all(STDOUT_FILENO, buf, (size_t)n);
    if (n < 0) fail("read");
    close_fd(fd);
    return 0;
}
