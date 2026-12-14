#!/bin/bash
set -e
cd "$(dirname "$0")"
B=${1:?usage: $0 <path to f4_run>}
LOG=results/f4_timing_log.txt
echo "start $(date -u +%FT%TZ) binary_sha=$(sha256sum $B | cut -d' ' -f1) load=$(cat /proc/loadavg)" > $LOG
K=0
for L in H L D; do
  T=300; [ $L = D ] && T=60
  out=$(./run_timing.sh $B instances_$L.txt "1 2 3" $T results/f4_timing_$L.tsv $K)
  K=${out#next_triple=}
  echo "$L done $(date -u +%FT%TZ) next_triple=$K" >> $LOG
done
echo "end $(date -u +%FT%TZ)" >> $LOG
