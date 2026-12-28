# TP5 — Inversion de priorité, mémoire et communication temps réel

Mesures sur Ubuntu 26.04.1 dans WSL 2, noyau 6.18.33.2. Les priorités sont appliquées par le noyau invité. Les mesures décrivent cette VM. Aucun réglage global du noyau n’a été modifié.

## A — Défauts de page et mémoire verrouillée

Le programme alloue 32 Mio et lit puis écrit un octet par page de 4 096 octets. `getrusage` comptabilise les défauts. Le tableau donne les médianes de trois exécutions par condition.

| mlockall | Phase | Durée (ms) | Fautes mineures | Fautes majeures |
|---|---|---:|---:|---:|
| Inactif | Préparation | 0,000330 | 2 | 0 |
| Inactif | Allocation | 0,004541 | 1 | 0 |
| Inactif | Premier parcours | 32,323800 | 16 382 | 0 |
| Inactif | Second parcours | 0,152788 | 0 | 0 |
| Actif | Verrouillage | 0,107686 | 50 | 0 |
| Actif | Allocation | 10,712755 | 8 193 | 0 |
| Actif | Premier parcours | 0,131773 | 0 | 0 |
| Actif | Second parcours | 0,126762 | 0 | 0 |

- **A2.** Sans verrouillage, les 16 382 fautes pour environ 8 192 pages donnent presque deux défauts par page. Le code réalise une lecture puis une écriture. Une page anonyme jamais touchée peut d’abord être mappée sur la page zéro. L’écriture alloue ensuite une page privée par copie sur écriture. Une page déjà modifiée par l’allocateur ne suit pas forcément les deux étapes.
- **A3.** Avec `MCL_CURRENT|MCL_FUTURE`, la population des pages futures se produit à l’allocation dans cette expérience. Le coût se déplace au démarrage et le premier parcours ne déclenche plus de fautes. Pour un thread temps réel, préparer et verrouiller les allocations avant le traitement périodique réduit ces retards. [Linux man-pages — mlockall](https://www.man7.org/linux/man-pages/man2/mlockall.2.html)
- **A4.** `prefault_pile` touche les pages d’un tableau local volatile de 64 Kio. Dans un processus neuf, le premier appel récursif passe de **11 fautes et 0,012965 ms** à **0 faute et 0,001181 ms** en médiane. Le préchargement coûte 17 fautes et 0,050690 ms dans la phase de préparation.
- **A5.** La limite mesurée est de 67 108 864 octets, soit **64 Mio**. Sur la carte de 512 Mo nominaux, le budget dépend des valeurs souple et dure de RLIMIT_MEMLOCK, des privilèges et de la RAM réellement disponible. Le verrouillage excessif réduit la mémoire récupérable et peut faire échouer une allocation.

[Mesures A](results/fautes.csv) · [Capture de vérification](screenshots/V.png)

## B — Inversion de priorité

B détient le mutex pendant 500 ms de calcul CPU à la priorité 10. H, priorité 30, est libérée nominalement à 100 ms. M, priorité 20, est libérée à 200 ms et demande 2 000 ms de calcul. Les événements sont enregistrés en mémoire, puis imprimés après la fin des threads. Les chronogrammes représentent les intervalles d’événements et la possession du mutex, sans tracer chaque changement de contexte.

| Affinité | Protocole | Demande H depuis t0 (ms) | Attente dans le mutex (ms) | Acquisition depuis réveil prévu (ms) |
|---|---|---:|---:|---:|
| CPU 4 | Aucun | 100,037 | 2 403,514 | 2 403,551 |
| CPU 4 | Héritage | 100,202 | 400,047 | 400,250 |
| CPU 4 | Plafond 30 | 500,291 | 0,043 | 400,334 |
| B/H sur 4, M sur 5 | Aucun | 100,017 | 400,236 | 400,253 |
| B/H sur 4, M sur 5 | Héritage | 100,013 | 400,181 | 400,194 |
| B/H sur 4, M sur 5 | Plafond 30 | 500,344 | 0,041 | 400,386 |

1. **Sans protocole**, H attend le mutex et M préempte B. B reprend après la fin de M et libère vers 2 504 ms. Le scénario correspond à l’inversion décrite dans le polycopié.
2. **Avec héritage**, H bloquée transmet temporairement sa priorité à B. M ne préempte plus B pendant la section critique et H attend environ 400 ms.
3. **Avec plafond**, B prend immédiatement la priorité effective 30. Sur le même CPU, H de même rang FIFO n’arrive à appeler le verrou qu’après la libération. Son attente dans le mutex est donc presque nulle mais son délai depuis le réveil prévu reste d’environ 400 ms. Un plafond de 20 est invalide pour H et son appel renvoie **EINVAL (22)**. Le plafond doit couvrir la priorité la plus élevée d’un utilisateur du mutex. [POSIX — validation du plafond](https://www.man7.org/linux/man-pages/man3/pthread_mutex_timedlock.3p.html)
4. **Sur deux CPU**, M n’interrompt plus l’exécution de B. Le retard causé par l’interposition de M disparaît. H attend le temps de calcul résiduel de la section critique sans protocole et avec héritage.
5. **TD 4, exercice 3.** Sans protocole, B travaille de 0 à 3, M de 3 à 9 et B termine sa section critique à 10. H obtient le verrou à 10, termine à 13 et a un temps de réponse de 11 unités. Avec héritage, B libère à 4, H finit à 7 et sa réponse vaut 5 unités. Les attentes dans le verrou sont 8 et 2 unités. Le TP illustre la même différence entre interférence de M et travail résiduel de B.

[Chronogramme mono-CPU](figures/chronogramme_mono.svg) · [Chronogramme à deux CPU](figures/chronogramme_multi.svg) · [Traces complètes](results/AB.log)

## C — Communication et récupération

**C1–C2.** Le producteur FIFO 70 envoie 5 000 échantillons à 1 kHz dans un anneau POSIX de 64 places. Quand il est plein, le dépôt est abandonné et la perte comptée. Le consommateur FIFO 60 attend par une condition monotone bornée à deux secondes. Il mesure l’intervalle entre l’horodatage à l’émission et la réception. Après la fin de production, il vide le tampon et compte les trous de séquence, y compris les pertes en fin de flux.

**C3 et C5.** Trois séries de 5 000 échantillons par combinaison. Producteur, consommateur et, pour la charge, deux processus de fond sont épinglés au CPU 4. Les valeurs regroupent les 15 000 échantillons par ligne. La gigue est maximum moins minimum.

| Transport | Condition | Reçus | Perdus | Min (µs) | Moy (µs) | P99 (µs) | Max (µs) | Gigue (µs) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Anneau | Repos | 15 000 | 0 | 1,721 | 13,078 | 36,964 | 207,999 | 206,278 |
| Tube FIFO | Repos | 15 000 | 0 | 1,797 | 15,572 | 46,363 | 652,126 | 650,329 |
| Anneau | Charge | 15 000 | 0 | 1,529 | 5,186 | 24,941 | 643,302 | 641,773 |
| Tube FIFO | Charge | 15 000 | 0 | 1,498 | 3,940 | 19,366 | 588,767 | 587,269 |

Au repos, l’anneau a une moyenne, un P99 et une gigue inférieurs. Le FIFO est plus rapide en moyenne et au P99 pendant la charge testée. La mémoire partagée évite la copie dans le tampon du tube, permet de prévoir la capacité et laisse le contrôle de la synchronisation à l’application. Le FIFO requiert une interface noyau et le découpage explicite d’un flux d’octets. Ces propriétés ne suffisent pas à prédire un classement uniforme des latences.

**C4.** Le mutex et la condition partagés doivent avoir `PTHREAD_PROCESS_SHARED`. L’héritage de priorité réduit l’impact d’un tiers de priorité intermédiaire si l’un des processus attend un verrou détenu par un participant de priorité inférieure.

**C6.** Le détenteur meurt volontairement pendant une modification dans une démonstration séparée. Le prochain acquéreur reçoit **EOWNERDEAD (130)** avec le verrou acquis. Il répare l’état, appelle `pthread_mutex_consistent`, déverrouille puis vérifie la réutilisation du mutex. Un déverrouillage sans réparation peut rendre le mutex irrécupérable. [Linux man-pages — mutex robuste](https://www.man7.org/linux/man-pages/man3/pthread_mutexattr_setrobust.3.html)

[Capture directe de la communication](screenshots/C.png) · [Statistiques de chaque série](results/C.log) · [Capture de la récupération](screenshots/V.png)
