#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
out=$root/results
work=$(mktemp -d)
controller=/sys/fs/cgroup
partition=''
changed=0
children=()
cleanup() {
    for pid in "${children[@]}"; do kill "$pid" 2>/dev/null || true; done
    for pid in "${children[@]}"; do wait "$pid" 2>/dev/null || true; done
    if [[ -n $partition ]]; then
        if rmdir "$partition"; then echo "Partition temporaire supprimee."; fi
    fi
    if ((changed)); then
        if printf '%s\n' -cpuset > "$controller/cgroup.subtree_control"; then
            echo "Controleurs de la racine retablis."
        fi
    fi
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for binary in deadline spin; do
    gcc -std=gnu11 -Wall -Wextra -Werror -O2 -pthread "$root/src/$binary.c" -o "$work/$binary"
done
if [[ ${TP4_WAIT_C:-0} == 1 ]]; then
    timeout 600 bash -c 'until grep -qs "^C termine$" "$1"; do sleep 1; done' _ "$out/C.log"
fi
exec > >(tee "$out/D.log") 2>&1
ab_cpu=${TP4_CPU_AB:-4}
test "$(cat /proc/sys/kernel/sched_rt_runtime_us)" -gt 0

echo "=== FIFO 50 avec boucle bornee a 4 s, CPU $ab_cpu ==="
taskset -c "$ab_cpu" chrt -f 50 "$work/spin" > "$work/spin.log" 2>&1 &
spin=$!
children+=("$spin")
top -b -d 1 -n 4 -p "$spin" > "$out/top_fifo.txt"
wait "$spin"
children=()
grep -E "^(top -|[[:space:]]*$spin[[:space:]])" "$out/top_fifo.txt"
cat "$work/spin.log"
echo "=== DEADLINE: 2/8/10 ms, travail 75 % et 150 % ==="
timeout 45 "$work/deadline" 2000 8000 10000 75 "$out/deadline_75.csv"
timeout 45 "$work/deadline" 2000 8000 10000 150 "$out/deadline_150.csv"

echo '=== Parametres invalides ==='
status=0
"$work/deadline" 9000 8000 10000 75 hold || status=$?
test "$status" -eq 22
status=0
"$work/deadline" 2000 11000 10000 75 hold || status=$?
test "$status" -eq 22

echo '=== Admission dans un domaine a un seul CPU ==='
ad_cpu=${TP4_CPU_DL:-11}
[[ $ad_cpu =~ ^[0-9]+$ ]]
taskset -c "$ad_cpu" true
if ! grep -qw cpuset "$controller/cgroup.subtree_control"; then
    printf '%s\n' +cpuset > "$controller/cgroup.subtree_control"
    changed=1
fi
candidate="$controller/tp4-admission-$BASHPID"
mkdir "$candidate"
partition=$candidate
printf '%s\n' "$ad_cpu" > "$partition/cpuset.cpus"
printf '%s\n' root > "$partition/cpuset.cpus.partition"
printf 'partition='; cat "$partition/cpuset.cpus.partition"
printf 'cpu effectif='; cat "$partition/cpuset.cpus.effective"
test "$(cat "$partition/cpuset.cpus.partition")" = root
test "$(cat "$partition/cpuset.cpus.effective")" = "$ad_cpu"
admit() (
    printf '%s\n' "$BASHPID" > "$partition/cgroup.procs"
    exec "$work/deadline" "$1" 10000 10000 75 hold
)
for runtime in 4000 3500; do
    admit "$runtime" > "$work/admit-$runtime.log" 2>&1 &
    children+=("$!")
    for i in {1..50}; do
        grep -q '^admis ' "$work/admit-$runtime.log" && break
        sleep .02
    done
    cat "$work/admit-$runtime.log"
    grep -q '^admis ' "$work/admit-$runtime.log"
done
status=0
admit 3000 || status=$?
echo "Retour de la troisieme reservation: $status"
test "$status" -eq 16
for pid in "${children[@]}"; do wait "$pid"; done
children=()
rmdir "$partition"
partition=''
if ((changed)); then
    printf '%s\n' -cpuset > "$controller/cgroup.subtree_control"
    changed=0
fi
echo 'Partition temporaire retiree; controleurs retablis.'

echo '=== cyclictest facultatif ==='
if ! bash "$root/cyclic-run.sh"; then
    echo 'cyclictest a echoue; consulter cyclictest_setup.txt et cyclictest.txt.'
fi
echo 'D termine'
