# Passage de relais — TP4

TP4 terminé. Attendre la demande d’Ayoub avant de commencer TP5. Sujet dans `td-tps.pdf`, pages physiques 33 à 37 (imprimées 32 à 36). Corrections dans `td_tp_corr.pdf`, pages physiques 75 et 76 (imprimées 74 et 75). Limite de six pages respectée.

## Environnement

- Ubuntu 26.04.1 sous WSL 2, noyau 6.18.33.2, `CONFIG_PREEMPT_DYNAMIC=y`, `CONFIG_PREEMPT_RT` et `CONFIG_RT_GROUP_SCHED` désactivés. Utiliser WSL pour les politiques du noyau, pas une émulation ARM en mode utilisateur. FIFO et DEADLINE sont disponibles via le compte root WSL. Le compte Windows et VirtualBox n’ont pas été modifiés.
- Le CPU logique 4 sert à la latence, à la charge de deux yes, à RM et à cyclictest. Le domaine d’admission a été réduit temporairement au CPU 11 via une partition cpuset v2. Le groupe et l’activation temporaire de cpuset ont été retirés. Après l’essai, `cgroup.subtree_control` affichait `cpu memory pids`, comme au départ.
- Aucun réglage de `sched_rt_*_us` modifié. Le ratio reste 950 000 / 1 000 000. Le plafond DEADLINE est bien observé dans la partition. Sur ce noyau sans RT_GROUP_SCHED, la boucle FIFO bornée a atteint 99,95 % d’un CPU. Garder les tâches RT bornées, vérifier la configuration effective du noyau et le retour à l’état initial.

## Reproduction

Dans WSL, `make -C src` compile `latence`, `rm`, `deadline` et `spin`. Les scripts compilent dans des dossiers temporaires et archivent dans `results/`. Exécuter sous root WSL, depuis TP4, dans l’ordre suivant.

1. `bash latency-run.sh` mesure les cinq séries de 6 000 réveils. Durée d’environ cinq minutes.
2. `bash rm-run.sh` exécute A, B et A inversé sur une fenêtre de 30 s chacun.
3. `bash extras-run.sh` mesure le spinner borné, teste DEADLINE à 75 % et 150 %, les paramètres invalides et l’admission. Le test optionnel est délégué à `cyclic-run.sh`.
4. Pour le test optionnel seul, `bash cyclic-run.sh`. Les paquets Ubuntu `rt-tests` et `libnuma1` sont extraits temporairement. La première tentative notée dans D.log a échoué sans libnuma. L’essai final a terminé et figure dans `cyclictest.txt`.

`report.py` régénère le PDF et l’histogramme SVG en lisant les CSV, les journaux et les captures. Sous Windows, il utilise ReportLab, Pillow et les polices Arial. L’interpréteur disponible était `C:/Program Files/Odoo 19.0.20261012/python/python.exe`.

## Résultats

- A–B. Maximum OTHER au repos 13 407,248 µs, OTHER en charge 9 314,302 µs, FIFO au repos 1 713,365 µs, FIFO en charge 1 481,074 µs, FIFO chargé sans mlockall 1 347,724 µs. Une série par cas.
- C. A sans échéance manquée. B, 343 échéances manquées pour τ2. A inversé, 500 échéances manquées pour τ1. Le temps idéal inversé de τ1 est à la frontière de 60 ms, ce qui rend la mesure sensible à l’activation suivante de τ2.
- D. Périodes moyennes de 10 040,227 µs à 75 % et 20 000,221 µs à 150 %. Deux EINVAL (22). Réservations 0,40 et 0,35 admises, 0,30 refusée avec EBUSY (16). cyclictest 6 000/6 000, min/moy/max 11/135/3 502 µs. Test sur noyau WSL, pas de mesure PREEMPT_RT.
- C et Cyclic sont des captures directes. AB et D sont des captures d’extraits des journaux affichés dans un terminal.

## Livrables

`output/pdf/Compte_Rendu_TP4.pdf`, `Compte_Rendu_TP4.md`, `TP4_remise.zip`, l’histogramme SVG et les captures PNG. Les CSV du benchmark sont complets.
