#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
r=$TP1_SHARE/results
shots=$TP1_SHARE/screenshots
exec > >(tee "$r/session.log") 2>&1
trap 'echo "Error at line $LINENO"; sleep 5' ERR
ulimit -c 0
capture() {
    sleep 0.6
    import -window "$WINDOWID" "$shots/$1.png" || echo "Capture failed: $1"
}
clear
echo '$ uname -a; uname -v; cat /proc/version; free -m'
{ uname -a; uname -v; cat /proc/version; free -m
  grep -m1 'model name' /proc/cpuinfo
  grep -c '^processor' /proc/cpuinfo
  cat /etc/os-release | head -n 3
} | tee "$r/system.txt"
echo '$ chmod +x info.sh && ./info.sh'
./info.sh | tee "$r/info.txt"
capture A_system
clear
{
echo '$ grep "^processor" /proc/cpuinfo | wc -l'
grep '^processor' /proc/cpuinfo | wc -l
echo '$ ps aux --sort=-%mem | head -6'
ps aux --sort=-%mem | sed -n '1,6p' | cut -c1-86
echo '$ ps -u "$(id -un)" --no-headers | wc -l'
ps -u "$(id -un)" --no-headers | wc -l
} | tee "$r/processes.txt"
capture A_process
make all
arm-linux-gnueabihf-gcc -Wall -Wextra -O2 hello.c -o hello_default
clear
{
echo '$ file hello_x86 hello_arm'
file hello_x86 hello_arm
for f in hello_arm hello_default; do
    echo "$ readelf -A $f | grep Tag_CPU_arch"
    readelf -A "$f" | grep Tag_CPU_arch
done
arm-linux-gnueabihf-gcc -march=armv6 -mfpu=vfp -mfloat-abi=hard -marm -c hello.c -o hello_v6.o
echo '$ readelf -A hello_v6.o | grep Tag_CPU_arch'
readelf -A hello_v6.o | grep Tag_CPU_arch
echo '$ ./hello_x86'
./hello_x86
echo '$ qemu-arm -L /usr/arm-linux-gnueabihf ./hello_arm'
qemu-arm -L /usr/arm-linux-gnueabihf ./hello_arm
for f in hello_arm hello_default; do
    echo "$ qemu-arm -cpu arm1176 -L /usr/arm-linux-gnueabihf ./$f"
    qemu-arm -cpu arm1176 -L /usr/arm-linux-gnueabihf "./$f" || echo "exit $?"
done
} | tee "$r/arch.txt"
capture B_arch
# The QEMU user-mode GDB stub uses a local socket on recent releases.
debug_arm() {
    local exe=$1
    shift
    local sock="$PWD/$exe.sock"
    local endpoint=$sock
    if ! qemu-arm -help | grep -Ei '^ *-g .*endpoint|^ *-g .*socket' >/dev/null; then
        if [[ ${ISOLATED:-0} != 1 ]] && ! ip route show default | grep '^default via 10\.0\.2\.2 ' >/dev/null; then
            unshare -Urn bash -c 'ip link set lo up && ISOLATED=1 debug_arm "$@"' _ "$exe" "$@" ||
                echo "Network isolation unavailable. GDB skipped."
            return
        fi
        endpoint=2345
        sock=127.0.0.1:2345
    fi
    qemu-arm -L /usr/arm-linux-gnueabihf -g "$endpoint" "./$exe" > "$r/$exe.out" 2>&1 &
    local pid=$!
    sleep .4
    if kill -0 "$pid" 2>/dev/null; then
        timeout 40 gdb-multiarch -q -nx -batch "$exe" -ex 'set pagination off' \
          -ex 'set sysroot /usr/arm-linux-gnueabihf' -ex "target remote $sock" "$@" || echo "Check GDB output"
        kill "$pid" 2>/dev/null || true
    fi
    wait "$pid" || true
    cat "$r/$exe.out"
}
export r
export -f debug_arm
clear
echo 'GDB / QEMU ARM   |   continue, bt, frame 0, print t, info locals'
debug_arm bug_arm -ex continue -ex bt -ex 'frame 0' -ex 'print t' -ex 'info locals' |& tee "$r/crash.txt"
capture C_crash
clear
echo 'GDB / QEMU ARM   |   break somme, next, watch s, continue'
args=(-ex 'break somme' -ex continue -ex next -ex 'set can-use-hw-watchpoints 0' -ex 'watch s')
for i in {1..9}; do args+=(-ex continue); done
debug_arm bug_fixed_arm "${args[@]}" |& tee "$r/watch.txt"
capture C_watch
clear
echo 'Mint x86_64 | CLOCK_MONOTONIC | 200 x 500 ms per test'
echo '$ ./blink led idle.csv   (about 100 s)'
./blink led idle.csv | tee "$r/idle.txt"
cp idle.csv "$r/"
echo '$ yes >/dev/null &  # twice'
yes >/dev/null & p1=$!
yes >/dev/null & p2=$!
trap 'kill "$p1" "$p2" 2>/dev/null || true' EXIT
echo '$ ./blink led load.csv   (about 100 s)'
./blink led load.csv | tee "$r/load.txt"
kill "$p1" "$p2" 2>/dev/null || true
trap - EXIT
cp load.csv "$r/"
capture D_timing
touch complete
echo 'TP1 complete'
sleep 2
