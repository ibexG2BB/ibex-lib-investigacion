#!/bin/bash
# Overhead of the instrumentation: same instances, one run at a time (no parallel
# jobs, so the runs do not compete for the CPU), interleaving the three variants:
#   base   : unmodified IBEX
#   expoff : instrumented IBEX, log disabled (bisection_log == NULL)
#   expon  : instrumented IBEX, log written to a temporary file
# The time reported is the one measured by the Optimizer itself (field time=).
#
# usage: overhead.sh <bindir> <instances.txt> <repetitions> <out.tsv>
# Run it from experiments/lbhist; the instances are paths relative to the repo root.
set -u
BIN=$1; LIST=$2; REPS=$3; OUT=$4
ROOT=$(cd ../.. && pwd)
TMPLOG=$(mktemp -d)
: > "$OUT"
for rep in $(seq 1 "$REPS"); do
  while read -r f; do
    [ -z "$f" ] && continue
    for v in base expoff expon; do
      case $v in
        base)   cmd=("$BIN/lbhist_run_base" "$f" --seed 1) ;;
        expoff) cmd=("$BIN/lbhist_run_exp"  "$f" --seed 1) ;;
        expon)  cmd=("$BIN/lbhist_run_exp"  "$f" --seed 1 --log "$TMPLOG/log.csv") ;;
      esac
      line=$(cd "$ROOT" && "${cmd[@]}" | grep '^RESULT')
      printf "%s\tvariant=%s\trep=%s\n" "$line" "$v" "$rep" >> "$OUT"
      rm -f "$TMPLOG/log.csv"
    done
  done < "$LIST"
done
rmdir "$TMPLOG"
