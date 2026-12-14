#!/usr/bin/env python3
"""
Prefix identity of two sets of E1 bisection logs of time-limited runs (I3 in PREREG_F2a.md).

usage: python3 -I prefix_identity.py <ref_dir> <cand_dir> [label]
For every <name>.csv.gz present in both directories, the rows of the shorter log must be
exactly the first rows of the longer one (all columns, as text). With a CPU time limit the
two searches stop at different points, but up to there they must be the same search.
"""
import sys, os, glob, gzip
ref, cand = sys.argv[1], sys.argv[2]
label = sys.argv[3] if len(sys.argv) > 3 else ""
ok = n = 0
for f in sorted(glob.glob(os.path.join(cand, "*.csv.gz"))):
    g = os.path.join(ref, os.path.basename(f))
    if not os.path.exists(g): continue
    a = gzip.open(g, "rt").read().splitlines(); b = gzip.open(f, "rt").read().splitlines()
    k = min(len(a), len(b)); n += 1
    first_diff = next((i for i in range(k) if a[i] != b[i]), None)
    if first_diff is None: ok += 1
    print(f"  {os.path.basename(f)}: ref rows {len(a)-1}, cand rows {len(b)-1}, common prefix {k-1} rows: "
          + ("IDENTICAL" if first_diff is None else f"DIFFERENT at line {first_diff}"))
print(f"{label} prefix-identical: {ok}/{n}")
sys.exit(0 if ok == n else 1)
