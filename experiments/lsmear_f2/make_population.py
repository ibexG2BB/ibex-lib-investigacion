#!/usr/bin/env python3
"""
F2b population (PREREG_F2b.md section 4), from BASELINE runs only (C1 off).

usage: python3 -I make_population.py <screen.tsv> <A_base.tsv> <B_base.tsv> <out.tsv>
  affected : lsm_goal_skips > 0 in the baseline screen (seed 1, 30 s), or in the A/B baseline runs
  trivial  : nb_cells < 50 in the baseline screen
  sets     : diag (affected, in A or B), eval (affected, non-trivial, not in A or B),
             trivial (affected, trivial, not in A or B), unaffected (the rest)
Also reports the static prediction (objective written as 'minimize <var>;').
"""
import sys, re
import pandas as pd
screen, a_tsv, b_tsv, out = sys.argv[1:5]
def load(p):
    rows = []
    for line in open(p):
        if line.startswith("RESULT"):
            rows.append(dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv))
    return pd.DataFrame(rows)
S = load(screen); A = load(a_tsv); B = load(b_tsv)
for df in (S, A, B):
    for c in ["nb_cells", "lsm_goal_skips", "lsm_getdual"]:
        if c in df: df[c] = pd.to_numeric(df[c], errors="coerce")
inA = set(A.file); inB = set(B.file)
skipsAB = pd.concat([A, B]).groupby("file").lsm_goal_skips.sum()
static_re = re.compile(r"^\s*minimize\s+-?\s*[A-Za-z_][A-Za-z_0-9]*\s*;", re.M)
rows = []
for t in S.itertuples():
    f = t.file
    skips = t.lsm_goal_skips if pd.notna(t.lsm_goal_skips) else 0
    aff = skips > 0 or skipsAB.get(f, 0) > 0
    static = bool(static_re.search(open(f).read()))
    triv = t.nb_cells < 50
    if not aff: s = "unaffected"
    elif f in inA or f in inB: s = "diag"
    elif triv: s = "trivial"
    else: s = "eval"
    rows.append(dict(file=f, set=s, screen_status=t.status, screen_cells=int(t.nb_cells) if pd.notna(t.nb_cells) else -1,
                     screen_goal_skips=int(skips), screen_getdual=int(t.lsm_getdual) if pd.notna(t.lsm_getdual) else -1,
                     static_minimize_var=int(static), in_A=int(f in inA), in_B=int(f in inB)))
P = pd.DataFrame(rows).sort_values(["set", "screen_cells"])
P.to_csv(out, sep="\t", index=False)
print(P.set.value_counts().to_string())
aff = P[P.set != "unaffected"]
print("affected but not predicted statically:", list(aff[aff.static_minimize_var == 0].file))
print("predicted statically but not affected:", list(P[(P.set == "unaffected") & (P.static_minimize_var == 1)].file))
for s in ["diag", "eval", "trivial"]:
    sub = P[P.set == s]
    print(f"{s}: " + ", ".join(f"{r.file.split('/',2)[2][:-4]}({r.screen_cells})" for r in sub.itertuples()))
