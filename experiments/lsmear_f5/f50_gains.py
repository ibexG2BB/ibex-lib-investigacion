#!/usr/bin/env python3
"""F5-0, part 3: realized one-step rewards inside each search tree (E1 child outcomes), linked to the score.

(a) Bound pressure test. For the variable actually bisected at a sampled decision (.var), with LP point x*_j:
    the "near" child contains x*_j, the "far" child does not. If x*_j is at a bound with multiplier mu_j != 0,
    LP duality (convexity of the LP value in the bound) says that, for the SAME linear program, moving that bound
    by w_j/2 raises the LP optimum by at least |mu_j| w_j / 2 in the far child, and by nothing in the near child.
    The question is whether that shows up in the real lower bounds after contraction (y.lb after ctc), which do
    NOT come from LSmear's LP (midpoint linearization, not a relaxation). Same tree, observational.
(b) Realized rewards of V1's choice when V1 and V2 agree vs disagree on the box (V1 trees). Observational:
    the boxes are different, so it is stratified by instance and depth band.

usage (from experiments/): python3 -I lsmear_f5/f50_gains.py lsmear_f5/results/f50
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f50_lib import runs, goal_var, transition, band, child_rewards  # noqa: E402

OUT = sys.argv[1]
FN, AG = [], []
for r in runs():
    if r["arm"] == "V2N":
        continue
    g = goal_var(r["dual"])
    if g is None:
        continue
    e = pd.read_csv(r["e1"])
    rw = child_rewards(e)
    e = pd.concat([e, rw], axis=1)
    d = pd.read_csv(r["dual"] + ".dec.csv.gz", usecols=["dec", "bis", "rc_ok", "v1_win", "v2_win"])
    d = d[d.rc_ok == 1]
    d["tcat"] = transition(d, g)
    m = d.merge(e, left_on="bis", right_on="row")
    m = m[(m.path == 1) & m.ok]
    m["band"] = band(m.depth)
    # (b) per (instance, band): realized rewards of the actual bisection, by same-box category
    for (b, c), q in m.groupby(["band", "tcat"], observed=True):
        AG.append(dict(source=r["source"], inst=r["inst"], arm=r["arm"], seed=r["seed"], band=b, cat=c, n=len(q),
                       fmean=q.fmean.mean(), dmin=q.dmin.mean(), nclosed=q.nclosed.mean(),
                       ybis=float((q["var"] == g).mean())))
    # (a) far / near on sampled decisions
    v = pd.read_csv(r["dual"] + ".var.csv.gz", usecols=["dec", "j", "elig", "lb", "ub", "w", "x", "pirow", "rc", "mu", "atb"])
    z = m[["dec", "var", "depth", "fL", "fR", "closedL", "closedR", "L_ymax", "y_lb", "tcat"]].merge(
        v, left_on=["dec", "var"], right_on=["dec", "j"])
    z = z[z["var"] != g]
    if not len(z):
        continue
    mid = (z.lb + z.ub) / 2
    near_L = z.x <= mid
    z["f_near"] = np.where(near_L, z.fL, z.fR)
    z["f_far"] = np.where(near_L, z.fR, z.fL)
    z["c_near"] = np.where(near_L, z.closedL, z.closedR)
    z["c_far"] = np.where(near_L, z.closedR, z.closedL)
    z["far_is_R"] = near_L.astype(int)
    G = z.L_ymax - z.y_lb
    z["pred"] = (z.mu.abs() * z.w / 2) / G          # first-order LP gain in the far child, in units of the gap
    z["has_mu"] = (z.mu.abs() > 1e-12) & (z.atb == 1)
    z["mu_col"] = z.rc.abs() > 1e-12
    for col in ("source", "inst", "arm", "seed"):
        z[col] = r[col]
    FN.append(z[["source", "inst", "arm", "seed", "dec", "depth", "var", "tcat", "has_mu", "mu_col", "pred", "f_near",
                 "f_far", "c_near", "c_far", "far_is_R"]])

FN = pd.concat(FN, ignore_index=True)
AG = pd.DataFrame(AG)
FN.to_csv(f"{OUT}/farnear_sampled.csv.gz", index=False)
AG.to_csv(f"{OUT}/realized_by_cat.csv", index=False)
L = []


def P(s=""):
    L.append(s)


def spearman(a, b):
    a, b = pd.Series(a).rank(), pd.Series(b).rank()
    return float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 else np.nan


P("F5-0 parte 3: recompensas realizadas dentro de cada árbol (E1), ligadas al puntaje (bearing excluido)")
P()
P("=== (a) Presión de cota: hija lejana (no contiene x*_j) frente a cercana, variable bisecada en decisiones muestreadas")
P("    f = fracción del gap cerrada (1 si la hija se elimina). Δ = f_lejana - f_cercana.")
for arm in ("V1", "V2"):
    q = FN[FN.arm == arm]
    P(f"  Árboles de {arm}: {len(q)} bisecciones de x muestreadas en {q.inst.nunique()} instancias")
    for lab, z in (("μ_j ≠ 0 (x* en cota activa)", q[q.has_mu]), ("μ_j = 0", q[~q.has_mu])):
        dlt = z.f_far - z.f_near
        P(f"    {lab:30s} n={len(z):7d}  f_lejana {z.f_far.mean():.3f}  f_cercana {z.f_near.mean():.3f}  Δ media {dlt.mean():+.3f}  "
          f"Δ>0 {(dlt > 0).mean():.1%}  Δ<0 {(dlt < 0).mean():.1%}  lejana eliminada {z.c_far.mean():.1%}  cercana eliminada {z.c_near.mean():.1%}")
    z = q[q.has_mu]
    P(f"    Spearman(|μ|w/2 / gap, f_lejana) con μ≠0: {spearman(z.pred, z.f_far):.3f};  con f_cercana: {spearman(z.pred, z.f_near):.3f}")
    for lab, zz in (("μ en columna (V1 lo ve)", z[z.mu_col]), ("μ en fila (V1 no lo ve)", z[~z.mu_col])):
        dlt = zz.f_far - zz.f_near
        P(f"      {lab:26s} n={len(zz):7d}  Δ media {dlt.mean():+.3f}  Δ>0 {(dlt > 0).mean():.1%}  Δ<0 {(dlt < 0).mean():.1%}")
    P()
P("  Por instancia (árboles de V1, μ_j ≠ 0): Δ media (lejana - cercana) y n; macro = media de las instancias con n ≥ 30")
q = FN[(FN.arm == "V1") & FN.has_mu]
per = q.groupby("inst").apply(lambda z: pd.Series(dict(n=len(z), d=(z.f_far - z.f_near).mean(),
                                                         pos=((z.f_far - z.f_near) > 0).mean(),
                                                         neg=((z.f_far - z.f_near) < 0).mean())), include_groups=False)
per = per[per.n >= 30].sort_values("d")
for i, z in per.iterrows():
    P(f"    {i:14s} n={int(z.n):6d}  Δ {z.d:+.3f}  Δ>0 {z.pos:.1%}  Δ<0 {z.neg:.1%}")
P(f"    macro ({len(per)} instancias): Δ {per.d.mean():+.3f}; instancias con Δ>0: {(per.d > 0).sum()}, con Δ<0: {(per.d < 0).sum()}")
q0 = FN[(FN.arm == "V1") & ~FN.has_mu]
per0 = q0.groupby("inst").apply(lambda z: pd.Series(dict(n=len(z), d=(z.f_far - z.f_near).mean())), include_groups=False)
per0 = per0[per0.n >= 30]
P(f"    control μ_j = 0, macro ({len(per0)} instancias): Δ {per0.d.mean():+.3f}; con Δ>0: {(per0.d > 0).sum()}, con Δ<0: {(per0.d < 0).sum()}")
P()
P("  Dentro de cada instancia (controla la composición): Δ(μ en columna) - Δ(μ = 0) y Δ(μ en fila) - Δ(μ = 0);")
P("  Spearman dentro de instancia entre |μ|w/2/gap y f_lejana (μ ≠ 0). Instancias con n ≥ 30 en ambos grupos.")
for arm in ("V1", "V2"):
    q = FN[FN.arm == arm]
    dc, dr, rho = [], [], []
    for i, z in q.groupby("inst"):
        zc, zr, z0 = z[z.has_mu & z.mu_col], z[z.has_mu & ~z.mu_col], z[~z.has_mu]
        d0 = (z0.f_far - z0.f_near).mean() if len(z0) >= 30 else np.nan
        if len(zc) >= 30 and not np.isnan(d0):
            dc.append((zc.f_far - zc.f_near).mean() - d0)
        if len(zr) >= 30 and not np.isnan(d0):
            dr.append((zr.f_far - zr.f_near).mean() - d0)
        zm = z[z.has_mu]
        if len(zm) >= 30 and zm.pred.nunique() > 2:
            rho.append(spearman(zm.pred, zm.f_far))
    dc, dr, rho = np.array(dc), np.array(dr), np.array([x for x in rho if not np.isnan(x)])
    P(f"    {arm}: col-cero media {dc.mean():+.3f} en {len(dc)} inst. (>0 en {(dc > 0).sum()});  fila-cero media {dr.mean():+.3f} "
      f"en {len(dr)} inst. (>0 en {(dr > 0).sum()});  Spearman intra mediana {np.median(rho):+.3f} en {len(rho)} inst. (>0 en {(rho > 0).sum()})")
P()
P("  ¿Asimetría o ganancia total? Spearman intra-instancia (μ ≠ 0) de |μ|w/2/gap con f_cercana, fmean, dmin y nº de hijas eliminadas")
for arm in ("V1", "V2"):
    q = FN[(FN.arm == arm) & FN.has_mu].copy()
    q["fm"] = (q.f_far + q.f_near) / 2
    q["dm"] = np.minimum(q.f_far, q.f_near)
    q["nc"] = q.c_far + q.c_near
    out = {}
    for col in ("f_near", "fm", "dm", "nc"):
        rr = [spearman(z.pred, z[col]) for _, z in q.groupby("inst") if len(z) >= 30 and z.pred.nunique() > 2 and z[col].nunique() > 1]
        rr = np.array([x for x in rr if not np.isnan(x)])
        out[col] = (np.median(rr), (rr > 0).sum(), len(rr))
    P(f"    {arm}: " + "  ".join(f"{k} mediana {v[0]:+.3f} (>0 en {v[1]}/{v[2]})" for k, v in out.items()))
    q["band"] = band(q.depth)
    out = {}
    for col in ("f_far", "f_near", "fm", "nc"):
        rr = [spearman(z.pred, z[col]) for _, z in q.groupby(["inst", "band"], observed=True)
              if len(z) >= 30 and z.pred.nunique() > 2 and z[col].nunique() > 1]
        rr = np.array([x for x in rr if not np.isnan(x)])
        out[col] = (np.median(rr), (rr > 0).sum(), len(rr))
    P(f"    {arm} dentro de (instancia, franja de profundidad): " + "  ".join(f"{k} mediana {v[0]:+.3f} (>0 en {v[1]}/{v[2]})" for k, v in out.items()))
P()
P("=== (b) Árboles de V1: recompensa realizada de la bisección de V1 según la categoría en la misma caja")
P("    Comparación estratificada: diferencia (desacuerdo - acuerdo) dentro de cada (instancia, franja), luego media")
a = AG[AG.arm == "V1"]
for cat in ("x->x'", "x->y", "x->none"):
    rows = []
    for (i, b), q in a.groupby(["inst", "band"], observed=True):
        qa, qd = q[q.cat == "agree"], q[q.cat == cat]
        if qa.n.sum() >= 20 and qd.n.sum() >= 20:
            wa = lambda col, qq: (qq[col] * qq.n).sum() / qq.n.sum()
            rows.append(dict(inst=i, band=b, n=qd.n.sum(), dfm=wa("fmean", qd) - wa("fmean", qa),
                             ddm=wa("dmin", qd) - wa("dmin", qa), dnc=wa("nclosed", qd) - wa("nclosed", qa)))
    R = pd.DataFrame(rows)
    if len(R):
        byi = R.groupby("inst")[["dfm", "ddm", "dnc"]].mean()
        P(f"  {cat:8s} estratos {len(R)} en {len(byi)} instancias; diferencia media por instancia: fmean {byi.dfm.mean():+.3f}, "
          f"dmin {byi.ddm.mean():+.3f}, nclosed {byi.dnc.mean():+.3f}; instancias con fmean mayor en desacuerdo: "
          f"{(byi.dfm > 0).sum()} de {len(byi)}")
open(f"{OUT}/gains_summary.txt", "w").write("\n".join(L) + "\n")
print("\n".join(L))
