#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
share=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
cd "$work"
r=$share/results
exec > >(tee "$r/wsl-timing.log") 2>&1
uname -srmo
echo '$ gcc -Wall -Wextra -O2 blink.c -o blink'
gcc -Wall -Wextra -O2 "$share/src/blink.c" -o blink
echo '200 x 500 ms | CLOCK_MONOTONIC | WSL 2'
echo '$ ./blink led idle.csv'
./blink led idle.csv | tee "$r/wsl-idle.txt"
cp idle.csv "$r/wsl-idle.csv"
echo '$ yes >/dev/null &  # twice'
yes >/dev/null & p1=$!
yes >/dev/null & p2=$!
trap 'kill "$p1" "$p2" 2>/dev/null || true' EXIT
echo '$ ./blink led load.csv'
./blink led load.csv | tee "$r/wsl-load.txt"
kill "$p1" "$p2" 2>/dev/null || true
trap - EXIT
cp load.csv "$r/wsl-load.csv"
echo 'TP1 timing complete'
rm -f blink led idle.csv load.csv
cd /
rmdir "$work"
