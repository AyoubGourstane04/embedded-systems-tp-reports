from pathlib import Path
from xml.sax.saxutils import escape
import os
import re

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

os.chdir(Path(__file__).resolve().parent)
guest=Path("results/guest.log").read_text(encoding="utf-8")
build=Path("results/build.log").read_text(encoding="utf-8")
release=re.search(r"^Linux \(none\) (\S+)",guest,re.M)[1]
major=re.search(r"mknod /dev/tpbuf c (\d+) 0",guest)[1]
vermagic=re.search(r"^vermagic:\s*(.+?)\s*$",guest,re.M)[1]
ticks=re.findall(r"^tick (\d+)$",guest,re.M)
assert release=="7.0.0-14-generic" and vermagic.startswith(release)
assert ticks[:3]==["1","2","3"]
for marker in ("Bonjour, ENSA","Au revoir, ENSA","File exists","statut 17",
               "Octets lisibles apres dd: 1024","ENOSPC (28)","ENOTTY (25)",
               "400 ecritures, 400 lectures homogenes","512 B puis 512 A",
               "TP6_GUEST_OK","reboot: Power down"):
    assert marker in guest,marker
assert "TP6_GUEST_FAIL" not in guest and "TP6 termine." in build

W,H=595.28,841.89
M,TEXT=41,W-82
ink,teal,muted,pale=map(colors.HexColor,("#152941","#006C62","#425B73","#EDF5F5"))
for name,file in (("Arial","arial"),("Bold","arialbd"),("Mono","consola")):
    pdfmetrics.registerFont(TTFont(name,f"C:/Windows/Fonts/{file}.ttf"))
body=ParagraphStyle("body",fontName="Arial",fontSize=10.6,leading=14.65,textColor=ink)
small=ParagraphStyle("small",parent=body,fontSize=9.25,leading=12.2,textColor=muted)
Path("output/pdf").mkdir(exist_ok=True,parents=True)
pdf=Canvas("output/pdf/Compte_Rendu_TP6.pdf",pagesize=(W,H))
pdf.setTitle("TP6 | Pilote de périphérique à caractères Linux")

def text(x,y,s,size=11,font="Arial",color=ink):
    assert x+pdfmetrics.stringWidth(s,font,size)<W-20,s
    pdf.setFont(font,size)
    pdf.setFillColor(color)
    pdf.drawString(x,H-y,s)
def box(x,y,w,h,col):
    pdf.setFillColor(col)
    pdf.rect(x,H-y-h,w,h,fill=1,stroke=0)
def para(y,s,style=body):
    p=Paragraph(escape(s),style)
    _,h=p.wrap(TEXT,800)
    assert y+h<792,(y,s)
    p.drawOn(pdf,M,H-y-h)
    return y+h
def head(y,s):
    text(M,y,s,12.8,"Bold",teal)
    return y+8
def page(i,title):
    if i>1: pdf.showPage()
    box(0,0,W,6,teal)
    text(M,38,"ENSAH  /  SYSTÈMES EMBARQUÉS ET TEMPS RÉEL",9.6,"Bold",teal)
    text(W-97,38,f"TP 06  /  {i} sur 5",9,"Bold")
    text(M,79,title,23,"Bold")
    box(M,801,TEXT,1,pale)
    text(M,820,"GI–GL  /  S5",9,"Bold",muted)
    text(W-187,820,"QEMU x86-64  /  Linux 7.0.0-14",9,"Arial",muted)
def table(y,headers,data,offsets,height=26,font=9.5):
    for i,row in enumerate([headers]+data):
        box(M,y+i*height,TEXT,height-1,ink if i==0 else (pale if i%2 else colors.HexColor("#F8FAFA")))
        for x,s in zip(offsets,row):
            text(M+x,y+i*height+height*.68,str(s),font,"Bold" if i==0 else "Arial",
                 colors.white if i==0 else ink)
    return y+(len(data)+1)*height
def photo(y,name,caption,max_h,bottom=None):
    with Image.open(Path("screenshots")/name) as f:
        im=f.convert("RGB")
    if bottom: im=im.crop((0,0,im.width,min(bottom,im.height)))
    scale=min(TEXT/im.width,max_h/im.height)
    w,h=im.width*scale,im.height*scale
    pdf.drawImage(ImageReader(im),M,H-y-h,w,h)
    return para(y+h+6,caption,small)
def url(y,label,href):
    text(M,y,label,9.1,"Arial",teal)
    pdf.linkURL(href,(M,H-y-2,M+pdfmetrics.stringWidth(label,"Arial",9.1),H-y+10),relative=0)
    return y+15

page(1,"A  /  Premier module noyau")
y=para(101,f"Le laboratoire utilise un invité QEMU x86-64 à deux CPU virtuels, sans réseau ni disque. Il démarre sur le noyau Ubuntu {release} et un initramfs temporaire. Le code est compilé avec les en-têtes du même paquet noyau, depuis WSL 2. Les modules sont chargés dans l’invité uniquement.")
y=head(y+24,"A1–A2   Construction, insertion et retrait")
y=para(y,"Kbuild fabrique hello.ko. modinfo confirme le paramètre nom, la licence GPL et le vermagic. insmod hello.ko nom=ENSA charge le module, lsmod le montre, puis rmmod le retire. dmesg affiche les salutations à l’insertion et à la sortie.")
y=table(y+11,["Contrôle","Observation"],[
    ["Version","7.0.0-14-generic SMP preempt mod_unload modversions"],
    ["Deuxième insertion","File exists ; EEXIST (17)"],
    ["Déchargement","Au revoir, ENSA. ; entrée absente de /proc/modules"],
],[9,207],25,9.3)
y=head(y+25,"A3   Compatibilité des modules")
y=para(y,"L’architecture, la configuration du noyau, les interfaces exportées et les CRC de symboles avec MODVERSIONS doivent correspondre au noyau cible. Le vermagic est un premier contrôle. La compilation croisée ARM était facultative. Les résultats présentés concernent l’invité x86-64.")
y=head(y+24,"A4   Outils, licence et niveaux de journalisation")
y=para(y,"insmod charge le fichier indiqué. modprobe recherche par nom ou alias et consulte les dépendances et la configuration. MODULE_LICENSE indique au chargeur la licence déclarée et intervient dans l’accès aux symboles réservés GPL et le marquage du noyau. Le module hors arbre de ce TP charge sans signature, et le noyau le signale dans son journal.")
y=para(y+8,"pr_info ajoute un message de niveau informatif dans le journal noyau. printk(KERN_ALERT …) émet au niveau alerte, réservé à un problème qui exige une intervention rapide.")
url(y+22,"Documentation du noyau Linux — Building External Modules","https://www.kernel.org/doc/html/latest/kbuild/modules.html")

page(2,"B  /  Tampon caractère de 1 Kio")
y=head(111,"B1–B3   Enregistrement et lecture")
y=para(y,f"alloc_chrdev_region alloue le numéro de périphérique. cdev_add installe les opérations. Dans cet invité, le majeur vaut {major} et le mineur 0. Le nœud est créé manuellement par mknod et les permissions 0666 ne s’appliquent qu’au guest du TP.")
y=table(y+12,["Appel","Effet sur le tampon ou le descripteur"],[
    ["open / release","Alloue / libère une zone de copie par ouverture."],
    ["read","Lit au plus les octets valides restants. Retourne 0 à EOF."],
    ["write","Écrit au plus la place restante et étend la longueur utile."],
    ["llseek","Gère SET, CUR et END avec une capacité de 1 024 octets."],
],[9,147],26,9.5)
y=para(y+12,"echo bonjour > /dev/tpbuf puis cat donnent bonjour. cat lit en boucle parce que read peut renvoyer une partie du flux. La boucle se termine sur 0. Si f_pos n’avançait jamais, cat relirait les mêmes données.")
y=head(y+26,"B4–B5   Écriture partielle et positions")
y=para(y,"dd demande 2 048 octets. Le périphérique en conserve 1 024. dd signale « No space left on device » après cette écriture partielle. Le test C confirme séparément le mécanisme : write de 1 200 octets retourne 1 024, puis write au même descripteur et à la position 1 024 échoue avec ENOSPC (28).")
y=para(y+8,"Le test lit bonjour en deux appels de 2 et 5 octets, puis obtient EOF. SEEK_CUR suit la position, SEEK_END désigne la fin logique et SEEK_SET permet de relire depuis le début. Une écriture après un déplacement au-delà de la fin crée un intervalle rempli de zéros.")
y=head(y+26,"B6   Sérialisation interruptible")
para(y,"verrou_io sérialise les opérations en contexte processus, notamment la zone intermédiaire et la position. mutex_lock_interruptible permet d’interrompre l’attente avec un signal. Le retour noyau ERESTARTSYS permet au système de redémarrer l’appel ou de remonter EINTR selon la gestion du signal. Les données partagées avec la minuterie sont aussi protégées par un spinlock.")

page(3,"B7 et C  /  Concurrence et ioctl")
y=head(111,"B7   Cohérence observée")
y=para(y,"Deux cat simultanés obtiennent le même bonjour. Avec deux écrivains et deux lecteurs concurrents, les 400 écritures complètes et les 400 lectures sont vérifiées. Chaque lecture voit un bloc homogène de 1 024 octets, composé uniquement de A ou de B.")
y=para(y+8,"Un second chargement active split_demo=1. Pour une écriture de 1 024 octets à l’origine, la variante contourne uniquement le mutex de transaction et publie deux moitiés sous spinlock, avec une pause bornée entre les deux. Le lecteur voit 512 B suivis de 512 A pendant cette fenêtre, puis 1 024 B. Le spinlock continue de protéger les bornes et l’état partagé. La variante reste désactivée par défaut.")
y=head(y+26,"C1–C2   Interface des commandes")
y=table(y+8,["Commande","Action","Mesure"],[
    ["TPBUF_LONGUEUR","Lit la longueur avec put_user","7 après « bonjour »"],
    ["TPBUF_RAZ","Fixe la longueur logique à 0","0, position du fichier inchangée"],
    ["Commande inconnue","Le pilote ne prend pas en charge l’opération","ENOTTY (25)"],
],[9,158,398],28,8.9)
y=para(y+12,"TPBUF_RAZ remet la longueur logique à zéro. Il ne déplace pas les positions déjà ouvertes. Avant une nouvelle écriture à l’origine, le test utilise lseek. put_user intervient après le relâchement du spinlock. En cas d’échec de la copie vers l’adresse utilisateur, le pilote renvoie EFAULT.")
y=head(y+25,"C3   Identifiant et erreurs")
para(y,"Le caractère t sert d’identifiant dans le numéro ioctl encodé. Le pilote vérifie ce champ ainsi que le numéro complet de la commande. Le test reçoit ENOTTY tant pour une commande inconnue du bon groupe que pour un autre identifiant. C’est l’erreur conventionnelle des ioctl que le fichier ne prend pas en charge.")

page(4,"D  /  Minuterie noyau")
y=head(111,"D1–D2   Contexte du callback et accès utilisateur")
y=para(y,"La fonction de minuterie s’exécute en contexte softirq. Un mutex noyau peut dormir en cas de contention et ne convient pas à ce contexte. Le callback utilise spin_lock_irqsave pour protéger le tampon et sa longueur pendant l’ajout d’une ligne complète.")
y=para(y+8,"copy_to_user et copy_from_user peuvent provoquer un défaut de page. Les copies doivent donc rester hors de la section protégée par le spinlock. read prend un instantané noyau sous le spinlock, le relâche et copie ensuite vers l’espace utilisateur. write prépare ses octets avant de tenir le spinlock.")
y=head(y+25,"D3   Arrêt avant retrait")
y=para(y,"Le callback se réarme avec mod_timer et jiffies + HZ. timer_shutdown_sync attend la fin d’un callback en cours et empêche tout réarmement. Cette opération précède cdev_del et la libération du numéro. Elle protège contre un rappel vers du code déjà déchargé.")
y=head(y+25,"D4   Contrôle dans l’invité")
y=para(y,f"Après insmod avec timer_enabled=1, cat a lu {len(ticks)} lignes. Les trois premières sont tick 1, tick 2 et tick 3. Le module a ensuite été retiré et le journal confirme l’arrêt normal de l’invité.")
y=photo(y+13,"Live.png","Capture directe du second essai dans la console série QEMU.",206,468)
url(y+20,"Documentation du noyau Linux — cycle de vie des timers","https://kernel.org/doc/html/latest/driver-api/basics.html")

page(5,"Annexe  /  Traces de vérification")
y=para(101,"Les deux captures de cette page montrent des extraits du journal série réel après l’exécution. La capture de la minuterie à la page précédente a été prise sur sa console d’exécution.")
y=photo(y+15,"A.png","A  /  Métadonnées, insertion répétée et messages dmesg.",229,436)
y=photo(y+16,"BC.png","B et C  /  EOF, écriture partielle, commandes ioctl et concurrence.",232,463)
y=head(y+22,"Traces complémentaires")
para(y,"L’archive contient build.log et guest.log. Les en-têtes Ubuntu fournissent Module.symvers. La génération BTF des modules est ignorée parce que vmlinux n’est pas fourni par le paquet d’en-têtes. Les modules ont été chargés et exécutés dans l’invité malgré cet avertissement.")
pdf.save()
print("Compte rendu TP6 : cinq pages.")
