#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
cache=${TP6_CACHE:-/var/tmp/tp6-ubuntu-7.0.0-14}
mkdir -p "$cache/debs/partial" "$cache/kernel" "$cache/qemu"
cd "$cache/kernel"
apt-get download linux-image-unsigned-7.0.0-14-generic=7.0.0-14.14 \
  linux-headers-7.0.0-14=7.0.0-14.14 linux-headers-7.0.0-14-generic=7.0.0-14.14 \
  busybox-static
version=1:10.2.1+ds-1ubuntu3
apt-get -y --no-install-recommends --download-only \
  -o "Dir::Cache::archives=$cache/debs/" \
  install "qemu-system-x86=$version" "qemu-system-common=$version" "qemu-system-data=$version" \
    "ubuntu-virt=$version" libasound2t64=1.2.15.3-1ubuntu1 libasound2-data=1.2.15.3-1ubuntu1 seabios
mkdir -p "$cache/package"
for pkg in "$cache"/kernel/*.deb; do dpkg-deb -x "$pkg" "$cache/package"; done
for pkg in "$cache"/debs/*.deb; do dpkg-deb -x "$pkg" "$cache/qemu"; done
printf 'Dispositif pret: %s\n' "$cache"
