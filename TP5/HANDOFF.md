# Passage de relais — TP5

TP5 est terminé. Attendre la demande d’Ayoub avant de commencer TP6. Le sujet correspond aux pages PDF 38 à 43 de `td-tps.pdf` (folios 37 à 42). Le corrigé TP5 correspond aux pages PDF 77 et 78 de `td_tp_corr.pdf` (folios 76 et 77). Le rapport respecte la limite de sept pages.

## Environnement et reproduction

- Ubuntu 26.04.1 sous WSL 2, noyau 6.18.33.2. Le compte root WSL a permis d’utiliser FIFO. Aucun quota RT ni paramètre noyau n’a été modifié. Les CPU logiques 4 et 5 sont utilisés. La limite MEMLOCK mesurée est de 64 Mio.
- `make -C src` construit notamment `fautes`, les variantes d’inversion, `shm_prod`, `shm_cons` et `robuste`. La totalité des sources a été compilée avec `-Werror`.
- Sous root WSL, depuis TP5, lancer `bash ab-run.sh`, puis `bash ipc-run.sh` pour reproduire les mesures sans superposition. Les échantillons de C sont écrits après retour à SCHED_OTHER. Chaque essai lance et nettoie ses propres objets IPC. `bash validation-run.sh` refait une vérification courte de la mémoire et du mutex robuste.
- `report.py` génère le PDF et les deux figures SVG. Il utilise ReportLab, Pillow et Arial sous Windows. L’interpréteur qui a servi était `C:/Program Files/Odoo 19.0.20261012/python/python.exe`.
- Les captures `V.png` et `C.png` sont des captures directes. `B.png` montre un extrait réel du journal AB ouvert après les mesures. Les traces détaillées sont dans les CSV.

## Résultats et précautions

- A. Premier parcours sans verrouillage : 16 382 fautes mineures. Avec verrouillage : 8 193 à l’allocation, zéro au parcours. Le préchargement de 64 Kio de pile fait passer le premier appel récursif de 11 fautes à zéro. Le corrigé annonce environ une faute par page, mais le code fourni fait une lecture puis une écriture, compatible avec le relevé proche de deux.
- B. Même CPU : H attend 2 403,514 ms sans protocole et 400,047 ms avec héritage. Avec plafond 30, le délai de l’appel au verrou est 0,043 ms, mais H ne tourne que vers t = 500 ms, soit 400 ms après son réveil programmé. Plafond 20 : EINVAL pour H. Mettre M sur le CPU 5 élimine son interférence sur B, qui reste sur 4 avec H.
- C. Douze essais de 5 000 échantillons et zéro perte. L’anneau est plus rapide en moyenne au repos et le FIFO est plus rapide en moyenne sous la charge testée. Les maxima et P99 sont reportés sans extrapolation matérielle. Le test d’un mutex robuste, séparé, donne EOWNERDEAD (130), puis état réparé et verrou réutilisable.
- Les scripts n’installent aucun paquet, ne modifient aucun paramètre global et utilisent des noms IPC distincts. Les noms et objets temporaires sont retirés à la fin.

## Livrables

`output/pdf/Compte_Rendu_TP5.pdf`, `Compte_Rendu_TP5.md`, `TP5_remise.zip`, deux chronogrammes SVG, les captures PNG, les sources avec Makefile et les CSV bruts.
