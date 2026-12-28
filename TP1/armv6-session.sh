#!/usr/bin/env bash
set -euo pipefail
r=$TP1_ARM_SHARE/results
shots=$TP1_ARM_SHARE/screenshots
exec > >(tee "$r/armv6-session.log") 2>&1
trap 'echo "ARMv6 experiment interrupted at line $LINENO"; sleep 5' ERR
capture() {
    if [[ -n ${WINDOWID:-} ]]; then
        sleep .6
        import -window "$WINDOWID" "$shots/$1.png" || echo "Capture failed: $1"
    fi
}
{
    uname -srmo
    echo '$ readelf -A hello | grep Tag_CPU_arch'
    readelf -A hello | grep Tag_CPU_arch
    echo '$ qemu-arm -cpu arm1176 ./hello'
    qemu-arm -cpu arm1176 ./hello
} | tee "$r/armv6.txt"
capture B_arm1176
echo 'QEMU ARM1176 | CLOCK_MONOTONIC | 200 x 500 ms per test'
echo '$ qemu-arm -cpu arm1176 ./blink led idle.csv'
qemu-arm -cpu arm1176 ./blink led idle.csv | tee "$r/armv6-idle.txt"
cp idle.csv "$r/armv6-idle.csv"
echo '$ yes >/dev/null &  # twice'
yes >/dev/null & p1=$!
yes >/dev/null & p2=$!
trap 'kill "$p1" "$p2" 2>/dev/null || true' EXIT
echo '$ qemu-arm -cpu arm1176 ./blink led load.csv'
qemu-arm -cpu arm1176 ./blink led load.csv | tee "$r/armv6-load.txt"
kill "$p1" "$p2" 2>/dev/null || true
trap - EXIT
cp load.csv "$r/armv6-load.csv"
capture D_arm1176
touch complete
echo 'ARM1176 timing complete'
sleep 2
