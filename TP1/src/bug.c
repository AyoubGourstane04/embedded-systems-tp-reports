#include <stdio.h>

static int somme(const int *t, int n) {
    int s = 0;
    for (int i = 0; i < n; ++i)
        s += t[i];
    return s;
}

int main(void) {
    int *mesures = NULL;
    int n = 8;
    printf("somme = %d\n", somme(mesures, n));
    return 0;
}
