#!/usr/bin/env bash
# F4 freeze (PREREG_F4.md section 4): code state used for ALL timed runs of F4-1.
# Written AFTER F4-0 passes and BEFORE the timing block.
# usage: freeze.sh <f4_run binary> > freeze_v2n.txt
set -euo pipefail
cd "$(dirname "$0")"
BIN=$(readlink -f "$1")
ROOT=$(git rev-parse --show-toplevel)
BASE=147d62685bc5e8ec1027511f10a0293fe2d272a6
echo "# F4 freeze (PREREG_F4.md section 4): code state used for ALL timed runs of F4-1. Written BEFORE the timing block."
echo "utc=$(date -u +%FT%TZ)"
echo "branch=$(git branch --show-current) head=$(git rev-parse HEAD) (uncommitted working tree on top)"
echo "diff_${BASE:0:7}_src_lp_lib_wrapper_sha256=$(git -C "$ROOT" diff "$BASE" -- src lp_lib_wrapper | sha256sum | cut -d' ' -f1)"
echo "# changed source files:"
git -C "$ROOT" diff --stat "$BASE" -- src lp_lib_wrapper | sed 's/^/#   /'
echo "# harness:"
for f in f4_run.cpp f4_toy.cpp Makefile run_f4.sh run_timing.sh instances_H.txt instances_L.txt instances_D.txt \
         f40_verify.py f4_analyze.py PREREG_F4.md; do
  sha256sum "$f" | sed 's#  #  experiments/lsmear_f4/#'
done
echo "# binary (Release, LP_LIB=soplex, INTERVAL_LIB=gaol):"
echo "$(sha256sum "$BIN" | cut -d' ' -f1)  $(basename "$(dirname "$BIN")")/$(basename "$BIN")"
echo "# verification before the freeze: results/f40_verify.txt"
