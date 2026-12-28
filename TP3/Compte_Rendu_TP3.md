# TP3 — Threads POSIX et synchronisation

PC sous Ubuntu 26.04.1 dans WSL 2, noyau 6.18.33.2. La cible ARM est un binaire v6KZ exécuté par QEMU 10.2.1 sur le modèle ARM1176, avec une affinité au seul CPU logique 0. Le noyau utilisé pour les appels système est celui de WSL. Les temps sont mesurés avec `CLOCK_MONOTONIC`.

## A — Course de données

Quatre threads incrémentent chacun le compteur un million de fois. Dix essais ont été exécutés pour chaque version et sur chaque plateforme. [CSV des 60 essais](results/compteur.csv) · [Capture du journal](screenshots/A.png)

| Plateforme | Variante | Valeur min–max | Temps médian (ms) |
|---|---|---:|---:|
| PC | Simple | 1 000 314–2 064 211 | 2,931 |
| PC | Mutex | 4 000 000 | 167,608 |
| PC | Atomique | 4 000 000 | 41,391 |
| ARM1176, un CPU | Simple | 3 000 000–4 000 000 | 10,173 |
| ARM1176, un CPU | Mutex | 4 000 000 | 702,263 |
| ARM1176, un CPU | Atomique | 4 000 000 | 48,177 |

Deux incréments ordinaires peuvent lire la même valeur puis écrire le même résultat. La course de données rend le comportement indéfini en C. `volatile` conserve les accès du programme de démonstration et ne les synchronise pas. Le mutex protège toute la séquence. `atomic_fetch_add` effectue une lecture-modification-écriture atomique. L’atomique est moins coûteuse dans les mesures. Sur un CPU, la préemption permet encore une mise à jour perdue. L’écart entre les versions protégées dépend aussi du compilateur, des chemins de verrou et de la traduction QEMU.

## B — Producteurs et consommateurs

Deux producteurs fournissent chacun 50 000 entiers. Deux consommateurs les lisent dans le tampon circulaire. Le mutex protège les indices, l’occupation et le drapeau de fin. Les producteurs attendent `pas_plein` tant que le tampon est plein. Les consommateurs attendent `pas_vide` tant qu’il est vide et que la production continue. Quand les producteurs sont joints, le parent positionne `fin` sous mutex et réveille tous les consommateurs. Ils peuvent vider le tampon avant de sortir.

- **Validation.** Les 20 essais successifs à (N = 8) ont consommé 100 000 éléments pour une somme de **2 500 050 000**.
- **`if` au lieu de `while`.** L’essai a détecté un réveil sur tampon vide, production encore active. Un consommateur est sorti prématurément. L’autre a terminé le lot et la somme reste correcte dans cet essai. Un thread réveillé peut retrouver un prédicat faux si son concurrent reprend le mutex en premier ou si le réveil est spontané.
- **Une condition, `signal`, N = 1.** Le délai de 5 s a été atteint. Le père et les quatre threads étaient en attente futex. Le signal commun peut réveiller un consommateur alors qu’un producteur est celui qui peut faire progresser le tampon. Avec `broadcast` et les boucles de prédicat, les trois essais corrigés se terminent. La médiane est **1 598,265 ms** contre **2 416,897 ms** avec deux conditions ciblées. Le résultat ne démontre pas un avantage général du broadcast.

| Capacité N | Temps médian (ms) | Débit médian (éléments/s) |
|---|---:|---:|
| 1 | 2 416,897 | 41 375 |
| 2 | 1 614,840 | 61 926 |
| 8 | 1 341,927 | 74 520 |
| 64 | 599,210 | 166 887 |
| 1 024 | 51,310 | 1 948 948 |

Le débit croît avec la taille dans les cas mesurés. Les lots plus grands permettent de réduire les attentes quand le tampon est plein ou vide. Aucun plateau n’est établi. [Courbe](figures/debit.svg) · [Vingt essais](results/prodcons_20.csv) · [Essais fautifs](results/prodcons_defauts.csv) · [Capture du journal](screenshots/B.png)

## C — Mutex et verrou lecteur-écrivain

Chaque thread accède 200 000 fois à la table, avec les mêmes graines de tirage pour les deux implémentations. Pour chaque cas, le nombre d’écritures attendu et le total des cases coïncident. Temps médians de cinq exécutions, en ms.

| Lectures | PC mutex | PC lecteur-écrivain | Mono mutex | Mono lecteur-écrivain |
|---|---:|---:|---:|---:|
| 90 % | 42,009 | 200,933 | 10,944 | 14,217 |
| 50 % | 49,250 | 105,527 | 12,303 | 22,337 |
| 10 % | 44,172 | 72,521 | 11,423 | 20,400 |

Le verrou lecteur-écrivain permet des lectures simultanées sur plusieurs CPU. Il est intéressant si la proportion de lectures et leur durée permettent d’amortir la gestion des lecteurs et les synchronisations supplémentaires. Ici, les opérations protégées sont très courtes et le mutex est plus rapide dans tous les cas. Sur un CPU, il n’y a pas de lectures simultanées à exploiter. [CSV](results/lecteurs.csv) · [Capture du journal](screenshots/C.png)

## D — Barrière et passage à l’échelle

Pour N = 65 536, chaque configuration produit la somme **849,379504** et l’empreinte bit à bit **acdbc7e6e2800e5c**. L’accélération est `S = T(1)/T(p)` et l’efficacité est `E = S/p`. Chaque durée standard est une médiane de trois essais.

| Threads | PC ms | PC S | PC E | ARM ms | ARM S | ARM E |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 9,330 | 1,000 | 100,0 % | 304,831 | 1,000 | 100,0 % |
| 2 | 9,136 | 1,021 | 51,1 % | 296,927 | 1,027 | 51,3 % |
| 4 | 13,010 | 0,717 | 17,9 % | 309,323 | 0,985 | 24,6 % |
| 8 | 16,368 | 0,570 | 7,1 % | 306,040 | 0,996 | 12,5 % |

La loi d’Amdahl donne `f = (1/S - 1/p)/(1 - 1/p)`. Pour p = 2, 4 et 8, les valeurs effectives sont 0,958, 1,526 et 1,862 sur PC. À partir de p = 4, l’équation prédit 0,685 à huit threads, contre 0,570 mesuré. Les valeurs supérieures à 1 reflètent le ralentissement et les limites de ce modèle, qui n’isole pas les surcoûts. En ARM mono-CPU, l’ordonnancement des threads et les barrières ajoutent des coûts sans augmenter la capacité de calcul.

Une seule barrière garantit que toutes les écritures sont achevées avant la lecture suivante. Les pointeurs `src` et `dst` sont privés à chaque thread, donc leurs échanges n’ont pas à être synchronisés par une deuxième barrière. Les résultats correspondent bit à bit avec et sans la barrière supplémentaire. [Vérification directe à quatre threads](screenshots/direct.png) · [Mesures de diffusion](results/chaleur.csv)

### Cas N = 2²² sur PC

Le premier jeu de trois essais donnait 7,891 à huit threads, avec des temps à un thread de 719,761 à 3 214,869 ms. Le contrôle a effectué un échauffement par configuration puis cinq tours dont l’ordre est alterné.

| Threads | Médiane de contrôle (ms) | Accélération | Efficacité |
|---|---:|---:|---:|
| 1 | 1 365,334 | 1,000 | 100,0 % |
| 2 | 543,145 | 2,514 | 125,7 % |
| 4 | 437,511 | 3,121 | 78,0 % |
| 8 | 395,518 | 3,452 | 43,2 % |

L’empreinte **42a2aa4317000e5c** reste identique. Les temps à un thread varient encore de 737,326 à 3 097,285 ms au contrôle. L’accélération apparente à deux threads doit être interprétée avec cette dispersion. Une taille plus grande amortit le coût de synchronisation sur davantage de calcul, ce qui rejoint l’intuition de Gustafson. La comparaison porte sur deux tailles fixées au départ.

[Courbe des accélérations](figures/speedup.svg) · [Contrôle à ordre alterné](results/chaleur_grand_controle.csv) · [Capture du contrôle](screenshots/D5.png)
