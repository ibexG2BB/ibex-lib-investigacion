#!/bin/bash
# P1a: cada instancia con redes embebidas, una corrida por brazo (relajación).
# Uso: BIN=/ruta/ibexopt-ml JOBS=1 TLIM=60 bash scripts/brazos_redes.sh [brazo ...]
# Reanudable (correr.py salta lo hecho). Cada corrida en su propio directorio.
set -e
cd "$(dirname "$0")/.."
BIN=${BIN:?ruta a ibexopt-ml}; TLIM=${TLIM:-60}; JOBS=${JOBS:-1}
C=../../complejidad
export PATH=/home/user/ibex-install/bin:$PATH   # ibex-features
mkdir -p resultados

opciones() {
  local comun="--random-seed 1 --bisector lsmear-lffix"
  local ipopt="--loup ipoptxn --ipopt-diam=1e8"
  local cvx="--cvx-close --cvx-backoff=64 --cvx-test 2"
  case $1 in
    both)     echo "$comun --relax both $ipopt $cvx" ;;     # = completo
    affine)   echo "$comun --relax affine $ipopt $cvx" ;;
    xtaylor)  echo "$comun --relax xtaylor $ipopt $cvx" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
export -f opciones; export BIN TLIM C

correr_brazo() {
  python3 $C/scripts/correr.py --grupo redes --timeout $TLIM --formato json --kkt-auto \
    --features ibex-features --ibexopt "$BIN" --opciones "$(opciones $1)" \
    --salida resultados/$1.csv instancias/*.bch
}
export -f correr_brazo

printf '%s\n' ${@:-both affine xtaylor} | xargs -P $JOBS -I{} bash -c 'correr_brazo {} >> resultados/{}.log 2>&1'
