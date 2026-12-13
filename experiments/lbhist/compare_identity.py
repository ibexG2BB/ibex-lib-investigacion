#!/usr/bin/env python3
"""
Identity test: two sets of RESULT lines must give exactly the same search.

usage: compare_identity.py <reference.tsv> <candidate.tsv> [label]

For each (file, seed) present in both files, compares as strings (17 significant
digits): status, nb_cells, uplo, loup, rel_prec, abs_prec, loup_point.
Runs that stopped on the time limit (TIME_OUT) are skipped: the number of cells
reached at a CPU time limit depends on speed, not on the decisions.
Exit code 0 if every compared run is identical, 1 otherwise.
"""
import sys

FIELDS = ["status", "nb_cells", "uplo", "loup", "rel_prec", "abs_prec", "loup_point"]


def load(path):
    runs = {}
    for line in open(path):
        if not line.startswith("RESULT"):
            continue
        d = dict(t.split("=", 1) for t in line.rstrip("\n").split("\t")[1:])
        runs[(d["file"], d.get("seed", "?"))] = d
    return runs


def main():
    ref, cand = load(sys.argv[1]), load(sys.argv[2])
    label = sys.argv[3] if len(sys.argv) > 3 else ""
    common = sorted(set(ref) & set(cand))
    compared = identical = skipped = 0
    diffs = []
    for k in common:
        a, b = ref[k], cand[k]
        if "TIME_OUT" in (a.get("status"), b.get("status")):
            skipped += 1
            continue
        compared += 1
        bad = [f for f in FIELDS if a.get(f) != b.get(f)]
        if bad:
            diffs.append((k, bad, {f: (a.get(f), b.get(f)) for f in bad}))
        else:
            identical += 1
    only = len(set(ref) ^ set(cand))
    print("%s compared=%d identical=%d different=%d skipped_timeout=%d unmatched=%d"
          % (label, compared, identical, len(diffs), skipped, only))
    for k, bad, vals in diffs[:20]:
        print("  DIFF", k, bad, vals)
    sys.exit(0 if not diffs else 1)


if __name__ == "__main__":
    main()
