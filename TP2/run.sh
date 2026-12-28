#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C.UTF-8
root=$(cd "$(dirname "$0")" && pwd)
r=$root/results
mkdir -p "$r"
part=${1:?section A1, A2, A3, B, C, D1 ou D2}
case "$part" in A1|A2|A3|B|C|D1|D2) ;; *) exit 2;; esac
work=$(mktemp -d)
declare -a children=()
marker=
if [[ $part == A1 || $part == A2 ]]; then
    run_id=${2:?identifiant commun aux deux terminaux}
    [[ $run_id =~ ^[A-Za-z0-9_-]+$ ]]
    marker="$r/.kill-target-$run_id"
fi
cleanup() {
    for pid in "${children[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then kill -TERM "$pid" 2>/dev/null || true; fi
    done
    if [[ $part == A1 && -n $marker ]]; then rm -f -- "$marker"; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
ulimit -c 0
exec > >(tee "$r/$part.log") 2>&1

if [[ $part == A2 ]]; then
    for i in {1..200}; do [[ -s $marker ]] && break; sleep .05; done
    read -r parent target binary < "$marker"
    [[ $(ps -o ppid= -p "$target" | tr -d ' ') == "$parent" ]]
    [[ $(readlink "/proc/$target/exe") == "$binary" && $(readlink "/proc/$parent/exe") == "$binary" ]]
    echo "$ kill -9 $target"
    kill -9 "$target"
    exit 0
fi

cp "$root"/src/* "$work/"
cd "$work"
make -s all

case "$part" in
A1)
    echo '$ ./fils 3 normal'
    ./fils 3 normal
    echo '$ ./fils 6 normal   # le deuxième terminal envoie SIGKILL'
    ./fils 6 normal > kill.log & parent=$!
    children+=("$parent")
    target=
    for i in {1..100}; do
        target=$(awk '/^cree i=5 / { sub(/^PID=/, "", $3); print $3 }' kill.log)
        [[ -n $target ]] && break
        sleep .05
    done
    [[ -n $target ]]
    printf '%s %s %s\n' "$parent" "$target" "$work/fils" > "$work/target"
    mv -- "$work/target" "$marker"
    wait "$parent"
    children=()
    sed -n '/^pere /p; /^wait /p' kill.log
    cp kill.log "$r/kill.log"
    ;;
A3)
    echo '$ ./fils 2 zombie &'
    ./fils 2 zombie > zombie.log & parent=$!
    children+=("$parent")
    sleep 1.5
    echo "$ ps -o pid,ppid,stat,cmd --ppid $parent"
    ps -o pid,ppid,stat,cmd --ppid "$parent"
    echo '$ ./fils 2 orphelin &'
    ./fils 2 orphelin > orphan.log & orphan_parent=$!
    children+=("$orphan_parent")
    for i in {1..30}; do
        mapfile -t ids < <(awk '/^cree / { sub(/^PID=/, "", $3); print $3 }' orphan.log)
        [[ ${#ids[@]} == 2 ]] && break
        sleep .02
    done
    [[ ${#ids[@]} == 2 ]]
    grep '^fils ' orphan.log || true
    wait "$orphan_parent"
    children=("$parent")
    echo "$ ps -o pid,ppid,stat,cmd -p ${ids[0]},${ids[1]}"
    ps -o pid,ppid,stat,cmd -p "${ids[0]},${ids[1]}" | tee new-parent.log
    adopter=$(awk 'NR==2 {print $2}' new-parent.log)
    ps -o pid,comm,args -p "$adopter" | cut -c1-100
    echo '$ ./lance   # sortie de ls -l /etc enregistrée'
    ./lance > "$r/lance.txt"
    tail -1 "$r/lance.txt"
    wait "$parent"
    children=()
    grep '^wait ' zombie.log
    cp zombie.log orphan.log "$r/"
    ;;
B)
    echo '$ ./tubes'
    ./tubes
    echo '$ ./tubes duplex'
    ./tubes duplex
    echo '$ ./sigpipe'
    status=0
    ./sigpipe || status=$?
    echo "$ echo \$? -> $status"
    [[ $status == 141 ]]
    echo '$ ./sigpipe ignore'
    ./sigpipe ignore
    echo '$ ./compte'
    ./compte
    ;;
C)
    echo '$ ./signaux int   # trois Ctrl-C via un pseudo-terminal'
    python3 "$root/ctrl_c.py"
    echo '$ ./signaux tic'
    ./signaux tic
    echo '$ ./signaux chld &'
    ./signaux chld > reaped.log & parent=$!
    children+=("$parent")
    for i in {1..100}; do [[ -s reaped.log ]] && break; sleep .03; done
    [[ -s reaped.log ]]
    cat reaped.log
    echo "$ ps -o pid,ppid,stat,cmd --ppid $parent"
    status=0
    ps -o pid,ppid,stat,cmd --ppid "$parent" || status=$?
    [[ $status == 1 ]]
    wait "$parent"
    children=()
    echo '$ ./signaux stop &'
    ./signaux stop 2> stop.log & worker=$!
    children+=("$worker")
    for i in {1..80}; do [[ -s stop.log ]] && break; sleep .025; done
    grep -F 'sigaction(SIGSTOP)' stop.log
    echo "$ kill -STOP $worker"
    kill -STOP "$worker"
    state=''
    for i in {1..20}; do
        state=$(ps -o stat= -p "$worker")
        [[ $state == T* ]] && break
        sleep .05
    done
    [[ $state == T* ]]
    ps -o pid,stat,comm -p "$worker"
    echo "$ kill -CONT $worker"
    kill -CONT "$worker"
    sleep .2
    ps -o pid,stat,comm -p "$worker"
    kill -TERM "$worker"
    wait "$worker" || true
    children=()
    ;;
D1)
    socket=/tmp/tp2.sock
    [[ ! -e $socket && ! -L $socket ]]
    echo '$ ./serveur_unix &'
    ./serveur_unix & server=$!
    children+=("$server")
    for i in {1..100}; do [[ -S $socket ]] && break; sleep .02; done
    echo '$ ./client_unix "Bonjour socket"'
    [[ $(./client_unix 'Bonjour socket' | tee client.log) == 'BONJOUR SOCKET' ]]
    cat client.log
    echo "\$ printf 'deuxieme ligne\\nligne suivante\\n' | nc -N -U /tmp/tp2.sock"
    printf 'deuxieme ligne\nligne suivante\n' | timeout 5 nc -N -U "$socket" | tee nc.log
    diff -u <(printf 'DEUXIEME LIGNE\nLIGNE SUIVANTE\n') nc.log
    kill -TERM "$server"
    wait "$server"
    children=()
    [[ ! -e $socket ]]
    echo 'Socket nettoye apres SIGTERM.'
    ;;
D2)
    envdir=$(bash "$root/prepare-arm.sh" "$work/toolchain")
    export PATH="$envdir/usr/bin:$PATH"
    export LD_LIBRARY_PATH="$envdir/usr/lib/x86_64-linux-gnu"
    cc=arm-linux-gnueabihf-gcc
    lib=$envdir/alpine/usr/lib
    runtime=$lib/gcc/armv6-alpine-linux-musleabihf/14.2.0
    flags=(-march=armv6 -mfpu=vfp -mfloat-abi=hard -marm)
    "$cc" "${flags[@]}" -std=gnu11 -Wall -Wextra -g -fno-pie -nostdinc \
        -isystem "$envdir/alpine/usr/include" -isystem "$("$cc" -print-file-name=include)" \
        -c pingpong.c -o pingpong-arm.o
    "$cc" "${flags[@]}" -nostdlib -static -no-pie "$lib/crt1.o" "$lib/crti.o" pingpong-arm.o \
        -Wl,--start-group "$lib/libc.a" "$runtime/libgcc.a" "$runtime/libgcc_eh.a" -Wl,--end-group \
        "$lib/crtn.o" -o pingpong-arm
    readelf -A pingpong-arm | awk '/Tag_CPU_arch:/'
    echo '3 series de 100000 allers-retours par mecanisme et configuration'
    read -r cpu0 cpu1 < <(python3 -c 'import os; print(*sorted(os.sched_getaffinity(0))[:2])')
    printf 'Cas taskset: CPU %s seul, puis pere %s et fils %s\n' "$cpu0" "$cpu0" "$cpu1"
    echo 'configuration,repetition,pipes_us,socketpair_us' > "$r/performances.csv"
    for config in pc arm1176 meme_cpu cpu_distincts; do
        case "$config" in
          pc) cmd=(./pingpong);;
          arm1176) cmd=(qemu-arm -cpu arm1176 ./pingpong-arm);;
          meme_cpu) cmd=(taskset -c "$cpu0" ./pingpong);;
          cpu_distincts) cmd=(./pingpong "$cpu0" "$cpu1");;
        esac
        for repeat in 1 2 3; do
            timeout 30 "${cmd[@]}" > sample.log
            awk -v cfg="$config" -v i="$repeat" '
                /^pipes:/ { p=$2 }
                /^socketpair:/ { s=$2 }
                END { if (p=="" || s=="") exit 1; print cfg "," i "," p "," s }
            ' sample.log >> "$r/performances.csv"
        done
    done
    python3 - "$r/performances.csv" <<'PY'
import csv
import statistics
import sys
rows = list(csv.DictReader(open(sys.argv[1])))
print(f"{'Configuration':<20} {'Pipes (us)':>12} {'Socketpair (us)':>16}")
for key in dict.fromkeys(row["configuration"] for row in rows):
    subset = [row for row in rows if row["configuration"] == key]
    med = [statistics.median(float(row[field]) for row in subset) for field in ("pipes_us", "socketpair_us")]
    print(f"{key:<20} {med[0]:12.3f} {med[1]:16.3f}")
PY
    ;;
esac
