#!/usr/bin/env python3
"""
E2 pilot: robustness checks of the history result (NOT pre-registered; added after
seeing that the history predicts much better than the LSmear scores).

Same pairs, same thresholds, same train/test split (first/second half of each run)
and same logistic model as e2_analyze.py; only the features change:
  M0        LSmear score ratio                         (pre-registered baseline)
  M1        M0 + history (rows < t of the same run)    (pre-registered)
  M1_lag    M0 + history using only rows < t - LAG      (no local / immediate information)
  M1_xseed  M0 + history of the WHOLE run of another seed of the same instance
            (a stable trait of the variable, learnable offline)
  M1_shuf   M0 + history after shuffling the variable labels of the main log
            (null: must be ~ M0)
  M0_diam   M0 + log width ratio of the two variables in the box (no history)
  M1_both   M1 + log width ratio
usage: e2_history_checks.py <pilot.tsv> <data dir> <plan dir> <out dir>
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2_analyze as A  # noqa: E402

LAG = 200
SHUF_SEED = 7


def feats_for(m, nvar, rows, variant, other=None, rng=None):
    if variant == "same":
        return A.history_features(m, nvar, rows), {r: r for r in rows}
    if variant == "lag":
        lag_rows = {r: max(0, r - LAG) for r in rows}
        return A.history_features(m, nvar, set(lag_rows.values())), lag_rows
    if variant == "xseed":
        last = len(other) - 1
        return A.history_features(other, nvar, [last]), {r: last for r in rows}
    if variant == "shuf":
        m2 = m.copy()
        x = m2["var"].to_numpy().copy()
        sel = x != nvar
        x[sel] = rng.permutation(x[sel])
        m2["var"] = x
        return A.history_features(m2, nvar, rows), {r: r for r in rows}
    raise ValueError(variant)


def build_pairs(cr, probes, plan, mains, res):
    nvar = {r["file"]: int(r["nvar"]) for _, r in res.iterrows()}
    x = cr[(cr["stratum"] == "X") & (cr["is_extra"] == 0) & ~cr["failed"]]
    mean_rw = x.groupby(["file", "seed", "row", "var", "is_chosen", "score"])[A.REWARDS].mean().reset_index()
    diam = probes[(probes["side"] == 0) & (probes["rep"] == 0) & (probes["replay"] == 0)] \
        .set_index(["file", "seed", "row", "var"])["var_diam"]
    pl = plan[plan["stratum"] == "X"]
    rng = np.random.default_rng(SHUF_SEED)
    pairs = []
    for (f, s), g in mean_rw.groupby(["file", "seed"]):
        rows = set(g["row"].unique())
        other_seed = s % 3 + 1
        F = {v: feats_for(mains[(f, s)], nvar[f], rows, v, mains[(f, other_seed)], rng)
             for v in ["same", "lag", "xseed", "shuf"]}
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
                         x_diam=np.log(diam[(f, s, row, a["var"])] / diam[(f, s, row, c["var"])]))
                for v, (fe, rmap) in F.items():
                    rr = rmap[row]
                    d["x_n_" + v] = np.log1p(fe["n"].loc[rr, a["var"]]) - np.log1p(fe["n"].loc[rr, c["var"]])
                    for r in A.REWARDS:
                        d["x_h_%s_%s" % (v, r)] = fe[r].loc[rr, a["var"]] - fe[r].loc[rr, c["var"]]
                for r in A.REWARDS:
                    d["diff_" + r] = a[r] - c[r]
                pairs.append(d)
    return pd.DataFrame(pairs)


def evaluate(pairs, delta):
    out = []
    for r in A.REWARDS:
        thr = 0.5 if r == "nclosed" else max(delta[r], A.MIN_DELTA)
        p = pairs[np.abs(pairs["diff_" + r]) > thr].copy()
        p["y"] = (p["diff_" + r] > 0).astype(float)
        models = {
            "M0": ["x_score"],
            "M0_diam": ["x_score", "x_diam"],
            "M1": ["x_score", "x_h_same_" + r, "x_n_same"],
            "M1_lag": ["x_score", "x_h_lag_" + r, "x_n_lag"],
            "M1_xseed": ["x_score", "x_h_xseed_" + r, "x_n_xseed"],
            "M1_shuf": ["x_score", "x_h_shuf_" + r, "x_n_shuf"],
            "M1_both": ["x_score", "x_diam", "x_h_same_" + r, "x_n_same"],
        }
        row = dict(reward=r, kept=len(p))
        for name, cols in models.items():
            q = p.dropna(subset=cols)
            tr, te = q[~q["test"]], q[q["test"]]
            mu, sd = tr[cols].mean(), tr[cols].std().replace(0, 1)
            Z = lambda d: ((d[cols] - mu) / sd).to_numpy()
            w = A.logistic_fit(Z(tr), tr["y"].to_numpy())
            row["auc_" + name] = A.auc(te["y"].to_numpy(), A.logistic_pred(w, Z(te)))
            row["n_test_" + name] = len(te)
        out.append(row)
    return pd.DataFrame(out).set_index("reward")


def main():
    res_tsv, data, plan_dir, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    res, probes, plan, mains = A.load(res_tsv, data, plan_dir)
    cr = A.candidate_rewards(probes)
    delta = A.noise_thresholds(cr)["q95"].to_dict()
    pairs = build_pairs(cr, probes, plan, mains, res)
    pairs.to_csv(os.path.join(out, "history_checks_pairs.csv.gz"), index=False)
    ev = evaluate(pairs, delta)
    ev.to_csv(os.path.join(out, "history_checks.csv"))
    pd.set_option("display.width", 250)
    print(ev[[c for c in ev.columns if c.startswith("auc_")] + ["kept"]].T.to_string(float_format=lambda x: "%.3f" % x))
    # how strongly do the per-variable traits agree between seeds?
    print("\nSpearman(history same run, history other seed), test pairs:")
    t = pairs[pairs["test"]]
    for r in A.REWARDS:
        print("  %-8s %.3f" % (r, t["x_h_same_" + r].rank().corr(t["x_h_xseed_" + r].rank())))


if __name__ == "__main__":
    main()
