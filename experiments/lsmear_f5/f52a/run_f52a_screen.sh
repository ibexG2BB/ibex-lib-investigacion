#!/bin/bash
# F5-2a (PREREG_F5-2a.md sections 5 and 7): V1-only optimization runs. Frozen f4_run, WITHOUT --v2/--v2n and
# without logs, seed 1, 60 s, 4 in parallel, virtual memory limit 3 GB per process (the F4-2a protocol).
#
#   run_f52a_screen.sh <f4_run> g2      G2: the 4 instances shared with GLOBALLib, converted and original
#                                       -> results/f52a/g2_conv_s1_t60.tsv, g2_orig_s1_t60.tsv; then f52a_g2.py
#   run_f52a_screen.sh <f4_run> screen  screen of the VALIDATED candidates (lists/screen_candidates.txt), only if
#                                       G2 passed -> results/f52a/screen_s1_t60.tsv; then f52a_select.py
# Each output is written once (no overwrite). Never runs V2.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
B=$(readlink -f "${1:?usage: $0 <f4_run> g2|screen}"); MODE="${2:?usage: $0 <f4_run> g2|screen}"
F4=$HERE/../../lsmear_f4; R=$HERE/../results/f52a; mkdir -p "$R"
want=$(awk '/bin_f4\/f4_run/{print $1}' "$F4/freeze_v2n.txt")
have=$(sha256sum "$B" | cut -d' ' -f1)
[ "$want" = "$have" ] || { echo "binary sha $have != frozen $want" >&2; exit 1; }
LOG=$R/runs_log.txt
run() {   # <list> <out.tsv>
  [ -e "$2" ] && { echo "$2 exists: each run set is executed once (no overwrite)" >&2; exit 1; }
  echo "start $(basename "$2") $(date -u +%FT%TZ) binary_sha=$have load=$(cat /proc/loadavg) nproc=$(nproc)" >> "$LOG"
  ( ulimit -v 3145728; unset E1DIR DUALDIR EXTRA; "$F4/run_f4.sh" "$B" "$1" "1" 60 "$2" 4 )
  echo "end $(basename "$2") $(date -u +%FT%TZ)" >> "$LOG"
}
case "$MODE" in
  g2)
    run "$HERE/lists/g2_converted.txt" "$R/g2_conv_s1_t60.tsv"
    run "$HERE/lists/g2_original.txt" "$R/g2_orig_s1_t60.tsv"
    cd "$HERE/../.." && python3 -I lsmear_f5/f52a/f52a_g2.py ;;
  screen)
    grep -q '^G2: PASA' "$R/g2_report.txt" || { echo "G2 did not pass: no screen (PREREG section 5)" >&2; exit 1; }
    run "$HERE/lists/screen_candidates.txt" "$R/screen_s1_t60.tsv"
    cd "$HERE/../.." && python3 -I lsmear_f5/f52a/f52a_select.py ;;
  *) echo "mode must be g2 or screen" >&2; exit 1 ;;
esac
