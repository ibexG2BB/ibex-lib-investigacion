#!/usr/bin/env python3
"""Post-F3 diagnostic of the V2-Guard proposal. NOT pre-registered; uses only existing logs, no new run.

Logs used (all produced before this analysis; nothing is re-run):
  V2 trajectory: experiments/lsmear_f3/data/verif/{e1,dual}   (F3 verification runs, V2 active)
  V1 trajectory: experiments/lsmear_f2/data/f2a/{A,B}/{e1,dual} (F2a runs, original LSmear)
On each LP-optimal decision the dual log has the passive selections v1/v0/v2/v3 computed on the SAME LP
(ibex_LSmearDualLog.cpp:252-253, same filter > 1e-10 and the same y rules as ibex_LSmear.cpp:185,195).

Questions:
  G1  On the V2 trajectory: where would the guard act (V2 has an optimal LP but no winner), what would
      it choose (V1 winner, V0 winner, SSR), and does that differ from what V2 did (SSR)?
      If the guard never acts on a run, V2-Guard's run is identical to V2's (same decisions -> same tree).
  G2  bearing: how much of the V2 tree is above the first guard action of its branch?
  G3  On the V1 trajectory: where would the guard differ from V1?
  G4  Numerical noise: are the tiny V2 scores of x above the rounding noise of their computation? What would a zero
      test based on that rounding floor (instead of the absolute 1e-10) change?
  G5  Scale: score of y vs best x in the guard decisions.

usage: python3 -I guard_diag.py <repo_root> <outdir>
"""
import sys, os, gzip, json, math
import numpy as np
import pandas as pd

ROOT = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
V2DIR = os.path.join(ROOT, "experiments/lsmear_f3/data/verif")
V1DIRS = [os.path.join(ROOT, "experiments/lsmear_f2/data/f2a", g) for g in ("A", "B")]
INST = [("H", "medium__ex2_1_7"), ("H", "medium__ex2_1_8"), ("H", "medium__ex2_1_9"),
        ("H", "medium__bearing"), ("H", "medium__himmel16"),
        ("L", "hard__ex8_5_1bis"), ("L", "medium__ex6_2_12"),
        ("D", "easy__ex7_2_3"), ("D", "hard__sambal")]
SEEDS = (1, 2, 3)
U = 2.0**-53  # unit roundoff (double)
lines = []


def say(s=""):
    print(s)
    lines.append(s)


def v1dir(inst):
    for d in V1DIRS:
        if os.path.exists(os.path.join(d, "e1", f"{inst}__s1.csv.gz")):
            return d
    raise FileNotFoundError(inst)


def load(d, inst, s):
    e1 = pd.read_csv(os.path.join(d, "e1", f"{inst}__s{s}.csv.gz"))
    dec = pd.read_csv(os.path.join(d, "dual", f"{inst}__s{s}.dec.csv.gz"))
    var = pd.read_csv(os.path.join(d, "dual", f"{inst}__s{s}.var.csv.gz"))
    return e1, dec, var


def tree_taint(e1, trig_rows):
    """For each E1 row (one bisection of cell `node`), True if an ancestor bisection is a guard action."""
    parent_row = {}
    for r in e1.itertuples(index=False):
        parent_row[int(r.L_id)] = int(r.row)
        parent_row[int(r.R_id)] = int(r.row)
    tainted = {}
    trig = set(trig_rows)
    out = np.zeros(len(e1), dtype=bool)
    for idx, r in enumerate(e1.itertuples(index=False)):
        p = parent_row.get(int(r.node))
        t = False if p is None else (tainted[p] or p in trig)
        tainted[int(r.row)] = t
        out[idx] = t
    return out


# ---------------------------------------------------------------- G1 + G2 (V2 trajectory)
say("=" * 100)
say("G1. V2 trajectory (F3 verification runs): decisions where V2-Guard would act")
say("    trigger = LP optimal and V2 has no winner (path 4 = SSR 'no lvar'); y = goal variable = n-1")
say("    g_V1 = V1 winner on the same LP (else SSR); g_V0 = V0 winner (else SSR)")
say("=" * 100)
hdr = ("inst", "s", "bis", "lp_opt", "trig", "k0", "y_only", "v1_ok", "v1_is_y", "g1!=ssr",
       "v0_ok", "v0_is_y", "v0==v1", "ssr_is_y", "1st_trig_row", "1st_trig_depth", "above_trig")
rows_g1 = []
say("%-18s %s" % ("", " ".join("%8s" % h for h in hdr[1:])))
trig_all = []
for stratum, inst in INST:
    for s in SEEDS:
        e1, dec, var = load(V2DIR, inst, s)
        n = int(dec.n.iloc[0]) if len(dec) else None
        y = n - 1 if n else -1
        e1i = e1.set_index("row")
        t = dec[dec.lvar == -1].copy()
        t["ssr_var"] = e1i.loc[t.bis, "var"].values
        t["path"] = e1i.loc[t.bis, "path"].values
        t["depth"] = e1i.loc[t.bis, "depth"].values
        assert (t.path == 4).all()
        assert ((e1.path == 4).sum() == len(t))
        g1 = np.where(t.v1_win >= 0, t.v1_win, t.ssr_var)
        g0 = np.where(t.v0_win >= 0, t.v0_win, t.ssr_var)
        k0 = int((t.v2_k == 0).sum())
        yonly = int(((t.v2_k == 1)).sum())
        trig_rows = t.bis.astype(int).tolist()
        taint = tree_taint(e1, trig_rows)
        above = int((~taint).sum())
        first_row = int(t.bis.min()) if len(t) else -1
        first_depth = int(t.loc[t.bis.idxmin(), "depth"]) if len(t) else -1
        r = dict(stratum=stratum, inst=inst.split("__")[1], s=s, bis=len(e1), lp_opt=len(dec), trig=len(t), k0=k0,
                 y_only=yonly, v1_ok=int((t.v1_win >= 0).sum()), v1_is_y=int((t.v1_win == y).sum()),
                 g1_ne_ssr=int((g1 != t.ssr_var.values).sum()), v0_ok=int((t.v0_win >= 0).sum()),
                 v0_is_y=int((t.v0_win == y).sum()), v0_eq_v1=int((t.v0_win == t.v1_win).sum()),
                 ssr_is_y=int((t.ssr_var == y).sum()), first_trig_row=first_row, first_trig_depth=first_depth,
                 above_trig=above)
        rows_g1.append(r)
        say("%-18s %s" % (r["inst"], " ".join("%8s" % r[h] for h in
                                              ("s", "bis", "lp_opt", "trig", "k0", "y_only", "v1_ok", "v1_is_y",
                                               "g1_ne_ssr", "v0_ok", "v0_is_y", "v0_eq_v1", "ssr_is_y",
                                               "first_trig_row", "first_trig_depth", "above_trig"))))
        if inst.endswith("bearing"):
            t["inst"] = inst; t["s"] = s
            trig_all.append(t)
g1df = pd.DataFrame(rows_g1)
g1df.to_csv(os.path.join(OUT, "g1_v2_trajectory.csv"), index=False)
say()
say("Columns: bis = bisections (E1 rows); lp_opt = LP-optimal decisions; trig = guard actions;")
say("  k0 = no candidate at all; y_only = y is the only candidate (rule k==1 && y);")
say("  v1_ok / v1_is_y = V1 has a winner / the winner is y; g1!=ssr = guard choice differs from what V2 did;")
say("  v0_* = same for V0 (canonical: no bound-row dual); ssr_is_y = SSR chose y;")
say("  above_trig = bisections whose branch has no guard action above them (incl. the guard rows themselves).")
say()
zero = g1df[g1df.trig == 0]
say("Runs where the guard never acts (=> V2-Guard run identical to V2 run, decision by decision): "
    f"{len(zero)}/{len(g1df)}: " + ", ".join(f"{r.inst}/s{r.s}" for r in zero.itertuples()))
say("Note: for D (60 s, partial searches) identity holds only for the part of the search that was logged.")

# ---------------------------------------------------------------- G2 bearing tree structure
say()
say("=" * 100)
say("G2. bearing: V2 tree vs V1 tree; first feasible point; split-robustness of V1's choices")
say("=" * 100)
for s in SEEDS:
    e1v2, decv2, _ = load(V2DIR, "medium__bearing", s)
    e1v1, decv1, _ = load(v1dir("medium__bearing"), "medium__bearing", s)
    y = int(decv2.n.iloc[0]) - 1
    r = g1df[(g1df.inst == "bearing") & (g1df.s == s)].iloc[0]
    trig = set(decv2[decv2.lvar == -1].bis.astype(int))
    taint = tree_taint(e1v2, trig)
    front = e1v2[(~taint) & e1v2.row.isin(trig)]
    say(f"s{s}: V1 bisections {len(e1v1)} (y chosen {int((e1v1['var'] == y).sum())}, "
        f"{100 * (e1v1['var'] == y).mean():.1f} %); V2 bisections {len(e1v2)} "
        f"(y chosen {int((e1v2['var'] == y).sum())}); V2 guard actions {r.trig}")
    say(f"    V2: first guard action of each branch ('frontier'): {len(front)} cells, depth median "
        f"{front.depth.median():.0f} (min {front.depth.min()}, max {front.depth.max()}); bisections below the "
        f"frontier {int(taint.sum())}; above or at it {int((~taint).sum())}")
    for name, e in (("V1", e1v1), ("V2", e1v2)):
        la = np.fmin(e.L_loup_after.values, e.R_loup_after.values)
        fin = np.nanmin(la[np.isfinite(la)]) if np.isfinite(la).any() else np.inf
        first = np.where(la <= fin * (1 + 1e-5))[0]
        say(f"    {name}: final loup {fin:.10g}, first reached (within 1e-5 rel.) at bisection "
            f"{first[0] if len(first) else -1} of {len(e)}")
    for name, e in (("V1", e1v1), ("V2", e1v2)):
        prof = e.groupby(pd.cut(e.depth, [-1, 10, 20, 30, 40, 60, 1000]), observed=False)
        txt = "; ".join(f"d{iv.left + 1}-{iv.right}: n={len(g)} LP={100 * (g.path == 1).mean():.0f}% "
                        f"ssr_nolvar={100 * (g.path == 4).mean():.0f}% y={100 * (g['var'] == y).mean():.0f}%"
                        for iv, g in prof if len(g))
        say(f"    {name} by depth: {txt}")
    m = (decv1.v2_win < 0) & (decv1.v1_win == y)
    ally = decv1.v1_win == y
    say(f"    V1 trajectory: V1 chose y where V2 would fall back: {int(m.sum())}; robust to the split of the bound "
        f"multipliers: {int((decv1[m].robust == 1).sum())} (dual-log column 'robust'). All V1 y-choices: "
        f"{int(ally.sum())}, robust {int((decv1[ally].robust == 1).sum())}")
say("Note: in bearing the first feasible point (loup) appears at the very end of the search, so the number of cells")
say("is essentially the number of cells processed before a feasible point is certified. The part of the V2 tree")
say("above the frontier is NOT a lower bound for a guarded variant (processing order and termination change).")

# ---------------------------------------------------------------- G3 V1 trajectory
say()
say("=" * 100)
say("G3. V1 trajectory (F2a runs): where would V2-Guard differ from V1?")
say("    guard = V2 winner if any, else V1 winner, else SSR. On this trajectory it differs from V1 exactly")
say("    where V2 has a winner different from V1's.")
say("=" * 100)
rows_g3 = []
for stratum, inst in INST:
    for s in SEEDS:
        e1, dec, _ = load(v1dir(inst), inst, s)
        y = int(dec.n.iloc[0]) - 1
        e1i = e1.set_index("row")
        dep = e1i.loc[dec.bis, "depth"].values
        diff = (dec.v2_win >= 0) & (dec.v2_win != dec.v1_win)
        v2fail_v1ok = (dec.v2_win < 0) & (dec.v1_win >= 0)
        rows_g3.append(dict(stratum=stratum, inst=inst.split("__")[1], s=s, lp_opt=len(dec),
                            guard_ne_v1=int(diff.sum()), pct=100 * diff.mean() if len(dec) else 0,
                            mean_depth_diff=float(dep[diff.values].mean()) if diff.any() else float("nan"),
                            v2_fail_v1_ok=int(v2fail_v1ok.sum()),
                            v1_is_y_there=int((v2fail_v1ok & (dec.v1_win == y)).sum()),
                            v1_y_total=int((dec.v1_win == y).sum())))
g3df = pd.DataFrame(rows_g3)
g3df.to_csv(os.path.join(OUT, "g3_v1_trajectory.csv"), index=False)
say(g3df.to_string(index=False, float_format=lambda x: f"{x:.1f}"))
say("Columns: guard_ne_v1 = decisions where the guard would choose V2's (different) winner;")
say("  v2_fail_v1_ok = V2 would fall back but V1 has a winner (guard keeps V1); v1_is_y_there = and it is y.")

# ---------------------------------------------------------------- G4 + G5 numerical noise and scale
say()
say("=" * 100)
say("G4. Rounding noise of the V2 score (all 9 instances, both trajectories; raw samples = first 5 decisions + every")
say("    1000th, with the complete LP and Jacobian). Floor eps_j = (m+3+R) u w_j S_j, where")
say("    S_j = |pi_row_j| + |r_j| + sum_i |dual_i| mag(J_ij). It is a worst-case bound for the m+2 interval terms of the")
say("    score plus SoPlex's r_j = c_j - A^T pi over R rows (u = 2^-53). The logged V2 (the exact IBEX value) comes")
say("    from the .var rows of the same decision.")
say("=" * 100)
cnt = dict(decisions=0, x_rows=0, lin_rows=0, lin_above_eps=0, dropped=0, winner_dropped=0, flips=0,
           flips_at_v2_fallback=0, v2_fallbacks=0, nonlin_max_le_eps=0)
worst_lin = 0.0
rawrows = []
for traj, base in (("V2", V2DIR),) + tuple(("V1", d) for d in V1DIRS):
    for stratum, inst in INST:
        for s in SEEDS:
            p = os.path.join(base, "dual", f"{inst}__s{s}.raw.jsonl.gz")
            if not os.path.exists(p):
                continue
            var = pd.read_csv(os.path.join(base, "dual", f"{inst}__s{s}.var.csv.gz"))
            dec = pd.read_csv(os.path.join(base, "dual", f"{inst}__s{s}.dec.csv.gz")).set_index("dec")
            with gzip.open(p, "rt") as f:
                for line in f:
                    d = json.loads(line)
                    n, m, R, y = d["n"], d["m"], d["R"], d["goal_var"]
                    vr = var[var.dec == d["dec"]].set_index("j")
                    if len(vr) == 0:
                        continue
                    cnt["decisions"] += 1
                    pi = np.array(d["pi"]); rc = np.array(d["rc"]); du = np.array(d["dual"])[n:]
                    Jm = np.maximum(np.abs(np.array(d["J_lb"])), np.abs(np.array(d["J_ub"])))
                    w = np.array(d["box_ub"]) - np.array(d["box_lb"])
                    xs = [j for j in range(n) if d["elig"][j] and j != y]
                    eps = {j: (m + 3 + R) * U * w[j] * (abs(pi[j]) + abs(rc[j]) + float(np.sum(np.abs(du) * Jm[:, j])))
                           for j in xs}
                    V2v = {j: float(vr.loc[j, "V2"]) for j in xs}
                    lin = {j: int(vr.loc[j, "lin"]) for j in xs}
                    fb = bool(dec.loc[d["dec"]].v2_win < 0)
                    cnt["v2_fallbacks"] += int(fb)
                    for j in xs:
                        cnt["x_rows"] += 1
                        rawrows.append(dict(traj=traj, inst=inst, s=s, dec=d["dec"], j=j, lin=lin[j], w=w[j],
                                            V2=V2v[j], eps=eps[j], v2_fallback=int(fb)))
                        if lin[j]:
                            cnt["lin_rows"] += 1
                            cnt["lin_above_eps"] += int(V2v[j] > eps[j])
                            if eps[j] > 0:
                                worst_lin = max(worst_lin, V2v[j] / eps[j])
                        cnt["dropped"] += int(1e-10 < V2v[j] <= eps[j])
                    w2 = int(dec.loc[d["dec"]].v2_win)
                    if w2 >= 0 and w2 != y and V2v[w2] <= eps[w2]:
                        cnt["winner_dropped"] += 1
                    old = any(V2v[j] > 1e-10 for j in xs)
                    new = any(V2v[j] > eps[j] for j in xs)
                    if old != new:
                        cnt["flips"] += 1
                        cnt["flips_at_v2_fallback"] += int(fb)
                    nl = [j for j in xs if not lin[j]]
                    if nl and max((V2v[j] / eps[j]) if eps[j] > 0 else np.inf for j in nl) <= 1:
                        cnt["nonlin_max_le_eps"] += 1
RAW = pd.DataFrame(rawrows)
RAW.to_csv(os.path.join(OUT, "g4_noise_floor_raw.csv.gz"), index=False, compression="gzip")
for k, v in cnt.items():
    say(f"   {k:22s} {v}")
say(f"   max V2/eps over linear-only x rows (exact V2 = 0): {worst_lin:.3g}")
fbn = RAW[(RAW.v2_fallback == 1) & (RAW.lin == 0)]
if len(fbn):
    say(f"   nonlinear x rows in V2-fallback decisions: {len(fbn)}; V2/eps median {np.median(fbn.V2 / fbn.eps):.3g}, "
        f"min {np.min(fbn.V2 / fbn.eps):.3g}; V2 median {fbn.V2.median():.3g}")
say("   dropped = x rows with 1e-10 < V2 <= eps (a floor-only rule would remove a candidate the original filter keeps);")
say("   flips = decisions where 'some x passes' differs between the original filter (1e-10) and the floor;")
say("   nonlin_max_le_eps = decisions where no nonlinear x is above its floor.")

say()
say("=" * 100)
say("G5. bearing, V2 trajectory, sampled .var rows (first 100 decisions + every 10th): scale of y vs x")
say("=" * 100)
recs = []
for s in SEEDS:
    e1, dec, var = load(V2DIR, "medium__bearing", s)
    var = var.merge(dec[["dec", "lvar", "v2_k", "y_ok"]], on="dec")
    var["s"] = s
    var["y"] = int(dec.n.iloc[0]) - 1
    var["trig"] = var.lvar == -1
    recs.append(var)
V = pd.concat(recs)
X = V[(V.elig == 1) & (V.j != V.y)]
for lab, sub in (("linear-only x (exact V2 = 0)", X[X.lin == 1]), ("nonlinear x", X[X.lin == 0])):
    for tl, ss in (("guard decisions", sub[sub.trig]), ("decisions with a V2 winner", sub[~sub.trig])):
        if len(ss):
            say(f"   {lab:30s} {tl:28s} n={len(ss):6d}  V2 median {ss.V2.median():.2e}  q90 {ss.V2.quantile(.9):.2e}  "
                f"exactly 0: {100 * (ss.V2 == 0).mean():.1f} %")
g = X[X.trig].groupby(["s", "dec"]).agg(maxx=("V2", "max")).reset_index()
gy = V[V.trig & (V.j == V.y)][["s", "dec", "V2"]].rename(columns={"V2": "V2y"})
g = g.merge(gy, on=["s", "dec"], how="left")
say(f"   guard decisions sampled: {len(g)}; V2 of y (= w_y): median {g.V2y.median():.3g}, q10 {g.V2y.quantile(.1):.3g}; "
    f"best x: median {g.maxx.median():.3g}; ratio y/best-x median {np.nanmedian(g.V2y / g.maxx):.3g}, "
    f"min {np.nanmin(g.V2y / g.maxx):.3g}")
say(f"   -> if the best x is accepted as a candidate (k >= 2), argmax picks y in {100 * np.mean(g.V2y > g.maxx):.1f} % "
    f"of these decisions.")
V.to_csv(os.path.join(OUT, "g5_bearing_var_sample.csv.gz"), index=False, compression="gzip")
if trig_all:
    pd.concat(trig_all).to_csv(os.path.join(OUT, "g1_bearing_guard_decisions.csv.gz"), index=False,
                               compression="gzip")

with open(os.path.join(OUT, "guard_diag.txt"), "w") as f:
    f.write("[NOT pre-registered; post-F3 diagnostic on existing logs only; no new runs]\n")
    f.write("\n".join(lines) + "\n")
