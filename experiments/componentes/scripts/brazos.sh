#!/bin/bash
# Ablación de componentes con ibexopt-ml (rama upstream/ml-branching de rilianx/ibex-lib).
# Uso: BIN=/ruta/ibexopt-ml JOBS=3 TLIM=60 bash scripts/brazos.sh [brazo ...]
# Cada brazo corre las mismas 275 instancias que experiments/complejidad (suites + familias),
# en serie dentro del brazo; JOBS brazos a la vez. Reanudable (correr.py salta lo hecho).
set -e
cd "$(dirname "$0")/.."
BIN=${BIN:?ruta a ibexopt-ml}; TLIM=${TLIM:-60}; JOBS=${JOBS:-3}
C=../complejidad
export PATH=/home/user/ibex-install/bin:$PATH   # ibex-features

opciones() {
  local comun="--random-seed 1"
  local relax="--bisector lsmear-lffix --relax both"
  local ipopt="--loup ipoptxn --ipopt-diam=1e8"
  local cvx="--cvx-close --cvx-backoff=64 --cvx-test 2"
  case $1 in
    ref)         echo "$comun" ;;                       # = ibexopt base (verificado: mismos nodos)
    relax)       echo "$comun $relax" ;;                # + X-Taylor/ART + LSmear-lffix  (= anoip del paper)
    ipopt)       echo "$comun $ipopt" ;;                # + Ipopt para la cota superior
    ipopt_cvx)   echo "$comun $ipopt $cvx" ;;           # + Ipopt + cota lagrangiana
    relax_ipopt) echo "$comun $relax $ipopt" ;;         # completo sin cota lagrangiana (= abase)
    completo)    echo "$comun $relax $ipopt $cvx" ;;    # todo lo disponible (= acvx0)
    # línea ML, fase 1: la relajación afín sola, sin el LP de X-Taylor
    completo_affine) echo "$comun --bisector lsmear-lffix --relax affine $ipopt $cvx" ;;
    relax_affine)    echo "$comun --bisector lsmear-lffix --relax affine" ;;
    # réplicas para comparar en las mismas condiciones de máquina
    completo_r2) opciones completo ;;
    relax_r2)    opciones relax ;;
    # línea ML, P2: bisección por strong branching (contraer los dos hijos de cada candidato)
    completo_r3)      opciones completo ;;
    completo_sb)      echo "$(opciones completo) --oracle --oracle-score sb" ;;
    completo_sbcons)  echo "$(opciones completo) --oracle --oracle-score sb --sb-ratio 0.1" ;;
    # verificación A(ii): binario con el parche cvx-sin-restricciones (BIN=build-fix)
    completo_fix)     opciones completo ;;
    # techo de A(ii): multiplicadores frescos en cada nodo (Ipopt en todos los nodos, cota revisada siempre)
    techo_a2)         echo "$comun $relax $ipopt --ipopt-freq 1 --cvx-close --cvx-backoff=0 --cvx-test 2" ;;
    # control del techo: Ipopt en todos los nodos SIN cota lagrangiana (separa el efecto de la mejor cota superior)
    techo_ub)         echo "$comun $relax $ipopt --ipopt-freq 1" ;;
    *) echo "brazo desconocido: $1" >&2; exit 1 ;;
  esac
}
export -f opciones; export BIN TLIM C

correr_brazo() {
  b=$1; o=$(opciones $b); out=resultados/$b.csv
  for g in easy medium hard unsolved; do
    python3 $C/scripts/correr.py --grupo $g --timeout $TLIM --formato json --kkt-auto \
      --features ibex-features --ibexopt "$BIN" --opciones "$o" --salida $out $C/../../benchs/optim/$g/*.bch
  done
  python3 $C/scripts/correr.py --grupo familias --timeout $TLIM --corte 2 --formato json --kkt-auto \
    --features ibex-features --ibexopt "$BIN" --opciones "$o" --salida $out $C/instancias/*.bch
}
export -f correr_brazo

printf '%s\n' ${@:-ref relax ipopt ipopt_cvx relax_ipopt completo} | xargs -P $JOBS -I{} bash -c 'correr_brazo {} > resultados/{}.log 2>&1'
