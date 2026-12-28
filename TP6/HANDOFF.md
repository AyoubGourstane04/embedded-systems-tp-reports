# Passage de relais — TP6

TP6 est terminé. C’est le dernier TP de ce polycopié. Le sujet correspond aux pages PDF 44 à 48 de `td-tps.pdf` (folios 43 à 47). La correction est aux pages PDF 79 à 81 de `td_tp_corr.pdf` (folios 78 à 80). Le PDF livré contient cinq pages sur six autorisées.

## Environnement

- WSL 2 ne fournit pas d’arbre de compilation correspondant à son noyau. Les modules ont été compilés et testés pour un invité jetable QEMU x86-64, noyau Ubuntu **7.0.0-14-generic**, deux vCPU et mémoire RAM seulement. Aucun disque ni réseau n’est attaché.
- Les paquets de l’image noyau, des en-têtes, de BusyBox et de QEMU ont été extraits dans `/var/tmp/tp6-ubuntu-7.0.0-14`. Ils n’ont pas été installés dans WSL. Aucun module TP6 n’a été chargé dans le noyau WSL ou dans la VM Mint.
- Les en-têtes génériques fournissent `Module.symvers`. L’avertissement de construction BTF vient de l’absence de vmlinux et de pahole. La compilation C et les tests ont réussi. La compilation croisée ARM facultative n’a pas été effectuée.

## Reproduction

Depuis WSL Ubuntu, sous root pour les chemins de cache et l’accès éventuel à KVM, lancer `bash guest/prepare.sh` si le cache n’existe pas. Lancer ensuite `bash guest/run.sh`. Ce script compile les modules et le programme C dans un dossier temporaire, assemble l’initramfs et démarre QEMU. Préférer ce script à toute insertion manuelle depuis WSL. Il vérifie le marqueur `TP6_GUEST_OK`. Le noyau et le CPU virtuel sont configurés dans le script.

- `guest/init` refuse de s’exécuter hors PID 1 et vérifie le marqueur de la ligne de commande du noyau avant les essais. Le `modules.dep` minimal de l’initramfs a été nécessaire pour l’applet BusyBox modinfo.
- Le pilote normal laisse `split_demo=0` et `timer_enabled=0`. Le scénario B7 est un chargement distinct. Il retire le mutex de transaction pour cette seule écriture fractionnée, tout en protégeant les blocs par spinlock. Aucun changement de paramètre global.
- L’exécution QEMU redirige stdin depuis /dev/null et utilise timeout --foreground. Cela évite le SIGTTOU de la première tentative en terminal WSL.
- `report.py` refait le PDF à partir des résultats et des captures. Sur Windows, l’interpréteur utilisé est `C:/Program Files/Odoo 19.0.20261012/python/python.exe`. Il utilise ReportLab, Pillow et les polices Arial et Consolas.

## Résultats et preuves

- A. Insertion de hello avec `nom=ENSA`, deuxième insmod refusé avec EEXIST (17), messages de chargement et de retrait dans dmesg.
- B/C. Majeur 240 dans cette exécution, tampon de 1 024 octets, EOF après lecture, ENOSPC au-delà de la capacité, longueur 7 puis 0, ENOTTY (25) pour deux commandes inconnues. Les 400 lectures concurrentes sont homogènes dans la variante normale. La variante de démonstration expose 512 B et 512 A avant la publication finale de 1 024 B.
- D. Le terminal direct affiche trois lignes tick et le retrait de tpbuf. Le callback est synchronisé et désarmé par timer_shutdown_sync. L’invité s’éteint normalement.
- `screenshots/A.png` et `screenshots/BC.png` sont des captures d’extraits du journal réel. `screenshots/Live.png` est une capture directe d’une seconde exécution du test dans la console QEMU, conservée dans `results/guest_reexecution.log`.

## Livrables

`output/pdf/Compte_Rendu_TP6.pdf`, `Compte_Rendu_TP6.md`, `TP6_remise.zip`, les sources et le Makefile dans `src/`, les scripts dans `guest/`, les journaux bruts dans `results/` et les captures PNG.
