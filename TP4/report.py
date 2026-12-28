from csv import DictReader
from pathlib import Path
from math import log10
from statistics import mean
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
from reportlab.graphics.shapes import Drawing, Line, Rect, String

os.chdir(Path(__file__).resolve().parent)
R=Path("results")
IDS=("other_idle","other_load","fifo_idle","fifo_load","fifo_load_nolock")
LABELS=("OTHER au repos","OTHER en charge","FIFO au repos","FIFO en charge","FIFO en charge sans mlockall")
W,H=595.28,841.89
M,TEXT=41,W-82
ink,teal,muted,pale,orange,blue=map(colors.HexColor,("#152941","#006C62","#425B73","#EDF5F5","#A94A24","#366DB1"))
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
def stats(ns):
    return min(ns)/1000,mean(ns)/1000,max(ns)/1000

delays,hist,p99={},{},{}
for test in IDS:
    ns=read(test+".csv")
    assert [int(x["cycle"]) for x in ns]==list(range(1,6001)),test
    delays[test]=[int(x["latence_ns"]) for x in ns]
    assert min(delays[test])>=0,test
    classes=[0]*6
    for x in delays[test]:
        classes[sum(x>=b for b in (50_000,100_000,200_000,500_000,1_000_000))]+=1
    hist[test]=classes
    p99[test]=sorted(delays[test])[5939]/1000

actual={}
theory={"A":(10,30,100),"B":(20,80),"inverse":(60,50,30)}
for group,targets in theory.items():
    data=read(f"rm_{group}.csv")
    for i in range(len(targets)):
        task=f"tau{i+1}"
        sample=[r for r in data if r["tache"]==task]
        period=int(sample[0]["periode_ms"])
        times=[int(r["reponse_ns"]) for r in sample]
        assert len(sample)==(30000+period-1)//period,(group,task)
        assert sum(int(r["manquee"]) for r in sample)==sum(x>period*1000000 for x in times)
        actual[group,task]=(len(sample),max(times)/1e6,sum(x>period*1000000 for x in times))

dl={}
for p in (75,150):
    data=read(f"deadline_{p}.csv")
    assert [int(r["cycle"]) for r in data]==list(range(1,1001))
    starts=[int(r["debut_ns"]) for r in data]
    intervals=[int(r["periode_observee_ns"]) for r in data[1:]]
    assert intervals==[b-a for a,b in zip(starts,starts[1:])]
    durations=[int(r["fin_ns"])-int(r["debut_ns"]) for r in data]
    dl[p]=(*stats(intervals),(max(intervals)-min(intervals))/1000,
           max(durations)/1e6,sum(x>8_000_000 for x in durations),mean(durations)/1e6)
dlog=log("D.log")
spin=float(re.search(r"part_cpu_pct=([0-9.]+)",dlog)[1])
assert re.findall(r"sched_setattr: errno=(\d+)",dlog)[:2]==["22","22"]
assert "Retour de la troisieme reservation: 16" in dlog
cycle_match=re.search(r"Min:\s*(\d+).*Avg:\s*(\d+).*Max:\s*(\d+)",log("cyclictest.txt"))

def histogram():
    chart=Drawing(507,255)
    base,top,left,right=46,205,47,503
    palette=(blue,colors.HexColor("#8FADEA"),teal,orange)
    for j,(tag,col) in enumerate(zip(("OTHER repos","OTHER charge","FIFO repos","FIFO charge"),palette)):
        x=47+j*111
        chart.add(Rect(x,231,10,8,fillColor=col,strokeColor=None))
        chart.add(String(x+14,231,tag,fontName="Arial",fontSize=8.4,fillColor=ink))
    for tick in (0,1,10,100,1000,6000):
        y=base+(top-base)*log10(1+tick)/log10(6001)
        chart.add(Line(left,y,right,y,strokeColor=pale))
        chart.add(String(left-6,y-3,str(tick),textAnchor="end",fontName="Arial",fontSize=8.4,fillColor=muted))
    chart.add(String(left,219,"Effectif par classe",fontName="Arial",fontSize=9,fillColor=muted))
    labels=("< 50","50–<100","100–<200","200–<500","500–<1 000","≥ 1 000")
    spacing=(right-left)/6
    for i,label in enumerate(labels):
        x=left+spacing*i+spacing/2
        chart.add(String(x,base-15,label,textAnchor="middle",fontName="Arial",fontSize=8.2,fillColor=muted))
        for j,(case,col) in enumerate(zip(IDS[:4],palette)):
            y=(top-base)*log10(1+hist[case][i])/log10(6001)
            if y > 0: chart.add(Rect(x-23+j*12,base,10,y,fillColor=col,strokeColor=None))
    chart.add(String(right,12,"Classe de retard (µs)",textAnchor="end",fontName="Arial",fontSize=9,fillColor=muted))
    return chart

drawing=histogram()
Path("figures").mkdir(exist_ok=True)
renderSVG.drawToFile(drawing,"figures/histogramme_latence.svg")
Path("output/pdf").mkdir(parents=True,exist_ok=True)
pdf=Canvas("output/pdf/Compte_Rendu_TP4.pdf",pagesize=(W,H))
pdf.setTitle("TP4 | Ordonnancement temps réel sous Linux")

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
    text(W-97,38,f"TP 04  /  {i} sur 6",9,"Bold")
    text(M,79,title,23,"Bold")
    box(M,801,TEXT,1,pale)
    text(M,820,"GI–GL  /  S5",9,"Bold",muted)
    text(W-188,820,"Ubuntu WSL 2  /  noyau 6.18.33.2",9,"Arial",muted)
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
def url(y,label,href):
    text(M,y,label,9.1,"Arial",teal)
    pdf.linkURL(href,(M,H-y-2,M+pdfmetrics.stringWidth(label,"Arial",9.1),H-y+10),relative=0)
    return y+15

page(1,"A  /  Latence de réveil")
y=para(101,"Mesures sous Ubuntu dans WSL 2, noyau 6.18.33.2 PREEMPT_DYNAMIC. Les essais A et B exécutent la même boucle sur le CPU logique 4. Les essais en charge ajoutent deux processus yes de politique normale sur ce même CPU. Les séries se succèdent.")
y=head(y+24,"A1–A2   Échéances absolues et mesures")
y=para(y,"L’échéance du cycle k est l’instant initial plus k fois la période. clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, …) attend cet instant. Un retard ne décale donc pas les échéances suivantes. Après une longue interruption, une échéance déjà passée peut produire un retour immédiat.")
y=para(y+7,"La latence est l’instant observé après le réveil moins l’instant théorique. Chaque essai comprend 6 000 cycles de 10 ms. Les CSV contiennent les latences en ns. Les six classes de l’histogramme sont définies en µs.")
y=head(y+25,"A3   Histogramme comparatif")
renderPDF.draw(drawing,pdf,M,H-y-255)
y=para(y+261,"Échelle verticale log10(effectif + 1). Les graduations indiquent les effectifs réels. Une classe vide n’a pas de barre.",small)
y=table(y+11,["Condition","< 50","50–<100","100–<200","200–<500","500–<1000","≥ 1000"],
        [[LABELS[i]]+hist[test] for i,test in enumerate(IDS[:4])],
        [9,150,202,263,326,390,459],21,8.9)
p_idle=stats(delays["other_idle"])[2]
p_load=stats(delays["other_load"])[2]
para(y+12,f"Le maximum OTHER vaut {fr(p_idle)} µs au repos et {fr(p_load)} µs en charge. Le maximum baisse dans cette paire de mesures. Le résultat peut varier avec l’activité de la VM et de l’hôte.")

page(2,"B  /  Politique FIFO et mémoire")
y=head(111,"B1   Résultats par politique et condition")
data=[[label,*[fr(x) for x in stats(delays[test])],fr(p99[test])]
      for test,label in zip(IDS,LABELS)]
y=table(y+6,["Condition","Min. µs","Moy. µs","Max. µs","P99 µs"],data,[9,237,305,372,443],25,9.1)
y=para(y+12,"P99 est le 5 940e retard après tri des 6 000 mesures. Chaque ligne correspond à une minute de mesure.",small)
y=head(y+25,"B2   Priorité et verrouillage des pages")
y=para(y,"ps affiche la classe TS pour OTHER et FF pour FIFO. RTPRIO vaut 80 sous FIFO. chrt -p confirme la politique. Une tâche FIFO réveillée peut interrompre les deux processus yes de politique normale sur le CPU testé.")
yesmax=stats(delays["fifo_load"])[2]
nomax=stats(delays["fifo_load_nolock"])[2]
y=para(y+8,f"mlockall(MCL_CURRENT | MCL_FUTURE) garde les pages en mémoire lorsqu’il réussit. Le maximum en charge vaut {fr(yesmax)} µs avec l’appel et {fr(nomax)} µs sans l’appel. Une seule paire de mesures ne permet pas d’isoler les défauts de page de la variabilité de la VM.")
y=head(y+24,"B3   Limitation de la bande passante temps réel")
y=para(y,f"sched_rt_period_us vaut 1 000 000 et sched_rt_runtime_us vaut 950 000. Pour une boucle chrt -f 50 bornée à quatre secondes, top indique 99 à 100 % et la mesure interne donne {fr(spin,2)} % de temps CPU. CONFIG_RT_GROUP_SCHED est désactivé. Dans cette configuration, le ratio 95 % sert à l’admission DEADLINE et ne plafonne pas cette tâche FIFO. Le quota n’a pas été modifié.")
y=head(y+24,"B4   Portée du maximum mesuré")
extreme=max((stats(delays[test])[2],label) for test,label in zip(IDS,LABELS))
para(y,f"Le maximum des cinq séries est de {fr(extreme[0])} µs pour {extreme[1]}. C’est un extrême empirique. Les interruptions, les zones du noyau peu préemptibles et la planification du CPU virtuel et de son hôte peuvent accroître le retard lors d’un autre essai.")

page(3,"C  /  Rate Monotonic")
y=para(101,"Chaque essai dure 30 s. Toutes les tâches sont FIFO sur le CPU 4. Une activation consomme son WCET en temps CPU du thread. La réponse est mesurée entre le lancement théorique et la fin du travail. Une réponse strictement supérieure à la période compte comme échéance manquée.")
y=head(y+24,"C1–C3   Théorie et mesures")
data=[]
for group,values in theory.items():
    for i,expected in enumerate(values,1):
        cycles,seen,misses=actual[group,f"tau{i}"]
        data.append(["A inversé" if group=="inverse" else group,f"τ{i}",expected,fr(seen),cycles,misses])
y=table(y+5,["Ensemble","Tâche","R th. ms","R max. ms","Cycles","Manquées"],data,[9,117,185,280,377,448],23,9.5)
y=para(y+12,"Le calcul idéal cherche le point fixe R(i) = C(i) + Σ ceil(R(i)/T(j)) C(j), en sommant sur les tâches de priorité plus haute. Pour B, la récurrence de τ2 donne 40 → 60 → 80 ms. Avec A inversé, τ1 subit 20 + 30 ms d’interférence et atteint 60 ms pour une période de 40 ms.")
y=para(y+8,f"Le relevé A cumule {sum(actual['A',f'tau{i}'][2] for i in (1,2,3))} échéance manquée. B en relève {actual['B','tau2'][2]} pour τ2. Avec les priorités inversées, τ1 en relève {actual['inverse','tau1'][2]}. Son résultat idéal est exactement à 60 ms. Un léger retard peut y faire intervenir la prochaine activation de τ2, ce qui est compatible avec le maximum proche de 81 ms.")
y=head(y+25,"C4   Utilisation et test de Liu et Layland")
para(y,"U(A) = 10/40 + 20/60 + 30/120 = 0,833. La borne suffisante pour trois tâches vaut 0,780. A dépasse la borne, mais le calcul des temps de réponse confirme la faisabilité idéale sous RM. Pour B, U = 20/50 + 40/70 = 0,971 contre une borne de 0,828. R(2) = 80 > 70 ms démontre l’échec sous RM.")

page(4,"D  /  Périodes et réservations")
y=head(111,"D1–D2   Cycle normal et dépassement du budget")
y=para(y,"La réservation utilise 2 ms de budget CPU, une échéance relative de 8 ms et une période de 10 ms. Les 1 000 itérations donnent 999 intervalles entre départs. La gigue est le maximum moins le minimum.")
data=[[f"{p} %"]+[fr(v) for v in dl[p][:4]] for p in (75,150)]
y=table(y+12,["Travail","Min. µs","Moy. µs","Max. µs","Gigue µs"],data,[9,131,230,325,418],25,9.3)
y=para(y+11,f"À 75 %, le travail demande 1,5 ms de CPU. À 150 %, il en demande 3 ms pour un budget de 2 ms. La durée murale moyenne entre le départ effectif et la fin vaut {fr(dl[75][6])} et {fr(dl[150][6])} ms respectivement. À 150 %, {dl[150][5]} travaux sur 1 000 durent plus de 8 ms après leur départ effectif.")
y=para(y+8,"sched_yield abandonne le budget restant et reporte le cycle jusqu’à la prochaine recharge. Lors d’un dépassement, CBS suspend la tâche jusqu’au réapprovisionnement du budget. L’instant de départ mesuré est un point du programme utilisateur. Il ne donne pas la date limite interne du noyau.")
y=head(y+25,"D3   Paramètres refusés")
y=para(y,"Les deux cas donnent EINVAL (22). Le premier a runtime = 9 ms et deadline = 8 ms. Le second a deadline = 11 ms et period = 10 ms. Le noyau exige runtime ≤ deadline ≤ period.")
y=head(y+25,"D4   Contrôle d’admission")
y=para(y,"Une partition cpuset temporaire limite le domaine à un CPU. Le premier processus réserve 0,40, le deuxième 0,35. Le troisième demande 0,30. Les deux premiers sont admis et le troisième reçoit EBUSY (16). Le total demandé vaut 1,05, au-delà du plafond de 0,95 de ce domaine.")
para(y+8,"Le plafond DEADLINE s’applique au domaine d’ordonnancement. L’essai sur un seul CPU impose la contrainte demandée. La partition et l’activation temporaire du contrôleur cpuset ont été retirées après l’essai.")

page(5,"D5–D6  /  Comparaison et contrôle")
y=head(111,"EDF avec réservation et priorités fixes")
y=table(y+6,["Critère","DEADLINE","FIFO + RM"],[
    ["Ordre","Échéance absolue la plus proche","Priorités fixes par période"],
    ["Contrôle","Admission dans le domaine","Analyse des réponses par tâche"],
    ["Paramètres","Budget, échéance, période","Priorité et paramètres applicatifs"],
    ["Surcharge","Budget épuisé, tâche suspendue","Tâches de faible priorité retardées"],
],[9,125,321],27,9)
y=para(y+12,"FIFO + RM suppose que le développeur définit les priorités et vérifie les temps de réponse. DEADLINE combine EDF avec un serveur à bande passante constante (CBS). L’admission réserve une fraction de CPU. Les garanties dépendent du modèle de tâche, du budget déclaré, du domaine et de l’environnement.")
y=head(y+27,"D6   Comparaison optionnelle avec cyclictest")
if cycle_match:
    lo,avg,hi=map(int,cycle_match.groups())
    y=para(y,f"cyclictest, extrait du paquet rt-tests, a exécuté 6 000 réveils à 10 ms avec FIFO 80, mémoire verrouillée et affinité CPU 4. Minimum {lo} µs, moyenne {avg} µs, maximum {hi} µs. Le programme du TP en FIFO au repos donne un maximum de {fr(stats(delays['fifo_idle'])[2])} µs.")
    y=para(y+8,"cyclictest a aussi demandé une latence de 0 µs à /dev/cpu_dma_latency pendant le test. La comparaison porte sur deux exécutions du même noyau WSL 2. Elle ne mesure pas l’effet d’un passage à PREEMPT_RT.")
else:
    y=para(y,"Le test optionnel cyclictest n’a pas produit de série exploitable. Le journal D.log décrit la tentative. Aucune mesure PREEMPT_RT n’a été réalisée.")
y=head(y+27,"Références techniques")
y=url(y+4,"Documentation du noyau Linux — Deadline Task Scheduling",
      "https://www.kernel.org/doc/html/latest/scheduler/sched-deadline.html")
y=url(y+6,"Linux man-pages — sched_setattr(2) et codes d’erreur",
      "https://man7.org/linux/man-pages/man2/sched_getattr.2.html")
y=para(y+6,"Les CSV enregistrent les temps bruts en ns pour permettre le contrôle des calculs.")
if cycle_match:
    photo(y+15,"Cyclic.png","Capture directe du terminal cyclictest avec le résultat final.",151,395)

page(6,"Annexe  /  Relevés du terminal")
y=para(101,"Les captures montrent les commandes et résultats observés. Les extraits affichés après les essais sont identifiés comme relecture des journaux.")
y=photo(y+16,"AB.png","A–B  /  Extrait des retards et politiques relevées par chrt.",191,498)
y=photo(y+15,"C.png","C  /  Tâches FIFO et relevés des deux premiers ensembles.",191,464)
photo(y+15,"D.png","D  /  Contrôle d’admission et codes d’erreur du noyau.",169,345)
pdf.save()
print("Compte rendu TP4 : six pages.")
