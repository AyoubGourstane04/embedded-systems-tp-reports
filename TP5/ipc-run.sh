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
exec > >(tee "$out/C.log") 2>&1
make -s shm_prod shm_cons robuste CFLAGS='-std=gnu11 -Wall -Wextra -Werror -O2 -pthread'
cpu=${TP5_CPU_BH:-4}
echo "=== CPU $cpu: producteur FIFO 70, consommateur FIFO 60 ==="
run() (
    local mode=$1 load=$2 repeat=$3
    local key="${mode}_${load}_$repeat"
    local name="/tp5_$BASHPID"
    if [[ $mode == pipe ]]; then name="$work/$key.fifo"; fi
    local -a jobs=()
    cleanup() {
        for job in "${jobs[@]}"; do kill "$job" 2>/dev/null || true; done
        for job in "${jobs[@]}"; do wait "$job" 2>/dev/null || true; done
        if [[ $mode == shm ]]; then rm -f -- "/dev/shm/$name"; fi
        if [[ $mode == pipe ]]; then rm -f -- "$name"; fi
    }
    trap cleanup EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    if [[ $load == charge ]]; then
        taskset -c "$cpu" yes >/dev/null & jobs+=("$!")
        taskset -c "$cpu" yes >/dev/null & jobs+=("$!")
    fi
    echo "=== $key ==="
    taskset -c "$cpu" timeout -k 2 14 ./shm_prod "$mode" "$name" >"$work/prod.log" 2>&1 &
    local prod=$!
    jobs+=("$prod")
    for i in {1..100}; do
        if grep -q '^pret:' "$work/prod.log"; then break; fi
        sleep .01
    done
    if ! grep -q '^pret:' "$work/prod.log"; then cat "$work/prod.log"; exit 1; fi
    local rc=0 rp=0
    taskset -c "$cpu" timeout -k 2 14 ./shm_cons "$mode" "$name" "$out/$key.csv" || rc=$?
    wait "$prod" || rp=$?
    cat "$work/prod.log"
    test "$rc" -eq 0 && test "$rp" -eq 0
)
for i in 1 2 3; do
    for load in repos charge; do
        for mode in shm pipe; do
            run "$mode" "$load" "$i"
        done
    done
done
echo '=== Recuperation suite a la mort du detenteur ==='
timeout -k 1 5 ./robuste
echo 'C termine'
