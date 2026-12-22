#!/usr/bin/env bash
# F5-2: downloadable, verifiable backup of the raw data (outside git), as for F5-1 (export/descarga_F5-1).
# Run ONLY after all phases have finished (it uses CPU and disk; never during the timed runs).
#
# usage (from experiments/lsmear_f5/): f52/backup_f52.sh
#   export/f52_data_<commit>.tar         data/f52/ as is (logs already gzip-compressed; frozen binary copy)
#   export/f52_results_<commit>.tar.xz   results/f52/ (raw RESULT lines, logs of the drivers, analysis outputs)
#   export/MANIFEST_F5-2.txt             sha256, size and path of every file inside both archives
#   export/descarga_F5-2/                F5-2_respaldo_<commit>.tar in 95 MiB parts + SHA256SUMS + LEEME_RESTAURAR.txt
# Then a restore test: join the parts, check every sha256, extract into a temporary directory and compare each file
# with MANIFEST_F5-2.txt and with the original. The result goes to export/descarga_F5-2/PRUEBA_RESTAURACION.txt.
set -euo pipefail
cd "$(dirname "$0")/.."
if pgrep -f 'run_f52.sh' > /dev/null || pgrep -f '^[^ ]*/f4_run ' > /dev/null; then
  echo "F5-2 is still running: no backup now" >&2; exit 1
fi
C=$(git rev-parse --short=9 HEAD)
E=export; D=$E/descarga_F5-2; mkdir -p $E $D
DT=$E/f52_data_$C.tar; RT=$E/f52_results_$C.tar.xz; P=F5-2_respaldo_$C.tar
tar --sort=name --owner=0 --group=0 --numeric-owner -cf $DT data/f52
tar --sort=name --owner=0 --group=0 --numeric-owner -cf - results/f52 | xz -9 -T2 > $RT
( cd $E && sha256sum "$(basename $DT)" > "$(basename $DT).sha256" && sha256sum "$(basename $RT)" > "$(basename $RT).sha256" )
{
  echo "# F5-2: respaldo de los datos crudos (fuera de git). sha256, tamaño en bytes, ruta. Generado el $(date -u +%F)."
  echo "# Base: commit $C de exp/lsmear-f5. data/f52/ está en $(basename $DT); results/f52/, en $(basename $RT)."
  echo "#"
  echo "# --- $(basename $DT) ---"
  find data/f52 -type f | sort | while read -r f; do printf '%s %12d  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c %s "$f")" "$f"; done
  echo "# --- $(basename $RT) ---"
  find results/f52 -type f | sort | while read -r f; do printf '%s %12d  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c %s "$f")" "$f"; done
} > $E/MANIFEST_F5-2.txt
rm -f $D/$P.part-*
tar --owner=0 --group=0 --numeric-owner -cf $E/$P -C $E "$(basename $DT)" "$(basename $DT).sha256" \
    "$(basename $RT)" "$(basename $RT).sha256" MANIFEST_F5-2.txt
cp f52/LEEME_RESTAURAR_F5-2.txt $D/LEEME_RESTAURAR.txt
sed -i "s/@C@/$C/g" $D/LEEME_RESTAURAR.txt
split -b 95M -a 2 $E/$P $D/$P.part-
( cd $D && sha256sum $P.part-* > SHA256SUMS && sha256sum ../$P | sed "s#../$P#$P#" >> SHA256SUMS )
rm -f $E/$P

# ---- restore test ----
T=$(mktemp -d)
{
  echo "Prueba de restauración de $P ($(date -u +%FT%TZ))"
  ( cd $D && sha256sum -c --ignore-missing SHA256SUMS )
  cat $D/$P.part-* > $T/$P
  ( cd $T && grep " $P\$" "$OLDPWD/$D/SHA256SUMS" | sha256sum -c - )
  mkdir $T/x && tar -xf $T/$P -C $T/x
  ( cd $T/x && sha256sum -c "$(basename $DT).sha256" && sha256sum -c "$(basename $RT).sha256" )
  mkdir $T/y && tar -xf $T/x/$(basename $DT) -C $T/y && xz -dc $T/x/$(basename $RT) | tar -xf - -C $T/y
  n=0; bad=0
  while read -r h s f; do
    case "$h" in \#*) continue;; esac
    n=$((n + 1))
    [ "$(sha256sum "$T/y/$f" | cut -d' ' -f1)" = "$h" ] && cmp -s "$T/y/$f" "$f" || { bad=$((bad + 1)); echo "DIFERENTE: $f"; }
  done < $E/MANIFEST_F5-2.txt
  echo "archivos comprobados contra MANIFEST y contra el original: $n; diferentes: $bad"
  [ "$bad" = 0 ] && echo "RESTAURACIÓN: CORRECTA" || echo "RESTAURACIÓN: FALLA"
} 2>&1 | tee $D/PRUEBA_RESTAURACION.txt
rm -rf $T
ls -la $D
