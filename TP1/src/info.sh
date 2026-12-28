#!/bin/sh
echo "=== $(date) ==="
echo "Machine : $(hostname)"
echo "Noyau : $(uname -r)"
echo "Coeurs logiques : $(grep -c '^processor' /proc/cpuinfo)"
echo "Memoire libre (Mio) : $(LC_ALL=C free -m | awk '/^Mem:/ {print $4}')"
echo "Charge moyenne : $(cut -d' ' -f1-3 /proc/loadavg)"
echo "Processus : $(ps -e --no-headers | wc -l)"
for i in 1 2 3 4 5; do
    echo "Iteration $i, charge : $(cut -d' ' -f1 /proc/loadavg)"
    sleep 1
done
