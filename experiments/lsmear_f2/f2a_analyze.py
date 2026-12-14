#!/usr/bin/env python3
"""
F2a analysis (pre-registered in PREREG_F2a.md): passive diagnostic of the split of the
bound multipliers in the LSmear LP.

usage: python3 -I f2a_analyze.py <group> <result.tsv> <dual_dir> <e1_dir> <out_dir>

  <dual_dir>  *.dec.csv.gz, *.var.csv.gz, *.raw.jsonl.gz written by LSmearDualLog
  <e1_dir>    E1 bisection logs of the same runs (*.csv.gz)

Writes <out_dir>/{summary.txt, per_instance.csv, per_run.csv, overall.csv, raw_check.csv}.
Every number is computed from the raw files; nothing here influences any search.
"""
import sys, os, glob, gzip, json, math
import numpy as np
import pandas as pd

grp, res_tsv, dual_dir, e1_dir, out = sys.argv[1:6]
os.makedirs(out, exist_ok=True)
lines = []
def say(s=""):
    print(s); lines.append(s)

# ---------------------------------------------------------------- RESULT lines
meta = {}
for line in open(res_tsv):
    if not line.startswith("RESULT"): continue
    d = dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)
    name = d["file"].replace("benchs/optim/", "").replace("/", "__")[:-4]
    meta[(name, int(float(d["seed"])))] = d

VARS = ["v1", "v0", "v2", "v3"]
per_run, decs = [], []
for f in sorted(glob.glob(os.path.join(dual_dir, "*.dec.csv.gz"))):
    base = os.path.basename(f)[:-len(".dec.csv.gz")]
    name, s = base.rsplit("__s", 1); seed = int(s)
    d = pd.read_csv(f)
    d["inst"] = name.split("__")[-1]; d["seed"] = seed
    m = meta.get((name, seed), {})
    # E1 log of the same run: path of the bisection recorded in 'bis'
    e1f = os.path.join(e1_dir, base + ".csv.gz")
    if os.path.exists(e1f) and len(d):
        e = pd.read_csv(e1f, usecols=["row", "var", "path", "s1"])
        e = e.set_index("row")
        ok = d["bis"].isin(e.index)
        d["e1_path"] = -1; d["e1_var"] = -2; d["e1_s1"] = np.nan
        d.loc[ok, "e1_path"] = e.loc[d.loc[ok, "bis"], "path"].values
        d.loc[ok, "e1_var"] = e.loc[d.loc[ok, "bis"], "var"].values
        d.loc[ok, "e1_s1"] = e.loc[d.loc[ok, "bis"], "s1"].values
        e1_rows = len(e); e1_lp = int(((e["path"] == 1) | (e["path"] == 4)).sum())
    else:
        e1_rows = e1_lp = -1
    per_run.append(dict(inst=name.split("__")[-1], seed=seed, status=m.get("status"), cells=m.get("nb_cells"),
                        dual_decisions=len(d), dual_decisions_result=m.get("dual_decisions"),
                        e1_rows=e1_rows, e1_lp_rows=e1_lp))
    decs.append(d)
D = pd.concat([d for d in decs if len(d)], ignore_index=True)  # runs without LP decisions add no rows
for c in D.columns:
    if c != "inst": D[c] = pd.to_numeric(D[c])
PR = pd.DataFrame(per_run)
PR.to_csv(os.path.join(out, "per_run.csv"), index=False)

say(f"== F2a group {grp}: {len(PR)} runs, {len(D)} LP decisions (LSmear LP optimal with k>=2)")
say(f"   runs with dual_decisions == RESULT dual_decisions: {(PR.dual_decisions.astype(str) == PR.dual_decisions_result.astype(str)).sum()}/{len(PR)}")

# ---------------------------------------------------------------- checks before interpretation
say("\n-- C-a reimplementation of the LSmear rule")
ca1 = (D.v1_win == D.lvar).mean()
say(f"   V1 winner == variable chosen by LSmear (incl. -1): {100*ca1:.4f} % ({int((D.v1_win != D.lvar).sum())} mismatches)")
if "e1_path" in D:
    has = D.e1_path >= 0
    say(f"   decisions linked to an E1 row: {has.sum()}/{len(D)}; E1 path distribution: {D.loc[has,'e1_path'].value_counts().to_dict()}")
    p1 = has & (D.e1_path == 1)
    say(f"   E1 path 1 rows: E1 var == lvar in {100*(D.loc[p1,'e1_var'] == D.loc[p1,'lvar']).mean():.4f} %;"
        f" E1 top score == V1 top score (exact, 17 digits) in {100*(D.loc[p1,'e1_s1'] == D.loc[p1,'v1_s1']).mean():.4f} %")
    p4 = has & (D.e1_path == 4)
    say(f"   E1 path 4 (LP optimal, no usable variable): {p4.sum()} rows, lvar == -1 in {100*(D.loc[p4,'lvar'] == -1).mean() if p4.sum() else float('nan'):.2f} %")
say(f"   reduced costs read: {100*D.rc_ok.mean():.3f} %; basis read: {100*D.bs_ok.mean():.3f} %")

say("\n-- C-b stationarity residual, normalized (c = A^T pi + r expected for SoPlex)")
for col in ["res_std", "res_opp"]:
    q = D[col].quantile([0.5, 0.99, 1.0]).values
    say(f"   {col}: median {q[0]:.3g}  q99 {q[1]:.3g}  max {q[2]:.3g};  <= 1e-6 in {100*(D[col] <= 1e-6).mean():.3f} % of decisions")

say("\n-- C-c signs (SoPlex rule, minimization) and complementarity, tolerance 1e-9")
for col in ["sgn_row", "sgn_col", "cs_row", "cs_col"]:
    say(f"   {col}: decisions with >=1 violation {100*(D[col] > 0).mean():.4f} %, total violations {int(D[col].sum())}")

# ---------------------------------------------------------------- primary criteria
say("\n== PRIMARY (pre-registered, pooled over all LP decisions)")
idv = D.id_rel.dropna()
frac_id = (idv <= 1e-6).mean()
say(f"1. identity: rel_err <= 1e-6 in {100*frac_id:.4f} % of {len(idv)} decisions (excluded max S1 = 0: {D.id_rel.isna().sum()});"
    f" quantiles q50 {idv.quantile(.5):.3g} q99 {idv.quantile(.99):.3g} max {idv.max():.3g}")
say(f"   -> mechanism {'CONFIRMED' if frac_id >= 0.99 else 'NOT confirmed'} (criterion >= 99 %)")
chg = {v: (D[f"{v}_win"] != D.v1_win).mean() for v in ["v0", "v2", "v3"]}
any_c = ((D.v2_win != D.v1_win) | (D.v3_win != D.v1_win)).mean()
say(f"2. winner changes vs V1: V2 {100*chg['v2']:.3f} %   V3 {100*chg['v3']:.3f} %   (aux V0 {100*chg['v0']:.3f} %;"
    f" V2 or V3 {100*any_c:.3f} %)")
mx = max(chg["v2"], chg["v3"])
verdict = "OPENS (>= 10 % with a canonical variant)" if mx >= 0.10 else ("CLOSES (< 3 % with both)" if mx < 0.03 else "INCONCLUSIVE (3-10 %)")
say(f"   -> D2 line {verdict}")

# ---------------------------------------------------------------- per instance
g = D.groupby("inst")
PI = pd.DataFrame({
    "lp_decisions": g.size(),
    "nvar_lp": g.n.first(),
    "id_ok_pct": g.apply(lambda x: 100*(x.id_rel.dropna() <= 1e-6).mean()),
    "res_ok_pct": g.apply(lambda x: 100*(x.res_std <= 1e-6).mean()),
    "chg_v2_pct": g.apply(lambda x: 100*(x.v2_win != x.v1_win).mean()),
    "chg_v3_pct": g.apply(lambda x: 100*(x.v3_win != x.v1_win).mean()),
    "chg_v0_pct": g.apply(lambda x: 100*(x.v0_win != x.v1_win).mean()),
    "v0_ne_v2_pct": g.apply(lambda x: 100*(x.v0_win != x.v2_win).mean()),
    "not_robust_pct": g.apply(lambda x: 100*(x.robust == 0).mean()),
    "mu_dec_pct": g.apply(lambda x: 100*(x.n_mu > 0).mean()),
    "mu_col_share": g.apply(lambda x: x.n_mu_col.sum()/max(1, x.n_mu.sum())),
    "mu_row_share": g.apply(lambda x: x.n_mu_row.sum()/max(1, x.n_mu.sum())),
    "deg_pct": g.apply(lambda x: 100*x.deg.mean()),
    "v1_y_pct": g.apply(lambda x: 100*(x.v1_win == x.n - 1).mean()),
    "v2_y_pct": g.apply(lambda x: 100*(x.v2_win == x.n - 1).mean()),
    "v1_lin_win_pct": g.apply(lambda x: 100*x.win_lin.mean()),
    "v2_none_pct": g.apply(lambda x: 100*(x.v2_win == -1).mean()),
    "v3_none_pct": g.apply(lambda x: 100*(x.v3_win == -1).mean()),
}).round(3)
PI.to_csv(os.path.join(out, "per_instance.csv"))
say("\n== per instance (all seeds pooled); secondary: macro = mean over instances")
with pd.option_context("display.width", 250, "display.max_columns", 30):
    say(PI.to_string())
say(f"   macro mean: chg V2 {PI.chg_v2_pct.mean():.3f} %, chg V3 {PI.chg_v3_pct.mean():.3f} %, chg V0 {PI.chg_v0_pct.mean():.3f} %,"
    f" identity ok {PI.id_ok_pct.mean():.3f} %")

# ---------------------------------------------------------------- secondary, pooled
say("\n== SECONDARY (planned, descriptive)")
say(f"b. V1 winner not robust to the split of the bound multipliers: {100*(D.robust == 0).mean():.3f} %"
    f" (robust {100*(D.robust == 1).mean():.3f} %, n/a no winner {100*(D.robust == -1).mean():.3f} %);"
    f" winners of the two extreme splits V0 and V2 differ: {100*(D.v0_win != D.v2_win).mean():.3f} %")
tot_mu = D.n_mu.sum()
say(f"c. bound multipliers != 0: {int(tot_mu)} (in {100*(D.n_mu > 0).mean():.2f} % of decisions);"
    f" only on the column copy {100*D.n_mu_col.sum()/max(1,tot_mu):.2f} %, only on the row copy {100*D.n_mu_row.sum()/max(1,tot_mu):.2f} %,"
    f" split same sign {100*D.n_mu_split.sum()/max(1,tot_mu):.2f} %, opposite signs {100*D.n_mu_opp.sum()/max(1,tot_mu):.2f} %")
say(f"   V1 == V0 (all on column) for the winner's score? decisions with V1 and V0 same top score: {100*(np.isclose(D.v1_s1, D.v0_s1, rtol=1e-12, atol=0)).mean():.2f} %;"
    f" V1 == V2: {100*(np.isclose(D.v1_s1, D.v2_s1, rtol=1e-12, atol=0)).mean():.2f} %")
say(f"d. primal degeneracy (active distinct constraints > n): {100*D.deg.mean():.2f} % of decisions")
for dg in [0, 1]:
    sub = D[D.deg == dg]
    if len(sub):
        say(f"   deg={dg}: {len(sub)} decisions; chg V2 {100*(sub.v2_win != sub.v1_win).mean():.2f} %, chg V3 {100*(sub.v3_win != sub.v1_win).mean():.2f} %,"
            f" not robust to split {100*(sub.robust == 0).mean():.2f} %")
say(f"   decisions with both copies non-basic for some variable: {100*(D.n_both_nb > 0).mean():.2f} %")
say(f"e. eligible 'linear-only' variables per decision: mean {D.n_lin.mean():.2f} (of {D.n_elig.mean():.2f} eligible);"
    f" V1 winner is linear-only in {100*D.win_lin.mean():.3f} % of decisions")
say(f"f. no winner (-> fallback) with V2: {100*(D.v2_win == -1).mean():.3f} %, with V3: {100*(D.v3_win == -1).mean():.3f} %"
    f" (V1: {100*(D.v1_win == -1).mean():.3f} %)")
y = D.n - 1
say(f"g. y chosen: V1 {100*(D.v1_win == y).mean():.3f} %, V0 {100*(D.v0_win == y).mean():.3f} %, V2 {100*(D.v2_win == y).mean():.3f} %, V3 {100*(D.v3_win == y).mean():.3f} %;"
    f" |V1_y/w_y - 1| <= 1e-9 in {100*(D.v1y_rel.dropna().abs() <= 1e-9).mean():.3f} % (y at a bound in {100*D.y_atb.mean():.3f} %)")
say(f"   V2 == V3 on x (v23_rel <= 1e-6): {100*(D.v23_rel.dropna() <= 1e-6).mean():.3f} %")

# change matrix: what the canonical variants choose instead
def kind(w, n):
    return np.where(w == -1, "none", np.where(w == n - 1, "y", "x"))
for v in ["v2", "v3", "v0"]:
    ch = D[D[f"{v}_win"] != D.v1_win]
    if len(ch):
        tab = pd.crosstab(kind(ch.v1_win.values, ch.n.values), kind(ch[f"{v}_win"].values, ch.n.values))
        say(f"   changes V1 -> {v.upper()} (rows: V1 winner kind, cols: {v.upper()} winner kind):\n" + tab.to_string())

# ---------------------------------------------------------------- independent recomputation on the raw sample
say("\n== raw sample: independent recomputation in Python (floats, interval ends)")
rows = []
for f in sorted(glob.glob(os.path.join(dual_dir, "*.raw.jsonl.gz"))):
    base = os.path.basename(f)[:-len(".raw.jsonl.gz")]
    for line in gzip.open(f, "rt"):
        r = json.loads(line)
        n, m, R = r["n"], r["m"], r["R"]
        A = np.array(r["rows"]); pi = np.array(r["pi"]); rc = np.array(r["rc"]); c = np.array(r["cost"])
        Jl = np.array(r["J_lb"]); Ju = np.array(r["J_ub"]); dual = np.array(r["dual"])
        atpi = A.T @ pi
        scale = max(1.0, np.max(np.abs(c) + np.abs(rc) + np.abs(A * pi[:, None]).sum(0)))
        res = np.max(np.abs(c - atpi - rc)) / scale
        # aggregated constraint duals and coefficients
        first, rr = [], n
        for i in range(m):
            first.append(rr if r["nb_lctrs"][i] > 0 else -1); rr += r["nb_lctrs"][i]
        pic = np.array([pi[first[i]:first[i] + r["nb_lctrs"][i]].sum() if first[i] >= 0 else 0.0 for i in range(m)])
        a = np.array([A[first[i]] if first[i] >= 0 else np.zeros(n) for i in range(m)])
        w = np.array(r["box_ub"]) - np.array(r["box_lb"])
        el = np.array(r["elig"], dtype=bool)
        def mag(lo, hi): return np.maximum(np.abs(lo), np.abs(hi))
        # sum_i pic_i * [Jl, Ju]
        lo = np.where(pic[:, None] >= 0, pic[:, None] * Jl, pic[:, None] * Ju).sum(0)
        hi = np.where(pic[:, None] >= 0, pic[:, None] * Ju, pic[:, None] * Jl).sum(0)
        V1 = np.where(el, w * mag(pi[:n] + lo, pi[:n] + hi), 0)
        V2 = np.where(el, w * mag(pi[:n] + rc + lo, pi[:n] + rc + hi), 0)
        nlo = lo - pic @ a; nhi = hi - pic @ a
        V3 = np.where(el, w * mag(nlo, nhi), 0)
        def win(s):
            k, best, mx = 0, -1, 0.0
            for j in range(n):
                if s[j] > 1e-10 and (j != r["goal_var"] or r["y_ok"]):
                    k += 1
                    if s[j] > mx: mx, best = s[j], j
            return -1 if (k == 1 and best == r["goal_var"]) else best
        rows.append(dict(run=base, dec=r["dec"], res=res, dual_match=np.max(np.abs(dual[n:] - pic)) if m else 0.0,
                         w1=win(V1), w2=win(V2), w3=win(V3), lvar=r["lvar"]))
RC = pd.DataFrame(rows)
if len(RC):
    RC["run_dec"] = RC.run + ":" + RC.dec.astype(str)
    Dk = D.copy(); Dk["run_dec"] = Dk.inst  # placeholder
    # match with the C++ decision rows
    keyed = {}
    for f in sorted(glob.glob(os.path.join(dual_dir, "*.dec.csv.gz"))):
        base = os.path.basename(f)[:-len(".dec.csv.gz")]
        dd = pd.read_csv(f, usecols=["dec", "v1_win", "v2_win", "v3_win"])
        for t in dd.itertuples(): keyed[(base, t.dec)] = (t.v1_win, t.v2_win, t.v3_win)
    RC["cpp"] = [keyed.get((a, b)) for a, b in zip(RC.run, RC.dec)]
    RC["agree"] = [c is not None and (c[0], c[1], c[2]) == (w1, w2, w3) for c, w1, w2, w3 in zip(RC.cpp, RC.w1, RC.w2, RC.w3)]
    say(f"   {len(RC)} raw decisions; Python winners (V1,V2,V3) == C++ winners in {100*RC.agree.mean():.2f} %;"
        f" Python V1 winner == LSmear choice in {100*(RC.w1 == RC.lvar).mean():.2f} %;"
        f" Python residual <= 1e-6 in {100*(RC.res <= 1e-6).mean():.2f} %; max |dual_agg - sum of row duals| = {RC.dual_match.max():.3g}")
    RC.drop(columns=["cpp"]).to_csv(os.path.join(out, "raw_check.csv"), index=False)

ov = dict(group=grp, runs=len(PR), lp_decisions=len(D), ca_match_pct=100*ca1, id_ok_pct=100*frac_id,
          res_ok_pct=100*(D.res_std <= 1e-6).mean(), chg_v2_pct=100*chg["v2"], chg_v3_pct=100*chg["v3"], chg_v0_pct=100*chg["v0"],
          chg_any_canonical_pct=100*any_c, not_robust_pct=100*(D.robust == 0).mean(), v0_ne_v2_pct=100*(D.v0_win != D.v2_win).mean(),
          deg_pct=100*D.deg.mean(), macro_chg_v2=PI.chg_v2_pct.mean(), macro_chg_v3=PI.chg_v3_pct.mean(), verdict=verdict)
pd.DataFrame([ov]).to_csv(os.path.join(out, "overall.csv"), index=False)
open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
