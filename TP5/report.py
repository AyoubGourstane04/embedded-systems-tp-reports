from csv import DictReader
from pathlib import Path
from statistics import median, mean
from math import ceil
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
from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Drawing, Line, Rect, String, Circle

os.chdir(Path(__file__).resolve().parent)
R=Path("results")
W,H=595.28,841.89
M,TEXT=41,W-82
ink,teal,muted,pale,orange,blue,soft=map(colors.HexColor,
    ("#152941","#006C62","#425B73","#EDF5F5","#A94A24","#366DB1","#C5CFDA"))
for name,file in (("Arial","arial"),("Bold","arialbd")):
    pdfmetrics.registerFont(TTFont(name,f"C:/Windows/Fonts/{file}.ttf"))
body=ParagraphStyle("body",fontName="Arial",fontSize=10.7,leading=14.6,textColor=ink)
small=ParagraphStyle("small",parent=body,fontSize=9.25,leading=12.2,textColor=muted)

def read(name):
    with (R/name).open(newline="",encoding="utf-8") as f:
        return list(DictReader(f))
def log(name):
    return (R/name).read_text(encoding="utf-8",errors="replace")
def fr(value,n=3):
    return f"{value:,.{n}f}".replace(","," ").replace(".",",")
def aggregate(rows,key):
    return median(float(r[key]) for r in rows)

memory=read("fautes.csv")
assert len(memory)==36
assert all(r["defauts_majeurs"]=="0" for r in memory)
def phase(test,opt,kind):
    rows=[r for r in memory if (r["test"],r["option"],r["phase"])==(test,str(opt),kind)]
    assert [int(r["essai"]) for r in rows]==[1,2,3]
    return aggregate(rows,"temps_ms"),int(aggregate(rows,"defauts_mineurs"))

traces={}
protos=("none","inherit","protect")
labels=("Sans protocole","Héritage","Plafond 30")
for mode in ("mono","multi"):
    for proto in protos:
        ev=read(f"inversion_{mode}_{proto}.csv")
        assert len(ev)==6 and all(r["errno"]=="0" for r in ev)
        pts={r["evenement"]:int(r["temps_ns"])/1e6 for r in ev}
        assert pts["B_verrou"]<=pts["B_avant_liberation"]<=pts["H_acquisition"]
        assert pts["H_demande"]<=pts["H_acquisition"]
        traces[mode,proto]=pts
bad=read("inversion_plafond20.csv")
assert [(r["evenement"],r["errno"]) for r in bad if r["errno"]!="0"]==[("H_refus","22")]

def wait(mode,proto):
    t=traces[mode,proto]
    return t["H_acquisition"]-t["H_demande"]
def response(mode,proto):
    return traces[mode,proto]["H_acquisition"]-100

ipc={}
runlog=log("C.log")
for mode in ("shm","pipe"):
    for load in ("repos","charge"):
        lags=[]
        sends=0
        for repeat in (1,2,3):
            key=f"{mode}_{load}_{repeat}"
            rows=read(key+".csv")
            ids=[int(r["numero"]) for r in rows]
            assert ids==sorted(set(ids)) and all(0<=n<5000 for n in ids)
            current=[int(r["latence_ns"]) for r in rows]
            assert all(x>=0 for x in current)
            assert current==[int(r["recu_ns"])-int(r["emis_ns"]) for r in rows]
            lags+=current
            match=re.search(rf"=== {key} ===\n(.*?producteur mode=.*?envoyes=(\d+))",runlog,re.S)
            assert match and int(match[2])==len(ids),key
            sends+=int(match[2])
        ordered=sorted(lags)
        ipc[mode,load]=(len(lags),15000-sends,min(lags)/1000,mean(lags)/1000,
                        max(lags)/1000,(max(lags)-min(lags))/1000,
                        ordered[ceil(.99*len(lags))-1]/1000)
assert "Etat repare=0, verrou reutilisable." in runlog
assert "Owner died" in runlog

def chronogram(mode):
    w,h,left,right=507,314,96,491
    d=Drawing(w,h)
    d.add(Rect(0,0,w,h,fillColor=colors.white,strokeColor=None))
    def xx(t):
        return left+max(0,t)/2600*(right-left)
    for i,lab in enumerate(labels):
        p=protos[i]
        ev=traces[mode,p]
        base=241-i*82
        d.add(String(8,base+24,lab,fontName="Bold",fontSize=9.7,fillColor=ink))
        for row,tag in zip((base+6,base-11,base-28),("B","M","H")):
            d.add(String(left-15,row-3,tag,fontName="Bold",fontSize=9,fillColor=muted))
            d.add(Line(left,row,right,row,strokeColor=pale,strokeWidth=.6))
        for y,a,b,col in (
            (base+6,ev["B_verrou"],ev["B_avant_liberation"],teal),
            (base-11,ev["M_debut"],ev["M_fin"],blue),
            (base-28,100,ev["H_demande"],soft),
            (base-28,ev["H_demande"],ev["H_acquisition"],orange),
        ):
            d.add(Rect(xx(a),y-4,max(0,xx(b)-xx(a)),8,fillColor=col,strokeColor=None))
        d.add(Circle(xx(ev["H_acquisition"]),base-28,2.3,fillColor=ink,strokeColor=None))
    for tick in (0,500,1000,1500,2000,2500):
        x=xx(tick)
        d.add(Line(x,38,x,42,strokeColor=muted))
        d.add(String(x,26,str(tick),textAnchor="middle",fontName="Arial",fontSize=8.3,fillColor=muted))
    d.add(Line(left,39,right,39,strokeColor=muted,strokeWidth=.5))
    d.add(String(right,11,"Temps depuis l’origine (ms)",textAnchor="end",fontName="Arial",fontSize=8.5,fillColor=muted))
    for x,col,tag in [(13,teal,"B détient le mutex"),(136,blue,"M en calcul"),
                       (247,soft,"H attend d’être lancé"),(373,orange,"H attend le mutex")]:
        d.add(Rect(x,289,9,8,fillColor=col,strokeColor=None))
        d.add(String(x+13,289,tag,fontName="Arial",fontSize=8.4,fillColor=ink))
    return d

charts={k:chronogram(k) for k in ("mono","multi")}
Path("figures").mkdir(exist_ok=True)
for key,chart in charts.items():
    renderSVG.drawToFile(chart,f"figures/chronogramme_{key}.svg")
Path("output/pdf").mkdir(parents=True,exist_ok=True)
pdf=Canvas("output/pdf/Compte_Rendu_TP5.pdf",pagesize=(W,H))
pdf.setTitle("TP5 | Inversion de priorité, mémoire et communication temps réel")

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
    assert y+h<795,(y,s)
    p.drawOn(pdf,M,H-y-h)
    return y+h
def head(y,s):
    text(M,y,s,12.8,"Bold",teal)
    return y+8
def page(i,title):
    if i>1: pdf.showPage()
    box(0,0,W,6,teal)
    text(M,38,"ENSAH  /  SYSTÈMES EMBARQUÉS ET TEMPS RÉEL",9.6,"Bold",teal)
    text(W-97,38,f"TP 05  /  {i} sur 7",9,"Bold")
    text(M,79,title,23,"Bold")
    box(M,801,TEXT,1,pale)
    text(M,820,"GI–GL  /  S5",9,"Bold",muted)
    text(W-185,820,"Ubuntu WSL 2  /  noyau 6.18.33.2",9,"Arial",muted)
def table(y,headers,data,offsets,height=25,font=9.6):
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
def graph(y,mode):
    d=charts[mode]
    renderPDF.draw(d,pdf,M,H-y-d.height)
    return y+d.height
def url(y,label,href):
    text(M,y,label,9.1,"Arial",teal)
    pdf.linkURL(href,(M,H-y-2,M+pdfmetrics.stringWidth(label,"Arial",9.1),H-y+10),relative=0)
    return y+15

page(1,"A1–A3  /  Défauts de page")
y=para(101,"Les essais sont exécutés sous Ubuntu 26.04.1 dans WSL 2, noyau 6.18.33.2. Le tampon de 32 Mio est alloué avec malloc. Chaque parcours incrémente un octet par page. La page de l’invité mesure 4 096 octets. getrusage compte les fautes et CLOCK_MONOTONIC mesure chaque phase.")
y=head(y+26,"Temps et fautes par phase")
data=[]
for opt in (0,1):
    for k,name in (("verrouillage","Préparation / verrouillage"),("allocation","Allocation"),
                   ("premier_parcours","Premier parcours"),("second_parcours","Second parcours")):
        ms,f=phase("tampon",opt,k)
        data.append(["Actif" if opt else "Inactif",name,fr(ms),fr(f,0),"0"])
y=table(y+8,["mlockall","Phase","Temps (ms)","Mineures","Majeures"],data,[9,104,285,365,444],24,9.5)
y=para(y+11,"Trois exécutions indépendantes par variante. Le tableau donne les médianes. De petites fautes apparaissent aussi dans l’instrumentation initiale.",small)
y=head(y+28,"A2   Pourquoi presque deux fautes par page ?")
y=para(y,"Sans verrouillage, le premier parcours compte 16 382 fautes mineures pour environ 8 192 pages touchées. Le code lit chaque octet avant de l’incrémenter. Cela correspond à une lecture qui peut mapper la page zéro, puis une écriture qui crée une page privée par copie sur écriture. Une page déjà préparée par l’allocateur peut expliquer l’écart aux 16 384 fautes théoriques de ce scénario.")
y=head(y+25,"A3   Déplacement du coût")
para(y,"Avec MCL_CURRENT | MCL_FUTURE, la phase d’allocation compte environ 8 193 fautes mineures et chaque parcours en compte zéro. Le coût est payé à la préparation au lieu du premier traitement périodique. Aucun de ces défauts n’a demandé une lecture disque.")

page(2,"A4–A5  /  Pile et budget mémoire")
y=head(111,"A4   Premier appel récursif")
y=para(y,"prefault_pile touche chaque page d’un tableau local volatile de 64 Kio. La fonction de test crée douze cadres d’environ 4 Kio. Chaque variante part d’un nouveau processus. On chronomètre la préparation et le premier appel avec le verrouillage mémoire désactivé pour isoler l’effet du préchargement.")
data=[]
for opt in (0,1):
    for k,title in (("preparation","Préparation de la pile"),("recursion","Premier appel récursif")):
        ms,f=phase("pile",opt,k)
        data.append(["Oui" if opt else "Non",title,fr(ms,6),f])
y=table(y+12,["Préchargée","Phase","Temps (ms)","Fautes mineures"],data,[9,131,303,421],27,9.3)
y=para(y+13,"Le préchargement déplace les fautes vers la préparation. Le premier appel passe de 11 fautes mineures à zéro. Il faut préparer assez de pile pour la profondeur et les cadres utilisés pendant le traitement. Un appel plus profond peut atteindre d’autres pages.")
y=head(y+30,"A5   Limites du verrouillage")
y=para(y,"Le plafond mesuré dans WSL est de 67 108 864 octets, soit 64 Mio, pour les limites souple et dure. ulimit -l exprime cette limite en Kio. Le tampon de 32 Mio prend déjà la moitié de ce budget avant les pages du programme, de la pile et des bibliothèques.")
y=para(y+8,"La carte citée dans l’énoncé dispose de 512 Mo nominaux. Son budget verrouillable dépend de RLIMIT_MEMLOCK, des privilèges et de la RAM réellement disponible. Verrouiller trop de mémoire peut faire échouer mlockall, malloc ou la croissance de la pile, et réduit la mémoire récupérable pour les autres processus.")
y=head(y+28,"Référence")
url(y+3,"Linux man-pages — mlockall et RLIMIT_MEMLOCK","https://www.man7.org/linux/man-pages/man2/mlockall.2.html")

page(3,"B1–B3  /  Inversion sur un CPU")
y=para(101,"B, M et H sont des threads FIFO de priorités 10, 20 et 30. B détient le mutex pendant 500 ms de calcul CPU. H est libérée à 100 ms. M est libérée à 200 ms et demande 2 000 ms de calcul. La barre de B indique la possession du mutex. Les barres montrent des intervalles d’événements, sans prétendre tracer chaque décision du noyau.")
y=graph(y+9,"mono")
data=[[label,fr(traces["mono",p]["H_demande"]),fr(wait("mono",p)),fr(response("mono",p))]
      for p,label in zip(protos,labels)]
y=table(y+7,["Protocole","Demande H (ms)","Attente mutex (ms)","Depuis libération (ms)"],
        data,[9,162,275,398],25,9)
y=head(y+24,"Interprétation")
y=para(y,"Sans protocole, M préempte B pendant que H attend le verrou. Avec héritage, le blocage de H élève B à la priorité 30 jusqu’au déverrouillage et M ne peut plus la préempter. Le plafond 30 élève B dès l’acquisition. Sur ce FIFO mono-CPU, B et H sont alors au même rang jusqu’à la libération du mutex.")
para(y+7,"Avec le plafond, H ne formule sa demande que vers 500 ms alors qu’elle est libérée à 100 ms. Son attente dans pthread_mutex_lock est presque nulle. Le retard à partir de la libération nominale reste proche de 400 ms.")

page(4,"B4–B5  /  Affinité et comparaison")
y=para(101,"B et H restent sur le CPU logique 4. M est exécutée sur le CPU logique 5. Les trois politiques de mutex utilisent les mêmes temps de travail et de réveil.")
y=graph(y+7,"multi")
data=[[label,fr(traces["multi",p]["H_demande"]),fr(wait("multi",p)),fr(response("multi",p))]
      for p,label in zip(protos,labels)]
y=table(y+6,["Protocole","Demande H (ms)","Attente mutex (ms)","Depuis libération (ms)"],
        data,[9,162,275,398],25,9)
y=para(y+12,"Sur deux CPU, M continue son calcul sans reprendre le CPU de B. L’inversion due à M disparaît. Le blocage résiduel de H vient de la section critique de B. Le plafond reste fixé à 30, la plus haute priorité autorisée à prendre ce mutex. Avec un plafond de 20, l’essai donne EINVAL (22) à H.")
y=head(y+23,"Lien avec le TD 4, exercice 3")
para(y,"Dans le TD, H est libérée à t = 2 et exécute trois unités. Sans protocole, M occupe six unités et H obtient le verrou à t = 10, finit à t = 13, et sa réponse vaut 11. Avec héritage, H obtient le verrou à t = 4, finit à t = 7, et sa réponse vaut 5. Le TP retrouve la différence entre blocage prolongé par M et blocage limité au travail résiduel de B.")

page(5,"C1–C4  /  Anneau en mémoire partagée")
y=head(111,"Production et consommation à 1 kHz")
y=para(y,"Le producteur ouvre l’objet POSIX puis initialise un anneau partagé de 64 places. Il émet 5 000 échantillons numérotés à intervalles absolus de 1 ms. L’horodatage d’émission précède le dépôt. Si l’anneau est plein, l’échantillon est abandonné et compté. Le consommateur est lancé après l’initialisation.")
y=para(y+8,"Le consommateur attend non_vide au plus deux secondes avec une échéance CLOCK_MONOTONIC. Il vérifie le prédicat dans une boucle, retire une entrée et horodate sa réception après la libération du mutex. La fin de production permet de terminer même après des pertes. Les numéros manquants incluent les trous au début, au milieu et à la fin.")
y=head(y+26,"C3   Statistiques de latence")
data=[]
for load in ("repos","charge"):
    n,lost,lo,avg,hi,jit,p99=ipc["shm",load]
    data.append([load,fr(n,0),lost,fr(lo),fr(avg),fr(hi),fr(jit)])
y=table(y+10,["Charge","Reçus","Perdus","Min. µs","Moy. µs","Max. µs","Gigue µs"],
        data,[9,89,165,228,297,368,446],26,9.1)
y=para(y+13,"Chaque ligne regroupe trois séries de 5 000 émissions. La moyenne utilise tous les échantillons reçus. La gigue est l’écart maximal entre deux observations de la condition, soit maximum moins minimum.",small)
y=head(y+28,"C4   Synchronisation entre processus")
para(y,"PTHREAD_PROCESS_SHARED permet aux deux processus d’utiliser le mutex et la condition placés dans la même zone mmap. PTHREAD_PRIO_INHERIT relève temporairement la priorité du détenteur si un participant plus prioritaire attend. La condition règle l’attente sur tampon vide. Le mutex protège les indices et l’occupation pendant les transitions.")

page(6,"C5–C6  /  Tube et récupération")
y=head(111,"C5   Comparaison de l’anneau et du FIFO nommé")
y=para(y,"Le FIFO transporte la même structure et utilise les mêmes priorités. Une écriture tient dans PIPE_BUF. Si le tube est saturé, l’écriture non bloquante renvoie EAGAIN et l’échantillon est compté comme perdu. Le lecteur reconstitue les enregistrements du flux et borne l’attente avec poll.")
data=[]
for load in ("repos","charge"):
    for mode,label in (("shm","Anneau"),("pipe","Tube")):
        n,lost,lo,avg,hi,jit,p99=ipc[mode,load]
        data.append([label,load,lost,fr(lo),fr(avg),fr(p99),fr(hi),fr(jit)])
y=table(y+11,["Transport","Charge","Perdus","Min. µs","Moy. µs","P99 µs","Max. µs","Gigue µs"],
        data,[9,89,164,218,279,339,403,461],25,8.9)
y=para(y+12,"Au repos, l’anneau a une moyenne, un P99 et une gigue plus faibles. Sous la charge testée, le tube a une moyenne et un P99 plus faibles. Aucun échantillon n’est perdu. La mémoire partagée évite les copies dans le tampon noyau du tube et permet de choisir la capacité et la politique de synchronisation. Le coût des réveils, la contention et l’hôte influencent les deux mécanismes.")
y=head(y+28,"C6   Mort du détenteur")
y=para(y,"Un mutex PTHREAD_MUTEX_ROBUST permet au prochain acquéreur de recevoir EOWNERDEAD avec le verrou acquis. Il faut vérifier et réparer l’état partagé, appeler pthread_mutex_consistent puis libérer le verrou. Un déverrouillage sans mise en cohérence peut rendre le mutex irrécupérable.")
y=para(y+8,"La démonstration fait sortir volontairement le fils pendant une modification. Le père observe EOWNERDEAD (130), restaure l’état et verrouille de nouveau avec succès. L’expérience de récupération est séparée du benchmark.")
y=url(y+21,"Linux man-pages — pthread_mutexattr_setrobust",
      "https://www.man7.org/linux/man-pages/man3/pthread_mutexattr_setrobust.3.html")
url(y+2,"POSIX — plafond et validation de la priorité au verrouillage",
    "https://www.man7.org/linux/man-pages/man3/pthread_mutex_timedlock.3p.html")

page(7,"Annexe  /  Captures et traces")
y=para(101,"Les CSV de l’archive contiennent les relevés de page, les événements horodatés et les échantillons IPC. Chaque tracé est aussi fourni au format SVG.")
y=photo(y+14,"V.png","A et C6  /  Contrôle en direct de mlockall et récupération du mutex robuste.",180,460)
y=photo(y+16,"B.png","B  /  Extrait des traces d’inversion affiché depuis le journal.",175,449)
photo(y+16,"C.png","C  /  Capture directe des essais FIFO et mémoire partagée.",173,471)
pdf.save()
print("Compte rendu TP5 : sept pages.")
