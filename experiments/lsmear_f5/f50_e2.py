#!/usr/bin/env python3
"""F5-0, part 2: same-box counterfactual evidence from the E2 probes (lbhist_e2), joined with the F2a dual logs.

E2 probed, on boxes of the V1 search (group A, seeds 1-3), the bisection of several candidate variables: the
V1 winner and up to two original variables whose V1 score was >= 0.9 x the winner's (stratum X), or y and up to
two variables when V1 chose y (stratum Y); y was also probed as an extra candidate when it was in the band.
Each candidate: both children contracted from the decision state, 3 repetitions (X-Taylor random corners).

F2a logged, on the same V1 searches (same binary behaviour, same seeds, E1 byte-identical; see E2 R1 and F2-2),
which variable V2 would choose on each box (.dec: v2_win). Joining both by (instance, seed, row = bis) gives,
for the boxes where V2 disagrees with V1 and V2's variable was probed, the one-step reward of V2's choice and of
V1's choice on the SAME box. This is a local (one-step) reward; it says nothing directly about tree size.

The sample is NOT random with respect to V2: it is made of V1 near-ties. That is stated with the results.

usage (from experiments/): python3 -I lsmear_f5/f50_e2.py lsmear_f5/results/f50
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "lbhist_e2"))
import e2_analyze as E2  # noqa: E402  (reward definitions of E2, reused unchanged)
from f50_lib import EXP, EXCLUDED, goal_var  # noqa: E402

OUT = sys.argv[1]
probes = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(f"{EXP}/lbhist_e2/data/probes/*.csv*"))],
                   ignore_index=True)
probes["seed"] = probes["seed"].astype(int)
probes["inst"] = probes.file.str.replace(r".*/", "", regex=True).str.replace(".bch", "", regex=False)
probes = probes[~probes.inst.isin(EXCLUDED)]
cr = E2.candidate_rewards(probes)
cr["inst"] = cr.file.str.replace(r".*/", "", regex=True).str.replace(".bch", "", regex=False)
delta = E2.noise_thresholds(cr)["q95"].to_dict()   # E2 noise thresholds (95th pct of |rep i - rep j|)
thr = {r: max(delta[r], E2.MIN_DELTA) for r in E2.REWARDS}

# V2 choice on the same box, from the F2a dual logs of the same V1 searches
dec = []
for (f, s), q in cr.groupby(["file", "seed"]):
    cat = f.split("/")[-2]
    inst = f.split("/")[-1].replace(".bch", "")
    pre = f"{EXP}/lsmear_f2/data/f2a/A/dual/{cat}__{inst}__s{s}"
    g = goal_var(pre)
    d = pd.read_csv(pre + ".dec.csv.gz", usecols=["bis", "v1_win", "v2_win", "rc_ok"])
    d["file"], d["seed"], d["goal"] = f, s, g
    dec.append(d.rename(columns={"bis": "row"}))
dec = pd.concat(dec, ignore_index=True)

boxes = cr[~cr.failed].groupby(["inst", "file", "seed", "row", "stratum"]).size().reset_index()[
    ["inst", "file", "seed", "row", "stratum"]]
boxes = boxes.merge(dec, on=["file", "seed", "row"], how="left")
chosen = cr[cr.is_chosen == 1].groupby(["file", "seed", "row"])["var"].first().rename("e2_chosen").reset_index()
boxes = boxes.merge(chosen, on=["file", "seed", "row"], how="left")

lines = []


def P(s=""):
    lines.append(s)


P("F5-0 parte 2: evidencia contrafactual en la MISMA caja (sondas de E2 + registro dual de F2a; bearing excluido)")
P()
P(f"Cajas de E2 (sin fallos): {len(boxes)}; con decisión en el registro dual: {int(boxes.v1_win.notna().sum())}; "
  f"rc_ok: {int((boxes.rc_ok == 1).sum())}")
P(f"Validación del cruce: ganador de V1 en el registro dual = variable elegida en E2: "
  f"{float((boxes.v1_win == boxes.e2_chosen).mean()):.4%}")
P(f"Umbrales de ruido de E2 (p95 |rep i - rep j|, mínimo 0,01): " + ", ".join(f"{k} {v:.3f}" for k, v in thr.items()))
P()

# per box: what V2 would pick and whether it was probed
probed = cr[~cr.failed].groupby(["file", "seed", "row"])["var"].apply(set).rename("probed").reset_index()
boxes = boxes.merge(probed, on=["file", "seed", "row"])
boxes["v2_probed"] = [int(v) in p if v == v else False for v, p in zip(boxes.v2_win, boxes.probed)]
boxes["kind"] = np.select(
    [boxes.v2_win == boxes.v1_win, boxes.v2_win == -1, boxes.v2_probed & (boxes.v2_win == boxes.goal),
     boxes.v2_probed],
    ["agree", "V2 sin ganador", "V2 elige y (sondeada)", "V2 elige otra x (sondeada)"], "V2 elige algo no sondeado")
P("=== Qué elegiría V2 en las cajas sondeadas (estrato X = casi-empate de V1 entre x; Y = V1 eligió y)")
for st, q in boxes.groupby("stratum"):
    P(f"  estrato {st}: {len(q)} cajas; " + ", ".join(f"{k} {v}" for k, v in q.kind.value_counts().items()))
P()

# rewards: mean over the 3 repetitions, and the E2 "clearly better" rule (all 3 reps, margin > threshold)
piv = {}
for r in E2.REWARDS:
    piv[r] = cr[~cr.failed].pivot_table(index=["file", "seed", "row", "var"], columns="rep", values=r)
rows = []
for _, b in boxes[boxes.kind.isin(["V2 elige otra x (sondeada)", "V2 elige y (sondeada)"])].iterrows():
    k1 = (b.file, b.seed, b.row, int(b.v1_win))
    k2 = (b.file, b.seed, b.row, int(b.v2_win))
    rec = dict(inst=b.inst, seed=b.seed, row=b.row, stratum=b.stratum, kind=b.kind)
    for r in E2.REWARDS:
        t = piv[r]
        if k1 not in t.index or k2 not in t.index:
            rec[f"{r}_d"] = np.nan
            continue
        a1, a2 = t.loc[k1].to_numpy(), t.loc[k2].to_numpy()
        dlt = a2 - a1
        rec[f"{r}_v1"], rec[f"{r}_v2"], rec[f"{r}_d"] = np.nanmean(a1), np.nanmean(a2), np.nanmean(dlt)
        rec[f"{r}_v2_better"] = bool(np.all(dlt > thr[r]))
        rec[f"{r}_v1_better"] = bool(np.all(-dlt > thr[r]))
    rows.append(rec)
C = pd.DataFrame(rows)
boxes.drop(columns=["probed"]).to_csv(f"{OUT}/e2_boxes.csv", index=False)
C.to_csv(f"{OUT}/e2_v1_vs_v2.csv", index=False)

P("=== Cajas donde V2 elige OTRA variable sondeada: recompensa de un paso (media de 3 repeticiones), V2 - V1")
for kind, q in C.groupby("kind"):
    P(f"  {kind}: {len(q)} cajas en {q.inst.nunique()} instancias")
    for r in E2.REWARDS:
        z = q[f"{r}_d"].dropna()
        P(f"    {r:8s} Δ media {z.mean():+.4f}  mediana {z.median():+.4f}  Δ>0 {(z > 0).mean():.1%}  Δ<0 {(z < 0).mean():.1%}  "
          f"V2 claramente mejor {q[f'{r}_v2_better'].mean():.1%}  V1 claramente mejor {q[f'{r}_v1_better'].mean():.1%}")
P()
P("=== Por instancia (V2 elige otra x sondeada; fmean y nclosed)")
q = C[C.kind == "V2 elige otra x (sondeada)"]
for i, z in q.groupby("inst"):
    P(f"  {i:12s} n={len(z):4d}  Δfmean {z.fmean_d.mean():+.4f}  V2 mejor {z.fmean_v2_better.mean():.1%}  V1 mejor "
      f"{z.fmean_v1_better.mean():.1%} | Δnclosed {z.nclosed_d.mean():+.3f}  V2 mejor {z.nclosed_v2_better.mean():.1%}  "
      f"V1 mejor {z.nclosed_v1_better.mean():.1%}")
P()
P("=== Por instancia (V2 elige y sondeada; fmean, dmin y nclosed)")
q = C[C.kind == "V2 elige y (sondeada)"]
for i, z in q.groupby("inst"):
    P(f"  {i:12s} n={len(z):4d}  Δfmean {z.fmean_d.mean():+.4f}  Δdmin {z.dmin_d.mean():+.4f}  Δnclosed {z.nclosed_d.mean():+.3f}  "
      f"V1 mejor (fmean) {z.fmean_v1_better.mean():.1%}  V2 mejor (fmean) {z.fmean_v2_better.mean():.1%}")
open(f"{OUT}/e2_summary.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
