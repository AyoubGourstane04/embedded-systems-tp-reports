# TP4 — Ordonnancement temps réel sous Linux

Les expériences utilisent Ubuntu 26.04.1 sous WSL 2, noyau 6.18.33.2 x86-64 avec PREEMPT_DYNAMIC. Le noyau invité exécute directement les politiques étudiées. Les expériences sont exécutées successivement. Le CPU logique 4 est utilisé pour la latence, la charge et les tâches Rate Monotonic. Le contrôle d’admission DEADLINE utilise une partition temporaire sur le CPU logique 11.

## A — Latence de réveil

Une attente absolue avec `clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, …)` vise l’instant initial augmenté de k périodes. Le retard subi à une activation ne décale pas les suivantes. Si l’instant demandé est déjà passé, l’attente retourne immédiatement. Le programme enregistre le retard entre l’échéance de réveil et l’instant mesuré juste après le réveil.

Cinq séries sont enregistrées, chacune sur 6 000 réveils espacés de 10 ms. Le CSV conserve les valeurs en nanosecondes. L’histogramme classe les observations selon les six intervalles de l’énoncé. Deux processus `yes` sont épinglés sur le CPU de mesure dans chaque condition chargée. Le maximum OTHER baisse de 13 407,248 à 9 314,302 µs dans cette paire de mesures. Cette observation ne caractérise pas une tendance générale sous charge. [Histogramme](figures/histogramme_latence.svg) · [Journal de mesure](results/AB.log)

## B — SCHED_FIFO

| Condition | Minimum (µs) | Moyenne (µs) | Maximum (µs) | P99 (µs) |
|---|---:|---:|---:|---:|
| OTHER au repos | 67,398 | 199,611 | 13 407,248 | 817,215 |
| OTHER en charge | 52,675 | 66,779 | 9 314,302 | 81,651 |
| FIFO 80 au repos | 16,082 | 138,796 | 1 713,365 | 750,538 |
| FIFO 80 en charge | 2,797 | 14,487 | 1 481,074 | 384,014 |
| FIFO 80 en charge sans mlockall | 2,767 | 11,947 | 1 347,724 | 93,091 |

- `ps` relève TS pour OTHER et FF pour FIFO, avec RTPRIO 80 dans ce dernier cas. `chrt -p` confirme la politique et la priorité. Une tâche FIFO peut préempter les processus de fond en politique normale.
- `mlockall` empêche l’éviction des pages verrouillées et évite certains défauts de page. Retirer l’appel a donné un maximum plus faible dans la répétition sous charge. La variation entre séries ne permet pas d’attribuer cet écart à la mémoire.
- Les réglages `sched_rt_period_us` et `sched_rt_runtime_us` ont été laissés à 1 000 000 et 950 000 µs. Le processus FIFO 50, borné à quatre secondes, a reçu **99,95 %** du temps CPU d’après sa propre mesure, avec **99 à 100 %** dans `top`. Le noyau WSL a `CONFIG_RT_GROUP_SCHED` désactivé. Dans cette configuration, le ratio de 95 % sert à l’admission DEADLINE et ne plafonne pas cette boucle FIFO. [Documentation du noyau](https://www.kernel.org/doc/html/latest/scheduler/sched-deadline.html#system-wide-settings)
- Le maximum de 13 407,248 µs est le plus grand retard observé parmi les cinq séries. Il n’établit aucune borne garantie. Le noyau PREEMPT_DYNAMIC, la planification de l’hôte et les interruptions de la VM peuvent ajouter des retards.

[Politiques et mesures](screenshots/AB.png) · [Relevés top](results/top_fifo.txt) · [Configuration noyau](results/kernel.txt)

## C — Rate Monotonic

Les tâches s’exécutent en FIFO pendant une fenêtre de lancement de 30 secondes, sur un CPU. Le travail est mesuré avec `CLOCK_THREAD_CPUTIME_ID`. Une échéance est manquée si la réponse à partir du lancement théorique dépasse la période.

| Ensemble | Tâche | R théorique (ms) | R max mesuré (ms) | Cycles | Échéances manquées |
|---|---|---:|---:|---:|---:|
| A | τ1 | 10 | 14,879 | 750 | 0 |
| A | τ2 | 30 | 34,886 | 500 | 0 |
| A | τ3 | 100 | 104,926 | 250 | 0 |
| B | τ1 | 20 | 20,869 | 600 | 0 |
| B | τ2 | 80 | 80,842 | 429 | 343 |
| A inversé | τ1 | 60 | 80,938 | 750 | 500 |
| A inversé | τ2 | 50 | 50,908 | 500 | 0 |
| A inversé | τ3 | 30 | 30,888 | 250 | 0 |

La récurrence idéale ajoute à C(i) l’interférence de chaque tâche de priorité supérieure, soit `ceil(R(i)/T(j)) × C(j)`. A est faisable sous RM. Pour B, τ2 suit 40 → 60 → 80 ms et dépasse son échéance de 70 ms. Pour A inversé, la période la plus longue obtient la priorité maximale. τ1 dépasse sa période de 40 ms dès le calcul idéal. Sa réponse idéale de 60 ms coïncide avec une activation de τ2. Si les coûts réels repoussent légèrement la fin, cette activation peut retarder τ1 d’environ 20 ms supplémentaires.

U(A) = 0,833 dépasse la borne suffisante de Liu et Layland, 0,780 pour trois tâches. A reste faisable d’après les réponses calculées. U(B) = 0,971 dépasse la borne de 0,828 pour deux tâches. Le test de réponse pour τ2 confirme l’échec de B.

[Capture des tâches](screenshots/C.png) · [Journal complet et priorités](results/C.log) · [CSV A](results/rm_A.csv) · [CSV B](results/rm_B.csv) · [CSV A inversé](results/rm_inverse.csv)

## D — SCHED_DEADLINE

Les deux essais réservent 2 ms de budget CPU, une échéance de 8 ms et une période de 10 ms. Les 1 000 départs donnent 999 intervalles.

| Travail | Min. (µs) | Moy. (µs) | Max. (µs) | Gigue (µs) |
|---|---:|---:|---:|---:|
| 75 % du budget | 9 261,606 | 10 040,227 | 20 163,596 | 10 901,990 |
| 150 % du budget | 19 367,699 | 20 000,221 | 20 664,361 | 1 296,662 |

1. À 75 %, la tâche demande 1,5 ms de CPU. La période moyenne observée reste proche de 10 ms, avec un intervalle maximal de 20,164 ms.
2. `sched_yield` abandonne le reste du budget et attend la recharge suivante. À 150 %, la charge demande 3 ms de CPU sur un budget de 2 ms, ce qui provoque une suspension au-delà du budget. La période moyenne passe à 20 ms. Les 1 000 travaux dépassent 8 ms en durée murale mesurée depuis leur départ effectif. Ce compteur n’est pas celui des échéances internes du noyau. [Comportement de sched_yield et du budget](https://www.kernel.org/doc/html/latest/scheduler/sched-deadline.html#behavior-of-sched-yield)
3. Les relations runtime > deadline et deadline > period donnent **EINVAL (22)**. [Appel système sched_setattr](https://man7.org/linux/man-pages/man2/sched_getattr.2.html)
4. Les réservations de 0,40 et 0,35 sont acceptées. La tentative à 0,30 porte la somme à 1,05 et est refusée avec **EBUSY (16)**. L’essai est réalisé dans une partition cpuset d’un seul CPU, avec plafond 0,95. La partition et l’activation du contrôleur sont retirées à la fin. [Contrôle d’admission et affinité](https://www.kernel.org/doc/html/latest/scheduler/sched-deadline.html#tasks-cpu-affinity)
5. DEADLINE choisit l’échéance absolue la plus proche et isole les budgets avec CBS. FIFO + RM utilise des priorités fixes et une analyse de réponse faite à part. Une surcharge individuelle sous DEADLINE peut étaler un travail sur plusieurs périodes. Sous FIFO, la priorité élevée peut retarder les tâches moins prioritaires.
6. Le test optionnel **cyclictest** a terminé 6 000 réveils en FIFO 80 à 10 ms sur CPU 4 avec mémoire verrouillée. Minimum **11 µs**, moyenne **135 µs**, maximum **3 502 µs**, alors que la série FIFO maison au repos atteint **1 713,365 µs**. cyclictest a aussi demandé temporairement une QoS de 0 µs via `/dev/cpu_dma_latency`. Il s’agit de deux mesures sous le même noyau WSL, sans PREEMPT_RT.

[Admission et erreurs](screenshots/D.png) · [Essai 75 %](results/deadline_75.csv) · [Essai 150 %](results/deadline_150.csv) · [Capture directe cyclictest](screenshots/Cyclic.png)
