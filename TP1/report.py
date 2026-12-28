# -*- coding: utf-8 -*-
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageChops
import os,csv,re
os.chdir(Path(__file__).resolve().parent)
for name,font in zip(('Body','Bold','Mono'),('arial','arialbd','consola')):
    fm.registerFont(TTFont(name,'C:/Windows/Fonts/'+font+'.ttf'))
out=Path('output/pdf')
out.mkdir(parents=True,exist_ok=True)
def log(name):
    p=Path('results',name+'.txt')
    return p.read_text(errors='replace').strip() if p.exists() else ''
def periods(name):
    p=Path('results',name+'.csv')
    if not p.exists(): return []
    with p.open(newline='') as f:
        entries=list(csv.DictReader(f))
    assert [int(row['cycle']) for row in entries] == list(range(1,201))
    return [int(row['period_ns']) for row in entries]
arm_idle,arm_load=periods('armv6-idle'),periods('armv6-load')
arm_timing=bool(arm_idle and arm_load)
mint_idle,mint_load=periods('idle'),periods('load')
wsl_idle,wsl_load=periods('wsl-idle'),periods('wsl-load')
wsl_timing=bool(not arm_timing and not (mint_idle and mint_load) and wsl_idle and wsl_load)
idle,load=(arm_idle,arm_load) if arm_timing else (wsl_idle,wsl_load) if wsl_timing else (mint_idle,mint_load)
armv6_log=log('armv6')
armv6_arch=re.search(r'Tag_CPU_arch:\s*(v6\S*)',armv6_log)
armv6_verified=armv6_arch and 'sizeof(long) = 4' in armv6_log and 'sizeof(void *) = 4' in armv6_log
arm_on_wsl='WSL2' in armv6_log
crash=log('crash')
watch=log('watch')+'\n'+Path('results/bug_fixed_arm.out').read_text(errors='replace') if Path('results/bug_fixed_arm.out').exists() else log('watch')
has_crash='SIGSEGV' in crash and re.search(r'\$\d+ = .*0x0',crash) and Path('screenshots/C_crash.png').exists()
has_watch='somme = 28' in watch and 'New value = 28' in watch
complete=bool(idle and load and has_crash and has_watch and log('arch') and log('system'))
filename='Compte_Rendu_TP1.pdf' if complete else 'TP1_provisoire.pdf'
c=Canvas(str(out/filename),pagesize=(595,842))
c.setTitle('TP 1 | Prise en main de l’environnement embarqué')
navy='#102942'
teal='#00695D'
grey='#466079'
pale='#EDF4F6'
def put(x,y,s,size=10,font='Body',color=navy):
    assert x+fm.stringWidth(s,font,size)<585,(x,s)
    c.setFillColor(HexColor(color)); c.setFont(font,size); c.drawString(x,842-y,s)
def box(x,y,w,h,color=pale):
    c.setFillColor(HexColor(color));c.rect(x,842-y-h,w,h,stroke=0,fill=1)
def page(i,title):
    if i>1: c.showPage()
    box(0,0,595,6,teal)
    put(36,36,'ENSAH    /    SYSTÈMES EMBARQUÉS ET TEMPS RÉEL',9,'Bold',teal)
    put(452,36,'TP 01     /     '+str(i)+' sur 4',10,'Bold')
    put(36,74,title,22,'Bold')
    box(36,797,523,1,'#BCD1D8')
    put(36,816,'GI–GL    •    S5    /    2026–2027',9,'Bold',grey)
    put(333,816,'VirtualBox et WSL 2   /   QEMU' if complete else 'Version de travail',10,'Body',grey)
def head(y,s): put(36,y,s,13,'Bold',teal)
def para(y,s,width=521,size=10.4):
    line=''
    for w in s.split():
        if fm.stringWidth((line+' '+w).strip(),'Body',size)>width:
            put(36,y,line,size);y+=size*1.37;line=''
        line=(line+' '+w).strip()
    put(36,y,line,size)
    return y+size*1.37
def code(y,s,size=9.2):
    lines=s.expandtabs(3).splitlines()
    box(36,y,523,len(lines)*(size+2)+14)
    for j,l in enumerate(lines):
        put(46,y+size+6+j*(size+2),l,size,'Mono',teal if l.strip().startswith('#') else navy)
    return y+len(lines)*(size+2)+14
def source(name):return Path('src',name).read_text(encoding='utf8')
def two_column_code(y,s):
    lines=(s.replace('{ perror("nanosleep"); return 1; }',
                     '{\n                perror("nanosleep"); return 1;\n            }')
           .replace(' - (int64_t)N_CYCLES', '\n                    - (int64_t)N_CYCLES')
           .replace(' gigue=%.3f derive=', ' "\n           "gigue=%.3f derive=')
           .replace(' (max-min)/1e6, drift/1e6);', '\n           (max-min)/1e6, drift/1e6);')
           .replace(' i+1, (long long)samples[i]);', '\n                    i+1, (long long)samples[i]);')).splitlines()
    split=(len(lines)+1)//2
    for x,group in [(36,lines[:split]),(302,lines[split:])]:
        box(x,y,257,split*9.2+12)
        for j,line in enumerate(group):
            assert fm.stringWidth(line,'Mono',6.7)<245
            put(x+6,y+11+j*9.2,line,6.7,'Mono',teal if line.lstrip().startswith('#') else navy)
    return y+split*9.2+12
def shot(name,y,h):
    with Image.open(name) as image:
        image=image.convert('RGB')
    if name.startswith('screenshots/'):
        background=Image.new('RGB',image.size,image.getpixel((image.width-1,image.height-1)))
        bounds=ImageChops.difference(image,background).getbbox()
        if bounds:
            image=image.crop((0,0,image.width,min(image.height,bounds[3]+6)))
    im=ImageReader(image);w0,h0=im.getSize()
    scale=min(523/w0,h/h0)
    c.drawImage(im,(595-w0*scale)/2,842-y-h0*scale,w0*scale,h0*scale)
page(1,'A   /   Environnement et scripts shell')
para(100,'La machine virtuelle Linux Mint sert de poste Linux. QEMU en mode utilisateur exécute les binaires ARM avec le noyau de la VM. Les informations de /proc décrivent donc le système invité.')
head(149,'A1    Identification de la machine')
rows=[('Processeur et architecture','grep -m1 "model name" /proc/cpuinfo ; uname -m'),('Processeurs logiques',"grep -c '^processor' /proc/cpuinfo"),('Mémoire totale','free -m   (ligne Mem, colonne total)'),('Version du noyau','uname -r ; cat /proc/version'),('Préemption','uname -v   (rechercher PREEMPT et PREEMPT_RT)')]
for i,(a,b) in enumerate(rows):
    y=161+i*21
    if i%2==0:box(36,y,523,21)
    put(44,y+14,a,9.5,'Bold');put(210,y+14,b,9.2,'Mono')
system=log('system')
if system:
    lines=system.splitlines()
    kernel=lines[0].split()[2]
    arch=re.search(r'\b(x86_64|aarch64|i686)\b',lines[0]).group()
    mem=re.search(r'^Mem:\s+(\d+)',system,re.M)[1]
    cpu=re.search(r'^model name\s+: (.*)\n(\d+)',system,re.M)
    preempt=re.search(r'\bPREEMPT(?:_[A-Z]+)?\b',lines[1])
    para(284,f'Mesures sous Mint. {cpu[1]}, {arch}, {cpu[2]} processeur(s) logique(s) et {mem} Mio. Noyau {kernel}. uname -v affiche '+(preempt[0]+'.' if preempt else 'une chaîne sans marqueur PREEMPT.'))
else:
    para(284,'Le marqueur PREEMPT seul ne prouve pas la présence de PREEMPT_RT. Les caractéristiques exactes de la VM restent à relever.')
head(331,'A2    État du système et cinq relevés de charge')
end=code(343,source('info.sh'))
info=log('info')
free_mem=re.search(r'Memoire libre \(Mio\) : (\d+)',info)
process_count=re.search(r'Processus : (\d+)',info)
if free_mem and process_count:
    put(36,end+13,f'Relevé du script • {free_mem[1]} Mio libres et {process_count[1]} processus.',9.3,'Body',grey)
head(end+27,'A3    Comptages et classement par mémoire')
code(end+38,"grep '^processor' /proc/cpuinfo | wc -l\nps aux --sort=-%mem | head -n 6\nps -u \"$(id -un)\" --no-headers | wc -l")
processes=log('processes')
process_result=(' Le premier comptage donne '+processes.splitlines()[1]+
                ' cœurs et le dernier donne '+processes.splitlines()[-1]+' processus pour ayoub.') if processes else ''
para(end+116,'La sortie de ps aux contient l’en-tête et cinq processus. Le dernier comptage exclut l’en-tête.'+process_result)
head(end+170,'A4    Sections du manuel')
para(end+192,'La section 2 décrit les appels système, dont nanosleep. La section 3 documente les fonctions de bibliothèque, dont printf. La syntaxe man SECTION NOM permet de préciser la section.')
code(end+230,'man 2 nanosleep       # appel système\nman 3 printf          # fonction C')
page(2,'B   /   Compilation croisée et déploiement')
head(107,'B1    Programme de comparaison')
end=code(119,source('hello.c'))
head(end+26,'B2–B3    Taille des types et compatibilité ARM')
sizes=re.findall(r'sizeof\(long\) = (\d+)\s+sizeof\(void \*\) = (\d+)',log('arch'))
y=para(end+47,'Le PID identifie chaque processus. Avec les ABI Linux usuelles, long et void * occupent chacun 8 octets en x86-64 (LP64) et 4 octets en ARM 32 bits (ILP32). '+('Ces tailles sont confirmées dans les deux exécutions.' if sizes[:2]==[('8','8'),('4','4')] else 'Ces valeurs sont à vérifier à l’exécution.'))
y=code(y+6,'make all && file hello_x86 hello_arm\n./hello_x86 && qemu-arm -L /usr/arm-linux-gnueabihf ./hello_arm\narm-linux-gnueabihf-gcc -Wall -Wextra -O2 hello.c -o hello_default\nreadelf -A hello_arm hello_default | grep -E "File:|Tag_CPU_arch"')
attrs=re.findall(r'Tag_CPU_arch:\s*(v\S+)',log('arch'))
if len(attrs)>=2:
    failures=log('arch').count('exit 132')
    details=['Les deux versions se lancent avec le modèle ARM1176.','Une des deux versions produit SIGILL avec le modèle ARM1176.','Les deux versions produisent SIGILL avec le modèle ARM1176.']
    object_info=f' L’objet avant édition de liens indique {attrs[2]}.' if len(attrs)>2 else ''
    y=para(y+19,f'readelf indique {attrs[0]} avec ARCHFLAGS et {attrs[1]} par défaut.{object_info} {details[min(failures,2)]} Le code de démarrage et la libc du sysroot peuvent aussi imposer ARMv7.')
else:
    y=para(y+19,'Un binaire par défaut peut cibler ARMv7. Une instruction absente de l’ARM1176 (ARMv6) provoque SIGILL. L’option -marm impose le mode ARM. Les bibliothèques et les fichiers de démarrage peuvent aussi exiger ARMv7. Il faut donc contrôler le binaire lié et tester les deux versions avec -cpu arm1176.')
head(y+13,'B4    Makefile')
end=code(y+23,source('Makefile'),8.7)
print('Makefile end',end)
deploy='La cible deploy prévoit un transfert SCP sur carte. QEMU ouvre le binaire local.'
if armv6_verified:
    deploy+=f' La liaison statique avec le sysroot armhf d’Alpine donne un ELF {armv6_arch[1]}. Avec QEMU ARM1176, hello affiche 4 octets pour chaque type.'
para(end+18,deploy,size=9.6)
page(3,'C   /   Diagnostic avec GDB')
head(110,'C1    Connexion au programme ARM')
y=para(131,'Les options -g -O0 conservent les symboles et facilitent le suivi ligne par ligne. Le serveur de débogage de QEMU remplace gdbserver sur la carte. Le client se connecte au port 2345 via l’interface de boucle locale.')
y=code(y+5,'qemu-arm -L /usr/arm-linux-gnueabihf -g 2345 ./bug_arm\ngdb-multiarch -q ./bug_arm\n(gdb) set sysroot /usr/arm-linux-gnueabihf\n(gdb) target remote 127.0.0.1:2345\n(gdb) continue')
head(y+25,'C2    Origine du défaut de segmentation')
y=para(y+45,'La commande bt remonte de somme à main. Dans frame 0, print t '+('donne 0x0' if has_crash else 'doit donner 0x0')+'. Le premier accès à t[i] déréférence le pointeur nul transmis par main, ce qui provoque SIGSEGV.')
if has_crash:
    shot('screenshots/C_crash.png',y+4,210)
    put(36,y+221,'Capture de la session GDB dans Mint. Le pointeur t vaut 0x0.',9,'Body',grey)
else:
    shot('../ip.png',y+4,203)
    put(36,y+221,'Capture fournie • Interface enp0s3 de Mint, 192.168.1.100. La capture GDB reste à obtenir.',9,'Body',grey)
head(y+252,'C3    Correction et vérification de la somme')
end=code(y+264,source('bug_fixed.c').split('int main(void) {')[1].split('return 0;')[0].strip())
y=para(end+22,'Avec le binaire corrigé, break somme puis continue arrête le programme à l’entrée de la fonction. Après next, watch s surveille les modifications. La première addition de 0 ne change pas s. Les valeurs suivantes sont 1, 3, 6, 10, 15, 21 et 28.')
para(y+10,'Pour huit valeurs de 0 à 7, la somme vaut 8 × 7 / 2 = 28. '+('La session GDB sous QEMU confirme s = 28 et le programme affiche somme = 28.' if has_watch else 'Le test local sous Windows a donné 28. La vérification sous QEMU reste à effectuer.'))
page(4,'D   /   Période, gigue et dérive')
head(106,'D1    Mesure avec CLOCK_MONOTONIC')
end=two_column_code(118,source('blink.c'))
head(end+25,'D2    Deux essais de 200 demi-périodes de 500 ms')
arm_platform='Ubuntu dans WSL 2' if arm_on_wsl else 'Mint'
platform=(f'Binaire ARMv6 sous QEMU ARM1176, avec {arm_platform} comme hôte Linux.' if arm_timing
          else 'Binaire x86-64 sous Ubuntu 26.04.1 dans WSL 2. Les blocages sous Mint ont motivé la reprise des deux essais sous WSL 2.' if wsl_timing
          else 'Binaire x86-64 exécuté sous Mint.')
y=para(end+45,platform+' LED simulée par fichier. Le second essai utilise deux processus yes. Durées en millisecondes.')
def stats(samples):
    if not samples:return ['—']*5
    total=sum(samples)
    values=[min(samples),total/len(samples),max(samples),max(samples)-min(samples),total-100_000_000_000]
    return [f'{value/1e6:.3f}'.replace('.',',') for value in values]
for i,row in enumerate([['Condition','Min.','Moy.','Max.','Gigue','Dérive'],['Au repos']+stats(idle),['En charge']+stats(load)]):
    box(36,y+6+22*i,523,22,navy if not i else pale if i==1 else '#F6F9FA')
    for x,v in zip([45,159,238,320,400,480],row):put(x,y+21+22*i,v,9.6,'Bold' if i==0 else 'Body','#FFFFFF' if i==0 else navy)
y=para(y+91,'La gigue est le maximum moins le minimum. La dérive correspond au temps écoulé diminué de 100 000 ms.')
if idle and load:
    idle_jitter=(max(idle)-min(idle))/1e6
    load_jitter=(max(load)-min(load))/1e6
    change='augmente' if load_jitter>idle_jitter else 'diminue' if load_jitter<idle_jitter else 'reste stable'
    jitter_values=[f'{value:.3f}'.replace('.',',') for value in (idle_jitter,load_jitter)]
    y=para(y+2,f'Sur ces deux essais, la gigue {change} en charge, de {jitter_values[0]} à {jitter_values[1]} ms.')
head(y+14,'D3–D4    Origine de la dérive et limites temporelles')
y=para(y+35,'À chaque attente relative s’ajoutent les écritures, les appels système et le délai de réordonnancement. Ces retards s’accumulent. Avec clock_nanosleep et TIMER_ABSTIME, on vise à chaque cycle l’échéance initiale augmentée de k × 500 ms. Le retard d’un cycle ne décale plus les échéances suivantes.')
y=para(y+6,'Sous QEMU, le réveil dépend de l’ordonnanceur Linux invité et de l’hyperviseur. Les blocages observés dans VirtualBox ont motivé le passage à WSL 2. Ces essais ne permettent pas de garantir une borne de pire cas.' if arm_timing else 'L’ordonnanceur et l’hyperviseur peuvent différer la reprise. VirtualBox a signalé des échecs de rattrapage d’horloge sous Mint. Ces essais ne permettent pas de garantir une borne de pire cas.')
y=para(y+6,'D5   L’essai facultatif sur GPIO17 nécessite une carte physique. Seule la simulation par fichier est prévue ici.')
print('last',y)
c.save()
