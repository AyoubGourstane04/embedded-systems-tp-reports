#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
cache=$HOME/.cache/tp2-debs
mkdir -p "$cache"
cd "$cache"
if ! compgen -G 'qemu-user_*.deb' >/dev/null; then
    apt-get download gcc-15-arm-linux-gnueabihf cpp-15-arm-linux-gnueabihf \
        binutils-arm-linux-gnueabihf qemu-user=1:10.2.1+ds-1ubuntu3 >&2
fi
tools=${1:?dossier temporaire pour la chaine ARM}
mkdir -p "$tools"
for package in ./*.deb; do dpkg-deb -x "$package" "$tools"; done
ln -s arm-linux-gnueabihf-gcc-15 "$tools/usr/bin/arm-linux-gnueabihf-gcc"
mkdir -p "$tools/alpine"
archive="$root/../TP1/alpine-armv6.tar.gz"
if [[ -f $root/alpine-armv6.tar.gz ]]; then archive="$root/alpine-armv6.tar.gz"; fi
printf '6bfdccee4d98224490a27953831f80c787285919b28cec310aa4da3a5a5e42d5  %s\n' "$archive" | sha256sum -c - >&2
tar -xzf "$archive" -C "$tools/alpine"
printf '%s\n' "$tools"
