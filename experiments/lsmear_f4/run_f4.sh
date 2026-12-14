#!/usr/bin/env bash
# Run an F4 runner on a list of instances and seeds, in parallel (NOT for timing measurements).
#
# usage: run_f4.sh <runner> <instances.txt> "<seeds>" <timeout> <out.tsv> <jobs>
# environment (optional):
#   E1DIR=dir     --log  <dir>/<instance>__s<seed>.csv       (E1 bisection log, gzipped afterwards)
#   DUALDIR=dir   --dual-log <dir>/<instance>__s<seed>        (F2a dual log, gzipped afterwards)
#   EXTRA="args"  extra runner arguments (e.g. "--v2" or "--v2n")
# Runs are executed from the repository root (same "file=" field as E1/E2).
# A run without RESULT line (crash or external safety kill) is reported with status=CRASH.
set -euo pipefail
export RUNNER=$(readlink -f "$1")
LIST=$(readlink -f "$2"); SEEDS="$3"; export TIMEOUT="$4"
OUT=$(readlink -f "$5"); JOBS="$6"
E1DIR="${E1DIR:-}"; DUALDIR="${DUALDIR:-}"; EXTRA="${EXTRA:-}"
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
for d in "$E1DIR" "$DUALDIR"; do [ -n "$d" ] && mkdir -p "$d"; done
[ -n "$E1DIR" ] && E1DIR=$(readlink -f "$E1DIR")
[ -n "$DUALDIR" ] && DUALDIR=$(readlink -f "$DUALDIR")
if awk "BEGIN{exit !($TIMEOUT>0)}"; then export SAFETY=$(awk "BEGIN{print int($TIMEOUT*3+60)}"); else export SAFETY=0; fi

run_one() {
  local f="$1"; shift
  local out
  if [ "$SAFETY" -gt 0 ]; then out=$(timeout "$SAFETY" "$RUNNER" "$f" "$@" 2>/dev/null | grep '^RESULT' || true)
  else out=$("$RUNNER" "$f" "$@" 2>/dev/null | grep '^RESULT' || true); fi
  if [ -n "$out" ]; then echo "$out"; else printf 'RESULT\tfile=%s\tstatus=CRASH\n' "$f"; fi
}
export -f run_one

cd "$ROOT"
for f in $(grep -v '^#' "$LIST"); do
  for s in $SEEDS; do
    name=$(echo "$f" | sed 's#^benchs/optim/##; s#^experiments/lsmear_f4/##; s#/#__#g; s#\.bch$##')
    args="$f --seed $s --timeout $TIMEOUT"
    [ -n "$EXTRA" ] && args="$args $EXTRA"
    [ -n "$E1DIR" ] && args="$args --log $E1DIR/${name}__s${s}.csv"
    [ -n "$DUALDIR" ] && args="$args --dual-log $DUALDIR/${name}__s${s}"
    echo "$args" | sed 's/[[:space:]]*$//'   # no trailing blank: xargs -L would join lines
  done
done | xargs -P "$JOBS" -L 1 bash -c 'run_one "$@"' _ >> "$OUT"

for d in "$E1DIR" "$DUALDIR"; do
  [ -n "$d" ] && find "$d" -type f \( -name '*.csv' -o -name '*.jsonl' \) -exec gzip -f {} +
done
exit 0
