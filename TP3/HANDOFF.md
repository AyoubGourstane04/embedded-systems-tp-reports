# Passage de relais — TP3

TP3 est terminé. Attendre qu’Ayoub demande le passage au TP4. Le sujet se trouve dans `td-tps.pdf`, pages physiques 28 à 32 (imprimées 27 à 31). Le corrigé est aux pages physiques 72 à 74 (imprimées 71 à 73) de `td_tp_corr.pdf`. Le compte rendu final respecte la limite de six pages.

## Environnement et reproduction

- Linux natif pour les mesures de référence sous Ubuntu 26.04.1 dans WSL 2. La VM Mint avait subi des blocages prolongés au TP1. Aucune modification VirtualBox pour TP3.
- Le benchmark ARM s’exécute via QEMU utilisateur, modèle ARM1176 et affinité au CPU logique 0. Il utilise un exécutable v6KZ lié statiquement. Les appels système restent ceux du noyau WSL 2. Le système hôte est commun aux deux séries.
- `make -C src` construit les huit variantes. La compilation native a aussi été vérifiée avec `-Werror`. `bash run.sh A`, `B`, `C`, `D` et `D5` relancent chaque groupe. Les CSV et journaux correspondants sont réécrits. Lancer les groupes successivement pour éviter de superposer les chronométrages.
- Les groupes A et D extraient temporairement la chaîne croisée depuis `~/.cache/tp2-debs`. `build-arm.sh` ajoute `libgcc-15-dev-armhf-cross` aux dépendances pour stdatomic.h. Le lien final utilise le sysroot Alpine armhf validé dans `TP1/alpine-armv6.tar.gz`, avec possibilité de placer une copie à la racine de TP3.
- `report.py` régénère le PDF et les deux figures SVG sous Windows. Il utilise ReportLab, Pillow et les polices Arial et Consolas. L’interpréteur de ce poste est `C:/Program Files/Odoo 19.0.20261012/python/python.exe`. Actualiser les captures et les valeurs du compte rendu Markdown après un nouvel essai.

## Résultats et points à conserver

- A. 60 essais. Les variantes mutex et atomique donnent toutes 4 000 000. La variante volontairement non protégée perd des incréments sur le PC et dans un des dix essais ARM mono-CPU.
- B. 20/20 sommes correctes à N = 8. Le mauvais `if` provoque un retrait abandonné après un réveil sur tampon vide, malgré une somme finale juste. Avec une condition et un seul signal à N = 1, le délai de 5 s expire et les cinq threads attendent sur futex. Trois exécutions broadcast correctes. Le débit médian augmente de 41 375 à 1 948 948 éléments/s entre N = 1 et 1 024.
- C. Le mutex est plus rapide pour les trois mélanges de lecture/écriture sur multicoeur et mono-CPU. La section critique ne contient qu’un accès à la table.
- D. Empreintes identiques avec une ou deux barrières. Le texte du corrigé introduit la seconde barrière par « Oui », mais sa conclusion précise qu’elle est superflue avec les pointeurs locaux. Les mesures confirment cette conclusion. Le petit tableau ralentit à huit threads dans les essais PC. Pour le grand, le premier rapport apparent de 7,891 dépend d’un temps à un thread très dispersé. Le contrôle avec ordre alterné donne 3,452 à huit threads. La dispersion demeure et les valeurs ne décrivent pas un Raspberry Pi physique.
- Les captures A à D montrent les journaux d’exécution affichés dans un terminal. `direct.png` et `D5.png` ont été prises sur les terminaux qui exécutaient les contrôles. Les CSV complets sont dans `results/`.

## Livrables

`output/pdf/Compte_Rendu_TP3.pdf`, `Compte_Rendu_TP3.md`, `TP3_remise.zip`, les captures PNG et les courbes SVG dans `figures/`.
