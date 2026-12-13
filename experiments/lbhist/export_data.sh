#!/bin/bash
# Pack the raw bisection logs (data/) into one archive that can be copied out of
# the machine, with a manifest and SHA-256 checksums to verify the copy.
#
# usage: export_data.sh [outdir] [part_size]
#   outdir     default: export
#   part_size  optional, e.g. 45M: also split the archive into parts of that size
#              (for transfers that limit the file size)
#
# Produces in <outdir>:
#   lbhist_data_<commit>.tar          the archive (the logs are already .csv.gz)
#   lbhist_data_<commit>.tar.sha256   checksum of the archive
#   MANIFEST.txt                      one line per log: sha256, size, path
#   lbhist_data_<commit>.tar.part_*   only if part_size was given
#
# Restore (from experiments/lbhist):
#   cat lbhist_data_<commit>.tar.part_* > lbhist_data_<commit>.tar   # only if split
#   sha256sum -c lbhist_data_<commit>.tar.sha256
#   tar -xf lbhist_data_<commit>.tar                                 # recreates data/
set -euo pipefail
cd "$(dirname "$0")"
OUT=${1:-export}
PART=${2:-}
[ -d data ] || { echo "no data/ directory" >&2; exit 1; }
COMMIT=$(git rev-parse --short HEAD)
NAME=lbhist_data_${COMMIT}.tar
mkdir -p "$OUT"
find data -type f -name '*.csv.gz' | sort | xargs sha256sum | while read -r h f; do
  printf "%s  %10d  %s\n" "$h" "$(stat -c %s "$f")" "$f"
done > "$OUT/MANIFEST.txt"
cp "$OUT/MANIFEST.txt" data/MANIFEST.txt
tar -cf "$OUT/$NAME" data
rm data/MANIFEST.txt
(cd "$OUT" && sha256sum "$NAME" > "$NAME.sha256")
if [ -n "$PART" ]; then
  rm -f "$OUT/$NAME".part_*
  (cd "$OUT" && split -b "$PART" -d "$NAME" "$NAME.part_" && sha256sum "$NAME".part_* > "$NAME.parts.sha256")
fi
echo "files: $(wc -l < "$OUT/MANIFEST.txt")"
ls -l "$OUT"
