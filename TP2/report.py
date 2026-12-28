from pathlib import Path
from csv import DictReader
from statistics import median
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
W, H = 595.28, 841.89
M, TEXT = 42, W - 84
ink, teal, muted, pale = map(colors.HexColor, ("#142942", "#006C62", "#435D71", "#EEF5F5"))
for name, filename in (("Arial", "arial"), ("ArialBold", "arialbd"), ("Mono", "consola")):
    pdfmetrics.registerFont(TTFont(name, f"C:/Windows/Fonts/{filename}.ttf"))
body = ParagraphStyle("body", fontName="Arial", fontSize=11, leading=15, textColor=ink)
small = ParagraphStyle("small", parent=body, fontSize=9.5, leading=13, textColor=muted)

def read(name):
    return (Path("results") / name).read_text(encoding="utf-8")

with Path("results/performances.csv").open(newline="") as csvfile:
    trials = list(DictReader(csvfile))
configs = {
    "pc": "PC natif, sans affinité",
    "arm1176": "ARM1176 émulé",
    "meme_cpu": "PC, même CPU logique",
    "cpu_distincts": "PC, deux CPU logiques",
}
fields = ("pipes_us", "socketpair_us")
samples = {}
for change in configs:
    rows = [row for row in trials if row["configuration"] == change]
    assert [int(row["repetition"]) for row in rows] == [1, 2, 3], change
    samples[change] = [[float(row[f]) for row in rows] for f in fields]
    assert all(all(value > 0 for value in serie) for serie in samples[change])
def fr(value):
    return f"{value:.3f}".replace(".", ",")

def text(x, y, message, size=11, font="Arial", color=ink):
    assert x + pdfmetrics.stringWidth(message,font,size) <= W - 25, message
    pdf.setFont(font, size)
    pdf.setFillColor(color)
    pdf.drawString(x, H-y, message)

def box(x, y, w, h, color):
    pdf.setFillColor(color)
    pdf.rect(x,H-y-h,w,h,fill=1,stroke=0)

def para(y, message, style=body):
    p = Paragraph(escape(message), style)
    _, height = p.wrap(TEXT, 800)
    assert y + height < 790, message
    p.drawOn(pdf, M, H-y-height)
    return y + height

def head(y, label):
    text(M, y, label, 13, "ArialBold", teal)
    return y + 7

def code(y, snippet):
    lines = snippet.splitlines()
    height = 13*len(lines)+16
    box(M,y,TEXT,height,pale)
    for i,line in enumerate(lines):
        assert pdfmetrics.stringWidth(line,"Mono",9.1)<TEXT-20, line
        text(M+10,y+15+13*i,line,9.1,"Mono")
    return y + height

def figure(y, filename, title, max_height, bottom=None):
    with Image.open(Path("screenshots") / filename) as src:
        image = src.convert("RGB")
    if bottom:
        image=image.crop((0,0,image.width,min(bottom,image.height)))
    scale = min(TEXT/image.width,max_height/image.height)
    sw, sh = image.width*scale, image.height*scale
    pdf.drawImage(ImageReader(image),M,H-y-sh,sw,sh)
    return para(y+sh+7,title,small)

def page(i, title):
    if i != 1: pdf.showPage()
    box(0,0,W,6,teal)
    text(M,39,"ENSAH  /  SYSTÈMES EMBARQUÉS ET TEMPS RÉEL",9.5,"ArialBold",teal)
    text(W-96,39,f"TP 02   /   {i} sur 5",9,"ArialBold")
    text(M,79,title,23,"ArialBold")
    box(M,800,TEXT,1,pale)
    text(M,820,"GI–GL  /  S5",9,"ArialBold",muted)
    text(W-199,820,"Ubuntu WSL 2 et QEMU ARM1176",9,"Arial",muted)

def table(y, headers, content, offsets):
    for i,row in enumerate([headers]+content):
        box(M,y+i*27,TEXT,26,ink if i==0 else (pale if i%2 else colors.HexColor("#F7F9FB")))
        for x,entry in zip(offsets,row):
            text(M+x,y+i*27+17,entry,10,"ArialBold" if i==0 else "Arial",
                 colors.white if i==0 else ink)
    return y+(1+len(content))*27

a1,a2,a3,b,c=map(read,("A1.log","A2.log","A3.log","B.log","C.log"))
killed = re.search(r"kill -9 (\d+)",a2)[1]
assert f"wait PID={killed} WIFSIGNALED=1 WTERMSIG=9" in a1
normal = re.findall(r"WEXITSTATUS=(\d+)",a1)[:3]
assert normal == ["10","11","12"]
zombies = re.findall(r"^\s*(\d+)\s+\d+\s+Z\+?\s+\[fils\]",a3,re.M)
orphans = re.findall(r"^\s*(\d+)\s+(\d+)\s+S\+?\s+\./fils 2 orphelin",a3,re.M)
assert len(zombies)==len(orphans)==2 and orphans[0][1]==orphans[1][1]
adopter=orphans[0][1]
before=re.search(r"fils 0 PID=\d+ PPID=(\d+)",a3)[1]
elapsed=re.search(r"duree = ([0-9.]+) ms, code retour = 0",a3)[1]
processes=re.search(r"lignes ps -e = (\d+), processus hors en-tete = (\d+)",b).groups()
assert all(f"Interruption n°{i}" in c for i in range(1,4))
assert all(re.search(rf"^tic {i}$",c,re.M) for i in range(1,11))
assert re.search(r"\d+ T\+?\s+signaux",c) and re.search(r"\d+ R\+?\s+signaux",c)

out=Path("output/pdf")
out.mkdir(parents=True,exist_ok=True)
pdf=Canvas(str(out/"Compte_Rendu_TP2.pdf"),pagesize=(W,H))
pdf.setTitle("TP2 | Processus et communication inter-processus")

page(1,"A  /  Création et fin des processus")
y=para(101,"Expériences sous Ubuntu 26.04.1 dans WSL 2. Le parent numérote les fils à partir de zéro. Chaque fils affiche ses identifiants, attend i secondes, puis transmet le code 10 + i avec _exit.")
y=head(y+25,"A1–A2   Terminaison normale et SIGKILL")
y=para(y,f"Les trois codes normaux sont {', '.join(normal)}. Dans le second terminal, kill -9 {killed} a tué un fils de la nouvelle série. Le père a obtenu WIFSIGNALED vrai et WTERMSIG égal à 9 (SIGKILL). Il utilise WEXITSTATUS uniquement si WIFEXITED est vrai.")
y=head(y+25,"A3–A4   Zombies et adoption")
y=figure(y+4,"A3.png","Capture directe des commandes ps. La colonne STAT et les PPID renseignent les deux situations.",256,432)
y=para(y+12,f"Pendant l’attente de 30 s avant wait, les fils {zombies[0]} et {zombies[1]} apparaissent en Z+. Ils ont terminé. Le noyau conserve leur statut jusqu’à sa collecte. Le + désigne un processus dans le groupe de premier plan du terminal.")
y=para(y+8,f"Les orphelins {orphans[0][0]} et {orphans[1][0]} ont d’abord le PPID {before}, puis le PPID {adopter} après la sortie de leur père. Dans cette session, le nouveau père est un processus /init de WSL, affiché comme Relay(333). Le S indique une attente interruptible.")
y=head(y+24,"A5   Exécution d’une autre commande")
para(y,f"Le fils remplace son image avec execlp pour exécuter ls -l /etc. Le père attend waitpid et calcule le temps écoulé avec CLOCK_MONOTONIC. Le relevé donne {elapsed.replace('.', ',')} ms et le code 0. La mesure inclut la création du fils, le lancement de ls, sa sortie et l’attente du parent.")

page(2,"B  /  Tubes anonymes")
y=head(111,"B1   Flux du père vers le fils")
y=para(y,"Le parent ferme la lecture et écrit cinq lignes. Le fils ferme son écriture, lit le flux et convertit chaque octet avec toupper appliqué à un unsigned char. Dès que le dernier descripteur d’écriture est fermé et que les octets ont été lus, read retourne 0.")
y=head(y+28,"B2   Deux flux en sens opposés")
y=para(y,"Le premier tube transporte les requêtes. Le second transporte les réponses. Chaque processus ferme les deux extrémités inutiles. Le lot de cinq lignes est assez petit pour tenir dans les buffers. Le parent peut donc fermer le premier tube après ses écritures puis lire les réponses du second jusqu’à EOF.")
y=figure(y+15,"B.png","Terminal des essais de tubes. Les lignes renvoyées et l’EOF sont visibles.",277,443)
y=head(y+24,"B3   Écriture alors que le lecteur est fermé")
y=para(y,"Lorsque le parent écrit après la fermeture de la dernière extrémité de lecture, l’action par défaut de SIGPIPE termine le processus. Le shell a donné 141, soit 128 + 13. Avec SIGPIPE ignoré, write renvoie -1 et errno vaut EPIPE. Le programme affiche Broken pipe.")
y=head(y+24,"B4   Lecture de la sortie d’un pipeline")
para(y,f"popen ouvre la sortie de ps -e | wc -l. fscanf lit un entier et pclose permet de contrôler le statut. Cette exécution a compté {processes[0]} lignes, soit {processes[1]} processus après retrait de l’en-tête. Le pipeline et les processus du poste influencent le relevé.")

page(3,"C  /  Signaux et attente")
y=head(111,"C1   Trois interruptions clavier")
y=para(y,"Un pseudo-terminal a envoyé trois caractères Ctrl-C et les trois interruptions ont été affichées. Le gestionnaire installé par sigaction incrémente un volatile sig_atomic_t. Le programme appelle printf dans la boucle principale, car printf n’est pas async-signal-safe.")
y=para(y+8,"Le signal est bloqué pendant le test du compteur. sigsuspend rétablit temporairement le masque et attend atomiquement. Cette opération évite la perte de réveil qui peut se produire entre le test du compteur et pause.")
y=head(y+26,"C2   Dix signaux d’horloge")
y=para(y,"setitimer arme ITIMER_REAL avec une première échéance et une période d’une seconde. Chaque SIGALRM incrémente le compteur. Le programme affiche dix lignes, de tic 1 à tic 10, puis se termine.")
y=head(y+26,"C3   Récolte de cinq fils")
y=para(y,"Un signal SIGCHLD peut représenter plusieurs terminaisons. Le gestionnaire préserve errno et appelle waitpid(-1, NULL, WNOHANG) jusqu’à épuisement. Une valeur positive identifie un enfant récolté. Un résultat nul indique qu’aucun enfant n’est collectable immédiatement.")
y=code(y+10,"waitpid(-1, NULL, WNOHANG)  ->  -1, ECHILD\nps -o pid,ppid,stat,cmd --ppid <pere>  ->  en-tete seul")
y=para(y+10,"Le compteur a atteint cinq et ps a affiché l’en-tête seul tandis que le père vivait encore. ECHILD confirme que le père n’avait plus d’enfant à récolter.")
y=head(y+26,"C4   Suspension et reprise")
y=para(y,"sigaction(SIGSTOP) a échoué avec EINVAL. Après kill -STOP, ps a relevé T+ pour signaux. Après kill -CONT, le même processus de calcul était en R+. SIGSTOP est géré par le noyau et ne peut être intercepté, bloqué ou ignoré.")
y=figure(y+14,"C.png","Extrait de la capture du terminal réel. Le journal C.log contient la séquence complète.",200)
assert y<790

page(4,"D1  /  Socket Unix nommé")
y=head(111,"Serveur d’écho et client")
y=para(y,"Le serveur crée une socket AF_UNIX/SOCK_STREAM et associe /tmp/tp2.sock avec bind. Il appelle listen, puis accepte les clients dans une boucle. Chaque bloc reçu est converti en majuscules et renvoyé. Une lecture à zéro clôt la session du client.")
y=para(y+9,"Le client établit la connexion et envoie son message. shutdown(SHUT_WR) signale la fin des données tout en gardant le côté lecture ouvert. Le client lit la réponse jusqu’à EOF. Les écritures partielles sont gérées par une boucle.")
y=figure(y+18,"D1.png","Essais réels avec le client C et nc. Le contrôle compare aussi les deux lignes retournées.",291,310)
y=head(y+28,"Résultats et fin de session")
y=para(y,"Le client C a reçu BONJOUR SOCKET. nc -N -U a reçu DEUXIEME LIGNE et LIGNE SUIVANTE. Les deux essais ont utilisé le même serveur. La terminaison par SIGTERM a fermé le socket et retiré le fichier d’adresse.")
y=head(y+29,"Propriétés du flux")
para(y,"SOCK_STREAM livre une suite d’octets. Un appel read peut recevoir une partie d’une ligne ou plusieurs lignes. La mise en majuscules opère octet par octet et préserve les séparateurs. Le serveur traite les connexions l’une après l’autre.")

page(5,"D2–D4  /  Performances des IPC")
y=head(111,"D2   Aller-retour d’un octet")
y=para(y,"Le père écrit un octet et attend l’écho du fils. Chaque série comprend 100 000 échanges. CLOCK_MONOTONIC encadre la boucle après un signal de départ du fils. Le tableau donne la médiane des moyennes de trois séries, en µs par aller-retour.")
y=table(y+14,["Configuration","Deux tubes (µs)","socketpair (µs)"],
        [[label]+[fr(median(serie)) for serie in samples[key]] for key,label in configs.items()],
        [10,264,384])
y=para(y+13,"PC natif et ARM1176 utilisent le même noyau Linux WSL 2 sur le même ordinateur. Le binaire ARM v6KZ lié statiquement s’exécute via QEMU en mode utilisateur. Les chiffres ARM caractérisent cette émulation.")
y=head(y+26,"D3   Coût observé")
y=para(y,"Chaque aller-retour combine la copie de l’octet, les appels système, les réveils et la planification du père et du fils. Sur un seul CPU, les partenaires se succèdent. Sur deux CPU, plusieurs opérations se recouvrent et des réveils inter-CPU peuvent intervenir.")
y=para(y+8,"La comparaison native/ARM inclut les effets de traduction et de synchronisation de QEMU. Un seul chronométrage du trajet complet ne permet pas de chiffrer séparément le coût des changements de contexte ni d’extrapoler les temps vers une carte réelle.")
ratios=[100*(median(target)/median(native)-1)
        for native,target in zip(samples["pc"],samples["arm1176"])]
percent=[f"{value:+.1f}".replace(".",",") for value in ratios]
y=para(y+7,f"Écart ARM par rapport au PC sur ces séries. Tubes {percent[0]} %, socketpair {percent[1]} %.",small)
y=head(y+26,"D4   Affinité sur le PC")
y=para(y,"taskset -c 0 place les deux processus sur le CPU logique 0. Pour la mesure sur deux CPU, sched_setaffinity fixe le père sur 0 et le fils sur 1. Dans cet environnement, la mesure sur un seul CPU est plus courte pour les deux mécanismes. Cela est compatible avec l’absence de réveil inter-CPU. L’expérience ne permet pas d’identifier la part de chaque cause.")
y=figure(y+8,"D2.png","Médianes du terminal de mesure. Les douze lignes brutes figurent dans performances.csv.",111,273)
assert y<790
pdf.save()
print("PDF généré, 5 pages")
