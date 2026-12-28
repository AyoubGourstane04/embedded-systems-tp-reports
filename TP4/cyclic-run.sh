#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
out=$root/results
cpu=${TP4_CPU_AB:-4}
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
{
    uname -a
    zcat /proc/config.gz | grep -E 'CONFIG_(RT_GROUP_SCHED|PREEMPT_RT|PREEMPT_DYNAMIC)'
    printf 'rt_period_us='; cat /proc/sys/kernel/sched_rt_period_us
    printf 'rt_runtime_us='; cat /proc/sys/kernel/sched_rt_runtime_us
    printf 'controleurs apres nettoyage: '; cat /sys/fs/cgroup/cgroup.subtree_control
} | tee "$out/kernel.txt"
cd "$work"
apt-get download rt-tests libnuma1 >>"$out/cyclictest_setup.txt" 2>&1
for package in ./*.deb; do dpkg-deb -x "$package" "$work"; done
printf '=== cyclictest FIFO 80, CPU %s, 6000 x 10 ms ===\n' "$cpu"
env LD_LIBRARY_PATH="$work/usr/lib/x86_64-linux-gnu" timeout 85 \
    "$work/usr/bin/cyclictest" --policy=fifo -p 80 -i 10000 -l 6000 -m -q "-a$cpu" -t1 \
    2>&1 | tee "$out/cyclictest.txt"
