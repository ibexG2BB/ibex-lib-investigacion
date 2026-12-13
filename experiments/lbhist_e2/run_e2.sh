#!/usr/bin/env bash
# Run e2_run on a list of instances and seeds, in parallel (one process per run).
#
# usage: run_e2.sh <e2_run> <instances.txt> "<seeds>" <out.tsv> <jobs> <logdir> [<plan.csv> <probedir> [reps]]
#   without plan: e2_run --log only (main search + E1 log; probe disabled)
#   with plan   : e2_run --log --plan --probe-out (probe enabled)
# No time limit: complete runs, so that the identity tests are exact.
# Runs are executed from the repository root ("file=" = path relative to it).
set -euo pipefail
export RUNNER=$(readlink -f "$1")
LIST=$(readlink -f "$2"); SEEDS="$3"; OUT=$(readlink -f "$4"); JOBS="$5"
mkdir -p "$6"; export LOGDIR=$(readlink -f "$6")
export PLAN=""; export PROBEDIR=""; export REPS="${9:-3}"
if [ $# -ge 8 ]; then
  PLAN=$(readlink -f "$7"); mkdir -p "$8"; PROBEDIR=$(readlink -f "$8")
fi
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)

run_one() {
  local f="$1" s="$2"
  local name; name=$(echo "$f" | sed 's#benchs/optim/##; s#/#__#g; s#\.bch$##')
  local args=(--seed "$s" --log "$LOGDIR/${name}__s${s}.csv")
  if [ -n "$PLAN" ]; then
    args+=(--plan "$PLAN" --probe-out "$PROBEDIR/${name}__s${s}.csv" --reps "$REPS")
  fi
  local line
  line=$("$RUNNER" "$f" "${args[@]}" 2>/dev/null | grep '^RESULT' || true)
  if [ -z "$line" ]; then line=$(printf "RESULT\tfile=%s\tseed=%s\tstatus=CRASH" "$f" "$s"); fi
  echo "$line"
}
export -f run_one

cd "$ROOT"
: > "$OUT"
grep -v '^\s*#' "$LIST" | grep -v '^\s*$' | while read -r f; do
  for s in $SEEDS; do echo "$f $s"; done
done | xargs -P "$JOBS" -L 1 bash -c 'run_one "$@"' _ >> "$OUT"
