#!/usr/bin/env bash
# F2b timing runs: ONE run at a time (sequential), interleaved base / C1 pairs.
#
# usage: run_timing.sh <f2_run_c1> <instances.txt> "<seeds>" <timeout> <out.tsv> [pair_offset]
#   For each (instance, seed) a pair of runs of the SAME binary: base (no --c1) and C1 (--c1).
#   Pair p (counted from pair_offset) runs base first if p is even, C1 first if p is odd.
#   Each RESULT line gets: pair=<p> order=<0|1> load1=<1-min load average before the run>.
#   A run without RESULT line (crash / external safety kill at 3*T+60 s) gets status=CRASH.
# Do not run anything else on the machine meanwhile.
set -euo pipefail
RUNNER=$(readlink -f "$1"); LIST=$(readlink -f "$2"); SEEDS="$3"; TIMEOUT="$4"
OUT=$(readlink -f "$5"); P="${6:-0}"
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
SAFETY=$(awk "BEGIN{print int($TIMEOUT*3+60)}")
cd "$ROOT"
one() { # file seed c1flag pair order
  local load out
  load=$(cut -d' ' -f1 /proc/loadavg)
  if [ "$3" = 1 ]; then out=$(timeout "$SAFETY" "$RUNNER" "$1" --seed "$2" --timeout "$TIMEOUT" --c1 2>/dev/null | grep '^RESULT' || true)
  else out=$(timeout "$SAFETY" "$RUNNER" "$1" --seed "$2" --timeout "$TIMEOUT" 2>/dev/null | grep '^RESULT' || true); fi
  [ -z "$out" ] && out=$(printf 'RESULT\tfile=%s\tseed=%s\tc1=%s\tstatus=CRASH' "$1" "$2" "$3")
  printf '%s\tpair=%s\torder=%s\tload1=%s\n' "$out" "$4" "$5" "$load" >> "$OUT"
}
for f in $(grep -v '^#' "$LIST"); do
  for s in $SEEDS; do
    if [ $((P % 2)) -eq 0 ]; then one "$f" "$s" 0 "$P" 0; one "$f" "$s" 1 "$P" 1
    else one "$f" "$s" 1 "$P" 0; one "$f" "$s" 0 "$P" 1; fi
    P=$((P+1))
  done
done
echo "next_pair=$P"
