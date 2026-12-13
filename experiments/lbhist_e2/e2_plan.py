#!/usr/bin/env python3
"""
E2 pilot: build the (reproducible) sample of boxes to probe, from the E1 logs.

The main search is deterministic and identical with or without the probe (checked by
the identity tests), so the bisection number `row` of an E1 log designates the same
box in the E2 run.

usage: e2_plan.py <E1 results.tsv> <E1 logdir> <instances.txt> <out_dir>
Writes <out_dir>/plan.csv (one line per probed box) and <out_dir>/plan_funnel.csv
(how many decisions survive each filter, per instance and seed).
"""
import os
import sys

import numpy as np
import pandas as pd

TAU = 0.10          # near-tie tolerance: score >= (1 - TAU) * score of LSmear's choice
MAX_CAND = 3        # candidates, LSmear's choice included (the goal variable y apart)
K_X = 100           # boxes per run, stratum X (LSmear chose an original variable)
K_Y = 30            # boxes per run, stratum Y (LSmear chose the goal variable y)
REPLAY_EVERY = 10   # every 10th sampled box is probed twice with the same state
SEEDS = (1, 2, 3)


def systematic(idx, k):
    """k indices spread evenly over the ordered list idx (all of them if len <= k)."""
    n = len(idx)
    if n <= k:
        return list(idx)
    return [idx[int((j + 0.5) * n / k)] for j in range(k)]


def main():
    res_tsv, logdir, inst_file, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    nvar = {}
    for line in open(res_tsv):
        if line.startswith("RESULT"):
            d = dict(t.split("=", 1) for t in line.rstrip("\n").split("\t")[1:])
            nvar[d["file"]] = int(d["nvar"])
    files = [l.strip() for l in open(inst_file) if l.strip() and not l.startswith("#")]

    plan, funnel = [], []
    for f in files:
        for s in SEEDS:
            name = f.replace("benchs/optim/", "").replace("/", "__").replace(".bch", "")
            d = pd.read_csv(os.path.join(logdir, "%s__s%d.csv.gz" % (name, s)))
            ny = nvar[f]
            V = d[["v%d" % k for k in range(1, 6)]].to_numpy()
            S = d[["s%d" % k for k in range(1, 6)]].to_numpy()
            gap = (d["L_ymax"] - d["y_lb"]).to_numpy()
            lp = (d["path"] == 1).to_numpy()
            ub = np.isfinite(gap) & (gap > 0)
            chosen = d["var"].to_numpy()
            chosen_y = chosen == ny
            inband = (V >= 0) & (S >= (1 - TAU) * S[:, [0]])
            xin = inband & (V != ny)
            nx = xin.sum(1)
            yin = (inband & (V == ny)).any(1)
            okX = lp & ub & ~chosen_y & (nx >= 2)
            okY = lp & ub & chosen_y & (nx >= 1)
            funnel.append(dict(file=f, seed=s, bisections=len(d), lsmear_lp=int(lp.sum()),
                               lp_finite_gap=int((lp & ub).sum()),
                               lp_gap_chosen_x=int((lp & ub & ~chosen_y).sum()),
                               eligible_X=int(okX.sum()), eligible_Y=int(okY.sum()),
                               eligible_X_3cand=int((okX & (nx >= 3)).sum()),
                               eligible_X_y_in_band=int((okX & yin).sum())))
            for stratum, ok, k in (("X", okX, K_X), ("Y", okY, K_Y)):
                idx = list(np.flatnonzero(ok))
                for j, i in enumerate(systematic(idx, k)):
                    xs = [int(v) for v, b in zip(V[i], xin[i]) if b]
                    if stratum == "X":
                        assert xs[0] == chosen[i]            # LSmear's choice is the top score
                        cands = xs[:MAX_CAND]
                        extra_y = ny if yin[i] else -1
                    else:
                        cands = [ny] + xs[:MAX_CAND - 1]
                        extra_y = -1
                    plan.append(dict(file=f, seed=s, row=int(d["row"].iat[i]), node=int(d["node"].iat[i]),
                                     stratum=stratum, chosen=int(chosen[i]),
                                     cands=";".join(map(str, cands)), extra_y=extra_y,
                                     replay=int(j % REPLAY_EVERY == 0),
                                     n_eligible=len(idx), sample_rank=j))
    plan = pd.DataFrame(plan)
    plan.to_csv(os.path.join(out, "plan.csv"), index=False)
    fun = pd.DataFrame(funnel)
    fun.to_csv(os.path.join(out, "plan_funnel.csv"), index=False)
    pd.set_option("display.width", 220)
    print(fun.groupby("file").sum(numeric_only=True).drop(columns="seed").to_string())
    print("\nprobed boxes:", len(plan), plan.groupby("stratum").size().to_dict(),
          " replays:", int(plan["replay"].sum()),
          " candidates (+y extra):", int(plan["cands"].str.count(";").sum() + len(plan)),
          int((plan["extra_y"] >= 0).sum()))


if __name__ == "__main__":
    main()
