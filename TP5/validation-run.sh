#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp "$root"/src/* "$work/"
cd "$work"
exec > >(tee "$root/results/verification.log") 2>&1
make -s all CFLAGS='-std=gnu11 -Wall -Wextra -Werror -O2 -pthread'
echo '$ ./fautes 0   (phase, ms, mineurs, majeurs)'
./fautes 0
echo '$ ./fautes 1   (phase, ms, mineurs, majeurs)'
./fautes 1
echo '$ ./robuste'
./robuste
