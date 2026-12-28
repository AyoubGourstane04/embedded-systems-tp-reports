# TP1 – Prise en main de l’environnement embarqué

Linux Mint 22.3 (Zena) fonctionne dans VirtualBox. QEMU en mode utilisateur exécute les binaires ARM. Les appels système s’exécutent avec le noyau de la VM. La LED est simulée par un fichier.

## A – Shell et scripts

| Information | Commande | Valeur relevée |
|---|---|---|
| Processeur et architecture | `grep -m1 'model name' /proc/cpuinfo`, `uname -m` | Intel Core i5-13420H, x86_64 |
| Processeurs logiques visibles | `grep -c '^processor' /proc/cpuinfo` | 3 |
| Mémoire totale | `free -m` | 3 916 Mio |
| Version du noyau | `uname -r`, `cat /proc/version` | 6.14.0-37-generic |
| Préemption | `uname -v` | SMP PREEMPT_DYNAMIC |

[info.sh](src/info.sh) a affiché 1 756 Mio libres et 216 processus. La charge moyenne sur 1, 5 et 15 min était de 2,37, 1,13 et 0,63. Les cinq relevés à une minute étaient 2,37, 2,18, 2,18, 2,18 et 2,18.

- `grep '^processor' /proc/cpuinfo | wc -l` a donné 3.
- `ps aux --sort=-%mem | head -n 6` affiche l’en-tête et les cinq processus les plus consommateurs de mémoire.
- `ps -u "$(id -un)" --no-headers | wc -l` a donné 76.
- `man 2 nanosleep` sélectionne la section des appels système. `man 3 printf` sélectionne celle des fonctions de bibliothèque.

[Capture système](screenshots/A_system.png) · [Capture des processus](screenshots/A_process.png)

## B – Compilation croisée et déploiement

[hello.c](src/hello.c) affiche le PID et les tailles de `long` et de `void *`. Les deux types occupent 8 octets dans le binaire natif et 4 dans le binaire ARM sous QEMU. Le [Makefile](src/Makefile) permet la compilation native et ARM, le nettoyage et le déploiement SCP vers une cible paramétrable. Dans cette expérience, QEMU ouvre les exécutables locaux.

Les deux binaires liés avec la glibc de la chaîne Ubuntu, avec et sans options ARMv6, portent l’attribut ELF v7 et renvoient 132 (SIGILL) sur le modèle ARM1176. Avant édition de liens, l’objet compilé avec les options requises porte bien l’attribut v6. L’écart apparaît donc à l’édition de liens avec les composants du sysroot. [Capture des exécutions](screenshots/B_arch.png) · [Journal ELF](results/arch.txt)

La [liaison statique avec les bibliothèques Alpine armhf](armv6.sh) a produit un ELF v6KZ. Le même `hello.c` a ensuite fonctionné sous QEMU avec le modèle ARM1176, en affichant 4 octets pour `long` et `void *`. [Capture ARM1176](screenshots/B_arm1176.png) · [Journal](results/armv6.txt)

## C – Débogage

GDB se connecte au serveur de débogage QEMU sur la boucle locale. Après `continue`, le programme reçoit SIGSEGV dans `somme`. `bt` montre l’appel depuis `main`. `frame 0`, `print t` et `info locals` confirment `t = 0x0`, `i = 0` et `s = 0`. La lecture `t[i]` déréférence le pointeur nul.

La [version corrigée](src/bug_fixed.c) alloue huit entiers, initialise chaque case à son indice et libère le tableau. `break somme`, `next` et `watch s` suivent les changements 1, 3, 6, 10, 15, 21 et 28. L’addition initiale de zéro laisse la somme inchangée. Le programme a affiché `somme = 28`.

[Capture du SIGSEGV](screenshots/C_crash.png) · [Capture du point de surveillance](screenshots/C_watch.png)

## D – Boucle périodique

[blink.c](src/blink.c) mesure 200 demi-périodes de 500 ms avec `CLOCK_MONOTONIC`. La gigue vaut le maximum moins le minimum. La dérive vaut la somme des périodes moins 100 000 ms. Deux processus `yes` ajoutent de la charge pendant le second essai.

Les blocages de l’invité Mint pendant l’essai en charge ont conduit à refaire les mesures sous Ubuntu dans WSL 2. Les deux lignes du tableau proviennent du même binaire ARMv6 exécuté avec `qemu-arm -cpu arm1176`.

| Condition | Min. (ms) | Moy. (ms) | Max. (ms) | Gigue (ms) | Dérive (ms) |
|---|---:|---:|---:|---:|---:|
| Au repos | 500,193 | 500,659 | 506,931 | 6,738 | 131,796 |
| En charge | 500,204 | 500,584 | 506,620 | 6,416 | 116,829 |

Sur ces deux séries ARM, la gigue diminue de 0,322 ms en charge. Ce résultat décrit la série observée, sans établir un effet général de la charge. À titre de contrôle, le binaire x86-64 sous WSL 2 a donné 0,517 ms de gigue au repos et 0,214 ms en charge. L’essai au repos dans Mint avait produit une gigue de 2 749,331 ms. Le journal VirtualBox signale des échecs de rattrapage de l’horloge.

[Capture du journal des mesures ARM1176](screenshots/D_arm1176.png) · [ARM au repos](results/armv6-idle.csv) · [ARM en charge](results/armv6-load.csv) · [Contrôle x86-64](screenshots/D_WSL.png) · [Horloge VirtualBox](results/virtualbox-clock.txt)

Les écritures, le coût des appels et le délai de réveil s’ajoutent à chaque attente relative. L’attente absolue avec `clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, ...)` vise l’échéance de départ augmentée de k × 500 ms et empêche le report du retard sur les échéances suivantes. Les deux essais ne démontrent pas une borne de pire cas. La plateforme ne peut donc pas être qualifiée de temps réel dur d’après ces mesures. L’essai facultatif sur GPIO17 demande une carte physique.
