#!/bin/bash
# F5-2a step 1 (PREREG_F5-2a.md sections 4-6): convert the 98 COCONUT .nl, validate each conversion against ASL,
# and compute the permutation-invariant signatures of the converted files and of benchs/optim/*/*.bch.
# No optimization run. usage: run_f52a_convert.sh <bin_dir with nl2bch, nlcheck, bchsig>
set -uo pipefail
BIN=$(readlink -f "$1"); HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
OUTB=$HERE/bch; R=$HERE/../results/f52a; mkdir -p "$OUTB" "$R/convert" "$R/check"
cd "$ROOT"
conv_one() {
  n=$(basename "$1" .nl)
  "$BIN/nl2bch" "$1" "$OUTB/$n.bch" "$R/convert/$n.json" > "$R/convert/$n.out" 2>&1; ec=$?
  echo "$ec" > "$R/convert/$n.exit"
  [ $ec -ne 0 ] && rm -f "$OUTB/$n.bch"
  if [ $ec -eq 0 ]; then
    timeout 1800 "$BIN/nlcheck" "$1" "$OUTB/$n.bch" 300 20261219 "$R/check/$n.json" > "$R/check/$n.out" 2>&1; echo $? > "$R/check/$n.exit"
  fi
}
export -f conv_one; export BIN OUTB R
ls benchs/optim/coconutbenchmark-library2/*.nl | xargs -P 4 -I{} bash -c 'conv_one {}'
# signatures
( for f in $(ls benchs/optim/*/*.bch | grep -v coconut); do "$BIN/bchsig" "$f"; done ) > "$R/sig_benchs.tsv"
( for f in $(ls "$OUTB"/*.bch); do "$BIN/bchsig" "$f" | sed "s#$ROOT/##"; done ) > "$R/sig_coconut.tsv"
echo done
