# TP6 — Pilote de périphérique à caractères Linux

Les essais sont exécutés dans un invité **QEMU x86-64** à deux CPU virtuels, sans disque ni réseau. Le noyau Ubuntu **7.0.0-14-generic** et ses en-têtes proviennent de la même version de paquet. WSL 2 sert à compiler et à exécuter QEMU. Les modules sont chargés dans l’invité temporaire.

## A — Premier module

1. Le Makefile appelle Kbuild avec la version correspondante des en-têtes. `modinfo` confirme la licence déclarée GPL, le paramètre `nom` et le vermagic `7.0.0-14-generic SMP preempt mod_unload modversions`. La génération BTF a été ignorée en l’absence de `vmlinux` dans le paquet d’en-têtes. Le chargement a réussi.
2. `insmod hello.ko nom=ENSA` fait apparaître hello dans `lsmod`. `dmesg` indique `Bonjour, ENSA !`. Une deuxième insertion échoue avec **EEXIST (17)**, affiché « File exists ». `rmmod hello` retire l’entrée de `/proc/modules` et produit `Au revoir, ENSA.`.
3. Le noyau et le module doivent correspondre en architecture, configuration, version et interfaces exportées. Avec MODVERSIONS, les CRC de symboles sont également contrôlés. La compilation ARM facultative n’a pas été exécutée. Le test utilise le noyau x86-64 contrôlé. [Documentation Kbuild](https://www.kernel.org/doc/html/latest/kbuild/modules.html)
4. `insmod` insère le fichier nommé. `modprobe` résout le nom ou l’alias et charge les dépendances selon les index et la configuration. `MODULE_LICENSE("GPL")` indique la licence au chargeur et intervient dans l’accès aux symboles GPL et le taint du noyau. Ce chargement hors arbre et sans signature produit les avertissements correspondants. `pr_info` journalise au niveau informatif (`KERN_INFO`). `printk(KERN_ALERT ...)` journalise au niveau alerte, réservé à une situation qui exige une intervention rapide.

[Capture de la partie A](screenshots/A.png) · [Journal de compilation](results/build.log)

## B — Périphérique caractère tpbuf

1. Le pilote réserve son numéro avec `alloc_chrdev_region` et enregistre la structure `cdev`. Le majeur alloué est **240** et le mineur **0** dans cet invité. La valeur se lit dans `/proc/devices` et dans `dmesg`.
2. `mknod /dev/tpbuf c 240 0` crée le nœud. Les permissions 0666 sont propres au guest de laboratoire. `echo bonjour > /dev/tpbuf` puis `cat /dev/tpbuf` donnent `bonjour`.
3. `cat` répète les lectures tant qu’elles renvoient un nombre positif. À la fin du tampon valide, `read` renvoie **0**. Le pilote avance la position après une lecture réussie. Sans cette mise à jour, `cat` pourrait relire le même préfixe indéfiniment.
4. Pour `dd if=/dev/zero of=/dev/tpbuf bs=2048 count=1`, le pilote accepte **1 024 octets**, puis signale **ENOSPC (28)**. La lecture suivante confirme une longueur de 1 024 octets. Le test C confirme séparément le résultat avec une écriture de 1 200 octets suivie d’un nouvel appel.
5. Le test C contrôle `SEEK_SET`, `SEEK_CUR` et `SEEK_END`. Il relit bonjour en **2 + 5 octets** puis vérifie EOF. Un déplacement au-delà de la fin suivi d’une écriture remplit l’intervalle de zéros. Deux descripteurs ouverts séparément ont chacun leur position.
6. Le mutex d’E/S sérialise les opérations et protège l’utilisation du tampon intermédiaire. `mutex_lock_interruptible` autorise la sortie d’attente sur signal. `-ERESTARTSYS` permet au noyau de redémarrer l’appel ou de renvoyer EINTR selon la configuration du signal. Le spinlock protège le tampon partagé avec le callback de minuterie.
7. Deux `cat` simultanés donnent deux sorties identiques. Le test de concurrence valide **400 écritures et 400 lectures homogènes** malgré deux écrivains et deux lecteurs. En mode de démonstration `split_demo=1`, une écriture complète est scindée en deux publications sans mutex de transaction. Chaque moitié garde son spinlock. Une lecture voit **512 B puis 512 A**, puis un bloc final de **1 024 B**. Ce mode borné est désactivé par défaut.

[Capture des tests B–C](screenshots/BC.png) · [Test C](src/test_tpbuf.c)

## C — ioctl

- `TPBUF_LONGUEUR` lit la longueur sous verrou puis la transfère avec `put_user` hors du spinlock. Le test donne **7** après l’écriture de bonjour. Un échec de transfert retourne EFAULT.
- `TPBUF_RAZ` ramène la longueur logique à **0**. La position courante reste 7 dans l’essai. Pour une réécriture depuis le début, le test repositionne le descripteur.
- Une commande inconnue reçoit **ENOTTY (25)**. Le test couvre une commande du groupe `t` avec un numéro inconnu et une commande portant un autre identifiant. Le magic fait partie du numéro ioctl et distingue les familles de commandes.

## D — Minuterie

1. Le callback tourne en contexte d’interruption logicielle. Un mutex susceptible de dormir est donc inadapté. Le callback protège la longueur et le tampon avec `spin_lock_irqsave` et ajoute la ligne entière seulement si elle tient.
2. `copy_to_user` ou `copy_from_user` peuvent dormir à cause d’un défaut de page. Les copies restent hors spinlock. La lecture prend un instantané en mémoire noyau sous spinlock et le rend à l’utilisateur après relâchement.
3. `mod_timer` réarme le callback à `jiffies + HZ`. Au retrait, `timer_shutdown_sync` attend un éventuel callback actif et empêche le réarmement. Le code et le cdev peuvent ensuite être retirés. [Documentation du noyau — timers](https://kernel.org/doc/html/latest/driver-api/basics.html)
4. L’insertion avec `timer_enabled=1` produit **tick 1**, **tick 2** et **tick 3** dans `cat /dev/tpbuf`. Le module est déchargé, l’invité reste actif pendant le contrôle post-retrait et s’éteint proprement.

[Capture directe de la minuterie](screenshots/Live.png) · [Trace série complète et messages dmesg](results/guest.log)
