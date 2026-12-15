#!/usr/bin/env bash
# F4-2 stage 2 (PREREG_F4-2.md sections 5 and 8bis.3): timed runs, ONE at a time (sequential), triples V1/V2/V2-N
# of the SAME frozen binary with rotated order, as run_timing.sh of F4-1, plus repetitions, CRASH retry and resume.
#
# usage: run_timing_f42.sh <f4_run> <instances.txt> "<seeds>" <timeout> <short.txt|-> <out.tsv> <triple_offset>
#   Triple k (one per instance and seed, counted from triple_offset) uses the order k mod 3:
#     0: V1 V2 V2N     1: V2 V2N V1     2: V2N V1 V2
#   Instances listed in <short.txt> (V1 < 1 s in the screen): the triple is repeated up to 5 times in a row, same
#   order. Repetition stops after a repetition in which some run took > 10 s or ended in CRASH (after its retry).
#   CRASH (no RESULT line, e.g. memory limit or external kill at 3T+60 s): the run is repeated once, at once; both
#   lines are kept (retry=0, retry=1); the analysis uses the last one.
#   Every RESULT line gets: triple, pos, arm, rep, retry, load1 (1-min load average just before the run).
#   A repetition (its 3 runs) is appended to <out.tsv> only when complete; on restart, repetitions already in
#   <out.tsv> are skipped (resume from the last complete triple).
#   Virtual memory limit: 8 GB per run (ulimit -v). Do not run anything else on the machine meanwhile.
set -euo pipefail
RUNNER=$(readlink -f "$1"); LIST=$(readlink -f "$2"); SEEDS="$3"; TIMEOUT="$4"; SHORT="$5"; OUT="$6"; K="$7"
[ "$SHORT" != "-" ] && SHORT=$(readlink -f "$SHORT")
touch "$OUT"; OUT=$(readlink -f "$OUT")
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
SAFETY=$(awk "BEGIN{print int($TIMEOUT*3+60)}")
ulimit -v 8388608
cd "$ROOT"

one() { # file seed arm -> RESULT line of one run (no extra fields)
  local opt="" out
  case "$3" in V1) opt="";; V2) opt="--v2";; V2N) opt="--v2n";; *) echo "bad arm $3" >&2; exit 1;; esac
  out=$("timeout" "$SAFETY" "$RUNNER" "$1" --seed "$2" --timeout "$TIMEOUT" $opt 2>/dev/null | grep '^RESULT' || true)
  [ -z "$out" ] && out=$(printf 'RESULT\tfile=%s\tseed=%s\tstatus=CRASH' "$1" "$2")
  printf '%s' "$out"
}

stop_after() { # RESULT lines of one repetition on stdin -> 1 if the final run of some arm took > 10 s or is CRASH
  awk -F'\t' '{ arm=""; st=""; t="";
                for (i = 2; i <= NF; i++) { split($i, a, "=");
                  if (a[1] == "arm") arm = a[2]; if (a[1] == "status") st = a[2]; if (a[1] == "time") t = a[2] }
                S[arm] = st; T[arm] = t }
       END { s = 0; for (k in S) if (S[k] == "CRASH" || T[k] + 0 > 10) s = 1; print s }'
}

is_short() { [ "$SHORT" != "-" ] && grep -v '^#' "$SHORT" | grep -Fxq "$1"; }

ORD0="V1 V2 V2N"; ORD1="V2 V2N V1"; ORD2="V2N V1 V2"
for f in $(grep -v '^#' "$LIST"); do
  R=1
  if is_short "$f"; then R=5; fi
  for s in $SEEDS; do
    case $((K % 3)) in 0) ord=$ORD0;; 1) ord=$ORD1;; 2) ord=$ORD2;; esac
    for rep in $(seq 1 "$R"); do
      prev=$(awk -F'\t' -v f="file=$f" -v s="seed=$s" -v r="rep=$rep" \
               '$2 == f && $3 == s { for (i = 4; i <= NF; i++) if ($i == r) { print; break } }' "$OUT")
      if [ -n "$prev" ]; then
        st=$(printf '%s\n' "$prev" | stop_after)
      else
        block=""
        p=0
        for a in $ord; do
          for try in 0 1; do
            load=$(cut -d' ' -f1 /proc/loadavg)
            out=$(one "$f" "$s" "$a")
            block+=$(printf '%s\ttriple=%s\tpos=%s\tarm=%s\trep=%s\tretry=%s\tload1=%s' \
                       "$out" "$K" "$p" "$a" "$rep" "$try" "$load")$'\n'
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
    K=$((K + 1))
  done
done
echo "next_triple=$K"
