#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
out=$root/results
work=$(mktemp -d)
child=''
cleanup() {
    if [[ -n $child ]]; then kill "$child" 2>/dev/null || true; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -pthread "$root/src/rm.c" -o "$work/rm"
if [[ ${TP4_WAIT_AB:-0} == 1 ]]; then
    timeout 450 bash -c 'until grep -q "^AB termine$" "$1"; do sleep 1; done' _ "$out/AB.log"
fi
exec > >(tee "$out/C.log") 2>&1
cpu=${TP4_CPU_RM:-4}
for mode in A B inverse; do
    echo "=== $mode: ./rm $mode $cpu 30 ==="
    "$work/rm" "$mode" "$cpu" 30 "$out/rm_$mode.csv" >"$work/$mode.log" 2>&1 &
    child=$!
    sleep .25
    ps -L -o tid,psr,cls,rtprio,comm -p "$child"
    wait "$child"
    child=''
    cat "$work/$mode.log"
done
echo 'C termine'
