#!/bin/bash
# F5-3a paso 2 (PREREG_F5-3a.md §5): convierte los .nl de MINLPLib descargados (lists/download_nl.txt), valida cada
# conversión contra la ASL y calcula las firmas invariantes por permutación de los archivos convertidos. Ninguna
# corrida de optimización. Las mismas herramientas y tolerancias que F5-2a (run_f52a_convert.sh), sin cambios.
#
# usage: run_f53a_convert.sh <bin_dir con nl2bch, nlcheck, bchsig de F5-2a> <dir de .nl (salida de fetch_minlplib.sh nl)>
set -uo pipefail
BIN=$(readlink -f "$1"); NL=$(readlink -f "$2"); HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(git -C "$HERE" rev-parse --show-toplevel)
OUTB=$HERE/bch; R=$HERE/../results/f53a; mkdir -p "$OUTB" "$R/convert" "$R/check"
# herramientas congeladas de F5-2a (PREREG_F5-2a.md, prereg_hashes_f52a.txt)
declare -A WANT=([nl2bch]=fbcbf86a8c59073d79007c5a8224dc4e8ab63ebdfef8f6d4142ca38ce089e5a9
                 [nlcheck]=30450c0b6044f5b8d0850f966e8adba4a7887d27d52a8003f8bf7b556be444e7
                 [bchsig]=f5084990390d650f83b10ebc244236f1b16c4cf3025ff08b06f8942eef34d865)
for t in nl2bch nlcheck bchsig; do
  [ "$(sha256sum "$BIN/$t" | cut -d' ' -f1)" = "${WANT[$t]}" ] || { echo "$t no es el binario congelado de F5-2a" >&2; exit 1; }
done
# los .nl deben ser exactamente los descargados (manifiesto de fetch_minlplib.sh) y estar todos
( cd "$NL" && sha256sum -c --quiet MANIFEST.sha256 ) || { echo "los .nl no coinciden con su MANIFEST.sha256" >&2; exit 1; }
missing=0
while read -r n; do [ -s "$NL/$n.nl" ] || { echo "falta $n.nl" >&2; missing=1; }; done < "$HERE/lists/download_nl.txt"
[ $missing -eq 0 ] || exit 1
# cada paso se ejecuta una vez (sin sobrescribir)
[ -z "$(ls -A "$R/convert")" ] || { echo "$R/convert no está vacío: la conversión se ejecuta una sola vez" >&2; exit 1; }
cp "$NL/MANIFEST.sha256" "$R/nl_MANIFEST.sha256"
echo "convert start $(date -u +%FT%TZ) nl_manifest_sha=$(sha256sum "$NL/MANIFEST.sha256" | cut -d' ' -f1)" >> "$R/runs_log.txt"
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
sed "s#^#$NL/#; s#\$#.nl#" "$HERE/lists/download_nl.txt" | xargs -P 4 -I{} bash -c 'conv_one {}'
# firmas de los convertidos (las de benchs/optim y COCONUT son las de F5-2a: results/f52a/sig_*.tsv)
( for f in $(ls "$OUTB"/*.bch); do "$BIN/bchsig" "$f" | sed "s#$ROOT/##"; done ) > "$R/sig_minlplib.tsv"
echo "convert end $(date -u +%FT%TZ)" >> "$R/runs_log.txt"
echo done
