#include "common.h"

int main(void) {
    FILE *output = popen("ps -e | wc -l", "r");
    if (!output) fail("popen");
    int lines;
    int parsed = fscanf(output, "%d", &lines);
    int status = pclose(output);
    check(status, "pclose");
    if (parsed != 1 || lines < 1 || !WIFEXITED(status) || WEXITSTATUS(status)) {
        fputs("sortie ou statut inattendu du pipeline\n", stderr);
        return 1;
    }
    printf("lignes ps -e = %d, processus hors en-tete = %d\n", lines, lines - 1);
    return 0;
}
