#include <stdio.h>
#include <stdlib.h>

static int somme(const int *t, int n) {
    int s = 0;
    for (int i = 0; i < n; ++i)
        s += t[i];
    return s;
}

int main(void) {
    int n = 8;
    int *mesures = malloc(n * sizeof *mesures);
    if (!mesures) return EXIT_FAILURE;
    for (int i = 0; i < n; ++i)
        mesures[i] = i;
    printf("somme = %d\n", somme(mesures, n));
    free(mesures);
    return 0;
}
