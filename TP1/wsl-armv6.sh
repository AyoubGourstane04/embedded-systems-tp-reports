#!/usr/bin/env bash
set -euo pipefail
share=$(cd "$(dirname "$0")" && pwd)
local_tools=$(mktemp -d)
cd "$local_tools"
apt-get download gcc-15-arm-linux-gnueabihf cpp-15-arm-linux-gnueabihf \
    binutils-arm-linux-gnueabihf qemu-user=1:10.2.1+ds-1ubuntu3
for package in ./*.deb; do
    dpkg-deb -x "$package" "$local_tools"
done
ln -s arm-linux-gnueabihf-gcc-15 "$local_tools/usr/bin/arm-linux-gnueabihf-gcc"
env PATH="$local_tools/usr/bin:$PATH" \
    LD_LIBRARY_PATH="$local_tools/usr/lib/x86_64-linux-gnu" \
    bash "$share/armv6.sh" "${1:---console}"
