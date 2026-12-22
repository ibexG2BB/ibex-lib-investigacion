#!/usr/bin/env bash
# F5-2 (F5-2_REGISTRO.md §4.3): runs WITH passive logs (E1 bisection log --log and LSmear dual log --dual-log), in
# parallel (4 processes, 3 GB each), NEVER at the same time as the timed runs. Adapted from lsmear_f4/run_f4.sh:
# a jobs file instead of list x seeds (so that an interrupted phase resumes job by job), the seed and the arm are
# written in every line (also in CRASH lines), and each run's logs are compressed as soon as it ends.
#
# usage: run_logged_f52.sh <f4_run> <jobs.tsv> <timeout> <results_dir> <data_dir>
#   jobs.tsv columns: job inst path seed arm   (no header; f52_resume.py writes the pending ones)
#   out: <results_dir>/logged_v1.tsv, logged_v2.tsv (one RESULT line per job, appended; extra fields job, arm, ts)
#        <data_dir>/<arm>/e1/<inst>__s<seed>.csv.gz and <data_dir>/<arm>/dual/<inst>__s<seed>.*.gz
set -euo pipefail
export RUNNER=$(readlink -f "$1"); JOBS=$(readlink -f "$2"); export TIMEOUT="$3"
export RES=$(readlink -f "$4"); mkdir -p "$5"; export DATA=$(readlink -f "$5")
export SAFETY=$(awk "BEGIN{print int($TIMEOUT*3+60)}")
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
exec 9> "$RES/.logged.lock"                  # two drivers would run the same jobs twice
flock -n 9 || { echo "another logged driver is running" >&2; exit 1; }
ulimit -v 3145728

job() { # job inst path seed arm
  local j="$1" inst="$2" f="$3" s="$4" a="$5" opt="" la e1 du out ts
  la=$(echo "$a" | tr 'A-Z' 'a-z'); [ "$a" = V2 ] && opt="--v2"
  e1="$DATA/$la/e1"; du="$DATA/$la/dual"; mkdir -p "$e1" "$du"
  rm -f "$e1/${inst}__s$s.csv" "$du/${inst}__s$s".*[!z]   # leftovers of an interrupted attempt (never .gz files)
  ts=$(date -u +%FT%TZ)
  out=$(timeout "$SAFETY" "$RUNNER" "$f" --seed "$s" --timeout "$TIMEOUT" $opt \
          --log "$e1/${inst}__s$s.csv" --dual-log "$du/${inst}__s$s" < /dev/null 2>/dev/null | grep '^RESULT' || true)
  [ -z "$out" ] && out=$(printf 'RESULT\tfile=%s\tseed=%s\tstatus=CRASH' "$f" "$s")
  find "$e1" "$du" -maxdepth 1 -type f -name "${inst}__s$s.*" ! -name '*.gz' -exec gzip -f {} +
  { flock 8; printf '%s\tjob=%s\tarm=%s\tts=%s\n' "$out" "$j" "$a" "$ts" >> "$RES/logged_$la.tsv"; } 8> "$RES/.append.lock"
}
export -f job

cd "$ROOT"
tr '\t' ' ' < "$JOBS" | xargs -P 4 -L 1 bash -c 'job "$@"' _
echo "jobs done: $(wc -l < "$JOBS")"
