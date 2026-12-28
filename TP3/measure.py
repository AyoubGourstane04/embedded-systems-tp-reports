"""Execute the four TP3 measurement groups and keep every sample in CSV."""
import csv
import os
from pathlib import Path
from statistics import median
import subprocess
import sys

PART, OUT_NAME, ARM_NAME = sys.argv[1:]
OUT = Path(OUT_NAME)
ARM = Path(ARM_NAME)
CPU = str(min(os.sched_getaffinity(0)))
MODES = ["simple", "mutex", "atomic"]

def invoke(program, *args, plat="pc", limit=45):
    if plat == "arm1176":
        command = ["taskset", "-c", CPU, str(ARM/"qemu-arm"), "-cpu", "arm1176", str(ARM/program)]
    elif plat == "pc_mono":
        command = ["taskset", "-c", CPU, "./"+program]
    else:
        command = ["./"+program]
    result = subprocess.run(command+list(map(str, args)), text=True, capture_output=True,
                            timeout=limit, check=True)
    return dict(token.split("=", 1) for token in result.stdout.split())

def write_csv(filename, rows):
    with (OUT / filename).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def med(rows, key):
    return median(float(r[key]) for r in rows)

def measure_a():
    rows = []
    print("A | 4 threads x 1 000 000 increments | 10 essais par mode")
    print(f"PC natif; QEMU ARM1176 epingle au CPU logique {CPU}")
    print("Plateforme  Variante       Obtenu min..max       Temps median (ms)")
    for plat in ("pc", "arm1176"):
        for mode in MODES:
            group = []
            for repeat in range(1, 11):
                values = invoke("compteur_"+mode, plat=plat)
                if mode != "simple":
                    assert values["obtenu"] == values["attendu"] == "4000000"
                group.append(dict(plateforme=plat, variante=mode, essai=repeat, **values))
            results = [int(r["obtenu"]) for r in group]
            print(f"{plat:<11} {mode:<10} {min(results):9} .. {max(results):<9} {med(group, 'temps_ms'):10.3f}")
            rows.extend(group)
    write_csv("compteur.csv", rows)

def guarded_failure(mode, limit):
    process = subprocess.Popen(["./prodcons", "1", mode], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True)
    try:
        stdout, stderr = process.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        paths = sorted(Path(f"/proc/{process.pid}/task").glob("*/wchan"))
        wait_channels = []
        for path in paths:
            try:
                wait_channels.append(path.read_text().strip())
            except OSError:
                continue
        process.kill()
        process.communicate()
        return dict(mode=mode, plafond_s=limit, status="timeout", attente=",".join(wait_channels),
                    sortie="")
    return dict(mode=mode, plafond_s=limit, status=f"code_{process.returncode}", attente="",
                sortie=(stdout+stderr).strip())

def measure_b():
    print("B | 2 producteurs, 2 consommateurs | 100 000 elements")
    rows = []
    for repeat in range(1, 21):
        values = invoke("prodcons", 8, "normal")
        assert values["resultat"] == "OK" and values["elements"] == "100000"
        assert values["somme"] == "2500050000"
        rows.append(dict(essai=repeat, **values))
    write_csv("prodcons_20.csv", rows)
    print("N=8: 20/20 resultats corrects; somme = 2 500 050 000")

    print("N=1 | variantes incorrectes avec delai de garde")
    failed = []
    for mode, limit, attempts in (("if", 3, 3), ("signal", 5, 3)):
        for _ in range(attempts):
            record = guarded_failure(mode, limit)
            failed.append(record)
            if record["status"] == "timeout":
                print(f"{mode}: delai {limit} s; attentes: {record['attente']}")
                break
            if "reveils_invalides=0 " not in record["sortie"]:
                print(f"{mode}: {record['status']} | {record['sortie']}")
                if mode == "if":
                    break
        else:
            print(f"{mode}: aucune defaillance visible en {attempts} essais")
    write_csv("prodcons_defauts.csv", failed)

    n_rows = []
    print("N        Temps median (ms)   Debit median (elements/s)")
    for n in (1, 2, 8, 64, 1024):
        group = [dict(essai=i, **invoke("prodcons", n, "normal")) for i in range(1, 4)]
        assert all(sample["resultat"] == "OK" for sample in group)
        print(f"{n:4d}         {med(group, 'temps_ms'):10.3f}     {med(group, 'debit'):14.0f}")
        n_rows.extend(group)
    write_csv("prodcons_debit.csv", n_rows)
    group = [dict(essai=i, **invoke("prodcons",1,"broadcast")) for i in range(1,4)]
    assert all(sample["resultat"] == "OK" for sample in group)
    write_csv("prodcons_broadcast.csv", group)
    print(f"N=1, broadcast: 3/3 corrects; mediane {med(group,'temps_ms'):.3f} ms")

def measure_c():
    print("C | 4 threads x 200 000 operations | 5 essais par cas")
    print("Plateforme   Lectures       Mutex (ms)         RW-lock (ms)")
    rows = []
    for plat in ("pc", "pc_mono"):
        for pct in (90, 50, 10):
            groups = []
            for mode in ("mutex", "rwlock"):
                group = [dict(plateforme=plat, variante=mode, essai=i,
                              **invoke("lecteurs_"+mode,pct,plat=plat)) for i in range(1,6)]
                assert all(r["ecritures"] == r["table"] for r in group)
                groups.append(group)
                rows.extend(group)
            print(f"{plat:<12} {pct:>5}% {med(groups[0],'temps_ms'):16.3f} {med(groups[1],'temps_ms'):20.3f}")
    write_csv("lecteurs.csv", rows)

def measure_d():
    print(f"D | 200 iterations | ARM1176 limite au CPU logique {CPU}")
    print("Plateforme    N          p  Barrieres     mediane_ms")
    rows = []
    cases = [
        ("pc",65536,1,range(1,4)), ("arm1176",65536,1,range(1,4)),
        ("pc",65536,2,range(1,4)), ("arm1176",65536,2,range(1,3)),
        ("pc",4194304,1,range(1,4))
    ]
    for plat,n,barriers,reps in cases:
        program = "chaleur" if barriers == 1 else "chaleur_double"
        for p in (1,2,4,8):
            group = [dict(plateforme=plat, barrieres=barriers, essai=i,
                          **invoke(program,p,n,plat=plat)) for i in reps]
            assert all(r["somme"] == group[0]["somme"] for r in group)
            rows.extend(group)
            print(f"{plat:<11} {n:9} {p:4} {barriers:9} {med(group,'temps_ms'):14.3f}")
    sums = {r["somme"] for r in rows}
    assert len(sums) == 1, sums
    for n in ("65536", "4194304"):
        digests = {r["empreinte"] for r in rows if r["N"] == n}
        assert len(digests)==1, (n,digests)
        print(f"N={n}: somme={next(iter(sums))}; empreinte={next(iter(digests))}")
    write_csv("chaleur.csv", rows)

def check_large():
    print("D5 | N=2^22, PC natif | 1 echauffement par cas, puis 5 tours alternes")
    sizes = (1, 2, 4, 8)
    for p in sizes:
        invoke("chaleur", p, 4194304)
    rows = []
    for i in range(5):
        for p in sizes[i%4:]+sizes[:i%4]:
            rows.append(dict(plateforme="pc", barrieres=1, essai=i+1,
                             **invoke("chaleur", p, 4194304)))
    assert len({r["empreinte"] for r in rows}) == 1
    write_csv("chaleur_grand_controle.csv", rows)
    print("Threads   Mediane (ms)   Min (ms)   Max (ms)")
    for p in sizes:
        group = [float(r["temps_ms"]) for r in rows if int(r["threads"]) == p]
        print(f"{p:7} {median(group):14.3f} {min(group):10.3f} {max(group):10.3f}")

{"A":measure_a,"B":measure_b,"C":measure_c,"D":measure_d,"D5":check_large}[PART]()
