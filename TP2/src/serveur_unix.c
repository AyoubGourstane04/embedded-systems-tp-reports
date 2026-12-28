#include "unix_addr.h"

static volatile sig_atomic_t stop;
static const char *owned_path;

static void on_stop(int sig) {
    (void)sig;
    stop = 1;
}

static void remove_socket(void) {
    if (owned_path && unlink(owned_path) < 0 && errno != ENOENT) perror("unlink");
}

static void serve(int client) {
    char buf[256];
    ssize_t n;
    while (!stop && (n = read(client, buf, sizeof buf)) != 0) {
        if (n < 0) {
            if (errno == EINTR) continue;
            perror("read client");
            return;
        }
        upper(buf, (size_t)n);
        for (ssize_t done = 0; done < n;) {
            ssize_t sent = send(client, buf + done, (size_t)(n - done), MSG_NOSIGNAL);
            if (sent < 0 && errno == EINTR && !stop) continue;
            if (sent <= 0) {
                if (sent < 0 && errno != EPIPE && errno != ECONNRESET)
                    perror("send client");
                return;
            }
            done += sent;
        }
    }
}

int main(int argc, char **argv) {
    if (argc > 2) return 2;
    const char *path = argc == 2 ? argv[1] : SOCKET_PATH;
    struct sockaddr_un addr = unix_address(path);
    struct sigaction action = { .sa_handler = on_stop };
    check(sigemptyset(&action.sa_mask), "sigemptyset");
    check(sigaction(SIGTERM, &action, NULL), "sigaction");
    check(sigaction(SIGINT, &action, NULL), "sigaction");
    int server = socket(AF_UNIX, SOCK_STREAM, 0);
    check(server, "socket");
    check(bind(server, (struct sockaddr *)&addr, sizeof addr), "bind");
    owned_path = path;
    if (atexit(remove_socket)) {
        remove_socket();
        return 1;
    }
    check(listen(server, 5), "listen");
    printf("ecoute: %s\n", path);
    check(fflush(stdout), "fflush");
    while (!stop) {
        int client = accept(server, NULL, NULL);
        if (client < 0 && errno == EINTR) continue;
        check(client, "accept");
        serve(client);
        close_fd(client);
    }
    close_fd(server);
    return 0;
}
