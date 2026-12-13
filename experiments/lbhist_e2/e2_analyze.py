#!/usr/bin/env python3
"""
E2 pilot analysis (criteria fixed in README.md, sections 5-9, before the run).

usage: e2_analyze.py <pilot_probe_on.tsv> <data dir (main/, probes/)> <plan dir> <out dir>
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

EPS = 1e-6
REWARDS = ["fmean", "dmin", "prod", "nclosed"]
PRIMARY = ["fmean", "dmin", "prod"]          # rewards used by the decision criteria
MIN_DELTA = 0.01                            # minimal practical difference (fraction of the gap)
PRIOR_N = 5                                 # shrinkage of the history towards the global mean
L2 = 1e-3
N_BOOT = 2000
RNG = np.random.default_rng(2026)


def short(f):
    return f.split("/")[-1].replace(".bch", "")


# ----------------------------------------------------------------------------- loading
def load(res_tsv, data, plan_dir):
    res = []
    for line in open(res_tsv):
        if line.startswith("RESULT"):
            res.append(dict(t.split("=", 1) for t in line.rstrip("\n").split("\t")[1:]))
    res = pd.DataFrame(res)
    probes = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(os.path.join(data, "probes", "*.csv*")))],
                       ignore_index=True)
    plan = pd.read_csv(os.path.join(plan_dir, "plan.csv"))
    mains = {}
    for _, r in res.iterrows():
        name = r["file"].replace("benchs/optim/", "").replace("/", "__").replace(".bch", "")
        p = os.path.join(data, "main", "%s__s%d.csv" % (name, int(float(r["seed"]))))
        if not os.path.exists(p):
            p += ".gz"
        mains[(r["file"], int(float(r["seed"])))] = pd.read_csv(p)
    probes["seed"] = probes["seed"].astype(int)
    return res, probes, plan, mains


# ----------------------------------------------------------------------------- rewards
def child_frac(status, lb, ylb, G):
    f = np.clip((lb - ylb) / G, 0.0, 1.0)
    f = np.where(np.isin(status, [1, 2]), 1.0, f)
    return np.where(status < 0, np.nan, f)


def rewards_from_fracs(fl, fr, cl, cr):
    return pd.DataFrame({
        "fmean": (fl + fr) / 2,
        "dmin": np.minimum(fl, fr),
        "prod": np.maximum(fl, EPS) * np.maximum(fr, EPS),
        "nclosed": cl.astype(float) + cr.astype(float),
    })


def candidate_rewards(probes):
    """one line per (box, candidate, rep): rewards of the bisection on that candidate."""
    p = probes[probes["replay"] == 0].copy()
    p["G"] = p["ymax"] - p["parent_y_lb"]
    p["f"] = child_frac(p["status"].to_numpy(), p["lb_ctc"].to_numpy(), p["parent_y_lb"].to_numpy(), p["G"].to_numpy())
    p["closed"] = p["status"].isin([1, 2])
    key = ["file", "seed", "row", "stratum", "rank", "var", "is_chosen", "is_y", "is_extra", "score", "rep"]
    L = p[p["side"] == 0].set_index(key)
    R = p[p["side"] == 1].set_index(key)
    j = L[["f", "closed", "status", "cpu_us", "G"]].join(R[["f", "closed", "status", "cpu_us"]], lsuffix="_L", rsuffix="_R")
    rw = rewards_from_fracs(j["f_L"].to_numpy(), j["f_R"].to_numpy(), j["closed_L"].to_numpy(), j["closed_R"].to_numpy())
    rw.index = j.index
    out = pd.concat([j, rw], axis=1).reset_index()
    out["failed"] = (out["status_L"] < 0) | (out["status_R"] < 0)
    return out


# ----------------------------------------------------------------------------- validation
def validation(probes, mains, res):
    v = {}
    for c in ["probe_plan", "probe_boxes", "probe_contractions", "probe_failures", "probe_mismatch"]:
        v[c] = int(pd.to_numeric(res[c]).sum())
    ch = probes[probes["is_chosen"] == 1]
    v["split_match_rate"] = float((ch["split_match"] == 1).mean())
    rows = []
    for (f, s), m in mains.items():
        q = ch[(ch["file"] == f) & (ch["seed"] == s) & (ch["rep"] == 0) & (ch["replay"] == 0)]
        q = q.merge(m[["row", "L_status", "L_lb_ctc", "R_status", "R_lb_ctc", "L_ymax", "y_lb"]], on="row")
        rows.append(q)
    q = pd.concat(rows)
    L, R = q[q["side"] == 0], q[q["side"] == 1]
    # main status 3 = emptied AFTER the contractor (new UB): alive at the end of the contractor
    mainL = L["L_status"].replace({3: 0}).to_numpy()
    same_lb = lambda a, b: (a == b) | (np.isnan(a) & np.isnan(b))
    v["exact_L_status"] = float((L["status"].to_numpy() == mainL).mean())
    v["exact_L_lb"] = float(same_lb(L["lb_ctc"].to_numpy(), L["L_lb_ctc"].to_numpy()).mean())
    v["n_exact_checks"] = len(L)
    mainR = R["R_status"].replace({3: 0}).to_numpy()
    v["R_same_status"] = float((R["status"].to_numpy() == mainR).mean())
    v["R_same_lb"] = float(same_lb(R["lb_ctc"].to_numpy(), R["R_lb_ctc"].to_numpy()).mean())
    G = (R["ymax"] - R["parent_y_lb"]).to_numpy()
    fc = child_frac(R["status"].to_numpy(), R["lb_ctc"].to_numpy(), R["parent_y_lb"].to_numpy(), G)
    fm = child_frac(mainR, R["R_lb_ctc"].to_numpy(), R["parent_y_lb"].to_numpy(), G)
    d = np.abs(fc - fm)
    v["R_state_absdiff_q50"], v["R_state_absdiff_q90"], v["R_state_absdiff_q95"] = np.nanquantile(d, [0.5, 0.9, 0.95])
    # determinism: replays of rep 0
    r0 = probes[(probes["rep"] == 0) & (probes["replay"] == 0)]
    rp = probes[probes["replay"] == 1]
    jj = rp.merge(r0, on=["file", "seed", "row", "var", "side"], suffixes=("_rp", "_r0"))
    v["replays"] = len(jj)
    v["replay_identical"] = float(((jj["status_rp"] == jj["status_r0"]) &
                                   same_lb(jj["lb_ctc_rp"].to_numpy(), jj["lb_ctc_r0"].to_numpy())).mean())
    return v


# ----------------------------------------------------------------------------- margin
def noise_thresholds(cr):
    """95th percentile of |reward(rep i) - reward(rep j)| for the same candidate (stratum X)."""
    x = cr[(cr["stratum"] == "X") & (cr["is_extra"] == 0) & ~cr["failed"]]
    piv = {r: x.pivot_table(index=["file", "seed", "row", "var"], columns="rep", values=r) for r in REWARDS}
    out = {}
    for r, t in piv.items():
        diffs = np.concatenate([np.abs(t[a] - t[b]).dropna().to_numpy() for a in t.columns for b in t.columns if a < b])
        out[r] = dict(q50=np.quantile(diffs, 0.5), q90=np.quantile(diffs, 0.9), q95=np.quantile(diffs, 0.95),
                      pct_nonzero=100 * np.mean(diffs > 0))
    return pd.DataFrame(out).T


def box_table(cr, delta, stratum="X"):
    """per box: chosen vs best alternative, per reward."""
    x = cr[(cr["stratum"] == stratum) & (cr["is_extra"] == 0) & ~cr["failed"]]
    boxes = []
    for (f, s, row), g in x.groupby(["file", "seed", "row"]):
        reps = sorted(g["rep"].unique())
        cho = g[g["is_chosen"] == 1].set_index("rep")
        alts = g[g["is_chosen"] == 0]
        if len(cho) != len(reps) or alts.empty:
            continue
        b = dict(file=f, seed=s, row=row, n_alt=alts["var"].nunique(), nreps=len(reps))
        for r in REWARDS:
            thr = 1.0 if r == "nclosed" else max(delta[r], MIN_DELTA)
            per_alt = []
            for v, ga in alts.groupby("var"):
                ga = ga.set_index("rep")
                d = (ga[r] - cho[r]).reindex(reps)
                per_alt.append(dict(var=v, mean=d.mean(), sup=bool((d >= thr - 1e-12).all() if r == "nclosed" else (d > thr).all()),
                                    inf=bool((d <= -thr + 1e-12).all() if r == "nclosed" else (d < -thr).all())))
            pa = pd.DataFrame(per_alt)
            ib = pa["mean"].idxmax()
            b["%s_chosen" % r] = cho[r].mean()
            b["%s_delta_best" % r] = pa["mean"].max()
            b["%s_sup" % r] = bool(pa["sup"].any())                  # some alternative clearly better
            b["%s_chosen_sup" % r] = bool(pa["inf"].all())           # LSmear's choice clearly better than all
            b["%s_best_var" % r] = int(pa.loc[ib, "var"]) if pa["mean"].max() > 0 else -1
            b["%s_delta_sup" % r] = pa.loc[pa["sup"], "mean"].max() if pa["sup"].any() else np.nan
        boxes.append(b)
    return pd.DataFrame(boxes)


def boot_macro(series_by_inst):
    """95% bootstrap interval of the mean over instances (instances resampled)."""
    a = np.asarray(series_by_inst, float)
    a = a[~np.isnan(a)]
    if len(a) < 2:
        return (np.nan, np.nan)
    m = RNG.choice(a, size=(N_BOOT, len(a)), replace=True).mean(1)
    return tuple(np.quantile(m, [0.025, 0.975]))


# ----------------------------------------------------------------------------- history
def main_rewards(m):
    """rewards observed in the main search at each bisection (what a history could use)."""
    G = (m["L_ymax"] - m["y_lb"]).to_numpy()
    ok = np.isfinite(G) & (G > 0)
    out = {}
    fr = {}
    for c in "LR":
        st = m["%s_status" % c].to_numpy()
        closed = np.isin(st, [1, 2, 3])
        f = np.where(closed, 1.0, np.clip((m["%s_lb_ctc" % c].to_numpy() - m["y_lb"].to_numpy()) / G, 0, 1))
        fr[c] = (f, closed)
    rw = rewards_from_fracs(fr["L"][0], fr["R"][0], fr["L"][1], fr["R"][1])
    rw[~ok] = np.nan
    return rw


def history_features(m, nvar, rows_needed):
    """for each row t in rows_needed and each variable j: n_j(t), shrunk mean_j(t) of each
    reward, using only the bisections < t (exclusive cumulative sums)."""
    rw = main_rewards(m)
    var = m["var"].to_numpy()
    T, V = len(m), nvar + 1
    feats = {}
    valid = ~rw["fmean"].isna().to_numpy() & (var != nvar)      # x-variable bisections with a finite gap
    onehot = np.zeros((T, V))
    onehot[np.arange(T), var] = valid
    cnt = np.vstack([np.zeros(V), np.cumsum(onehot, 0)[:-1]])  # exclusive
    gcnt = np.concatenate([[0], np.cumsum(valid)[:-1]])
    idx = np.array(sorted(rows_needed), int)
    for r in REWARDS:
        x = np.where(valid, rw[r].to_numpy(), 0.0)
        s = np.zeros((T, V)); s[np.arange(T), var] = x
        cs = np.vstack([np.zeros(V), np.cumsum(s, 0)[:-1]])
        gs = np.concatenate([[0], np.cumsum(x)[:-1]])
        gmean = np.where(gcnt > 0, gs / np.maximum(gcnt, 1), np.nan)
        shr = (cs + PRIOR_N * gmean[:, None]) / (cnt + PRIOR_N)
        feats[r] = pd.DataFrame(shr[idx], index=idx)
    feats["n"] = pd.DataFrame(cnt[idx], index=idx)
    return feats


def logistic_fit(X, y, l2=L2, it=50):
    X1 = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X1.shape[1])
    reg = l2 * np.eye(len(w)); reg[0, 0] = 0
    for _ in range(it):
        p = 1 / (1 + np.exp(-X1 @ w))
        g = X1.T @ (p - y) / len(y) + reg @ w
        H = (X1 * (p * (1 - p))[:, None]).T @ X1 / len(y) + reg
        step = np.linalg.solve(H + 1e-12 * np.eye(len(w)), g)
        w -= step
        if np.max(np.abs(step)) < 1e-10:
            break
    return w


def logistic_pred(w, X):
    return 1 / (1 + np.exp(-np.column_stack([np.ones(len(X)), X]) @ w))


def auc(y, p):
    y = np.asarray(y); p = np.asarray(p)
    if y.min() == y.max():
        return np.nan
    r = pd.Series(p).rank().to_numpy()
    n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n0 * n1)


def logloss(y, p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def history_analysis(cr, plan, mains, res, delta):
    nvar = {r["file"]: int(r["nvar"]) for _, r in res.iterrows()}
    x = cr[(cr["stratum"] == "X") & (cr["is_extra"] == 0) & ~cr["failed"]]
    mean_rw = x.groupby(["file", "seed", "row", "var", "is_chosen", "score"])[REWARDS].mean().reset_index()
    pl = plan[plan["stratum"] == "X"][["file", "seed", "row", "sample_rank", "n_eligible"]]
    pairs = []
    for (f, s), g in mean_rw.groupby(["file", "seed"]):
        feats = history_features(mains[(f, s)], nvar[f], g["row"].unique())
        nsamp = pl[(pl["file"] == f) & (pl["seed"] == s)]
        half = nsamp["sample_rank"].max() / 2.0
        rank = nsamp.set_index("row")["sample_rank"]
        for row, gb in g.groupby("row"):
            c = gb[gb["is_chosen"] == 1]
            if c.empty:
                continue
            c = c.iloc[0]
            for _, a in gb[gb["is_chosen"] == 0].iterrows():
                d = dict(file=f, seed=s, row=row, test=bool(rank[row] > half),
                         x_score=np.log(a["score"] / c["score"]),
                         x_n=np.log1p(feats["n"].loc[row, a["var"]]) - np.log1p(feats["n"].loc[row, c["var"]]))
                for r in REWARDS:
                    d["x_hist_" + r] = feats[r].loc[row, a["var"]] - feats[r].loc[row, c["var"]]
                    d["diff_" + r] = a[r] - c[r]
                    d["alt_" + r] = a[r]; d["cho_" + r] = c[r]
                pairs.append(d)
    pairs = pd.DataFrame(pairs)
    results, per_inst = [], []
    for r in REWARDS:
        thr = 0.5 if r == "nclosed" else max(delta[r], MIN_DELTA)
        p = pairs[np.abs(pairs["diff_" + r]) > thr].dropna(subset=["x_hist_" + r]).copy()
        p["y"] = (p["diff_" + r] > 0).astype(float)
        tr, te = p[~p["test"]], p[p["test"]]
        f0, f1 = ["x_score"], ["x_score", "x_hist_" + r, "x_n"]
        mu, sd = tr[f1].mean(), tr[f1].std().replace(0, 1)
        Z = lambda d, cols: ((d[cols] - mu[cols]) / sd[cols]).to_numpy()
        w0, w1 = logistic_fit(Z(tr, f0), tr["y"].to_numpy()), logistic_fit(Z(tr, f1), tr["y"].to_numpy())
        te = te.assign(p0=logistic_pred(w0, Z(te, f0)), p1=logistic_pred(w1, Z(te, f1)))
        # bootstrap over instances of the AUC difference
        insts = te["file"].unique()
        bd = []
        for _ in range(N_BOOT // 4):
            pick = RNG.choice(insts, len(insts), replace=True)
            bb = pd.concat([te[te["file"] == i] for i in pick])
            bd.append(auc(bb["y"], bb["p1"]) - auc(bb["y"], bb["p0"]))
        bd = np.array(bd)
        # decision rule on the test boxes: switch to the alternative of highest p1 if p1 > 0.5
        allp = pairs[pairs["test"]].copy()
        allp = allp.assign(p1=logistic_pred(w1, Z(allp.fillna({"x_hist_" + r: 0}), f1)))
        gain = []
        for _, gb in allp.groupby(["file", "seed", "row"]):
            best = gb.loc[gb["p1"].idxmax()]
            picked = best["alt_" + r] if best["p1"] > 0.5 else best["cho_" + r]
            oracle = max(gb["alt_" + r].max(), best["cho_" + r])
            gain.append((picked - best["cho_" + r], oracle - best["cho_" + r], best["p1"] > 0.5))
        gain = np.array(gain, float)
        sp = pd.Series(te["x_hist_" + r]).rank().corr(pd.Series(te["diff_" + r]).rank())
        results.append(dict(reward=r, thr=thr, pairs_all=len(pairs), pairs_kept=len(p), train=len(tr), test=len(te),
                            test_pos_rate=te["y"].mean(), auc_M0=auc(te["y"], te["p0"]), auc_M1=auc(te["y"], te["p1"]),
                            dauc=auc(te["y"], te["p1"]) - auc(te["y"], te["p0"]),
                            dauc_lo=np.nanquantile(bd, 0.025), dauc_hi=np.nanquantile(bd, 0.975),
                            logloss_M0=logloss(te["y"], te["p0"]), logloss_M1=logloss(te["y"], te["p1"]),
                            w1_score=w1[1], w1_hist=w1[2], w1_n=w1[3],
                            spearman_hist_diff_test=sp,
                            rule_switch_rate=gain[:, 2].mean(), rule_mean_gain=gain[:, 0].mean(),
                            oracle_mean_gain=gain[:, 1].mean()))
        for fname, gi in te.groupby("file"):
            per_inst.append(dict(reward=r, file=short(fname), test=len(gi), pos_rate=gi["y"].mean(),
                                 auc_M0=auc(gi["y"], gi["p0"]), auc_M1=auc(gi["y"], gi["p1"])))
    return pairs, pd.DataFrame(results), pd.DataFrame(per_inst)


# ----------------------------------------------------------------------------- main
def main():
    res_tsv, data, plan_dir, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
    fmt = lambda x: "%.3g" % x
    res, probes, plan, mains = load(res_tsv, data, plan_dir)

    print("== validation ==")
    val = validation(probes, mains, res)
    for k, v in val.items():
        print("  %-24s %s" % (k, v))
    pd.Series(val).to_csv(os.path.join(out, "validation.csv"))

    cr = candidate_rewards(probes)
    cr.to_csv(os.path.join(out, "candidate_rewards.csv.gz"), index=False)
    print("\n== probes == contractions: %d, candidate-reps: %d, failed: %d" % (len(probes), len(cr), int(cr["failed"].sum())))
    t = probes.groupby(probes["file"].map(short))["cpu_us"].median()
    print("median CPU time of one contraction (us) per instance:\n" + t.round(0).to_string())

    noise = noise_thresholds(cr)
    noise.to_csv(os.path.join(out, "noise.csv"))
    print("\n== noise between repetitions (same candidate, stratum X) ==\n" + noise.to_string(float_format=fmt))
    delta = noise["q95"].to_dict()

    bx = box_table(cr, delta, "X")
    bx.to_csv(os.path.join(out, "boxes_X.csv"), index=False)
    bx["inst"] = bx["file"].map(short)
    print("\n== stratum X: boxes = %d ==" % len(bx))
    summ = []
    for r in REWARDS:
        by_inst = bx.groupby("inst")["%s_sup" % r].mean() * 100
        by_inst_c = bx.groupby("inst")["%s_chosen_sup" % r].mean() * 100
        lo, hi = boot_macro(by_inst)
        dsup = bx["%s_delta_sup" % r].dropna()
        summ.append(dict(reward=r, thr=1.0 if r == "nclosed" else max(delta[r], MIN_DELTA),
                         pct_alt_sup_pooled=100 * bx["%s_sup" % r].mean(), pct_alt_sup_macro=by_inst.mean(),
                         macro_ci_lo=lo, macro_ci_hi=hi, n_inst_ge5=int((by_inst >= 5).sum()),
                         pct_chosen_sup_macro=by_inst_c.mean(),
                         median_delta_sup=dsup.median() if len(dsup) else np.nan,
                         q90_delta_sup=dsup.quantile(0.9) if len(dsup) else np.nan,
                         mean_delta_best=bx["%s_delta_best" % r].mean(),
                         pct_best_is_alt=100 * (bx["%s_delta_best" % r] > 0).mean()))
    summ = pd.DataFrame(summ).set_index("reward")
    summ.to_csv(os.path.join(out, "margin_summary.csv"))
    print(summ.to_string(float_format=fmt))

    per_inst = bx.groupby("inst").agg(boxes=("row", "size"), n_alt=("n_alt", "mean"),
                                      **{"sup_" + r: ("%s_sup" % r, lambda s: 100 * s.mean()) for r in REWARDS},
                                      **{"chosen_sup_" + r: ("%s_chosen_sup" % r, lambda s: 100 * s.mean()) for r in ["fmean", "dmin"]},
                                      **{"dbest_" + r: ("%s_delta_best" % r, "mean") for r in ["fmean", "dmin"]})
    per_inst.to_csv(os.path.join(out, "margin_per_instance.csv"))
    print("\n== per instance (%) ==\n" + per_inst.to_string(float_format=lambda x: "%.1f" % x))
    per_seed = bx.groupby(["inst", "seed"])[["%s_sup" % r for r in PRIMARY]].mean().mul(100).unstack("seed")
    per_seed.to_csv(os.path.join(out, "margin_per_seed.csv"))
    print("\n== per seed: % boxes with an alternative clearly better ==\n" + per_seed.round(1).to_string())

    # dependence on the reward
    agree = pd.DataFrame(index=REWARDS, columns=REWARDS, dtype=float)
    for a in REWARDS:
        for b in REWARDS:
            agree.loc[a, b] = 100 * (bx["%s_sup" % a] == bx["%s_sup" % b]).mean()
    agree.to_csv(os.path.join(out, "reward_agreement.csv"))
    print("\n== agreement between rewards on 'an alternative is clearly better' (%) ==\n" + agree.round(1).to_string())
    corr = bx[["%s_delta_best" % r for r in REWARDS]].rank().corr()
    print("Spearman between rewards of delta_best:\n" + corr.round(2).to_string())

    # criteria (README section 9)
    ok = []
    for r in PRIMARY:
        s = summ.loc[r]
        c = (s["pct_alt_sup_macro"] >= 10) and (s["n_inst_ge5"] >= 7) and (s["median_delta_sup"] > 2 * delta[r])
        ok.append(c)
        print("criterion margin [%s]: macro=%.1f%% (>=10), instances>=5%%: %d (>=7), median delta_sup=%.3g (> %.3g) -> %s"
              % (r, s["pct_alt_sup_macro"], s["n_inst_ge5"], s["median_delta_sup"], 2 * delta[r], c))
    print("MARGIN RELEVANT (>=2 of fmean, dmin, prod):", sum(ok) >= 2)

    # strata Y and extra y (apart)
    by = box_table(cr, delta, "Y")
    by.to_csv(os.path.join(out, "boxes_Y.csv"), index=False)
    if len(by):
        print("\n== stratum Y (LSmear chose y): boxes = %d ==" % len(by))
        print(pd.DataFrame({r: [100 * by["%s_sup" % r].mean(), 100 * by["%s_chosen_sup" % r].mean()] for r in REWARDS},
                           index=["% an x clearly better than y", "% y clearly better than all x"]).round(1).to_string())
    ey = cr[(cr["is_extra"] == 1) & ~cr["failed"]]
    if len(ey):
        ch = cr[(cr["stratum"] == "X") & (cr["is_chosen"] == 1) & ~cr["failed"]]
        j = ey.merge(ch, on=["file", "seed", "row", "rep"], suffixes=("_y", "_c"))
        print("\n== extra y in stratum X: %d boxes; mean(y - chosen) per reward ==" % j[["file", "seed", "row"]].drop_duplicates().shape[0])
        print(pd.Series({r: (j[r + "_y"] - j[r + "_c"]).mean() for r in REWARDS}).round(3).to_string())

    # history
    pairs, hres, hinst = history_analysis(cr, plan, mains, res, delta)
    pairs.to_csv(os.path.join(out, "history_pairs.csv.gz"), index=False)
    hres.to_csv(os.path.join(out, "history_models.csv"), index=False)
    hinst.to_csv(os.path.join(out, "history_per_instance.csv"), index=False)
    print("\n== history: test set (second half of each run) ==\n" + hres.set_index("reward").T.to_string(float_format=fmt))
    print("\n== history per instance (test) ==\n" + hinst.pivot(index="file", columns="reward", values=["auc_M0", "auc_M1"]).round(3).to_string())


if __name__ == "__main__":
    main()
