#!/bin/bash
# F4-2 stage 2 (PREREG_F4-2.md sections 5 and 8bis.3): V1 / V2 / V2-N runs on the frozen lists.
# usage: run_f42b.sh <path to f4_run> <timed-E | timed-D2 | logged>
# Phases, always one after the other (never overlapping):
#   timed-E   sequential timed triples on stratum E (24), seeds 1-3, 300 s, 8 GB; triples of the 15 short
#             instances repeated (run_timing_f42.sh)                                -> results/f42b_timed_E.tsv
#   timed-D2  the same on D2 (8), seeds 1-3, 300 s; triple counter continues at 72 -> results/f42b_timed_D2.tsv
#   logged    one run per arm, instance and seed with --log --dual-log (E1 and dual logs), 300 s, 4 in parallel,
#             3 GB per process (run_f4.sh)       -> results/f42b_logged_{v1,v2,v2n}_{E,D2}.tsv, data/f42/<arm>/
# Before each phase: binary sha = freeze_v2n.txt and every file of prereg_hashes_f42_etapa2.txt unchanged.
# The timed phases resume from the last complete triple if restarted; the logged phase refuses to overwrite.
set -euo pipefail
cd "$(dirname "$0")"
B=$(readlink -f "${1:?usage: $0 <path to f4_run> <phase>}"); PHASE="${2:?phase}"
want=$(awk '/bin_f4\/f4_run/{print $1}' freeze_v2n.txt)
have=$(sha256sum "$B" | cut -d' ' -f1)
[ "$want" = "$have" ] || { echo "binary sha $have != frozen $want" >&2; exit 1; }
grep -v '^#' prereg_hashes_f42_etapa2.txt | sha256sum -c --quiet - || { echo "a frozen file changed" >&2; exit 1; }
LOG=results/f42b_log.txt
FZ=f42_design/frozen
stamp() { echo "$1 $(date -u +%FT%TZ) binary_sha=$have head=$(git rev-parse HEAD) load=$(cat /proc/loadavg)" >> $LOG; }
case "$PHASE" in
  timed-E)
    stamp "timed-E start"
    out=$(./run_timing_f42.sh "$B" $FZ/instances_E_final.txt "1 2 3" 300 $FZ/instances_E_short.txt results/f42b_timed_E.tsv 0)
    stamp "timed-E end $out" ;;
  timed-D2)
    grep -q '^timed-E end' $LOG || { echo "timed-E has not finished" >&2; exit 1; }
    stamp "timed-D2 start"
    out=$(./run_timing_f42.sh "$B" $FZ/instances_D2.txt "1 2 3" 300 - results/f42b_timed_D2.tsv 72)
    stamp "timed-D2 end $out" ;;
  logged)
    grep -q '^timed-D2 end' $LOG || { echo "timed phases have not finished" >&2; exit 1; }
    for a in v1 v2 v2n; do for L in E D2; do
      [ -e results/f42b_logged_${a}_$L.tsv ] && { echo "results/f42b_logged_${a}_$L.tsv exists" >&2; exit 1; }
    done; done
    stamp "logged start"
    (
      ulimit -v 3145728
      for a in v1 v2 v2n; do
        case $a in v1) X="";; v2) X="--v2";; v2n) X="--v2n";; esac
        for L in E D2; do
          lst=$FZ/instances_E_final.txt; [ $L = D2 ] && lst=$FZ/instances_D2.txt
          EXTRA="$X" E1DIR=data/f42/$a/e1 DUALDIR=data/f42/$a/dual \
            ./run_f4.sh "$B" $lst "1 2 3" 300 results/f42b_logged_${a}_$L.tsv 4
          stamp "logged $a $L done"
        done
      done
    )
    stamp "logged end" ;;
  *) echo "unknown phase $PHASE" >&2; exit 1 ;;
esac
