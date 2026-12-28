#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
out=$root/results
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -pthread "$root/src/latence.c" -o "$work/latence"
cpu=${TP4_CPU_AB:-4}
taskset -c "$cpu" true
exec > >(tee "$out/AB.log") 2>&1
printf 'Noyau: '; uname -sr
printf 'CPU de mesure: %s; 6000 reveils a 10 ms par essai\n' "$cpu"
printf 'sched_rt_period_us='; cat /proc/sys/kernel/sched_rt_period_us
printf 'sched_rt_runtime_us='; cat /proc/sys/kernel/sched_rt_runtime_us
if [[ $(cat /proc/sys/kernel/sched_rt_runtime_us) -le 0 ]]; then
    echo "Le budget RT doit etre actif pour cet essai."
    exit 1
fi
run() (
    local name=$1 policy=$2 charge=$3 memlock=$4
    local -a jobs=()
    local pid=''
    function stop_jobs() {
        for job in "${jobs[@]}"; do kill "$job" 2>/dev/null || true; done
        if [[ -n $pid ]]; then kill "$pid" 2>/dev/null || true; fi
    }
    trap stop_jobs EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    if [[ $charge == yes ]]; then
        taskset -c "$cpu" yes >/dev/null & jobs+=("$!")
        taskset -c "$cpu" yes >/dev/null & jobs+=("$!")
    fi
    echo "=== $name ==="
    taskset -c "$cpu" "$work/latence" 10000 "$policy" 80 "$out/$name.csv" "$memlock" >"$work/$name.log" 2>&1 &
    pid=$!
    sleep .35
    ps -o pid,psr,cls,rtprio,pri,ni,comm -p "$pid"
    chrt -p "$pid"
    wait "$pid"
    pid=''
    cat "$work/$name.log"
)
run other_idle other no lock
run other_load other yes lock
run fifo_idle fifo no lock
run fifo_load fifo yes lock
run fifo_load_nolock fifo yes nolock
printf 'AB termine\n'
