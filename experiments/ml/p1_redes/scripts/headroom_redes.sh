#!/bin/sh
# P1c: margen por nodo de la bisección en las redes embebidas. Mismos parámetros
# que upstream/ml-branching results/headroom/collect.sh (y fase0), para comparar
# con COCONUT: trayectoria de lsmear-guard:10 con --relax both + Ipopt; en 20
# nodos muestreados se prueba cada candidato con el mismo presupuesto.
#   JOBS=1 sh scripts/headroom_redes.sh scripts/instancias_headroom.txt
set -e
AQUI=$(cd "$(dirname "$0")/.." && pwd)
BIN=${BIN:-/home/user/wt-ml/build-fix/bin/ibexopt-ml}
OUT=$AQUI/resultados/headroom
export BIN OUT AQUI
xargs -P "${JOBS:-1}" -I{} sh -c '
  out="$OUT/$(basename {} .bch).jsonl"
  [ -s "$out" ] && exit 0
  tmp=$(mktemp -d); cd "$tmp"
  timeout 400 "$BIN" "$AQUI/instancias/{}" --collect -o "$out.tmp" \
     --bisector lsmear-guard --guard-horizon 10 --relax both --loup ipoptxn \
     --no-prune --budget 500 --budget-start 0 --sample-prob 0.2 --max-samples 20 \
     --random-seed 1 --timeout 300 >/dev/null 2>"$out.err"
  echo "{} exit=$?" >> "$OUT/estado.txt"
  mv "$out.tmp" "$out"; cd /; rm -rf "$tmp"' < "$1"
