#!/usr/bin/env python3
"""
E1 analysis (branch exp/lsmear-lbhist): observation only, no decision is changed.

Reads the raw bisection logs written by lbhist_run_exp --log and the RESULT lines,
derives several candidate rewards OFFLINE (so they can be compared without new runs)
and prints/saves a summary.

usage: analyze_e1.py <results.tsv> <logdir> <outdir>
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

PATH = {0: "unknown", 1: "lsmear_lp", 2: "ssr_unbounded", 3: "ssr_lp_not_opt",
        4: "ssr_no_lvar", 5: "lf_inf_deriv", 6: "lf_no_var", 7: "smear_direct"}
# path 3 mixes two different situations, separated with lp_nb_mult:
#   lp_nb_mult >= 0 : the LP was optimal but had < 2 non-zero constraint multipliers
#                     (LSmear turns it into Unknown, ibex_LSmear.cpp)  -> "ssr_lp_k<2"
#   lp_nb_mult == -1: the LP itself was not optimal                    -> "ssr_lp_fail"
CHILD = {0: "alive", 1: "pruned_ymax", 2: "ctc_empty", 3: "loup_empty", 4: "epsbox", 5: "other_empty"}
CLOSED = [1, 2, 3]      # the child region is eliminated
EPS_PROD = 1e-6         # epsilon of the product score (as in SCIP)
TAUS = [0.01, 0.05, 0.10, 0.20]


def parse_results(path):
    rows = []
    for line in open(path):
        if not line.startswith("RESULT"):
            continue
        d = {}
        for tok in line.rstrip("\n").split("\t")[1:]:
            k, _, v = tok.partition("=")
            d[k] = v
        rows.append(d)
    df = pd.DataFrame(rows)
    for c in ["seed", "nb_cells", "time", "uplo", "loup", "nvar", "nctr", "log_rows", "log_no_bisectable"]:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def log_name(f, seed):
    name = f.replace("benchs/optim/", "").replace("/", "__").replace(".bch", "")
    return "%s__s%d.csv" % (name, int(seed))


def derive(df, nvar):
    """Add derived columns to one log (one instance, one seed)."""
    d = df
    d["is_y"] = d["var"] == nvar
    d["path_name"] = d["path"].map(PATH)
    if "lp_nb_mult" in d:
        d.loc[(d["path"] == 3) & (d["lp_nb_mult"] >= 0), "path_name"] = "ssr_lp_k<2"
        d.loc[(d["path"] == 3) & (d["lp_nb_mult"] < 0), "path_name"] = "ssr_lp_fail"

    # ---- scores: ratio between the 2 best candidates, with and without y ----
    vs = d[["v%d" % k for k in range(1, 6)]].to_numpy()
    ss = d[["s%d" % k for k in range(1, 6)]].to_numpy()
    def top2(mask_y):
        s1 = np.full(len(d), np.nan); s2 = np.full(len(d), np.nan)
        for i in range(len(d)):
            sel = [s for v, s in zip(vs[i], ss[i]) if v >= 0 and not (mask_y and v == nvar)]
            if len(sel) >= 1: s1[i] = sel[0]
            if len(sel) >= 2: s2[i] = sel[1]
        return s1, s2
    s1, s2 = top2(False)
    d["tie_ratio"] = np.where(s1 > 0, s2 / s1, np.nan)
    s1x, s2x = top2(True)
    d["tie_ratio_x"] = np.where(s1x > 0, s2x / s1x, np.nan)
    d["chosen_is_top1"] = d["var"] == d["v1"]

    # ---- gap at bisection time (reference upper bound = ymax used for the 1st child) ----
    d["gap"] = d["L_ymax"] - d["y_lb"]
    finite_gap = np.isfinite(d["gap"]) & (d["gap"] > 0)

    for c in ["L", "R"]:
        st = d["%s_status" % c]
        d["%s_closed" % c] = st.isin(CLOSED)
        d["%s_delta" % c] = np.where(st.isin([0, 4]), d["%s_lb" % c] - d["y_lb"], np.nan)
        frac = np.where(d["%s_closed" % c], 1.0, np.minimum(1.0, d["%s_delta" % c] / d["gap"]))
        d["%s_frac" % c] = np.where(finite_gap, frac, np.nan)

    # candidate rewards (computed offline, nothing decided here)
    d["dmin_frac"] = np.minimum(d["L_frac"], d["R_frac"])                      # proposal "min"
    d["dmax_frac"] = np.maximum(d["L_frac"], d["R_frac"])
    d["prod_frac"] = np.maximum(d["L_frac"], EPS_PROD) * np.maximum(d["R_frac"], EPS_PROD)
    d["n_closed"] = d["L_closed"].astype(int) + d["R_closed"].astype(int)

    # ---- measurement problems ----
    d["loup_changed_children"] = d["R_loup_after"] != d["L_loup_before"]
    d["loup_changed_child1"] = d["L_loup_after"] != d["L_loup_before"]
    d["loup_changed_child2"] = d["R_loup_after"] != d["R_loup_before"]
    # loup when the parent itself was handled (join with the row that created it)
    created = pd.concat([d[["L_id", "L_loup_after"]].rename(columns={"L_id": "id", "L_loup_after": "lh"}),
                         d[["R_id", "R_loup_after"]].rename(columns={"R_id": "id", "R_loup_after": "lh"})])
    lh = created.set_index("id")["lh"]
    d["loup_at_parent_handle"] = d["node"].map(lh)            # NaN for the root (node 0)
    d["stale_parent"] = d["loup_at_parent_handle"].notna() & (d["loup_at_parent_handle"] != d["loup"])
    # dive: the parent was created by the previous bisection
    prev_l = d["L_id"].shift(1); prev_r = d["R_id"].shift(1)
    d["dive"] = (d["node"] == prev_l) | (d["node"] == prev_r)
    # sanity: a child LB can never be lower than the parent LB
    for c in ["L", "R"]:
        d["%s_lb_below_parent" % c] = d["%s_status" % c].isin([0, 4]) & (d["%s_lb" % c] < d["y_lb"])
    return d


REWARDS = ["dmin_frac", "dmax_frac", "prod_frac", "n_closed"]
MIN_PREV = 3            # running mean of a variable used only after 3 previous observations
N_PERM = 50


def spearman(a, b):
    if len(a) < 20 or np.var(a) == 0 or np.var(b) == 0:
        return np.nan
    return float(np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1])


def signal_stats(d, rng):
    """Descriptive only (confounded by the selection itself): is there a per-variable
    regularity in the observed rewards that a history could exploit?
      eta2      : share of the variance of the reward explained by the variable bisected
      eta2_null : mean eta2 after shuffling the variable labels (finite-sample baseline)
      pred_rho  : Spearman correlation between the running mean of the reward of the
                  variable (previous bisections only, >= MIN_PREV) and the current reward
      pred_rho_global : same, but with the running mean of ALL previous bisections
                  (whatever the variable): a baseline that only captures the drift in time
      pred_rho_excess : Spearman correlation between (running mean of the variable - global
                  running mean) and (current reward - global running mean): what the
                  variable's own history adds beyond the drift
    Rows: x variables only (y excluded), finite gap."""
    g = d[(~d["is_y"]) & np.isfinite(d["gap"]) & (d["gap"] > 0)]
    out = {"signal_rows": len(g), "signal_nvars": g["var"].nunique()}
    for r in REWARDS:
        x = g[r].astype(float).to_numpy(); v = g["var"].to_numpy()
        ok = np.isfinite(x); x, v = x[ok], v[ok]
        if len(x) < 20 or len(np.unique(v)) < 2 or np.var(x) == 0:
            for k in ("eta2_", "eta2null_", "predrho_", "predrhoglob_", "predrhoexc_"):
                out[k + r] = np.nan
            continue
        def eta2(lbl):
            m = pd.Series(x).groupby(lbl).transform("mean").to_numpy()
            return np.sum((m - x.mean()) ** 2) / np.sum((x - x.mean()) ** 2)
        out["eta2_" + r] = eta2(v)
        out["eta2null_" + r] = np.mean([eta2(rng.permutation(v)) for _ in range(N_PERM)])
        s = pd.Series(x)
        cnt = s.groupby(v).cumcount()                       # previous observations of the var
        prev_mean = s.groupby(v).transform(lambda z: z.shift(1).expanding().mean())
        glob_mean = s.shift(1).expanding().mean().to_numpy()
        pm = prev_mean.to_numpy()
        m = cnt.to_numpy() >= MIN_PREV
        out["predrho_" + r] = spearman(pm[m], x[m])
        out["predrhoglob_" + r] = spearman(glob_mean[m], x[m])
        out["predrhoexc_" + r] = spearman(pm[m] - glob_mean[m], x[m] - glob_mean[m])
    return out


def pct(x):
    x = pd.Series(x).dropna()
    return 100.0 * x.mean() if len(x) else np.nan


def summarize(d):
    lp = d[d["path"] == 1]
    s = {
        "rows": len(d),
        "no_bisectable": np.nan,
        "pct_path_lsmear_lp": pct(d["path"] == 1),
        "pct_path_ssr_any": pct(d["path"].isin([2, 3, 4])),
        "pct_path_ssr_lp_k<2": pct(d["path_name"] == "ssr_lp_k<2"),
        "pct_path_ssr_lp_fail": pct(d["path_name"] == "ssr_lp_fail"),
        "pct_path_ssr_unbounded": pct(d["path"] == 2),
        "pct_path_ssr_no_lvar": pct(d["path"] == 4),
        "pct_path_lf_any": pct(d["path"].isin([5, 6])),
        "pct_y_bisected": pct(d["is_y"]),
        "pct_chosen_is_top1": pct(d.loc[d["path"].isin([1, 2, 3, 4, 7]), "chosen_is_top1"]),
        "pct_single_candidate": pct(d["nb_cand"] <= 1),
    }
    s["pct_exact_tie"] = pct(d["tie_ratio"] == 1)
    s["pct_exact_tie_lp"] = pct(lp["tie_ratio"] == 1) if len(lp) else np.nan
    s["pct_y_bisected_lp"] = pct(lp["is_y"]) if len(lp) else np.nan
    for t in TAUS:
        s["pct_neartie_%g" % t] = pct(d["tie_ratio"] >= 1 - t)
        s["pct_neartie_x_%g" % t] = pct(d["tie_ratio_x"] >= 1 - t)
        s["pct_neartie_lp_%g" % t] = pct(lp["tie_ratio"] >= 1 - t) if len(lp) else np.nan
    g = d[np.isfinite(d["gap"])]
    s.update({
        "pct_no_ub_yet": pct(~np.isfinite(d["gap"])),
        "pct_both_alive": pct(g["n_closed"] == 0),
        "pct_one_closed": pct(g["n_closed"] == 1),
        "pct_both_closed": pct(g["n_closed"] == 2),
        "pct_dmin_zero": pct(g["dmin_frac"] <= 0),
        "pct_dmin_tiny": pct(g["dmin_frac"] < 1e-6),
        "median_dmin_frac": g["dmin_frac"].median(),
        "median_dmax_frac": g["dmax_frac"].median(),
        "median_prod_frac": g["prod_frac"].median(),
        "pct_epsbox_child": pct((d["L_status"] == 4) | (d["R_status"] == 4)),
        "pct_pruned_ymax_child": pct((d["L_status"] == 1) | (d["R_status"] == 1)),
        "pct_loup_changed_children": pct(d["loup_changed_children"]),
        "pct_stale_parent": pct(d["stale_parent"]),
        "pct_dive": pct(d["dive"]),
        "n_lb_below_parent": int(d["L_lb_below_parent"].sum() + d["R_lb_below_parent"].sum()),
    })
    return s


def main():
    if len(sys.argv) != 4:
        print(__doc__); sys.exit(1)
    res = parse_results(sys.argv[1])
    logdir, outdir = sys.argv[2], sys.argv[3]
    os.makedirs(outdir, exist_ok=True)

    per_run, all_rows, sig = [], [], []
    rng = np.random.default_rng(12345)
    n_empty = 0
    for _, r in res.iterrows():
        p = os.path.join(logdir, log_name(r["file"], r["seed"]))
        if not os.path.exists(p) and os.path.exists(p + ".gz"):
            p = p + ".gz"                       # compressed raw log (pandas reads it directly)
        if not os.path.exists(p):
            continue
        d = pd.read_csv(p)
        if len(d) == 0:                         # solved without any bisection
            n_empty += 1
            continue
        d = derive(d, int(r["nvar"]))
        s = summarize(d)
        s.update({"file": r["file"], "seed": int(r["seed"]), "status": r["status"],
                  "nb_cells": r["nb_cells"], "time": r["time"], "nvar": r["nvar"], "nctr": r["nctr"],
                  "no_bisectable": r.get("log_no_bisectable", np.nan)})
        per_run.append(s)
        ss = signal_stats(d, rng); ss.update({"file": r["file"], "seed": int(r["seed"])})
        sig.append(ss)
        d["file"] = r["file"]; d["seed"] = int(r["seed"])
        all_rows.append(d)

    runs = pd.DataFrame(per_run)
    cols = ["file", "seed", "status", "nvar", "nctr", "nb_cells", "time"] + \
           [c for c in runs.columns if c not in ("file", "seed", "status", "nvar", "nctr", "nb_cells", "time")]
    runs = runs[cols]
    runs.to_csv(os.path.join(outdir, "e1_per_run.csv"), index=False)

    allr = pd.concat(all_rows, ignore_index=True)
    # per instance: average over seeds, then the macro average gives each instance the same weight
    num = runs.select_dtypes("number").columns.drop(["seed"])
    per_inst = runs.groupby("file")[list(num)].mean()
    per_inst.to_csv(os.path.join(outdir, "e1_per_instance.csv"))

    pooled = summarize(allr)
    macro = per_inst.mean(numeric_only=True)
    pd.DataFrame({"pooled": pd.Series(pooled), "macro_avg_instances": macro}).to_csv(
        os.path.join(outdir, "e1_overall.csv"))

    # gain distributions (quantiles), pooled over the rows with a finite gap
    g = allr[np.isfinite(allr["gap"])]
    q = [0.1, 0.25, 0.5, 0.75, 0.9]
    dist = pd.DataFrame({
        "dmin_frac": g["dmin_frac"].quantile(q),
        "dmax_frac": g["dmax_frac"].quantile(q),
        "prod_frac": g["prod_frac"].quantile(q),
        "L_frac": g["L_frac"].quantile(q),
        "R_frac": g["R_frac"].quantile(q),
    })
    dist.to_csv(os.path.join(outdir, "e1_gain_quantiles.csv"))
    # same quantiles but each instance weighs the same: per-instance quantile, then median
    qi = g.groupby("file")[["dmin_frac", "dmax_frac", "prod_frac"]].quantile(q)
    dist_inst = qi.groupby(level=1).median()
    dist_inst.to_csv(os.path.join(outdir, "e1_gain_quantiles_by_instance.csv"))

    sig = pd.DataFrame(sig)
    sig.to_csv(os.path.join(outdir, "e1_signal_per_run.csv"), index=False)
    sig_inst = sig.drop(columns=["seed"]).groupby("file").mean()

    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 50)
    print("runs:", len(runs), " instances:", runs["file"].nunique(), " bisections:", len(allr),
          " (runs without any bisection, skipped: %d)" % n_empty)
    print("\n== overall ==")
    print(pd.DataFrame({"pooled": pd.Series(pooled), "macro": macro}).to_string(float_format=lambda x: "%.3g" % x))
    print("\n== gain quantiles (fraction of the gap closed; closed child = 1) ==")
    print(dist.to_string(float_format=lambda x: "%.3g" % x))
    print("\n== gain quantiles, median over instances of the per-instance quantile ==")
    print(dist_inst.to_string(float_format=lambda x: "%.3g" % x))
    print("\n== per-variable signal (macro mean over instances; descriptive, confounded) ==")
    print(sig_inst.mean(numeric_only=True).to_string(float_format=lambda x: "%.3g" % x))
    print("\n== by path ==")
    print(allr.groupby("path_name").agg(rows=("row", "size"),
                                        neartie10=("tie_ratio", lambda x: pct(x >= 0.9)),
                                        dmin_zero=("dmin_frac", lambda x: pct(x <= 0)),
                                        one_closed=("n_closed", lambda x: pct(x == 1))).to_string())
    return allr


if __name__ == "__main__":
    main()
