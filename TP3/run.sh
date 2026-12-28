#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C.UTF-8
root=$(cd "$(dirname "$0")" && pwd)
part=${1:?usage: bash run.sh A|B|C|D|D5}
case "$part" in A|B|C|D|D5) ;; *) exit 2;; esac
out=$root/results
mkdir -p "$out"
marker=
if [[ ${2:-} == --sequence ]]; then
    run_id=${3:?identifiant neuf et commun a la sequence}
    [[ $run_id =~ ^[A-Za-z0-9_-]+$ ]]
    marker=$out/$part.$run_id.done
    if [[ $part != A ]]; then
        case "$part" in B) prev=A;; C) prev=B;; D) prev=C;; D5) prev=D;; esac
        timeout 600 bash -c 'until [[ -f $1 ]]; do sleep .5; done' _ "$out/$prev.$run_id.done"
    fi
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp "$root"/src/* "$work/"
cd "$work"
exec > >(tee "$out/$part.log") 2>&1
make -s all
arm="$work/arm"
if [[ $part == A || $part == D ]]; then
    mkdir -p "$arm"
    bash "$root/build-arm.sh" "$work" "$root"
fi
python3 -u "$root/measure.py" "$part" "$out" "$arm"
if [[ -n $marker ]]; then touch "$marker"; fi
