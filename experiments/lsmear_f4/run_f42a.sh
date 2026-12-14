#!/bin/bash
# F4-2a (PREREG_F4-2.md section 4): V1-only screen. Runs the frozen f4_run WITHOUT --v2/--v2n and without logs,
# seed 1, 60 s, 4 in parallel, virtual memory limit 3 GB per process, on
#   f42_design/instances_F42a_pool.txt  (58: D2 pool)       -> results/f42a_pool_s1_t60.tsv
#   f42_design/instances_E16.txt        (16: I-E control)   -> results/f42a_IE_s1_t60.tsv
# then classifies and freezes the lists with f42_design/f42a_select.py (-> f42_design/frozen/).
# usage: run_f42a.sh <path to f4_run>
set -euo pipefail
cd "$(dirname "$0")"
B=$(readlink -f "${1:?usage: $0 <path to f4_run>}")
want=$(awk '/bin_f4\/f4_run/{print $1}' freeze_v2n.txt)
have=$(sha256sum "$B" | cut -d' ' -f1)
[ "$want" = "$have" ] || { echo "binary sha $have != frozen $want" >&2; exit 1; }
for f in results/f42a_pool_s1_t60.tsv results/f42a_IE_s1_t60.tsv; do
  [ -e "$f" ] && { echo "$f exists: the screen is run once (no overwrite)" >&2; exit 1; }
done
LOG=results/f42a_log.txt
echo "start $(date -u +%FT%TZ) binary_sha=$have load=$(cat /proc/loadavg) nproc=$(nproc)" > $LOG
(
  ulimit -v 3145728
  unset E1DIR DUALDIR EXTRA
  ./run_f4.sh "$B" f42_design/instances_F42a_pool.txt "1" 60 results/f42a_pool_s1_t60.tsv 4
  echo "pool done $(date -u +%FT%TZ)" >> $LOG
  ./run_f4.sh "$B" f42_design/instances_E16.txt "1" 60 results/f42a_IE_s1_t60.tsv 4
  echo "I-E done $(date -u +%FT%TZ)" >> $LOG
)
echo "end $(date -u +%FT%TZ)" >> $LOG
cd .. && python3 -I lsmear_f4/f42_design/f42a_select.py lsmear_f4/results/f42a_pool_s1_t60.tsv \
  lsmear_f4/results/f42a_IE_s1_t60.tsv lsmear_f4/f42_design/frozen
