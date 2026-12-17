#!/usr/bin/env python3
"""F5-0, part 1: same-box comparison of V1 and V2 (and identity checks of the score algebra).

Every number here compares V1 and V2 on the SAME box: both scores are computed by the passive dual log
(ibex_LSmearDualLog.cpp) from the same LP of the same decision. The tree is the one of the arm that ran
(V1, V2 or V2-N); the other score is what that arm would have chosen on that very box.

usage (from experiments/): python3 -I lsmear_f5/f50_samebox.py lsmear_f5/results/f50
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from f50_lib import runs, goal_var, dec_table, transition, band, DEPTH_LABELS  # noqa: E402

OUT = sys.argv[1]
CATS = ["agree", "x->x'", "x->y", "x->none", "y->none", "y->x", "none->any", "other"]
RUN, BAND, IDN, WIN = [], [], [], []

for r in runs():
    g = goal_var(r["dual"])
    if g is None:  # no LP decision in this run (LSmear never solved its LP): nothing to compare
        RUN.append(dict(source=r["source"], stratum=r["stratum"], inst=r["inst"], arm=r["arm"], seed=r["seed"],
                        lp_dec=0))
        continue
    d, e = dec_table(r)
    d = d[d.rc_ok == 1].copy()
    d["tcat"] = transition(d, g)
    d["band"] = band(d.depth)
    own = {"V1": "v1_win", "V2": "v2_win", "V2N": "v2_win"}[r["arm"]]
    p1 = d[d.path == 1]
    row = dict(source=r["source"], stratum=r["stratum"], inst=r["inst"], arm=r["arm"], seed=r["seed"],
               bisections=len(e), lp_dec=len(d), path1=len(p1),
               chosen_eq_own=float((p1["var"] == p1[own]).mean()) if len(p1) else np.nan)
    for c in CATS:
        row[c] = int((d.tcat == c).sum())
    row["v1_y"] = int((d.v1_win == g).sum())
    row["v2_y"] = int((d.v2_win == g).sum())
    row["v1_none"] = int((d.v1_win == -1).sum())
    row["v2_none"] = int((d.v2_win == -1).sum())
    row["n_mu_col_dec"] = int((d.n_mu_col > 0).sum())
    RUN.append(row)
    for b, q in d.groupby("band", observed=True):
        BAND.append(dict(source=r["source"], inst=r["inst"], arm=r["arm"], seed=r["seed"], band=b, n=len(q),
                         disagree=int((q.tcat != "agree").sum()), x2y=int((q.tcat == "x->y").sum()),
                         x2x=int((q.tcat == "x->x'").sum()), x2n=int((q.tcat == "x->none").sum()),
                         v1_y=int((q.v1_win == g).sum()), v2_y=int((q.v2_win == g).sum())))

    # sampled decisions (.var): algebra check and composition of the V1 winner score.
    # Exact forms for an x (c_j = 0), with N_j = sum_i d_i (J_ij - a_ij) (columns N_lo, N_hi):
    #   V2_j = w_j mag(N_j) (+ stationarity residual),  V1_j = w_j mag(N_j - r_j),
    #   hence |V1_j - V2_j| <= w_j |r_j|,  V1_j >= w_j |r_j|,  and V1_j = V2_j + w_j |r_j| when N_j is symmetric.
    v = pd.read_csv(r["dual"] + ".var.csv.gz",
                    usecols=["dec", "j", "elig", "w", "pirow", "rc", "mu", "atb", "lin", "N_lo", "N_hi", "V1", "V2"])
    v = v[v.elig == 1]
    x = v[v.j != g].copy()
    wr = x.w * x.rc.abs()
    magN = x.w * np.maximum(x.N_lo.abs(), x.N_hi.abs())
    magNr = x.w * np.maximum((x.N_lo - x.rc).abs(), (x.N_hi - x.rc).abs())
    # tolerance: 1e-6 relative, plus 1e-9 of the largest V1 score of the same decision (noise-level scores,
    # far below anything that can win, otherwise fail a purely relative test)
    tol = 1e-9 * x.groupby("dec").V1.transform("max")
    ok2 = ((x.V2 - magN).abs() <= 1e-6 * np.maximum(x.V2, magN) + tol)
    ok1 = ((x.V1 - magNr).abs() <= 1e-6 * np.maximum(x.V1, magNr) + tol)
    rnz = x.rc.abs() > 1e-12
    addv = (x.V1 - (x.V2 + wr)).abs() <= 1e-6 * np.maximum(x.V1, 1e-12) + tol
    sym = np.isclose(x.N_lo, -x.N_hi, rtol=1e-6, atol=0) | (x.N_hi - x.N_lo <= 0)
    y = v[v.j == g]
    IDN.append(dict(source=r["source"], inst=r["inst"], arm=r["arm"], seed=r["seed"], x_rows=len(x),
                    v2_eq_wmagN=int(ok2.sum()), v1_eq_wmagNr=int(ok1.sum()),
                    v1_lt_wr=int((x.V1 < wr * (1 - 1e-9)).sum()),
                    diff_gt_wr=int(((x.V1 - x.V2).abs() > wr * (1 + 1e-9) + 1e-9 * np.maximum(x.V1, 1e-12)).sum()),
                    rc_nonzero=int(rnz.sum()), additive_rnz=int((addv & rnz).sum()), v1_lt_v2=int((x.V1 < x.V2 * (1 - 1e-9)).sum()),
                    n_symmetric=int(sym.sum()),
                    y_rows=len(y), y_v1_ne_v2=int((~np.isclose(y.V1, y.V2, rtol=1e-12, atol=0)).sum())))
    dk = d[["dec", "depth", "tcat", "v1_win", "v2_win"]]
    z = x.merge(dk, on="dec")
    z = z[z.j == z.v1_win]
    if len(z):
        WIN.append(pd.DataFrame(dict(
            source=r["source"], inst=r["inst"], arm=r["arm"], seed=r["seed"], dec=z.dec.values, depth=z.depth.values,
            cat=z.tcat.values, w1=z.j.values, V1=z.V1.values, V2=z.V2.values,
            bshare=np.where(z.V1 > 0, z.w * z.rc.abs() / z.V1.where(z.V1 > 0, 1), np.nan),
            mu_where=np.select([(z.rc.abs() > 1e-12) & (z.pirow.abs() <= 1e-12),
                                (z.pirow.abs() > 1e-12) & (z.rc.abs() <= 1e-12), z.mu.abs() <= 1e-12],
                               ["col", "row", "none"], "split"),
            atb=z.atb.values, lin=z.lin.values)))

RUN = pd.DataFrame(RUN)
BAND = pd.DataFrame(BAND)
IDN = pd.DataFrame(IDN)
WIN = pd.concat(WIN, ignore_index=True)
RUN.to_csv(f"{OUT}/samebox_runs.csv", index=False)
BAND.to_csv(f"{OUT}/samebox_depth.csv", index=False)
IDN.to_csv(f"{OUT}/identity_runs.csv", index=False)
WIN.to_csv(f"{OUT}/v1winner_sampled.csv", index=False)


def P(*a):
    print(*a)


P("F5-0 parte 1: V1 frente a V2 en la MISMA caja (registro dual pasivo; bearing excluido)")
P()
P("=== Identidades del puntaje (decisiones muestreadas .var, x elegibles distintas de y)")
T = IDN.sum(numeric_only=True)
P(f"  filas x: {int(T.x_rows)}; V2 = w·mag(N) (1e-6 rel. + 1e-9 del máximo de la decisión): {T.v2_eq_wmagN / T.x_rows:.4%}; V1 = w·mag(N - r): {T.v1_eq_wmagNr / T.x_rows:.4%}")
P(f"  V1 < w|r|: {int(T.v1_lt_wr)} filas; |V1 - V2| > w|r|: {int(T.diff_gt_wr)} filas; V1 < V2: {int(T.v1_lt_v2)} filas")
P(f"  filas con r != 0: {int(T.rc_nonzero)}; de ellas V1 = V2 + w|r| (aditivo): {T.additive_rnz / max(T.rc_nonzero, 1):.2%}; "
  f"N simétrico en {T.n_symmetric / T.x_rows:.2%} de las filas x")
P(f"  filas de y con V1_y != V2_y: {int(T.y_v1_ne_v2)} de {int(T.y_rows)}")
bad = IDN.groupby("inst")[["x_rows", "v2_eq_wmagN", "v1_eq_wmagNr", "v1_lt_v2", "rc_nonzero", "additive_rnz", "n_symmetric"]].sum()
bad = bad[(bad.v2_eq_wmagN < bad.x_rows) | (bad.v1_eq_wmagNr < bad.x_rows) | (bad.v1_lt_v2 > 0)]
P("  instancias donde alguna identidad no se cumple a 1e-6 o hay V1 < V2:")
for i, q in bad.iterrows():
    P(f"    {i:14s} filas {int(q.x_rows):8d}  V2=w·mag(N) {q.v2_eq_wmagN / q.x_rows:.4f}  V1=w·mag(N-r) {q.v1_eq_wmagNr / q.x_rows:.4f}"
      f"  V1<V2 {int(q.v1_lt_v2):6d}  aditivo|r≠0 {q.additive_rnz / max(q.rc_nonzero, 1):.3f}  N simétrico {q.n_symmetric / q.x_rows:.3f}")
P(f"  coherencia: variable bisecada = ganador del propio brazo (camino 1): mínimo por corrida {RUN.chosen_eq_own.min():.4f}")
P(f"  transiciones imposibles por álgebra (y->x, none->any, other): "
  f"{int(RUN['y->x'].sum())}, {int(RUN['none->any'].sum())}, {int(RUN['other'].sum())}")
P()
for arm in ("V1", "V2"):
    q = RUN[RUN.arm == arm]
    tot = q[CATS].sum()
    n = q.lp_dec.sum()
    P(f"=== Árboles de {arm}: decisiones LP {n} en {q.inst.nunique()} instancias")
    for c in CATS[:5]:
        P(f"  {c:8s} {int(tot[c]):8d}  {tot[c] / n:7.2%}")
    P()

P("=== Por instancia, árboles de V1 (fracción de decisiones LP; semillas sumadas)")
P(f"  {'fuente':6s} {'instancia':14s} {'dec':>8s} {'desac.':>7s} {'x->x´':>7s} {'x->y':>7s} {'x->none':>7s} "
  f"{'y V1':>6s} {'y V2':>6s}")
g1 = RUN[RUN.arm == "V1"].groupby(["source", "inst"])
for (s, i), q in g1:
    n = q.lp_dec.sum()
    P(f"  {s:6s} {i:14s} {n:8d} {1 - q.agree.sum() / n:7.3f} {q[CATS[1]].sum() / n:7.3f} "
      f"{q['x->y'].sum() / n:7.3f} {q['x->none'].sum() / n:7.3f} {q.v1_y.sum() / n:6.3f} {q.v2_y.sum() / n:6.3f}")
P()
P("=== Composición del puntaje del ganador de V1 (decisiones muestreadas; bshare = w|r| / V1)")
for c, q in WIN[WIN.arm == "V1"].groupby("cat"):
    P(f"  {c:8s} n={len(q):7d}  bshare mediana {q.bshare.median():.3f}  p10 {q.bshare.quantile(.1):.3f}  "
      f"p90 {q.bshare.quantile(.9):.3f}; μ del ganador en: "
      + ", ".join(f"{k} {v / len(q):.1%}" for k, v in q.mu_where.value_counts().items()))
P()
P("=== Desacuerdo por profundidad (árboles de V1, todas las instancias sumadas)")
b = BAND[BAND.arm == "V1"].groupby("band", observed=True)[["n", "disagree", "x2y", "x2x", "x2n", "v1_y", "v2_y"]].sum()
for k, q in b.iterrows():
    P(f"  {k:6s} n={int(q.n):8d}  desacuerdo {q.disagree / q.n:6.3f}  x->x´ {q.x2x / q.n:6.3f}  x->y {q.x2y / q.n:6.3f}  "
      f"x->none {q.x2n / q.n:6.3f}  y(V1) {q.v1_y / q.n:6.3f}  y(V2) {q.v2_y / q.n:6.3f}")
