#!/bin/bash
# F5-3a (PREREG_F5-3a.md §6-§8): corridas SOLO con V1. f4_run congelado, SIN --v2/--v2n y sin registros, semilla 1,
# 60 s, 4 en paralelo, límite de memoria virtual de 3 GB por proceso (protocolo de F4-2a y F5-2a, sin cambios).
#
#   run_f53a_screen.sh <f4_run> <dir .nl> g2      G2 análogo: las 12 compartidas, convertidas y originales
#                                                 -> results/f53a/g2_conv_s1_t60.tsv, g2_orig_s1_t60.tsv; f53a_g2.py
#   run_f53a_screen.sh <f4_run> <dir .nl> g2a3    criterios de A3 (no corre optimización): certificado exacto del
#                                                 modelo fuente de los fallos de G2 y reclasificación (f53a_g2_a3.py)
#   run_f53a_screen.sh <f4_run> <dir .nl> screen  cribado de las VALIDADAS (lists/screen_validated.txt), solo si G2 o
#                                                 G2-A3 pasaron -> results/f53a/screen_s1_t60.tsv; luego
#                                                 f53a_select.py, certificados de las INFEASIBLE y f53a_power.py
# Cada salida se escribe una vez (sin sobrescribir). Nunca corre V2.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
B=$(readlink -f "${1:?usage: $0 <f4_run> <nl_dir> g2|g2a3|screen}"); NL=$(readlink -f "${2:?}"); MODE="${3:?}"
F4=$HERE/../../lsmear_f4; R=$HERE/../results/f53a; mkdir -p "$R"
want=$(awk '/bin_f4\/f4_run/{print $1}' "$F4/freeze_v2n.txt")
have=$(sha256sum "$B" | cut -d' ' -f1)
[ "$want" = "$have" ] || { echo "binary sha $have != frozen $want" >&2; exit 1; }
cmp -s "$NL/MANIFEST.sha256" "$R/nl_MANIFEST.sha256" || { echo "el dir de .nl no es el convertido" >&2; exit 1; }
LOG=$R/runs_log.txt
run() {   # <list> <out.tsv>
  [ -e "$2" ] && { echo "$2 exists: each run set is executed once (no overwrite)" >&2; exit 1; }
  echo "start $(basename "$2") $(date -u +%FT%TZ) binary_sha=$have load=$(cat /proc/loadavg) nproc=$(nproc)" >> "$LOG"
  ( ulimit -v 3145728; unset E1DIR DUALDIR EXTRA; "$F4/run_f4.sh" "$B" "$1" "1" 60 "$2" 4 )
  echo "end $(basename "$2") $(date -u +%FT%TZ)" >> "$LOG"
}
cert() {  # <out.tsv> <names...>: certificado del modelo fuente desde el .nl descargado
  local out=$1; shift
  local files=(); for n in "$@"; do files+=("$NL/$n.nl"); done
  ( cd "$HERE/../../.." && python3 -I experiments/lsmear_f5/f52a/f52a_source_cert.py "$out" --nl "${files[@]}" )
}
case "$MODE" in
  g2)
    run "$HERE/lists/g2_converted.txt" "$R/g2_conv_s1_t60.tsv"
    run "$HERE/lists/g2_original.txt" "$R/g2_orig_s1_t60.tsv"
    cd "$HERE/../.." && python3 -I lsmear_f5/f53a/f53a_g2.py ;;
  g2a3)
    [ -e "$R/g2_a3_report.txt" ] && { echo "g2_a3_report.txt exists: written once" >&2; exit 1; }
    fails=$(awk -F, 'NR>1 && $2!="True"{print $1}' "$R/g2.csv")
    [ -n "$fails" ] && cert "$R/g2_a3_cert.tsv" $fails
    cd "$HERE/../.." && python3 -I lsmear_f5/f53a/f53a_g2_a3.py ;;
  screen)
    grep -q '^G2: PASA' "$R/g2_report.txt" || grep -q '^G2-A3: PASA' "$R/g2_a3_report.txt" 2>/dev/null \
      || { echo "neither G2 nor G2-A3 passed: no screen (PREREG_F5-3a §6)" >&2; exit 1; }
    run "$HERE/lists/screen_validated.txt" "$R/screen_s1_t60.tsv"
    cd "$HERE/../.." && python3 -I lsmear_f5/f53a/f53a_select.py
    inf=$(python3 -I -c "import csv,sys; print(' '.join(r['inst'] for r in csv.DictReader(open(sys.argv[1])) if r['status']=='INFEASIBLE'))" "$R/population.csv")
    if [ -n "$inf" ]; then cert "$R/screen_infeasible_cert.tsv" $inf; fi
    python3 -I lsmear_f5/f53a/f53a_power.py ;;
  *) echo "mode must be g2, g2a3 or screen" >&2; exit 1 ;;
esac
