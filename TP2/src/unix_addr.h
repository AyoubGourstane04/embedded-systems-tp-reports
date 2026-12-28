#ifndef TP2_UNIX_ADDR_H
#define TP2_UNIX_ADDR_H
#include "common.h"
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>

#define SOCKET_PATH "/tmp/tp2.sock"

static inline struct sockaddr_un unix_address(const char *path) {
    struct sockaddr_un addr = { .sun_family = AF_UNIX };
    if (strlen(path) >= sizeof addr.sun_path) {
        errno = ENAMETOOLONG;
        fail("chemin du socket");
    }
    strcpy(addr.sun_path, path);
    return addr;
}
#endif
