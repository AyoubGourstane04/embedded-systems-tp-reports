#!/usr/bin/env bash
set -euo pipefail
work=${1:?repertoire temporaire}
root=${2:?repertoire du TP}
cache=$HOME/.cache/tp2-debs
mkdir -p "$cache"
cd "$cache"
if ! compgen -G 'qemu-user_*.deb' >/dev/null || ! compgen -G 'libgcc-15-dev-armhf-cross_*.deb' >/dev/null; then
    apt-get download gcc-15-arm-linux-gnueabihf cpp-15-arm-linux-gnueabihf \
        binutils-arm-linux-gnueabihf libgcc-15-dev-armhf-cross qemu-user=1:10.2.1+ds-1ubuntu3
fi
tools=$work/tools
mkdir -p "$tools" "$work/alpine"
for package in ./*.deb; do dpkg-deb -x "$package" "$tools"; done
archive="$root/../TP1/alpine-armv6.tar.gz"
if [[ -f $root/alpine-armv6.tar.gz ]]; then archive="$root/alpine-armv6.tar.gz"; fi
printf '6bfdccee4d98224490a27953831f80c787285919b28cec310aa4da3a5a5e42d5  %s\n' "$archive" | sha256sum -c - >/dev/null
tar -xzf "$archive" -C "$work/alpine"
export PATH="$tools/usr/bin:$PATH"
export LD_LIBRARY_PATH="$tools/usr/lib/x86_64-linux-gnu"
cc=arm-linux-gnueabihf-gcc-15
lib=$work/alpine/usr/lib
runtime=$lib/gcc/armv6-alpine-linux-musleabihf/14.2.0
flags=(-march=armv6 -mfpu=vfp -mfloat-abi=hard -marm)
link() {
    local program=$1 source=$2
    shift 2
    "$cc" "${flags[@]}" -std=gnu11 -Wall -Wextra -Werror -O2 -pthread -fno-pie -nostdinc \
        -isystem "$work/alpine/usr/include" -isystem "$("$cc" -print-file-name=include)" \
        "$@" -c "$work/$source" -o "$work/arm/$program.o"
    "$cc" "${flags[@]}" -nostdlib -static -no-pie -pthread "$lib/crt1.o" "$lib/crti.o" "$work/arm/$program.o" \
        -Wl,--start-group "$lib/libc.a" "$runtime/libgcc.a" "$runtime/libgcc_eh.a" -Wl,--end-group \
        "$lib/crtn.o" -o "$work/arm/$program"
}
link compteur_simple compteur.c
link compteur_mutex compteur.c -DUSE_MUTEX
link compteur_atomic compteur.c -DUSE_ATOMIC
link chaleur chaleur.c
link chaleur_double chaleur.c -DDOUBLE_BARRIERE
ln -s "$tools/usr/bin/qemu-arm" "$work/arm/qemu-arm"
readelf -A "$work/arm/chaleur" | grep 'Tag_CPU_arch:'
"$work/arm/qemu-arm" --version | sed -n '1p'
