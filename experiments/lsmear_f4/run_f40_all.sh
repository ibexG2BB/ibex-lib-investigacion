#!/bin/bash
set -e
cd "$(dirname "$0")"
B=${1:?usage: $0 <path to f4_run>}
date -u +%FT%TZ > results/f40_runs_log.txt
./run_f4.sh $B instances_A.txt "1 2 3" 300 results/identity_off_A.tsv 4
echo "I1 done $(date -u +%FT%TZ)" >> results/f40_runs_log.txt
for arm in v1 v2 v2n; do
  case $arm in v1) X="";; v2) X="--v2";; v2n) X="--v2n";; esac
  for L in H L D; do
    T=300; [ $L = D ] && T=60
    EXTRA="$X" E1DIR=data/$arm/e1 DUALDIR=data/$arm/dual ./run_f4.sh $B instances_$L.txt "1 2 3" $T results/logged_${arm}_$L.tsv 4
  done
  echo "$arm done $(date -u +%FT%TZ)" >> results/f40_runs_log.txt
done
