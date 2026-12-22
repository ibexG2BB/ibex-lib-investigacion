#!/usr/bin/env bash
# F5-2 (F5-2_REGISTRO.md §4): timed runs, ONE at a time (sequential), pairs V1/V2 of the SAME frozen binary in the
# order fixed by the plan, with repetitions for short instances, CRASH retry and resume. Adapted from
# lsmear_f4/run_timing_f42.sh (triples -> pairs; plan file instead of a list; load wait; start time).
#
# usage: run_timing_f52.sh <f4_run> <plan.tsv> <timeout> <out.tsv>
#   plan.tsv columns: pair inst path seed order maxrep set   (order "V1,V2" or "V2,V1"; written by f52_plan.py)
#   For every plan line and repetition rep = 1..maxrep, the two runs of the pair are made in the plan order and the
#   two lines are appended to <out.tsv> together, only when both are complete (a pair is never split).
#   Repetition stops after a repetition in which some run took > 10 s or ended in CRASH (after its retry).
#   CRASH (no RESULT line, e.g. memory limit or the safety kill at 3T+60 s): the run is repeated once, at once; both
#   lines are kept (retry=0, retry=1); the analysis uses the last one.
#   Before every run: wait while the 1-min load average is > 1.10 (5 s steps, at most 120 s); the wait and the load
#   are recorded. Every line gets: pair pos arm rep retry load1 wait ts (UTC start of the run).
#   Resume: repetitions already complete in <out.tsv> are skipped (run_f52.sh first moves any incomplete trailing
#   block to <out.tsv>.discarded, with f52_resume.py).
#   Virtual memory limit: 8 GB per run (ulimit -v). Nothing else may run on the machine meanwhile (run_f52.sh).
set -euo pipefail
RUNNER=$(readlink -f "$1"); PLAN=$(readlink -f "$2"); TIMEOUT="$3"; OUT="$4"
touch "$OUT"; OUT=$(readlink -f "$OUT")
exec 9> "$OUT.lock"                          # two writers on the same output would duplicate pairs
flock -n 9 || { echo "another process is writing $OUT" >&2; exit 1; }
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
SAFETY=$(awk "BEGIN{print int($TIMEOUT*3+60)}")
ulimit -v 8388608
cd "$ROOT"

one() { # file seed arm -> RESULT line of one run (no extra fields)
  local opt="" out
  case "$3" in V1) opt="";; V2) opt="--v2";; *) echo "bad arm $3" >&2; exit 1;; esac
  out=$("timeout" "$SAFETY" "$RUNNER" "$1" --seed "$2" --timeout "$TIMEOUT" $opt < /dev/null 2>/dev/null | grep '^RESULT' || true)
  [ -z "$out" ] && out=$(printf 'RESULT\tfile=%s\tseed=%s\tstatus=CRASH' "$1" "$2")
  printf '%s' "$out"
}

wait_load() { # prints "<load1> <seconds waited>"
  local w=0 l
  l=$(cut -d' ' -f1 /proc/loadavg)
  while awk "BEGIN{exit !($l > 1.10)}" && [ "$w" -lt 120 ]; do sleep 5; w=$((w + 5)); l=$(cut -d' ' -f1 /proc/loadavg); done
  echo "$l $w"
}

stop_after() { # RESULT lines of one repetition on stdin -> 1 if the final run of some arm took > 10 s or is CRASH
  awk -F'\t' '{ arm=""; st=""; t="";
                for (i = 2; i <= NF; i++) { split($i, a, "=");
                  if (a[1] == "arm") arm = a[2]; if (a[1] == "status") st = a[2]; if (a[1] == "time") t = a[2] }
                S[arm] = st; T[arm] = t }
       END { s = 0; for (k in S) if (S[k] == "CRASH" || T[k] + 0 > 10) s = 1; print s }'
}

tail -n +2 "$PLAN" | while IFS=$'\t' read -r K inst f s order maxrep set; do
  for rep in $(seq 1 "$maxrep"); do
    prev=$(awk -F'\t' -v k="pair=$K" -v r="rep=$rep" '{ p = 0; q = 0; for (i = 2; i <= NF; i++) { if ($i == k) p = 1; if ($i == r) q = 1 } if (p && q) print }' "$OUT")
    if [ -n "$prev" ]; then
      st=$(printf '%s\n' "$prev" | stop_after)
    else
      block=""
      p=0
      for a in ${order//,/ }; do
        for try in 0 1; do
          read -r load w < <(wait_load)
          ts=$(date -u +%FT%TZ)
          out=$(one "$f" "$s" "$a")
          block+=$(printf '%s\tpair=%s\tpos=%s\tarm=%s\trep=%s\tretry=%s\tload1=%s\twait=%s\tts=%s' \
                     "$out" "$K" "$p" "$a" "$rep" "$try" "$load" "$w" "$ts")$'\n'
          if [ "$try" = 0 ] && printf '%s' "$out" | grep -q 'status=CRASH'; then continue; fi
          break
        done
        p=$((p + 1))
      done
      printf '%s' "$block" >> "$OUT"
      st=$(printf '%s' "$block" | stop_after)
    fi
    if [ "$st" = 1 ]; then break; fi
  done
done
echo "plan done: $(basename "$PLAN")"
