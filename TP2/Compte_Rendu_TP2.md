# TP2 — Processus et communication inter-processus

Les essais natifs utilisent Ubuntu 26.04.1 dans WSL 2, noyau 6.18.33.2, avec GCC 15.2. Les essais ARM utilisent un binaire v6KZ lié statiquement et QEMU en mode utilisateur avec le modèle ARM1176. Les deux exécutables sollicitent le noyau WSL 2.

## A — Création et terminaison

1. [fils.c](src/fils.c) crée N fils. Chaque fils affiche son PID et son PPID, attend i secondes et appelle `_exit(10+i)`. Le père récolte toutes les terminaisons. Les trois premiers codes mesurés sont **10, 11 et 12**.
2. Le second terminal a exécuté `kill -9 1329` sur le fils vérifié du programme. Le père a affiché `WIFSIGNALED=1 WTERMSIG=9`. Les macros `WEXITSTATUS` et `WTERMSIG` s’emploient selon le type de terminaison.
3. Le père 748 a attendu 30 s avant de récolter ses fils. Pendant l’attente, 750 et 751 étaient en **Z+**. Le noyau garde le statut d’un zombie après sa terminaison jusqu’à sa collecte par `wait`. Le signe + correspond au groupe de premier plan du terminal.
4. Les fils 805 et 806 avaient le PPID 803, puis 330 après la sortie du père. L’adoptant observé est **/init** de WSL, identifié comme `Relay(333)`. Dans une autre configuration, l’adoptant peut être le PID 1 ou un autre sous-récolteur.
5. [lance.c](src/lance.c) exécute `ls -l /etc` dans le fils via `execlp`. `CLOCK_MONOTONIC` a donné **4,975 ms** entre le point de départ avant fork et le retour de waitpid. Le code de retour est **0**.

[Statuts de wait](screenshots/A1.png) · [Terminal de kill](screenshots/A2.png) · [Captures ps zombie et orphelin](screenshots/A3.png) · [Sortie de ls](results/lance.txt)

## B — Tubes

1. [tubes.c](src/tubes.c) envoie cinq messages, de `message 0` à `message 4`. Le fils écrit les versions majuscules sur sa sortie standard. La lecture retourne 0 après fermeture du dernier écrivain et vidage du tube.
2. Avec `duplex`, un tube transporte les requêtes et l’autre les réponses. Chaque processus ferme les extrémités qu’il n’utilise pas. Le père affiche les cinq réponses. Il peut écrire le lot complet avant de lire grâce à sa taille bornée.
3. Le parent de [sigpipe.c](src/sigpipe.c) écrit après la fin du lecteur. L’action par défaut de SIGPIPE donne le statut shell **141** (128 + 13). En ignorant SIGPIPE, `write` renvoie **-1** et `errno` vaut **EPIPE**.
4. [compte.c](src/compte.c) ouvre la sortie de `ps -e | wc -l` avec `popen`. La série a compté **105 lignes**, soit **104 processus** après retrait de l’en-tête. Le nombre dépend notamment de l’activité du poste et des processus du pipeline.

[Capture des tubes](screenshots/B.png) · [Journal complet](results/B.log)

## C — Signaux

1. Trois Ctrl-C envoyés au pseudo-terminal ont produit trois messages `Interruption n°1` à `Interruption n°3`. Le gestionnaire incrémente un `volatile sig_atomic_t`. La boucle principale appelle printf, car printf n’est pas async-signal-safe. `sigsuspend` remplace `pause` pour débloquer et attendre atomiquement le signal, ce qui évite la fenêtre entre le test du compteur et l’attente.
2. `setitimer(ITIMER_REAL, …)` arme un intervalle d’une seconde. Le journal montre les dix tics attendus.
3. Le gestionnaire SIGCHLD sauvegarde errno et boucle sur `waitpid(-1, NULL, WNOHANG)`. Plusieurs sorties peuvent être représentées par un seul signal. Les cinq fils ont été collectés. `ps --ppid` a affiché l’en-tête seul pendant que le parent vivait encore, et un dernier appel à `waitpid` a confirmé `ECHILD`.
4. La tentative d’installer un gestionnaire pour SIGSTOP a échoué avec **EINVAL**. L’état du processus de calcul est passé à **T+** après SIGSTOP et à **R+** après SIGCONT. SIGSTOP ne peut être ni intercepté, ni bloqué, ni ignoré.

[Code](src/signaux.c) · [Capture des signaux](screenshots/C.png) · [Journal complet](results/C.log)

## D — Sockets Unix et performances IPC

1. Le [serveur](src/serveur_unix.c) lie `/tmp/tp2.sock` à un socket Unix en mode flux, appelle `listen` et traite les connexions avec `accept`. Le [client C](src/client_unix.c) reçoit `BONJOUR SOCKET`. Avec `nc -N -U /tmp/tp2.sock`, le serveur renvoie les deux lignes en majuscules. `shutdown(SHUT_WR)` signale la fin des requêtes. Le chemin est retiré après SIGTERM.
2. [pingpong.c](src/pingpong.c) envoie puis reçoit un octet 100 000 fois. Chaque cellule indique la médiane de trois moyennes, en µs par aller-retour. La boucle est chronométrée avec `CLOCK_MONOTONIC` après la mise en place du fils.

| Configuration | Deux tubes (µs) | socketpair (µs) |
|---|---:|---:|
| PC x86-64, sans affinité | 25,545 | 25,325 |
| ARM1176, QEMU utilisateur | 26,722 | 25,466 |
| PC, père et fils sur CPU logique 0 | 2,008 | 3,293 |
| PC, père sur CPU 0 et fils sur CPU 1 | 25,641 | 25,608 |

3. Le trajet complet comprend les appels système, la copie de données, les réveils et l’ordonnancement. L’emplacement des processus et les décisions du noyau modifient la part de chaque coût. Pour les tubes, l’ARM émulé est ici environ 4,6 % plus lent. Pour le socket, l’écart d’environ 0,6 % est inférieur à la dispersion observée sur les essais ARM. La traduction QEMU s’ajoute au contexte de mesure, qui ne permet pas d’établir une durée sur une carte réelle. Le chronométrage ne sépare pas le coût des changements de contexte.
4. `taskset -c 0` fixe les deux processus au même CPU logique. Le mode à deux CPU applique `sched_setaffinity` séparément au père et au fils. Sur cette VM, le même CPU a donné des durées plus courtes. L’absence de réveils inter-CPU peut contribuer à ce résultat. Les mesures ne permettent pas de l’isoler des effets de l’ordonnanceur et de l’hyperviseur.

[Serveur et client en cours d’exécution](screenshots/D1.png) · [Capture des mesures](screenshots/D2.png) · [CSV des douze essais](results/performances.csv)
