#!/usr/bin/env python3
"""F5-0, part 2b: same-box information test. On E2 boxes whose decision is in the sampled per-variable log (.var)
of the same F2a group-A V1 search, every pair of probed ORIGINAL variables (a, b) whose one-step rewards differ
clearly (all 3 repetitions, margin > E2 noise threshold) is a labelled comparison. For each score we count how
often it orders the pair like the reward (concordance). Scores compared, all from the same LP of the same box:
  V1 = w|pi_row + sum d J|,  V2 = w|mu + sum d J|,  B = w|mu| (bound pressure), Bc = w|r| (column copy of mu),
  N = w mag(N_j) (second-order part, = V2 up to the stationarity residual).
Caveat: E2 boxes are V1 near-ties (probed x have V1 >= 0.9 x winner), so V1 is nearly flat on them by design;
the test asks which OTHER quantity still separates the candidates, not whether V1 is good in general.

usage (from experiments/): python3 -I lsmear_f5/f50_e2pairs.py lsmear_f5/results/f50
"""
import glob
import itertools
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "lbhist_e2"))
import e2_analyze as E2  # noqa: E402
from f50_lib import EXP, EXCLUDED, goal_var  # noqa: E402

OUT = sys.argv[1]
probes = pd.concat([pd.read_csv(p) for p in sorted(glob.glob(f"{EXP}/lbhist_e2/data/probes/*.csv*"))], ignore_index=True)
probes["seed"] = probes["seed"].astype(int)
probes["inst"] = probes.file.str.replace(r".*/", "", regex=True).str.replace(".bch", "", regex=False)
probes = probes[~probes.inst.isin(EXCLUDED)]
cr = E2.candidate_rewards(probes)
cr = cr[~cr.failed]
delta = E2.noise_thresholds(cr)["q95"].to_dict()
thr = {r: max(delta[r], E2.MIN_DELTA) for r in E2.REWARDS}
piv = {r: cr.pivot_table(index=["file", "seed", "row", "var"], columns="rep", values=r) for r in E2.REWARDS}

S = []
for (f, s), q in cr.groupby(["file", "seed"]):
    cat, inst = f.split("/")[-2], f.split("/")[-1].replace(".bch", "")
    pre = f"{EXP}/lsmear_f2/data/f2a/A/dual/{cat}__{inst}__s{s}"
    g = goal_var(pre)
    d = pd.read_csv(pre + ".dec.csv.gz", usecols=["dec", "bis", "rc_ok"])
    v = pd.read_csv(pre + ".var.csv.gz", usecols=["dec", "j", "w", "rc", "mu", "N_lo", "N_hi", "V1", "V2"])
    rows = q[["row", "var"]].drop_duplicates().merge(d, left_on="row", right_on="bis")
    rows = rows[(rows.rc_ok == 1) & (rows["var"] != g)]
    m = rows.merge(v, left_on=["dec", "var"], right_on=["dec", "j"])
    m["B"] = m.w * m.mu.abs()
    m["Bc"] = m.w * m.rc.abs()
    m["N"] = m.w * np.maximum(m.N_lo.abs(), m.N_hi.abs())
    m["file"], m["seed"], m["inst"] = f, s, inst
    S.append(m[["inst", "file", "seed", "row", "var", "V1", "V2", "B", "Bc", "N"]])
S = pd.concat(S, ignore_index=True)

SC = ["V1", "V2", "B", "Bc", "N"]
P_ = []
for (f, s, row), q in S.groupby(["file", "seed", "row"]):
    if len(q) < 2:
        continue
    for a, b in itertools.combinations(q.to_dict("records"), 2):
        for r in E2.REWARDS:
            ka, kb = (f, s, row, a["var"]), (f, s, row, b["var"])
            t = piv[r]
            if ka not in t.index or kb not in t.index:
                continue
            dl = t.loc[ka].to_numpy() - t.loc[kb].to_numpy()
            lab = 1 if np.all(dl > thr[r]) else (-1 if np.all(-dl > thr[r]) else 0)
            if lab == 0:
                continue
            rec = dict(inst=a["inst"], file=f, seed=s, row=row, reward=r, lab=lab)
            for c in SC:
                x = a[c] - b[c]
                tie = abs(x) <= 1e-9 * max(abs(a[c]), abs(b[c]), 1e-300)
                rec[c] = 0.5 if tie else float(np.sign(x) == lab)
            P_.append(rec)
P_ = pd.DataFrame(P_)
P_.to_csv(f"{OUT}/e2_pairs.csv", index=False)

L = ["F5-0 parte 2b: ¿qué componente del puntaje ordena bien pares de candidatas en la MISMA caja? (E2 + .var de F2a; bearing excluido)",
     "",
     f"Cajas de E2 con decisión en el .var muestreado y ≥ 2 variables originales sondeadas: "
     f"{S.groupby(['file', 'seed', 'row']).filter(lambda z: len(z) >= 2).groupby(['file', 'seed', 'row']).ngroups}",
     "Par etiquetado = recompensa claramente distinta (3 repeticiones, margen > umbral de ruido de E2).",
     "Concordancia = fracción de pares en que el puntaje ordena igual que la recompensa (empate = 0,5). Azar = 0,5.",
     "Las cajas de E2 son casi-empates de V1 (≥ 0,9 × ganador): V1 es casi plano aquí por construcción.",
     ""]
for r, q in P_.groupby("reward"):
    L.append(f"  {r:8s} pares {len(q):5d} en {q.inst.nunique()} instancias:  " +
             "  ".join(f"{c} {q[c].mean():.3f}" for c in SC))
    per = q.groupby("inst")[SC].mean()
    per = per[q.groupby("inst").size() >= 10]
    if len(per):
        L.append(f"           por instancia (≥ 10 pares, {len(per)} inst.): media " + "  ".join(f"{c} {per[c].mean():.3f}" for c in SC) +
                 f";  inst. con B > 0,5: {(per.B > 0.5).sum()}, con V2 > V1: {(per.V2 > per.V1).sum()}")
L.append("")
L.append("  Detalle por instancia (fmean):")
q = P_[P_.reward == "fmean"]
for i, z in q.groupby("inst"):
    L.append(f"    {i:12s} pares {len(z):4d}  " + "  ".join(f"{c} {z[c].mean():.2f}" for c in SC))
open(f"{OUT}/e2_pairs_summary.txt", "w").write("\n".join(L) + "\n")
print("\n".join(L))
