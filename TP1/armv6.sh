#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
share=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d "$HOME/tp1-armv6.XXXXXXXX")
cd "$work"

# The archive contains headers, crt objects, musl's libc.a and static libgcc
# from Alpine v3.22's armhf packages. It does not change the VM's system libc.
archive="$share/alpine-armv6.tar.gz"
printf '6bfdccee4d98224490a27953831f80c787285919b28cec310aa4da3a5a5e42d5  %s\n' "$archive" | sha256sum -c -
tar -xzf "$archive"
cc=arm-linux-gnueabihf-gcc
flags=(-march=armv6 -mfpu=vfp -mfloat-abi=hard -marm)
lib="$work/usr/lib"
gcc_lib="$lib/gcc/armv6-alpine-linux-musleabihf/14.2.0"
programs=(hello blink)
if [[ ${1:-} == --hello-only ]]; then programs=(hello); fi
for program in "${programs[@]}"; do
    "$cc" "${flags[@]}" -Wall -Wextra -O2 -fno-pie -nostdinc \
        -isystem "$work/usr/include" -isystem "$("$cc" -print-file-name=include)" \
        -c "$share/src/$program.c" -o "$program.o"
    "$cc" "${flags[@]}" -nostdlib -static -no-pie \
        "$lib/crt1.o" "$lib/crti.o" "$program.o" \
        -Wl,--start-group "$lib/libc.a" "$gcc_lib/libgcc.a" "$gcc_lib/libgcc_eh.a" -Wl,--end-group \
        "$lib/crtn.o" -o "$program"
done
if [[ ${1:-} == --hello-only ]]; then
    {
        uname -srmo
        echo '$ readelf -A hello | grep Tag_CPU_arch'
        readelf -A hello | grep Tag_CPU_arch
        echo '$ qemu-arm -cpu arm1176 ./hello'
        qemu-arm -cpu arm1176 ./hello
    } | tee "$share/results/armv6.txt"
    exit
fi
export TP1_ARM_SHARE="$share"
if [[ ${1:-} == --console ]]; then
    bash "$share/armv6-session.sh"
    exit
fi
xterm -fa Monospace -fs 10 -geometry 88x26 -bg '#111827' -fg '#f1f5f9' -T 'TP1 | ARM1176' \
    -e bash "$share/armv6-session.sh"
test -f complete
