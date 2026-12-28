from csv import DictReader
from pathlib import Path
from statistics import median
from math import ceil
from xml.sax.saxutils import escape
import os

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph
from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Drawing, Line, PolyLine, Circle, Rect, String

os.chdir(Path(__file__).resolve().parent)
RESULTS = Path("results")
PLATFORMS = ("pc", "arm1176")
MODES = ("simple", "mutex", "atomic")
PROCS = (1, 2, 4, 8)
SIZES = (1, 2, 8, 64, 1024)
W, H = 595.28, 841.89
M, TEXT = 41, W - 82
ink, teal, muted, pale, copper = map(colors.HexColor,
    ("#152941", "#006C62", "#425B73", "#EEF5F5", "#A84A19"))
for name, filename in (("Arial","arial"),("ArialBold","arialbd"),("Mono","consola")):
    pdfmetrics.registerFont(TTFont(name,f"C:/Windows/Fonts/{filename}.ttf"))
body = ParagraphStyle("body",fontName="Arial",fontSize=10.7,leading=14.7,textColor=ink)
small = ParagraphStyle("small",parent=body,fontSize=9.2,leading=12.4,textColor=muted)

def rows(filename):
    with (RESULTS / filename).open(newline="", encoding="utf-8") as f:
        return list(DictReader(f))

def subset(data, **terms):
    return [r for r in data if all(r[k] == str(value) for k,value in terms.items())]

def med(data,key):
    return median(float(r[key]) for r in data)

def fr(value,n=3):
    return f"{value:,.{n}f}".replace(",", " ").replace(".", ",")

counts=rows("compteur.csv")
confirmed=rows("prodcons_20.csv")
defects=rows("prodcons_defauts.csv")
flow=rows("prodcons_debit.csv")
broadcast=rows("prodcons_broadcast.csv")
rw=rows("lecteurs.csv")
heat=rows("chaleur.csv")
large_check=rows("chaleur_grand_controle.csv")
assert len(counts)==60 and len(confirmed)==20 and len(flow)==15 and len(rw)==60
assert len(large_check)==20 and {r["empreinte"] for r in large_check}=={subset(heat,N=4194304)[0]["empreinte"]}
assert {r["somme"] for r in confirmed+broadcast+flow}=={"2500050000"}
assert all(r["obtenu"]=="4000000" for r in counts if r["variante"]!="simple")
assert all(r["ecritures"]==r["table"] for r in rw)
for size in (65536,4194304):
    assert len({r["empreinte"] for r in subset(heat,N=size)})==1
assert len({r["somme"] for r in heat})==1
csum=heat[0]["somme"].replace(".",",")
small_hash=subset(heat,N=65536)[0]["empreinte"]
large_hash=subset(heat,N=4194304)[0]["empreinte"]
cmed={(p,m):med(subset(counts,plateforme=p,variante=m),"temps_ms") for p in PLATFORMS for m in MODES}
throughput=[med(subset(flow,N=n),"debit") for n in SIZES]
bw=med(broadcast,"temps_ms")
b1=med(subset(flow,N=1),"temps_ms")
reader={(p,n,m):med(subset(rw,plateforme=p,lectures_pct=n,variante=m),"temps_ms")
        for p in ("pc","pc_mono") for n in (90,50,10) for m in ("mutex","rwlock")}
heat_med={(plat,n,b,p):med(group,"temps_ms")
          for plat in PLATFORMS for n in (65536,4194304) for b in (1,2) for p in PROCS
          if (group:=subset(heat,plateforme=plat,N=n,barrieres=b,threads=p))}

def speed(plat,n,p):
    return heat_med[(plat,n,1,1)] / heat_med[(plat,n,1,p)]

def amdahl(plat,p):
    return (1/speed(plat,65536,p)-1/p)/(1-1/p)

control={p:med(subset(large_check,threads=p),"temps_ms") for p in PROCS}
def control_speed(p):
    return control[1]/control[p]

def chart(labels, series, y_ticks, y_label, x_label, ymax):
    w,h, left,base,right,top = 506,207,62,39,489,166
    drawing=Drawing(w,h)
    drawing.add(Rect(0,0,w,h,fillColor=colors.white,strokeColor=None))
    drawing.add(String(left,181,y_label,fontName="Arial",fontSize=9,fillColor=muted))
    for n in y_ticks:
        y=base+(top-base)*n/ymax
        drawing.add(Line(left,y,right,y,strokeColor=pale))
        drawing.add(String(left-8,y-3,str(n).replace(".",","),textAnchor="end",
                           fontName="Arial",fontSize=8.7,fillColor=muted))
    drawing.add(Line(left,base,right,base,strokeColor=muted,strokeWidth=.5))
    xs=[left+(right-left)*i/(len(labels)-1) for i in range(len(labels))]
    for x,label in zip(xs,labels):
        drawing.add(String(x,base-14,label,textAnchor="middle",fontName="Arial",fontSize=9,fillColor=muted))
    drawing.add(String(right,9,x_label,textAnchor="end",fontName="Arial",fontSize=9,fillColor=muted))
    for idx,(label,values,color) in enumerate(series):
        ys=[base+(top-base)*n/ymax for n in values]
        drawing.add(PolyLine(list(zip(xs,ys)),strokeColor=color,strokeWidth=1.8))
        for x,y in zip(xs,ys):
            drawing.add(Circle(x,y,3.15,fillColor=color,strokeColor=None))
        if len(series)>1:
            x=left+idx*142
            drawing.add(Line(x,198,x+14,198,strokeColor=color,strokeWidth=2))
            drawing.add(String(x+19,195,label,fontName="Arial",fontSize=8.2,fillColor=ink))
    return drawing

top_flow=max(throughput)/1000
step=max(100,100*ceil(top_flow/400))
flow_chart=chart(list(map(str,SIZES)), [("WSL 2",[x/1000 for x in throughput],teal)],
                 [i*step for i in range(5)],"Débit (milliers d’éléments/s)","Capacité N (axe par catégorie)",4*step)
speed_series=[
    ("PC, N = 65 536",[speed("pc",65536,p) for p in PROCS],teal),
    ("ARM1176, N = 65 536",[speed("arm1176",65536,p) for p in PROCS],copper),
    ("PC, N = 2²² (contrôle)",[control_speed(p) for p in PROCS],muted)]
ymax=max(2,int(max(max(s[1]) for s in speed_series)+.999))
speed_chart=chart(list(map(str,PROCS)),speed_series,list(range(ymax+1)),
                  "Accélération T(1)/T(p)","Nombre de threads",ymax)
Path("figures").mkdir(exist_ok=True)
renderSVG.drawToFile(flow_chart,"figures/debit.svg")
renderSVG.drawToFile(speed_chart,"figures/speedup.svg")

out=Path("output/pdf")
out.mkdir(parents=True,exist_ok=True)
pdf=Canvas(str(out/"Compte_Rendu_TP3.pdf"),pagesize=(W,H))
pdf.setTitle("TP3 | Threads POSIX et synchronisation")

def text(x,y,message,size=11,font="Arial",color=ink):
    assert x+pdfmetrics.stringWidth(message,font,size)<W-20,message
    pdf.setFont(font,size)
    pdf.setFillColor(color)
    pdf.drawString(x,H-y,message)

def box(x,y,w,h,color):
    pdf.setFillColor(color)
    pdf.rect(x,H-y-h,w,h,fill=1,stroke=0)

def para(y,message,style=body):
    p=Paragraph(escape(message),style)
    _,height=p.wrap(TEXT,800)
    assert y+height<792,(y,message)
    p.drawOn(pdf,M,H-y-height)
    return y+height

def head(y,title):
    text(M,y,title,13,"ArialBold",teal)
    return y+8

def page(i,title):
    if i>1: pdf.showPage()
    box(0,0,W,6,teal)
    text(M,39,"ENSAH  /  SYSTÈMES EMBARQUÉS ET TEMPS RÉEL",9.5,"ArialBold",teal)
    text(W-96,39,f"TP 03  /  {i} sur 6",9,"ArialBold")
    text(M,78,title,23,"ArialBold")
    box(M,801,TEXT,1,pale)
    text(M,821,"GI–GL   /   S5",9,"ArialBold",muted)
    text(W-199,821,"Ubuntu WSL 2 et QEMU ARM1176",9,"Arial",muted)

def table(y,headers,data,offsets,height=24,size=9.5):
    for i,row in enumerate([headers]+data):
        box(M,y+i*height,TEXT,height-1,ink if i==0 else (pale if i%2 else colors.HexColor("#F8FAFA")))
        for x,cell in zip(offsets,row):
            text(M+x,y+i*height+height*.68,str(cell),size,
                 "ArialBold" if i==0 else "Arial",colors.white if i==0 else ink)
    return y+(len(data)+1)*height

def figure(x,y,w,h,filename,caption,bottom=None):
    with Image.open(Path("screenshots")/filename) as src:
        image=src.convert("RGB")
    if bottom:
        image=image.crop((0,0,image.width,min(bottom,image.height)))
    scale=min(w/image.width,h/image.height)
    sw,sh=image.width*scale,image.height*scale
    pdf.drawImage(ImageReader(image),x,H-y-sh,sw,sh)
    text(x,y+sh+13,caption,8.2,"Arial",muted)
    return y+sh+13

def graph(y,d):
    renderPDF.draw(d,pdf,M,H-y-d.height)
    return y+d.height

page(1,"A  /  Course de données")
y=para(100,"Quatre threads exécutent chacun un million d’incréments. CLOCK_MONOTONIC mesure la création des threads, leur travail et leur jonction. Ubuntu WSL 2 sert de PC. QEMU ARM1176 en mode utilisateur sert de cible et est limité à un CPU logique.")
y=head(y+25,"A1   Dix essais par version et par plateforme")
y=para(y,"Dans les colonnes « simple », la cellule donne la valeur et le temps en ms. Pour mutex et atomique, toutes les valeurs sont égales à 4 000 000. Le tableau indique leurs temps en ms.")
raw=[]
for i in range(1,11):
    line=[i]
    for p in PLATFORMS:
        for m in MODES:
            r=subset(counts,plateforme=p,variante=m,essai=i)[0]
            ms=fr(float(r["temps_ms"]),2)
            line.append(f"{r['obtenu']} / {ms}" if m=="simple" else ms)
    raw.append(line)
y=table(y+11,["Essai","PC simple","PC mutex","PC atom.","ARM simple","ARM mutex","ARM atom."],
        raw,[8,50,152,218,275,381,449],20,8.6)
y=head(y+23,"A2   Origine des incréments perdus")
y=para(y,"Un incrément ordinaire lit, ajoute puis écrit. Deux threads peuvent lire la même valeur avant d’écrire le même résultat. Une mise à jour est alors perdue. En C, la course de données est un comportement indéfini. volatile maintient les accès mémoire dans ce programme, sans rendre l’incrément atomique ni synchroniser les threads.")
y=head(y+24,"A3   Coût des protections")
y=para(y,f"PC, médianes mutex et atomique de {fr(cmed['pc','mutex'])} et {fr(cmed['pc','atomic'])} ms. ARM1176 sur un CPU, {fr(cmed['arm1176','mutex'])} et {fr(cmed['arm1176','atomic'])} ms. Une opération atomique évite le couple verrouillage/déverrouillage. Un mutex peut déclencher une attente noyau en cas de contention.")
para(y+8,f"Sur un CPU, la préemption permet encore de perdre des incréments. Le rapport mutex/atomique atteint {fr(cmed['arm1176','mutex']/cmed['arm1176','atomic'],1)} sous QEMU, contre {fr(cmed['pc','mutex']/cmed['pc','atomic'],1)} sur le PC. Le changement d’architecture, la traduction et l’ordonnancement empêchent d’attribuer cet écart au seul nombre de CPU.")

page(2,"B  /  Producteurs et consommateurs")
y=head(111,"B1   Prédicats et fermeture du tampon")
y=para(y,"Le tampon circulaire a une capacité N, un indice d’entrée, un indice de sortie, un nombre d’éléments et un drapeau de fin. Le mutex protège cet état. Les deux producteurs déposent 1 à 50 000 chacun. Les deux consommateurs additionnent les éléments retirés.")
y=table(y+13,["Action","Attente sous mutex","Après changement"],
        [["Déposer","count == N","Signaler pas_vide"],
         ["Retirer","count == 0 et production active","Signaler pas_plein"],
         ["Terminer","Joindre les deux producteurs","fin = 1, réveiller tous les lecteurs"]],
        [9,127,340],27,9.1)
y=para(y+12,"pthread_cond_wait libère le mutex pendant l’attente et le reprend avant de retourner. Le prédicat est testé dans un while. Quand la production est finie, les consommateurs vident le tampon puis s’arrêtent. Les 20 exécutions avec N = 8 donnent 100 000 éléments et la somme 2 500 050 000.")
y=head(y+27,"B2   Conséquence du remplacement de while par if")
bad_if=subset(defects,mode="if")
observed_if=next((r for r in bad_if if r["status"]=="timeout" or "reveils_invalides=0 " not in r["sortie"]),None)
msg="Un autre consommateur peut retirer le dernier élément avant qu’un thread réveillé reprenne le verrou. Un réveil spontané peut aussi laisser le prédicat faux. Sans le nouveau test, la variante étudiée peut quitter la consommation alors que la production continue."
if observed_if:
    if observed_if["status"]=="timeout":
        msg+=" L’exécution a atteint le délai de garde, avec les threads en attente."
    else:
        match=observed_if["sortie"].split("reveils_invalides=",1)[1].split()[0]
        msg+=f" L’essai relève {match} réveil sur tampon vide en cours de production. La somme reste correcte, car l’autre consommateur termine le travail."
else:
    msg+=" La défaillance n’est pas apparue dans cet échantillon."
y=para(y,msg)
y=head(y+27,"B3   Une condition commune et un signal unique")
bad_sig=subset(defects,mode="signal")
reached=next((r for r in bad_sig if r["status"]=="timeout"),None)
sig_msg=("Avec N = 1, deux classes de threads peuvent attendre la même condition. Par exemple, un consommateur "
         "réveille un autre consommateur après avoir vidé le tampon. Celui-ci se rendort, alors qu’un producteur "
         "pourrait remplir le tampon. Les threads capables de progresser peuvent rester endormis.")
y=para(y,sig_msg+(" La variante a atteint le délai de 5 s. Le relevé des canaux d’attente montre des attentes futex."
                   if reached and "futex" in reached["attente"] else " Consulter prodcons_defauts.csv pour les observations."))
y=para(y+8,f"Le broadcast réveille les deux classes et chaque thread revérifie son prédicat. Trois essais corrects à N = 1, médiane {fr(bw)} ms contre {fr(b1)} ms avec deux conditions ciblées. Broadcast est plus rapide dans cette série malgré ses réveils supplémentaires possibles. Le signal unique bloqué ne fournit aucun temps d’exécution complet.")
y=head(y+25,"B4   Mesure du débit")
y=para(y,"Les trois répétitions par capacité utilisent deux conditions. Le débit est mesuré en éléments par seconde.")
table(y+9,["Capacité N","1","2","8","64","1 024"],
      [["Débit médian"]+[fr(value,0) for value in throughput]],[9,130,202,276,351,426],22,9)

page(3,"B4 et C  /  Débit et types de verrou")
y=graph(101,flow_chart)
y=para(y+3,f"Le débit passe de {fr(throughput[0],0)} à {fr(throughput[-1],0)} éléments/s. Un tampon plus grand permet de travailler par lots avec moins d’attentes sur tampon plein ou vide. Aucun plateau n’apparaît dans les capacités testées.")
y=head(y+26,"C1   Tableau partagé, quatre threads")
y=para(y,"Chaque thread accède 200 000 fois à une table partagée de 1 024 cases. Il utilise les mêmes graines pour les deux mécanismes. Le total final de la table concorde avec le nombre d’écritures pour chaque essai. Le tableau donne les médianes de cinq durées, en ms.")
rwtable=[]
for n in (90,50,10):
    rwtable.append([f"{n} %"]+[fr(reader[p,n,m]) for p in ("pc","pc_mono") for m in ("mutex","rwlock")])
y=table(y+12,["Lectures","PC mutex","PC lecteur-écr.","Mono mutex","Mono lecteur-écr."],
        rwtable,[9,99,195,307,398],24,9)
y=head(y+26,"C2   Conditions favorables et surcoûts")
wins=[f"{n} %" for n in (90,50,10) if reader["pc",n,"rwlock"]<reader["pc",n,"mutex"]]
result=("Le verrou lecteur-écrivain est plus rapide ici à "+", ".join(wins)+" de lectures."
        if wins else "Le mutex est plus rapide ici pour les trois proportions de lecture.")
y=para(y,result+" Les accès à la table sont très courts. Avec le verrou lecteur-écrivain, les lecteurs coexistent, mais la tenue des compteurs, les écritures exclusives et les réveils coûtent du temps. Une forte proportion de lectures et une section suffisamment longue peuvent amortir ce surcoût sur plusieurs CPU.")
para(y+8,"Sur un seul CPU, aucun lecteur ne s’exécute en parallèle avec un autre. Le verrou lecteur-écrivain ne peut alors gagner par concurrence des lectures. La différence résiduelle dépend des implémentations de verrous et de l’ordonnanceur.")

page(4,"D1–D3  /  Mesures et loi d’Amdahl")
y=para(101,f"La diffusion effectue 200 itérations. La somme vaut {csum} pour tous les essais. Pour N = 65 536, l’empreinte bit à bit {small_hash} reste identique sur le PC et sous QEMU, avec une ou deux barrières.")
y=head(y+25,"D1–D2   Temps médian, accélération et efficacité")
for plat,label in (("pc","PC natif, plusieurs CPU disponibles"),("arm1176","ARM1176 QEMU, affinité limitée à un CPU")):
    y=head(y+14,label)
    lines=[]
    for p in PROCS:
        sp=speed(plat,65536,p)
        lines.append([p,fr(heat_med[plat,65536,1,p]),fr(sp),fr(100*sp/p,1)+" %",
                      "—" if p==1 else fr(amdahl(plat,p))])
    y=table(y+5,["Threads","Temps (ms)","S = T(1)/T(p)","E = S/p","f effectif"],
            lines,[9,112,219,321,432],22,9.3)
y=para(y+13,"Chaque cas standard comprend trois exécutions. Le modèle Amdahl donne S(p) = 1 / [f + (1 − f)/p], d’où f = (1/S − 1/p)/(1 − 1/p). La valeur calculée est un indice effectif. Les coûts de création, les barrières et les variations de mémoire et de planification dépendent de p.")
f4,f8=amdahl("pc",4),amdahl("pc",8)
prediction=1/(f4+(1-f4)/8)
y=para(y+8,f"À partir de p = 4 sur le PC, f vaut {fr(f4)}. Ce modèle prédit S(8) = {fr(prediction)}, contre {fr(speed('pc',65536,8))} observé. Une valeur effective hors de [0, 1] indique que le modèle simple décrit mal le cas.")
y=head(y+25,"D3   Effet d’un seul CPU disponible")
para(y,"Avec l’affinité à un CPU, ajouter des threads n’ajoute pas de capacité de calcul. Les barrières et la gestion de plusieurs threads entraînent des mises en attente, des réveils et des changements de contexte. La traduction QEMU et le noyau de la VM influencent aussi les temps. La colonne f pour ce cas illustre l’écart au modèle à p processeurs physiques.")

page(5,"D4–D5  /  Barrières et taille du calcul")
y=graph(102,speed_chart)
y=head(y+22,"D4   Une barrière par itération suffit")
y=para(y,"Le premier rendez-vous garantit que toutes les écritures dans dst sont terminées avant la prochaine lecture. Chaque thread échange ses pointeurs src et dst locaux. Il peut ensuite reprendre, car les autres utilisent chacun leur propre paire de pointeurs et n’ont plus accès aux données de l’itération précédente en écriture.")
y=para(y+7,"Une seconde synchronisation pourrait être utile avec un échange de pointeurs partagés effectué après le premier rendez-vous. Ici, les sommes et les empreintes des variantes à une et deux barrières concordent pour chaque nombre de threads.")
compare=[]
for p in PROCS:
    compare.append([p]+[fr(heat_med[plat,65536,b,p]) for plat in PLATFORMS for b in (1,2)])
y=table(y+11,["Threads","PC 1 barr.","PC 2 barr.","ARM 1 barr.","ARM 2 barr."],
        compare,[9,104,207,314,425],20,9)
y=para(y+5,"Temps médians en ms. La variante ARM à deux barrières utilise deux mesures par cas. Les autres utilisent trois mesures.",small)
y=head(y+24,"D5   Agrandir le tableau à 2²² cases")
y=para(y,f"À huit threads, le speedup PC est {fr(speed('pc',65536,8))} pour le petit tableau et {fr(control_speed(8))} pour le grand en contrôle alterné. La première série de grande taille donnait {fr(speed('pc',4194304,8))}, avec un temps à un thread très dispersé. Le contrôle alterne les configurations sur cinq tours après échauffement.")
para(y+8,f"Le grand tableau amortit les barrières sur davantage de calcul, selon l’intuition de Gustafson. Le placement et la bande passante comptent aussi. Les deux séries donnent la même empreinte {large_hash}. Il s’agit de deux tailles fixes, sans mesure à temps constant.")

page(6,"Annexe  /  Captures d’exécution")
y=para(101,"A à C montrent les journaux d’essai dans un terminal. D montre une vérification exécutée en direct. Les journaux et les CSV complets figurent dans l’archive.")
y=figure(M,y+13,TEXT,145,"A.png","A  /  Valeurs extrêmes et temps médians des six séries",410)
y=figure(M,y+14,TEXT,147,"B.png","B  /  Contrôle des sommes, variantes fautives et débits",386)
y=figure(M,y+14,TEXT,123,"C.png","C  /  Comparaison mutex et verrou lecteur-écrivain",263)
figure(M,y+14,TEXT,125,"direct.png","D  /  Exécution directe, une puis deux barrières, quatre threads",239)
pdf.save()
print("PDF TP3 : 6 pages")
