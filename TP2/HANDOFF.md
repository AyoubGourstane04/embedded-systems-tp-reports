# Passage de relais — TP2

TP2 terminé. Attendre la demande d’Ayoub pour commencer TP3. Le sujet TP2 est dans `td-tps.pdf`, pages physiques 24 à 27 (imprimées 23 à 26). Le corrigé est dans `td_tp_corr.pdf`, pages physiques 69 à 71 (imprimées 68 à 70). Le sujet fixe une limite de six pages. Le compte rendu produit en contient cinq.

## Environnement

- Ubuntu 26.04.1 sous WSL 2 x86-64, noyau 6.18.33.2, GCC 15.2. Cette VM a servi aux expériences natives car Mint/VirtualBox avait subi de longs blocages au TP1.
- Le benchmark ARM est exécuté via QEMU utilisateur avec `-cpu arm1176`. Un sysroot armhf Alpine fournit libc et libgcc, à partir de `TP1/alpine-armv6.tar.gz`. Les paquets Ubuntu requis sont téléchargés dans `~/.cache/tp2-debs` puis extraits temporairement. Aucun paquet n’a été installé dans WSL. Le benchmark ARM et le natif utilisent le même noyau WSL 2.
- Les captures PNG proviennent des terminaux d’exécution. Les deux états de la partie A se trouvent dans `screenshots/A3.png`. Le dossier `results` contient les journaux complets et les douze lignes de mesures.

## Résultats utiles

- A. Codes normaux 10, 11 et 12. PID 1329 visé depuis le second terminal, signal 9 reçu par le père. Zombies 750 et 751 en Z+. Les orphelins 805 et 806 passent du père 803 à `/init` PID 330. `lance` donne 4,975 ms et le code 0.
- B. Cinq lignes en majuscules dans chaque mode. EOF détecté. Statut shell 141 pour l’action par défaut de SIGPIPE, EPIPE pour le signal ignoré. Le relevé du pipeline compte 104 processus hors en-tête.
- C. Trois Ctrl-C dans un pseudo-terminal, dix tics, cinq fils récoltés et ECHILD. ps affiche T+ puis R+ pour le même calcul avec SIGSTOP puis SIGCONT.
- D. Le client C et nc renvoient les lignes en majuscules. Médianes tubes/socketpair en µs par aller-retour, PC natif 25,545/25,325, ARM1176 26,722/25,466, même CPU 2,008/3,293, CPU distincts 25,641/25,608.

## Reproduction

- Dans WSL, `make -C src` compile les neuf exécutables du TP. Les scripts de démonstration compilent dans un dossier temporaire.
- Dans un premier terminal, lancer `bash run.sh A2 exemple-unique`. Dans un second, lancer rapidement `bash run.sh A1 exemple-unique` en utilisant un identifiant neuf et identique. Le second terminal à démarrer crée les fils. Le terminal A2 vérifie le PPID et les chemins des exécutables avant d’envoyer SIGKILL.
- `bash run.sh A3` relève les zombies pendant les 30 s d’attente puis vérifie la collecte. `bash run.sh B`, `bash run.sh C` et `bash run.sh D1` reproduisent les autres démonstrations. D1 attend que /tmp/tp2.sock soit libre.
- `bash run.sh D2` fabrique et exécute le benchmark natif et ARM, avec trois répétitions par cas. Le benchmark à deux CPU nécessite deux CPU logiques autorisés. Le CSV est réécrit.
- Sous Windows, lancer `report.py` avec l’interpréteur Python de Odoo 19.0.20261012 pour régénérer le PDF à partir des captures et des journaux. Après une nouvelle session, mettre aussi à jour les valeurs de la version Markdown avant de refaire l’archive.
