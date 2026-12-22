#!/bin/bash
# F5-3a: descarga reproducible de archivos públicos de MINLPLib (https://www.minlplib.org, licencia CC-BY 4.0,
# verificada en el pie de página del sitio el 2026-12-22; PREREG_F5-3a.md §2).
#
#   fetch_minlplib.sh page <lista de nombres> <dir_salida>   -> <dir>/<nombre>.html   (página de la instancia)
#   fetch_minlplib.sh nl   <lista de nombres> <dir_salida>   -> <dir>/<nombre>.nl     (modelo en formato AMPL .nl)
#
# Descarga secuencial (una petición a la vez, pausa de 0,2 s), sin sobrescribir archivos existentes. Escribe
# <dir>/MANIFEST.sha256 (sha256 de cada archivo) y <dir>/FETCH_LOG.txt (fecha, URL base, código HTTP por archivo).
# Los archivos descargados son datos no confiables: el directorio de salida debe ser nuevo y vacío, y los scripts
# que los leen se ejecutan con python3 -I desde otro directorio. Nunca modifica un modelo.
set -uo pipefail
KIND="${1:?usage: $0 page|nl <list> <out_dir>}"; LIST=$(readlink -f "${2:?}"); OUT="${3:?}"
case "$KIND" in page) URL='https://www.minlplib.org/%s.html'; EXT=html ;; nl) URL='https://www.minlplib.org/nl/%s.nl'; EXT=nl ;;
  *) echo "kind must be page or nl" >&2; exit 1 ;; esac
mkdir -p "$OUT"; cd "$OUT" || exit 1
echo "# $(date -u +%FT%TZ) kind=$KIND base=$(printf "$URL" '<name>') list_sha256=$(sha256sum "$LIST" | cut -d' ' -f1)" >> FETCH_LOG.txt
fail=0
while read -r n; do
  [ -z "$n" ] && continue; case "$n" in \#*) continue ;; esac
  f="$n.$EXT"; [ -s "$f" ] && continue
  code=$(curl -sS -m 120 -o "$f.part" -w '%{http_code}' "$(printf "$URL" "$n")") || code="curl_error"
  if [ "$code" = "200" ] && [ -s "$f.part" ]; then mv "$f.part" "$f"; else rm -f "$f.part"; fail=$((fail + 1)); fi
  echo "$n $code" >> FETCH_LOG.txt
  sleep 0.2
done < "$LIST"
sha256sum -- *."$EXT" > MANIFEST.sha256
echo "archivos: $(wc -l < MANIFEST.sha256); fallos: $fail"
[ "$fail" -eq 0 ]
