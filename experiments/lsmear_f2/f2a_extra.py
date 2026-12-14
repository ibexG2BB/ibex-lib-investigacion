#!/usr/bin/env python3
"""
F2a: complements to the planned analysis, computed from the per-variable sample (*.var.csv.gz).
Items marked [planned] refine PREREG_F2a.md section 9 (e: linear-only variables);
items marked [not planned] were added after looking at the first results.

usage: python3 -I f2a_extra.py <dual_dir> <out_dir>
"""
import sys, os, glob
import numpy as np, pandas as pd
dual_dir, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
L = []
def say(s=""): print(s); L.append(s)
V, Dd = [], []
for f in sorted(glob.glob(os.path.join(dual_dir, "*.var.csv.gz"))):
    base = os.path.basename(f)[:-len(".var.csv.gz")]
    v = pd.read_csv(f)
    if not len(v): continue
    v["inst"] = base.split("__")[-2]; v["run"] = base
    d = pd.read_csv(f.replace(".var.csv.gz", ".dec.csv.gz"), usecols=["dec", "n", "v1_win", "v2_win", "v3_win"])
    d["run"] = base
    V.append(v); Dd.append(d)
V = pd.concat(V, ignore_index=True); Dd = pd.concat(Dd, ignore_index=True)
V = V.merge(Dd, on=["run", "dec"])
V["is_y"] = V.j == V.n - 1
say(f"sampled per-variable rows: {len(V)} from {V.groupby(['run','dec']).ngroups} decisions")

E = V[V.elig == 1]
lx = E[(E.lin == 1) & ~E.is_y]
say("\n[planned, refines 9e] linear-only variables, x only (y excluded)")
say(f"   eligible x variables that are linear-only: {len(lx)} of {(~E.is_y).sum()} ({100*len(lx)/max(1,(~E.is_y).sum()):.2f} %)")
if len(lx):
    w = lx.w.values
    say(f"   V2 == 0 (<= 1e-12 * max(1,w)): {100*(lx.V2 <= 1e-12*np.maximum(1,w)).mean():.2f} %;  V3 == 0: {100*(lx.V3 <= 1e-12*np.maximum(1,w)).mean():.2f} %")
    rel = np.abs(lx.V1 - w*np.abs(lx.rc)) / np.maximum(1e-300, np.maximum(lx.V1, w*np.abs(lx.rc)))
    say(f"   V1 == w*|r_j| (rel <= 1e-9 or both <= 1e-12): {100*((rel <= 1e-9) | ((lx.V1 <= 1e-12) & (w*np.abs(lx.rc) <= 1e-12))).mean():.2f} %")
    say(f"   V1 > 1e-10 (would be a candidate): {100*(lx.V1 > 1e-10).mean():.2f} %; V0 == w*|mu|: "
        f"{100*(np.abs(lx.V0 - w*np.abs(lx.mu)) <= 1e-9*np.maximum(1, lx.V0)).mean():.2f} %")
win = E[E.j == E.v1_win]
say(f"   sampled decisions where the V1 winner is a linear-only x: {100*((win.lin == 1) & ~win.is_y).sum()/max(1,len(win)):.3f} %")

say("\n[not planned] where SoPlex leaves the bound multiplier, by bound side and basis status")
M = V[(np.abs(V.mu) > 1e-10)].copy()
M["side"] = np.where(np.isclose(M.x, M.lb, rtol=0, atol=1e-9*np.maximum(1, np.abs(M.lb))), "lower",
             np.where(np.isclose(M.x, M.ub, rtol=0, atol=1e-9*np.maximum(1, np.abs(M.ub))), "upper", "?"))
M["mu_on"] = np.where(np.abs(M.rc) <= 1e-10, "row", np.where(np.abs(M.pirow) <= 1e-10, "column", "both"))
say(pd.crosstab([M.inst], [M.side, M.mu_on]).to_string())
say(pd.crosstab(M["mu_on"], [M.cstat, M.rstat], rownames=["mu on"], colnames=["col status", "bound-row status"]).to_string())
open(os.path.join(out, "extra.txt"), "w").write("\n".join(L) + "\n")
