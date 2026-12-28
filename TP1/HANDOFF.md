# Passage de relais — TP1

Ayoub décide quand passer au TP suivant. Le TP1 est aux pages PDF 21–23 de `td-tps.pdf` (pages imprimées 20–22). Le corrigé correspondant est aux pages PDF 67–68 de `td_tp_corr.pdf`. Le compte rendu individuel est en français et limité à quatre pages.

## Environnement

- VirtualBox, VM `mint`, Linux Mint 22.3 Zena, compte `ayoub`, interface `enp0s3`, trois processeurs logiques, 3 916 Mio, noyau 6.14.0-37-generic.
- Le test SSH sur l’adresse initiale du nouveau réseau, 100.93.98.13, a expiré. Le terminal graphique a été piloté via `VBoxManage controlvm mint keyboardputscancode`. Le clavier invité est AZERTY français.
- Le partage VirtualBox `TP1` est monté dans Mint sur `/mnt/tp1`. Depuis un terminal graphique, `bash /mnt/tp1/run.sh` prépare les dépendances apt, compile, exécute et capture les essais dans un xterm. L’utilisateur a saisi le mot de passe sudo dans la VM. Aucun secret dans les livrables.
- L’interface VirtualBox a été basculée en NAT pendant les essais pour accéder aux dépôts apt. Le pont d’origine `Realtek RTL8852BE WiFi 6 802.11ax PCIe Adapter` a été rétabli à la fin. Vérifier l’adresse de Mint avant une nouvelle tentative SSH.
- L’invité Mint a connu des blocages répétés pendant la mesure en charge. La VM est restée ouverte et la fin de cet essai n’a pas été confirmée. Les événements sont dans `results/virtualbox-clock.txt`. Les essais de substitution ont tourné sous Ubuntu 26.04.1 dans WSL 2, noyau 6.18.33.2. La capture ARM1176 montre le journal réel affiché dans un terminal après l’exécution. La capture GDB et le contrôle x86-64 sous WSL ont été pris sur leurs terminaux d’exécution.

## Résultats et fichiers

- `src/` contient les programmes, le script et le Makefile. `Compte_Rendu_TP1.md` présente les réponses et les liens vers les preuves.
- Les traces brutes et les CSV sont dans `results/`. Les PNG dans `screenshots/` proviennent du terminal réel de la VM.
- A. Processeur Intel Core i5-13420H, x86-64, trois processeurs logiques, noyau avec le marqueur PREEMPT_DYNAMIC. Comptage des processus de l’utilisateur au relevé, 76.
- B. `long` et `void *` ont la taille de 8 octets sur x86-64 et 4 octets sur ARM. Les deux exécutables liés avec la glibc Ubuntu sont v7 et échouent sur ARM1176 avec SIGILL (132). L’objet `hello_v6.o` est v6. La cible Makefile `deploy` reste prévue pour une machine SSH. Les tests locaux lisent les ELF directement dans QEMU.
- C. QEMU en mode utilisateur fournit le serveur GDB. SIGSEGV sur `s += t[i]`, `t=0x0`, `i=0`, `s=0`. Après correction, le point de surveillance montre la progression jusqu’à 28 et le programme affiche `somme = 28`.
- D. Les deux séries du PDF proviennent du binaire ARMv6 sous QEMU ARM1176 dans WSL 2. Chaque série compte 200 demi-périodes de 500 ms. Deux processus `yes` chargent Linux pour le second essai. Gigue de 6,738 ms au repos et 6,416 ms en charge. Les CSV `armv6-idle.csv` et `armv6-load.csv` font foi. Les fichiers `wsl-*` documentent le contrôle x86-64. `idle.csv` conserve le relevé au repos sous Mint.

## Reproduire le test ARM1176

`bash armv6.sh --hello-only` vérifie la compilation et l’exécution de hello. `bash armv6.sh --console` lance aussi les deux séries de chronométrage. Les dépendances sont `arm-linux-gnueabihf-gcc`, binutils et `qemu-arm` avec le support de l’ARM1176. Dans WSL, les paquets Ubuntu ont été extraits dans un répertoire temporaire et exécutés avec un PATH et un LD_LIBRARY_PATH propres à l’essai. Aucun paquet n’a été installé dans WSL pour cette étape. Le lanceur `wsl-armv6.sh` reproduit cette préparation sous Ubuntu 26.04.

Le sysroot autonome `alpine-armv6.tar.gz` contient les en-têtes, les objets crt et la libc de `musl-dev-1.2.5-r13.apk`, ainsi que les archives libgcc de `gcc-14.2.0-r6.apk`, issues du [dépôt Alpine v3.22 armhf](https://dl-cdn.alpinelinux.org/alpine/v3.22/main/armhf/). Il est utilisé uniquement pour l’édition de liens statique. Le binaire obtenu est marqué v6KZ et réussit sous `qemu-arm -cpu arm1176`.

## Génération et contrôle

Utiliser `report.py` avec ReportLab. Sur ce poste Windows, l’interpréteur fourni par Odoo est à `C:/Program Files/Odoo 19.0.20261012/python/python.exe`. Il produit le PDF dans `TP1/output/pdf/`. Le script utilise les polices Windows et sélectionne les mesures ARM1176 quand les deux CSV correspondants sont disponibles. Chaque CSV doit avoir exactement 200 cycles. Les périodes sont en ns. La dérive en ms vaut la somme des périodes divisée par 1e6, moins 100 000.
