#!/usr/bin/env bash
set -euo pipefail
share=$(cd "$(dirname "$0")" && pwd)
if [[ $EUID == 0 ]]; then echo "Run as your Mint user, without sudo."; exit 1; fi
if [[ ! -w $share/results ]]; then echo "Shared folder needs write access"; exit 1; fi
packages=(build-essential gcc-arm-linux-gnueabihf libc6-dev-armhf-cross qemu-user gdb-multiarch file xterm imagemagick)
missing=()
for p in "${packages[@]}"; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'install ok installed' || missing+=("$p")
done
if ((${#missing[@]})); then
    sudo apt-get update
    sudo apt-get install -y "${missing[@]}"
fi
work=$(mktemp -d "$HOME/tp1.XXXXXXXX")
cp "$share"/src/* "$work/"
cd "$work"
chmod +x info.sh
echo "Working directory: $work"
export TP1_SHARE="$share"
xterm -fa Monospace -fs 10 -geometry 88x26 -bg '#111827' -fg '#f1f5f9' -T 'TP1 | Mint + QEMU' -e bash "$share/session.sh"
if [[ -f complete ]]; then
    echo "Done. Results in $share/results"
else
    echo "Run interrupted. Check $share/results/session.log"
    exit 1
fi
