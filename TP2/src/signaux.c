#include "common.h"
#include <string.h>
#include <sys/time.h>

static volatile sig_atomic_t count;
static volatile sig_atomic_t reap_error;

static void increment(int sig) {
    (void)sig;
    ++count;
}

static void reap(int sig) {
    (void)sig;
    int saved = errno;
    for (;;) {
        pid_t pid = waitpid(-1, NULL, WNOHANG);
        if (pid > 0) {
            ++count;
        } else if (pid == -1 && errno == EINTR) {
            continue;
        } else {
            if (pid == -1 && errno != ECHILD) reap_error = errno;
            break;
        }
    }
    errno = saved;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int signal_number, target;
    if (!strcmp(argv[1], "int")) {
        signal_number = SIGINT;
        target = 3;
    } else if (!strcmp(argv[1], "tic")) {
        signal_number = SIGALRM;
        target = 10;
    } else if (!strcmp(argv[1], "chld")) {
        signal_number = SIGCHLD;
        target = 5;
    } else if (!strcmp(argv[1], "stop")) {
        struct sigaction ignored = { .sa_handler = increment };
        check(sigemptyset(&ignored.sa_mask), "sigemptyset");
        if (sigaction(SIGSTOP, &ignored, NULL) == 0 || errno != EINVAL)
            return 1;
        perror("sigaction(SIGSTOP)");
        volatile unsigned long steps = 0;
        for (;;) ++steps;
    } else {
        return 2;
    }

    sigset_t blocked, original;
    check(sigemptyset(&blocked), "sigemptyset");
    check(sigaddset(&blocked, signal_number), "sigaddset");
    check(sigprocmask(SIG_BLOCK, &blocked, &original), "sigprocmask");
    struct sigaction action = {
        .sa_handler = signal_number == SIGCHLD ? reap : increment,
        .sa_flags = signal_number == SIGCHLD ? SA_NOCLDSTOP : 0
    };
    check(sigemptyset(&action.sa_mask), "sigemptyset");
    check(sigaction(signal_number, &action, NULL), "sigaction");
    check(sigdelset(&original, signal_number), "sigdelset");

    if (signal_number == SIGINT) {
        printf("pret PID=%ld\n", (long)getpid());
        check(fflush(stdout), "fflush");
    } else if (signal_number == SIGALRM) {
        struct itimerval timer = { .it_interval = {1, 0}, .it_value = {1, 0} };
        check(setitimer(ITIMER_REAL, &timer, NULL), "setitimer");
    } else {
        for (int i = 0; i < target; ++i) {
            pid_t pid = fork();
            check((int)pid, "fork");
            if (pid == 0) {
                delay_seconds(1);
                _exit(i);
            }
        }
    }

    for (int displayed = 0; displayed < target;) {
        while (count <= displayed && !reap_error) {
            if (sigsuspend(&original) < 0 && errno != EINTR) fail("sigsuspend");
        }
        if (reap_error) {
            errno = reap_error;
            fail("waitpid dans SIGCHLD");
        }
        while (displayed < count && displayed < target) {
            ++displayed;
            if (signal_number != SIGCHLD) {
                printf(signal_number == SIGINT ? "Interruption n°%d\n" : "tic %d\n",
                       displayed);
                check(fflush(stdout), "fflush");
            }
        }
    }
    if (signal_number == SIGCHLD) {
        errno = 0;
        if (waitpid(-1, NULL, WNOHANG) != -1 || errno != ECHILD) return 1;
        printf("%d fils recoltes; waitpid = -1, ECHILD; pere PID=%ld\n",
               (int)count, (long)getpid());
        check(fflush(stdout), "fflush");
        delay_seconds(3);
    }
    return 0;
}
