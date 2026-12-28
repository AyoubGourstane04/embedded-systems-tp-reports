#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd)
out=${TP6_RESULT_DIR:-$root/results}
mkdir -p "$out"
cache=${TP6_CACHE:-/var/tmp/tp6-ubuntu-7.0.0-14}
pkg=$cache/package
qroot=$cache/qemu
release=7.0.0-14-generic
kdir=$pkg/usr/src/linux-headers-$release
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
cp "$root"/src/* "$work/"
export LD_LIBRARY_PATH="$qroot/usr/lib/x86_64-linux-gnu"
exec > >(tee "$out/build.log") 2>&1
printf '=== Compilation avec les en-tetes %s ===\n' "$release"
make -j2 -C "$work" KDIR="$kdir" CC=x86_64-linux-gnu-gcc \
  CFLAGS='-std=gnu11 -Wall -Wextra -Werror -O2' LDFLAGS=-static
printf '=== vermagic des modules ===\n'
modinfo -F vermagic "$work/hello.ko"
modinfo -F vermagic "$work/tpbuf.ko"
python3 "$root/guest/newc.py" "$pkg/usr/bin/busybox" "$root/guest/init" "$work" "$work/tp6-initramfs.gz" "$release"
echo '=== Demarrage du guest QEMU jetable ==='
qemu="$qroot/usr/bin/qemu-system-x86_64"
"$qemu" --version | sed -n '1p'
timeout --foreground -k 3 65 "$qemu" -machine pc,accel=kvm:tcg -cpu max -smp 2 -m 512 \
  -L "$qroot/usr/share/qemu" -bios "$qroot/usr/share/seabios/bios-256k.bin" \
  -nodefaults -display none -serial stdio -monitor none -nic none -no-reboot \
  -kernel "$pkg/boot/vmlinuz-$release" -initrd "$work/tp6-initramfs.gz" \
  -append 'console=ttyS0 rdinit=/init quiet loglevel=3 panic=10 tp6.disposable=1' </dev/null \
  | tee "$out/guest.log"
grep -q '^TP6_GUEST_OK' "$out/guest.log"
echo 'TP6 termine.'
