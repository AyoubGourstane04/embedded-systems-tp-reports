#include <stdio.h>
#include <unistd.h>

int main(void) {
    printf("PID = %ld\n", (long)getpid());
    printf("sizeof(long) = %zu\n", sizeof(long));
    printf("sizeof(void *) = %zu\n", sizeof(void *));
    return 0;
}
