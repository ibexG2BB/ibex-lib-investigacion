#!/bin/sh
# Fase 0: reproduce el experimento de margen por nodo de upstream/ml-branching
# (results/headroom/collect.sh) con los mismos parámetros, sobre un subconjunto
# de instancias, y deja las muestras en resultados/headroom/.
#   ML=/home/user/wt-ml JOBS=3 sh scripts/reproducir_headroom.sh [instancias.txt]
set -e
AQUI=$(cd "$(dirname "$0")/.." && pwd)
ML=${ML:-/home/user/wt-ml}
BIN=${BIN:-$ML/build-fix/bin/ibexopt-ml}
LISTA=${1:-$AQUI/scripts/instancias_headroom.txt}
OUT=$AQUI/resultados/headroom
mkdir -p "$OUT"
export BIN ML OUT
xargs -P "${JOBS:-3}" -I{} sh -c '
  out="$OUT/$(basename {} .bch).jsonl"
  [ -s "$out" ] && exit 0
  # cada instancia en su propio directorio: Ipopt escribe ipopt.out en el
  # directorio actual y varias corridas en paralelo se pisan
  tmp=$(mktemp -d); cd "$tmp"
  timeout 400 "$BIN" "$ML/benchs/optim/all/{}" --collect -o "$out.tmp" \
     --bisector lsmear-guard --guard-horizon 10 --relax both --loup ipoptxn \
     --no-prune --budget 500 --budget-start 0 --sample-prob 0.2 --max-samples 20 \
     --random-seed 1 --timeout 300 >/dev/null 2>"$out.err"
  echo "{} exit=$?" >> "$OUT/estado.txt"
  mv "$out.tmp" "$out"; cd /; rm -rf "$tmp"' < "$LISTA"
