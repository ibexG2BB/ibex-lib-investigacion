#!/bin/bash
# Pack the F4 raw logs (data/, gitignored) into one archive that can be copied out of the
# machine, with a manifest and SHA-256 checksums to verify the copy.
# While the F4 code is not committed, also pack a snapshot of the working tree
# (tracked changes as a patch against HEAD + untracked, non-ignored files), so that the
# code that produced the data is not lost with the container.
#
# usage: export_data.sh [outdir]          (default outdir: export, also gitignored)
#
# Produces in <outdir>:
#   f4_data_<head>.tar            data/ (logs are .csv.gz / .jsonl.gz) + data/MANIFEST.txt
#   f4_data_<head>.tar.sha256
#   MANIFEST.txt                  one line per log: sha256, size, path
#   f4_worktree_<head>.tar.gz     only if the working tree has changes:
#                                   worktree.patch  (git diff HEAD, binary-safe)
#                                   untracked files, repo-relative paths
#                                   HEAD.txt        (base commit, branch, status)
#   f4_worktree_<head>.tar.gz.sha256
#
# Restore the data (from experiments/lsmear_f4):
#   sha256sum -c f4_data_<head>.tar.sha256
#   tar -xf f4_data_<head>.tar                       # recreates data/
#   awk '{print $1"  "$3}' data/MANIFEST.txt | sha256sum -c --quiet   # check every log
# Restore the code (from the repo root, on a clean checkout of <head>):
#   mkdir /tmp/wt && tar -xzf f4_worktree_<head>.tar.gz -C /tmp/wt
#   git apply /tmp/wt/worktree.patch
#   (cd /tmp/wt && tar -cf - --exclude=worktree.patch --exclude=HEAD.txt .) | tar -xf -
set -euo pipefail
cd "$(dirname "$0")"
OUT=${1:-export}
[ -d data ] || { echo "no data/ directory" >&2; exit 1; }
HEAD=$(git rev-parse --short HEAD)
mkdir -p "$OUT"

# --- data ---
NAME=f4_data_${HEAD}.tar
find data -type f \( -name '*.csv.gz' -o -name '*.jsonl.gz' \) | sort | xargs sha256sum | while read -r h f; do
  printf "%s  %10d  %s\n" "$h" "$(stat -c %s "$f")" "$f"
done > "$OUT/MANIFEST.txt"
others=$(find data -type f ! -name '*.csv.gz' ! -name '*.jsonl.gz' ! -name MANIFEST.txt | wc -l)
[ "$others" -eq 0 ] || { echo "data/ has $others files that are not .csv.gz/.jsonl.gz; gzip them first" >&2; exit 1; }
cp "$OUT/MANIFEST.txt" data/MANIFEST.txt
tar -cf "$OUT/$NAME" data
rm data/MANIFEST.txt
(cd "$OUT" && sha256sum "$NAME" > "$NAME.sha256")
echo "data files: $(wc -l < "$OUT/MANIFEST.txt")"

# --- working-tree snapshot (only if there are uncommitted changes) ---
ROOT=$(git rev-parse --show-toplevel)
if [ -n "$(git -C "$ROOT" status --porcelain)" ]; then
  WT=$(mktemp -d)
  git -C "$ROOT" diff --binary HEAD > "$WT/worktree.patch"
  { echo "base: $(git rev-parse HEAD)"; echo "branch: $(git branch --show-current)";
    echo "date: $(date -u +%FT%TZ)"; git -C "$ROOT" status --short; } > "$WT/HEAD.txt"
  (cd "$ROOT" && git ls-files --others --exclude-standard -z | tar -cf - --null -T -) | tar -xf - -C "$WT"
  WNAME=f4_worktree_${HEAD}.tar.gz
  tar -czf "$OUT/$WNAME" -C "$WT" .
  rm -rf "$WT"
  (cd "$OUT" && sha256sum "$WNAME" > "$WNAME.sha256")
fi
ls -l "$OUT"
