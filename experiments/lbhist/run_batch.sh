#!/usr/bin/env bash
# Run a lbhist_run binary on a list of instances and seeds, in parallel.
#
# usage: run_batch.sh <runner> <instances.txt> "<seeds>" <timeout> <out.tsv> <jobs> [logdir]
#   runner        lbhist_run_base or lbhist_run_exp
#   instances.txt one .bch path per line, relative to the repository root ('#' = comment)
#   seeds         e.g. "1 2 3"
#   timeout       seconds (CPU time measured by IBEX), <=0 for none
#   out.tsv       one RESULT line per run (appended)
#   jobs          number of parallel runs
#   logdir        if given: --log <logdir>/<instance>__s<seed>.csv (exp runner only)
#
# Runs are executed from the repository root, so the "file=" field is the same
# relative path in every result file. A run that prints no RESULT line (crash,
# or killed by the external safety limit) is reported with status=CRASH.
set -euo pipefail
export RUNNER=$(readlink -f "$1")
LIST=$(readlink -f "$2"); SEEDS="$3"; export TIMEOUT="$4"
OUT=$(readlink -f "$5"); JOBS="$6"; LOGDIR="${7:-}"
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
if [ -n "$LOGDIR" ]; then mkdir -p "$LOGDIR"; LOGDIR=$(readlink -f "$LOGDIR"); fi

# external wall-clock safety limit (the real limit is the IBEX CPU timeout)
if awk "BEGIN{exit !($TIMEOUT>0)}"; then
  export SAFETY=$(awk "BEGIN{print int($TIMEOUT*3+60)}")
else
  export SAFETY=0
fi

run_one() {
  local f="$1"; shift
  local out
  if [ "$SAFETY" -gt 0 ]; then
    out=$(timeout "$SAFETY" "$RUNNER" "$f" "$@" 2>/dev/null | grep '^RESULT' || true)
  else
    out=$("$RUNNER" "$f" "$@" 2>/dev/null | grep '^RESULT' || true)
  fi
  if [ -n "$out" ]; then echo "$out"; else printf 'RESULT\tfile=%s\tstatus=CRASH\n' "$f"; fi
}
export -f run_one

cd "$ROOT"
for f in $(grep -v '^#' "$LIST"); do
  for s in $SEEDS; do
    if [ -n "$LOGDIR" ]; then
      name=$(echo "$f" | sed 's#^benchs/optim/##; s#/#__#g; s#\.bch$##')
      echo "$f --seed $s --timeout $TIMEOUT --log $LOGDIR/${name}__s${s}.csv"
    else
      echo "$f --seed $s --timeout $TIMEOUT"
    fi
  done
done | xargs -P "$JOBS" -L 1 bash -c 'run_one "$@"' _ >> "$OUT"
