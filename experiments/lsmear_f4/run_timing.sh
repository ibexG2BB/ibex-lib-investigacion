#!/usr/bin/env bash
# F4 timing runs: ONE run at a time (sequential), interleaved triples V1 / V2 / V2-N.
#
# usage: run_timing.sh <f4_run> <instances.txt> "<seeds>" <timeout> <out.tsv> [triple_offset]
#   For each (instance, seed) a triple of runs of the SAME binary: V1 (no option), V2 (--v2)
#   and V2-N (--v2n). Triple k (counted from triple_offset) uses the order k mod 3 of
#     0: V1, V2, V2N     1: V2, V2N, V1     2: V2N, V1, V2      (PREREG_F4.md section 3)
#   so that over 27 triples each arm takes each position 9 times.
#   Each RESULT line gets: triple=<k> pos=<0|1|2> arm=<V1|V2|V2N> load1=<1-min load average before the run>.
#   A run without RESULT line (crash / external safety kill at 3*T+60 s) gets status=CRASH.
# Do not run anything else on the machine meanwhile.
set -euo pipefail
RUNNER=$(readlink -f "$1"); LIST=$(readlink -f "$2"); SEEDS="$3"; TIMEOUT="$4"
OUT=$(readlink -f "$5"); K="${6:-0}"
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
SAFETY=$(awk "BEGIN{print int($TIMEOUT*3+60)}")
cd "$ROOT"
one() { # file seed arm triple pos
  local load out opt=""
  case "$3" in V1) opt="";; V2) opt="--v2";; V2N) opt="--v2n";; *) echo "bad arm $3" >&2; exit 1;; esac
  load=$(cut -d' ' -f1 /proc/loadavg)
  out=$(timeout "$SAFETY" "$RUNNER" "$1" --seed "$2" --timeout "$TIMEOUT" $opt 2>/dev/null | grep '^RESULT' || true)
  [ -z "$out" ] && out=$(printf 'RESULT\tfile=%s\tseed=%s\tstatus=CRASH' "$1" "$2")
  printf '%s\ttriple=%s\tpos=%s\tarm=%s\tload1=%s\n' "$out" "$4" "$5" "$3" "$load" >> "$OUT"
}
ORD0="V1 V2 V2N"; ORD1="V2 V2N V1"; ORD2="V2N V1 V2"
for f in $(grep -v '^#' "$LIST"); do
  for s in $SEEDS; do
    case $((K % 3)) in 0) ord=$ORD0;; 1) ord=$ORD1;; 2) ord=$ORD2;; esac
    p=0
    for a in $ord; do one "$f" "$s" "$a" "$K" "$p"; p=$((p+1)); done
    K=$((K+1))
  done
done
echo "next_triple=$K"
