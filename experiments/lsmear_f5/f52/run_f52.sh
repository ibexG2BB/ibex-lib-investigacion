#!/usr/bin/env bash
# F5-2 (F5-2_REGISTRO.md §4-§5): driver of the whole execution. Phases, always one after the other:
#   identity  I1: reproduce F4-2 E (24 instances x seeds 1-3, V1 and V2, 300 s) and compare cells and bounds with
#                 lsmear_f4/results/f42b_timed_E.tsv; I2: reproduce the screen (40 E instances, V1, seed 1, 60 s)
#                 and compare with composition.csv. 4 processes, 3 GB; not timed. -> results/f52/identity_*
#   timed-R   sequential timed pairs of plan_timed_R.tsv, 300 s, 8 GB                 -> results/f52/timed_R.tsv
#   timed-D   sequential timed pairs of plan_timed_D.tsv, 300 s, 8 GB                 -> results/f52/timed_D.tsv
#   logged    plan_logged.tsv with --log and --dual-log, 300 s, 4 processes, 3 GB  -> results/f52/logged_v{1,2}.tsv,
#             data/f52/{v1,v2}/{e1,dual}/
#   all       identity, timed-R, timed-D, logged (each phase skips what is already complete)
#   status    print the progress, change nothing
# Guards before every phase: binary sha = lsmear_f4/freeze_v2n.txt; every file of f52/registro_hashes_f52.txt
# unchanged; the registration committed (f52/ identical to HEAD); one driver at a time (flock); no other f4_run
# process on the machine; the previous phase finished (results/f52/runs_log.txt).
# Resume (F5-2_REGISTRO.md §4.4): rerun the same command. Complete pairs are kept; an incomplete trailing block is
# moved to <file>.discarded (never deleted) by f52_resume.py; each restart is written to runs_log.txt.
set -euo pipefail
cd "$(dirname "$0")/.."                      # experiments/lsmear_f5
B=$(readlink -f "${1:?usage: $0 <path to f4_run> <phase>}"); PHASE="${2:?phase}"
R=results/f52; LOG=$R/runs_log.txt; DATA=data/f52
mkdir -p $R
want=$(awk '/bin_f4\/f4_run/{print $1}' ../lsmear_f4/freeze_v2n.txt)
have=$(sha256sum "$B" | cut -d' ' -f1)
[ "$want" = "$have" ] || { echo "binary sha $have != frozen $want" >&2; exit 1; }
stamp() { echo "$1 $(date -u +%FT%TZ) binary_sha=$have head=$(git rev-parse --short=9 HEAD) load=$(cat /proc/loadavg)" >> $LOG; }

if [ "$PHASE" = status ]; then
  for f in $R/identity_I1_v1.tsv $R/identity_I1_v2.tsv $R/identity_I2.tsv $R/timed_R.tsv $R/timed_D.tsv \
           $R/logged_v1.tsv $R/logged_v2.tsv; do
    [ -e "$f" ] && echo "$(grep -c '^RESULT' "$f") RESULT  $f"
  done
  tail -n 5 $LOG 2>/dev/null || true
  exit 0
fi

grep -v '^#' f52/registro_hashes_f52.txt | grep -E '^[0-9a-f]{64}  ' | sha256sum -c --quiet - \
  || { echo "a registered file changed" >&2; exit 1; }
git diff --quiet HEAD -- f52/ results/f52/composition.csv results/f52/plan_timed_R.tsv \
  results/f52/plan_timed_D.tsv results/f52/plan_logged.tsv \
  || { echo "the registration is not committed (f52/ differs from HEAD)" >&2; exit 1; }
python3 -I - <<'EOF' || { echo "a .bch of E changed" >&2; exit 1; }
import csv, hashlib, os
root = os.path.normpath("../..")
for r in csv.DictReader(open("results/f52/composition.csv")):
    assert hashlib.sha256(open(os.path.join(root, r["path"]), "rb").read()).hexdigest() == r["sha256"], r["path"]
EOF
exec 9> $R/.lock
flock -n 9 || { echo "another F5-2 driver is running" >&2; exit 1; }
if pgrep -f '^[^ ]*/f4_run ' > /dev/null; then echo "an f4_run process is already running" >&2; exit 1; fi

plain() { # jobs file (path seed arm timeout) -> RESULT lines, 4 in parallel, 3 GB; out file
  ( ulimit -v 3145728
    export B OUTF="$2"
    tr '\t' ' ' < "$1" | xargs -P 4 -L 1 bash -c '
      f="$1"; s="$2"; a="$3"; t="$4"; opt=""; [ "$a" = V2 ] && opt="--v2"
      out=$(timeout $((t * 3 + 60)) "$B" "$f" --seed "$s" --timeout "$t" $opt < /dev/null 2>/dev/null | grep "^RESULT" || true)
      [ -z "$out" ] && out=$(printf "RESULT\tfile=%s\tseed=%s\tstatus=CRASH" "$f" "$s")
      { flock 8; printf "%s\tarm=%s\n" "$out" "$a" >> "$OUTF"; } 8> "$OUTF.lock"' _ )
  rm -f "$2.lock"
}

identity() {
  if grep -q '^identity end' $LOG 2>/dev/null; then echo "identity: ya hecha"; return; fi
  for f in $R/identity_I1_v1.tsv $R/identity_I1_v2.tsv $R/identity_I2.tsv; do
    [ -e "$f" ] && { mv "$f" "$f.discarded.$(date -u +%s)"; echo "identity rehecha: $f apartado" >> $LOG; }
  done
  stamp "identity start"
  local J RA; J=$(readlink -f $R)/.identity_jobs.tmp; RA=$(readlink -f $R)
  for a in V1 V2; do
    : > "$J"
    for f in $(grep -v '^#' ../lsmear_f4/f42_design/frozen/instances_E_final.txt); do
      for s in 1 2 3; do printf '%s\t%s\t%s\t300\n' "$f" "$s" "$a" >> "$J"; done
    done
    ( cd ../.. && plain "$J" "$RA/identity_I1_$(echo $a | tr A-Z a-z).tsv" )
  done
  : > "$J"
  python3 -I -c "
import csv
for r in csv.DictReader(open('$R/composition.csv')): print(r['path'] + '\t1\tV1\t60')" > "$J"
  ( cd ../.. && plain "$J" "$RA/identity_I2.tsv" )
  rm -f "$J"
  python3 -I f52/f52_identity.py $R | tee $R/identity_report.txt
  grep -q '^IDENTIDAD: PASA' $R/identity_report.txt || { stamp "identity FALLA"; echo "identity failed" >&2; exit 1; }
  stamp "identity end"
}

timed() { # R | D
  local X="$1" prev="$2"
  if grep -q "^timed-$X end" $LOG 2>/dev/null; then echo "timed-$X: ya hecha"; return; fi
  grep -q "^$prev end" $LOG || { echo "$prev has not finished" >&2; exit 1; }
  if [ -s $R/timed_$X.tsv ]; then
    stamp "timed-$X reanudación"
    python3 -I f52/f52_resume.py timed $R/plan_timed_$X.tsv $R/timed_$X.tsv | tee -a $LOG
  fi
  stamp "timed-$X start"
  out=$(f52/run_timing_f52.sh "$B" $R/plan_timed_$X.tsv 300 $R/timed_$X.tsv)
  stamp "timed-$X end $out"
}

logged() {
  if grep -q '^logged end' $LOG 2>/dev/null; then echo "logged: ya hecha"; return; fi
  grep -q '^timed-D end' $LOG || { echo "timed phases have not finished" >&2; exit 1; }
  [ -e $R/logged_v1.tsv ] || [ -e $R/logged_v2.tsv ] && stamp "logged reanudación"
  stamp "logged start"
  local out="" pass
  for pass in 1 2; do              # pass 2 only reruns a job whose first attempt ended in CRASH (one retry)
    python3 -I f52/f52_resume.py logged $R/plan_logged.tsv $R/logged_v1.tsv $R/logged_v2.tsv $R/logged_todo.tsv \
      | tee -a $LOG
    [ -s $R/logged_todo.tsv ] || break
    out=$(f52/run_logged_f52.sh "$B" $R/logged_todo.tsv 300 $R $DATA)
  done
  python3 -I f52/f52_resume.py logged $R/plan_logged.tsv $R/logged_v1.tsv $R/logged_v2.tsv $R/logged_todo.tsv | tee -a $LOG
  [ -s $R/logged_todo.tsv ] && { stamp "logged incompleta"; echo "logged: quedan corridas" >&2; exit 1; }
  rm -f $R/logged_todo.tsv $R/.append.lock
  stamp "logged end $out"
}

case "$PHASE" in
  identity) identity ;;
  timed-R)  timed R identity ;;
  timed-D)  timed D timed-R ;;
  logged)   logged ;;
  all)      identity; timed R identity; timed D timed-R; logged; stamp "F5-2 corridas completas" ;;
  *) echo "unknown phase $PHASE" >&2; exit 1 ;;
esac
