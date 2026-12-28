#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
out=$root/results
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
cp "$root"/src/* "$work/"
cd "$work"
exec > >(tee "$out/AB.log") 2>&1
echo '=== Systeme ==='
uname -sr
prlimit --memlock
cat /proc/sys/kernel/sched_rt_runtime_us
cat /sys/kernel/mm/transparent_hugepage/enabled
test "$(cat /proc/sys/kernel/sched_rt_runtime_us)" -gt 0
make -s fautes inversion_none inversion_inherit inversion_protect CFLAGS='-std=gnu11 -Wall -Wextra -Werror -O2 -pthread'
echo '=== A: 32 Mio; 3 repetitions; puis pile 64 Kio ==='
echo 'test,option,essai,phase,temps_ms,defauts_mineurs,defauts_majeurs' > "$out/fautes.csv"
for test in tampon pile; do
    args=()
    [[ $test == pile ]] && args=(pile)
    for lock in 0 1; do
        for repeat in 1 2 3; do
            ./fautes "$lock" "${args[@]}" > "$work/fautes.csv"
            sed "s/^/$test,$lock,$repeat,/" "$work/fautes.csv" >> "$out/fautes.csv"
            printf '%s option=%s essai=%s\n' "$test" "$lock" "$repeat"
            cat "$work/fautes.csv"
        done
    done
done
echo '=== B: inversion FIFO, priorites 10/20/30 ==='
cpu=${TP5_CPU_BH:-4}
cpu_m=${TP5_CPU_M:-5}
for mode in mono multi; do
    m=$cpu
    [[ $mode == multi ]] && m=$cpu_m
    for proto in none inherit protect; do
        echo "=== $mode / $proto ==="
        timeout 8 "./inversion_$proto" "$cpu" "$m" 30 "$out/inversion_${mode}_${proto}.csv"
    done
done
echo '=== controle plafond 20 < priorite H ==='
timeout 8 ./inversion_protect "$cpu" "$cpu" 20 "$out/inversion_plafond20.csv"
echo 'AB termine'
