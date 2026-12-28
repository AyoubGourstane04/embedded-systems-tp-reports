#ifndef TP2_COMMON_H
#define TP2_COMMON_H
#include <ctype.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static inline void fail(const char *what) {
    perror(what);
    exit(EXIT_FAILURE);
}

static inline void check(int result, const char *what) {
    if (result == -1) fail(what);
}

static inline void close_fd(int fd) {
    check(close(fd), "close");
}

static inline ssize_t read_retry(int fd, void *buf, size_t len) {
    ssize_t n;
    do n = read(fd, buf, len); while (n < 0 && errno == EINTR);
    return n;
}

static inline void write_all(int fd, const void *buf, size_t len) {
    const char *p = buf;
    while (len) {
        ssize_t n = write(fd, p, len);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) {
            if (n == 0) errno = EIO;
            fail("write");
        }
        p += n;
        len -= (size_t)n;
    }
}

static inline int wait_child(pid_t pid) {
    int status;
    pid_t got;
    do got = waitpid(pid, &status, 0); while (got < 0 && errno == EINTR);
    check((int)got, "waitpid");
    return status;
}

static inline void require_success(pid_t pid) {
    int status = wait_child(pid);
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) {
        fprintf(stderr, "fils %ld: statut brut %d\n", (long)pid, status);
        exit(EXIT_FAILURE);
    }
}

static inline void upper(char *buf, size_t len) {
    for (size_t i = 0; i < len; ++i)
        buf[i] = (char)toupper((unsigned char)buf[i]);
}

static inline void uppercase_stream(int input, int output) {
    char buf[256];
    ssize_t n;
    while ((n = read_retry(input, buf, sizeof buf)) > 0) {
        upper(buf, (size_t)n);
        write_all(output, buf, (size_t)n);
    }
    if (n < 0) fail("read");
}

static inline double now_us(void) {
    struct timespec ts;
    check(clock_gettime(CLOCK_MONOTONIC, &ts), "clock_gettime");
    return (double)ts.tv_sec * 1e6 + (double)ts.tv_nsec / 1e3;
}

static inline void delay_seconds(unsigned seconds) {
    struct timespec remaining = { .tv_sec = seconds };
    while (nanosleep(&remaining, &remaining) < 0)
        if (errno != EINTR) fail("nanosleep");
}
#endif
