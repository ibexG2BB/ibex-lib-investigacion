#!/usr/bin/env python3
"""F5-0, parts 4-5: DIFFERENT search trees (V1 vs V2 logged runs of F4-1 and F4-2) and the instance table.

Part 4 (different trees)
  * first divergence: first E1 row where the V1 and V2 trees bisect a different variable (same seed, same
    instance; the runs are deterministic, so before that row the trees are identical) and whether it coincides
    with the first same-box disagreement logged on the V1 tree (.dec v1_win != v2_win);
  * mechanism of the logged runs (F4-1 and F4-2 mechanism.csv): y share, SSR paths, V2-N activations.
Part 5 (instances)
  * features measured on the SAME boxes of the V1 trees (disagreement rate, transition shares, share of the
    V1 winner score coming from bound pressure) joined with outcomes V2 vs V1 measured on DIFFERENT trees
    (timed runs: R_cells of F4-1 dev without bearing, and F4-2 E; D2 compared with the F4-2 rule 6.8 applied
    descriptively to V2 vs V1). Correlations over instances are exploratory (small n, many features).

usage (from experiments/): python3 -I lsmear_f5/f50_trees.py lsmear_f5/results/f50
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f50_lib import EXP, EXCLUDED, runs  # noqa: E402

OUT = sys.argv[1]
L = []


def P(s=""):
    L.append(s)


def spearman(a, b):
    a, b = pd.Series(a).rank(), pd.Series(b).rank()
    return float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 else np.nan


# ------------------------------------------------------------------ part 4: first divergence
R = {(r["source"], r["inst"], r["seed"], r["arm"]): r for r in runs() if r["source"] in ("DEV", "F42")}
DV = []
for (src, inst, s, arm), r in R.items():
    if arm != "V1" or (src, inst, s, "V2") not in R:
        continue
    e1 = pd.read_csv(r["e1"], usecols=["row", "var", "depth", "path"])
    e2 = pd.read_csv(R[(src, inst, s, "V2")]["e1"], usecols=["row", "var", "depth", "path"])
    n = min(len(e1), len(e2))
    diff = np.nonzero(e1["var"].values[:n] != e2["var"].values[:n])[0]
    first = int(diff[0]) if len(diff) else (n if len(e1) != len(e2) else -1)
    d = pd.read_csv(r["dual"] + ".dec.csv.gz", usecols=["bis", "v1_win", "v2_win"])
    dd = d[d.v1_win != d.v2_win]
    first_dec = int(dd.bis.iloc[0]) if len(dd) else -1
    DV.append(dict(source=src, inst=inst, seed=s, n_v1=len(e1), n_v2=len(e2), first_div=first, first_samebox=first_dec,
                   match=(first == first_dec) or (first == -1 and first_dec == -1) or (first == n and first_dec == -1),
                   depth_div=int(e1.depth.iloc[first]) if 0 <= first < len(e1) else np.nan,
                   frac_before=first / len(e1) if first >= 0 else 1.0))
DV = pd.DataFrame(DV)
DV.to_csv(f"{OUT}/trees_divergence.csv", index=False)

P("F5-0 partes 4-5: árboles DIFERENTES (corridas con registro de F4-1 y F4-2) y tabla de instancias (bearing excluido)")
P()
P("=== (4a) Primera divergencia V1 vs V2 (misma instancia y semilla; corridas deterministas)")
P(f"  pares (instancia, semilla): {len(DV)}; árboles idénticos: {(DV.first_div == -1).sum()}")
P(f"  primera divergencia = primer desacuerdo en la misma caja registrado en el árbol de V1: {DV.match.mean():.1%} "
  f"({DV.match.sum()}/{len(DV)})")
q = DV[DV.first_div >= 0]
P(f"  entre los que divergen: fila mediana {q.first_div.median():.0f}, profundidad mediana {q.depth_div.median():.0f}, "
  f"fracción del árbol de V1 previa a la divergencia: mediana {q.frac_before.median():.3f}, p90 {q.frac_before.quantile(0.9):.3f}")
bad = DV[~DV.match]
if len(bad):
    P("  no coinciden: " + ", ".join(f"{a.inst} s{a.seed} (árbol {a.first_div}, caja {a.first_samebox})" for a in bad.itertuples()))
P()

# ------------------------------------------------------------------ part 4: mechanism of logged runs
M1 = pd.read_csv(f"{EXP}/lsmear_f4/results/f4/mechanism.csv")
M1["inst"] = M1.inst.str.replace(r".*/", "", regex=True)
M1["src"] = "DEV"
M2 = pd.read_csv(f"{EXP}/lsmear_f4/results/f42b/mechanism.csv")
M2["src"] = "F42"
M = pd.concat([M1, M2], ignore_index=True)
M = M[~M.inst.isin(EXCLUDED)]
M["ssr"] = M.path2 + M.path3 + M.path4
mm = M.groupby(["src", "inst", "arm"])[["y_share", "path4", "ssr", "act", "rescues"]].mean().unstack("arm")
P("=== (4b) Mecanismo en las corridas con registro (media de 3 semillas): cuota de y y de SSR (caminos 2-4), V1 → V2")
P(f"  instancia     y V1   y V2   SSR V1  SSR V2   act V2-N")
rows = []
for (src, inst), z in mm.iterrows():
    rows.append(dict(src=src, inst=inst, y1=z[("y_share", "V1")], y2=z[("y_share", "V2")], s1=z[("ssr", "V1")],
                     s2=z[("ssr", "V2")], p4_2=z[("path4", "V2")], act=z[("act", "V2N")]))
MT = pd.DataFrame(rows)
for z in MT.sort_values("inst").itertuples():
    if abs(z.y2 - z.y1) > 0.02 or abs(z.s2 - z.s1) > 0.01 or z.act > 0:
        P(f"  {z.inst:12s} {z.y1:5.3f}  {z.y2:5.3f}   {z.s1:5.3f}   {z.s2:5.3f}   {z.act:8.1f}")
P(f"  (se listan las instancias con |Δy| > 0,02, |ΔSSR| > 0,01 o activaciones de V2-N; {len(MT)} instancias en total)")
P(f"  instancias con más y en V2 que en V1: {(MT.y2 > MT.y1 + 1e-12).sum()}, con menos: {(MT.y2 < MT.y1 - 1e-12).sum()}")
P()

# ------------------------------------------------------------------ part 5: outcomes V2 vs V1
F41 = pd.read_csv(f"{EXP}/lsmear_f4/results/f4/per_instance.csv")
F41["inst"] = F41.inst.str.replace(r".*/", "", regex=True)
F41 = F41[~F41.inst.isin(EXCLUDED)].rename(columns={"R_cells_V2/V1": "R2"})
F42 = pd.read_csv(f"{EXP}/lsmear_f4/results/f42b/per_instance.csv").rename(columns={"R_cells_V2/V1": "R2"})
PS = pd.read_csv(f"{EXP}/lsmear_f4/results/f42b/per_seed.csv")


def rule68(a, b):
    """F4-2 rule 6.8 (copied from f42_analyze.compare68), applied here to V2 (a) vs V1 (b): descriptive only."""
    sa, sb = a["status"] == "SUCCESS", b["status"] == "SUCCESS"
    if sa != sb:
        return "win" if sa else "loss"
    if sa and sb:
        r = a["cells"] / b["cells"]
        return "win" if r < 0.95 else "loss" if r > 1.05 else "tie"
    la = a["loup"] if a["loup"] == a["loup"] else math.inf
    lb = b["loup"] if b["loup"] == b["loup"] else math.inf
    fa, fb = math.isfinite(la), math.isfinite(lb)
    if fa != fb:
        return "win" if fa else "loss"
    ua = a["uplo"] if a["uplo"] == a["uplo"] else -math.inf
    ub = b["uplo"] if b["uplo"] == b["uplo"] else -math.inf
    if fa and fb:
        ga, gb = (la - ua) / max(1.0, abs(la)), (lb - ub) / max(1.0, abs(lb))
        if ga < gb - max(0.01 * gb, 1e-9):
            return "win"
        if gb < ga - max(0.01 * ga, 1e-9):
            return "loss"
        return "tie"
    if not (math.isfinite(ua) and math.isfinite(ub)):
        if math.isfinite(ua) != math.isfinite(ub):
            return "win" if math.isfinite(ua) else "loss"
        return "tie"
    tol = max(1e-6 * max(1.0, abs(ub)), 1e-9)
    return "win" if ua > ub + tol else "loss" if ua < ub - tol else "tie"


OUTC = []
for z in F41.itertuples():
    R2 = z.R2
    if z.V1_solved == 3 and z.V2_solved == 3:
        cls = "neutral" if abs(R2 - 1) < 1e-12 else ("mejora" if R2 < 1 else "empeora")
        OUTC.append(dict(inst=z.inst, set="F4-1", R=R2, cls=cls))
    elif z.V2_solved > z.V1_solved:
        OUTC.append(dict(inst=z.inst, set="F4-1", R=np.nan, cls="mejora (solo V2 resuelve)"))
    else:
        OUTC.append(dict(inst=z.inst, set="F4-1", R=np.nan, cls="sin resolver ambos"))
for z in F42[F42.stratum != "D2"].itertuples():
    R2 = z.R2
    cls = "neutral" if abs(R2 - 1) < 1e-12 else ("mejora" if R2 < 1 else "empeora")
    OUTC.append(dict(inst=z.inst, set="F4-2 E", R=R2, cls=cls))
for inst, q in PS[PS.stratum == "D2"].groupby("inst"):
    res = []
    for s in q.itertuples():
        a = dict(status=s.V2_status, cells=s.V2_cells, loup=s.V2_loup, uplo=s.V2_uplo)
        b = dict(status=s.V1_status, cells=s.V1_cells, loup=s.V1_loup, uplo=s.V1_uplo)
        res.append(rule68(a, b))
    w, l = res.count("win"), res.count("loss")
    cls = "mejora" if w >= 2 else "empeora" if l >= 2 else "empate"
    OUTC.append(dict(inst=inst, set="F4-2 D2", R=np.nan, cls=cls + " (regla 6.8, " + "/".join(res) + ")"))
OUTC = pd.DataFrame(OUTC)

# ------------------------------------------------------------------ part 5: same-box features on V1 trees
SB = pd.read_csv(f"{OUT}/samebox_runs.csv")
SB = SB[(SB.arm == "V1") & SB.source.isin(["DEV", "F42"])].copy()
den = SB.lp_dec.replace(0, np.nan)
SB["dis"] = 1 - SB.agree / den
for c, k in (("x->x'", "xx"), ("x->y", "xy"), ("x->none", "xn")):
    SB[k] = SB[c] / den
SB["y1"] = SB.v1_y / den
SB["y2sb"] = SB.v2_y / den
SB["mucol"] = SB.n_mu_col_dec / den
SB["lp_frac"] = SB.lp_dec / SB.bisections
FE = SB.groupby("inst")[["dis", "xx", "xy", "xn", "y1", "y2sb", "mucol", "lp_frac"]].mean()
VW = pd.read_csv(f"{OUT}/v1winner_sampled.csv")
VW = VW[(VW.arm == "V1") & VW.source.isin(["DEV", "F42"])]
FE["bshare_mean"] = VW.groupby("inst").bshare.mean()
FE["bshare_p90"] = VW.groupby("inst").bshare.quantile(0.9)
nvar = {}
for (src, inst, s, arm), r in R.items():
    if arm == "V1" and inst not in nvar:
        d = pd.read_csv(r["dual"] + ".dec.csv.gz", usecols=["n", "m"], nrows=1)
        if len(d):
            nvar[inst] = (int(d.n.iloc[0]), int(d.m.iloc[0]))
FE["n"] = pd.Series({k: v[0] for k, v in nvar.items()})
FE["m"] = pd.Series({k: v[1] for k, v in nvar.items()})
T = OUTC.merge(FE, left_on="inst", right_index=True, how="left")
T.to_csv(f"{OUT}/instances.csv", index=False)

P("=== (5a) Resultados V2 vs V1 (árboles distintos, corridas cronometradas) con rasgos medidos en la misma caja (árboles de V1)")
P("  dis = fracción de decisiones LP en que V2 elegiría otra cosa; x' / y / none = tipo de cambio; bsh = media de la parte")
P("  del puntaje del ganador de V1 que es presión de cota (w|r|/V1, muestra .var); ycaja1/2 = cuota de y elegida en la misma caja")
P(f"  {'instancia':12s} {'conjunto':8s} {'R V2/V1':>8s}  {'clase':34s} {'n':>4s} {'dis':>6s} {'x´':>6s} {'y':>6s} {'none':>6s} {'bsh':>6s} {'ycaja1':>6s} {'ycaja2':>6s}")
order = {"mejora": 0, "mejora (solo V2 resuelve)": 0, "neutral": 2, "empeora": 3}
T["o"] = T.cls.map(lambda c: order.get(c, 1 if c.startswith("mejora") else 3 if c.startswith("empeora") else 2))
for z in T.sort_values(["o", "R"]).itertuples():
    P(f"  {z.inst:12s} {z.set:8s} {z.R:8.3f}  {z.cls:34s} {z.n:4.0f} {z.dis:6.3f} {z.xx:6.3f} {z.xy:6.3f} "
      f"{z.xn:6.3f} {z.bshare_mean:6.3f} {z.y1:6.3f} {z.y2sb:6.3f}")
P()
TT = T[T.R.notna() & (T.dis > 0)]
P(f"=== (5b) Correlaciones de Spearman con log R(V2/V1) sobre las {len(TT)} instancias resueltas por ambos y con dis > 0")
P("  EXPLORATORIO: n pequeño, varios rasgos, sin corrección por comparaciones múltiples; los árboles difieren.")
for c in ("dis", "xx", "xy", "xn", "bshare_mean", "bshare_p90", "y1", "y2sb", "mucol", "n"):
    P(f"  {c:12s} ρ = {spearman(TT[c], np.log(TT.R)):+.3f}")
P()
P("  Medias de rasgos por clase (todas las instancias con dis > 0):")
T["cls2"] = T.cls.str.split(" ").str[0]
g = T[T.dis > 0].groupby("cls2")[["dis", "xx", "xy", "xn", "bshare_mean", "y1", "y2sb"]].agg(["mean", "count"])
for cl, z in g.iterrows():
    P(f"  {cl:9s} n={int(z[('dis', 'count')]):2d}  dis {z[('dis', 'mean')]:.3f}  x´ {z[('xx', 'mean')]:.3f}  "
      f"y {z[('xy', 'mean')]:.3f}  none {z[('xn', 'mean')]:.4f}  bsh {z[('bshare_mean', 'mean')]:.3f}  "
      f"ycaja V1 {z[('y1', 'mean')]:.3f} → V2 {z[('y2sb', 'mean')]:.3f}")
open(f"{OUT}/trees_summary.txt", "w").write("\n".join(L) + "\n")
print("\n".join(L))

# ------------------------------------------------------------------ part 5c: tree-level noise scale
# Seed-to-seed spread of V1 itself (same heuristic, different random corners of X-Taylor => different trees):
# s_V1 = mean over the 3 seed pairs of |log(cells_s / cells_s')|. Compared with |log R(V2/V1)|. Descriptive only.
PS41 = pd.read_csv(f"{EXP}/lsmear_f4/results/f4/per_seed.csv")
PS41["inst"] = PS41.inst.str.replace(r".*/", "", regex=True)
PS41 = PS41[~PS41.inst.isin(EXCLUDED)].rename(columns={"V1_nb_cells": "V1_cells", "V2_nb_cells": "V2_cells"})
NZ = []
for src, ps in (("F4-1", PS41), ("F4-2 E", PS[PS.stratum != "D2"])):
    for inst, q in ps.groupby("inst"):
        if not ((q.V1_status == "SUCCESS").all() and (q.V2_status == "SUCCESS").all()):
            continue
        c1, c2 = q.V1_cells.to_numpy(float), q.V2_cells.to_numpy(float)
        sv1 = np.mean([abs(np.log(c1[i] / c1[j])) for i in range(len(c1)) for j in range(i + 1, len(c1))])
        r = np.log(c2 / c1)
        NZ.append(dict(inst=inst, set=src, logR=float(np.mean(r)), sV1=sv1, worse=int((r > 0).sum()), better=int((r < 0).sum())))
NZ = pd.DataFrame(NZ).merge(FE[["dis"]], left_on="inst", right_index=True, how="left")
NZ.to_csv(f"{OUT}/noise_scale.csv", index=False)
L2 = ["", "=== (5c) Escala de ruido entre árboles: dispersión de V1 entre semillas s_V1 = media |log(c_s/c_s')| frente a |log R(V2/V1)|",
      "  (instancias resueltas por V1 y V2 en las 3 semillas y con árboles distintos; descriptivo)",
      f"  {'instancia':12s} {'conjunto':7s} {'log R':>7s} {'s_V1':>6s} {'|logR|/s_V1':>11s}  semillas V2 peor/mejor   dis"]
for z in NZ[NZ.dis > 0].sort_values("logR").itertuples():
    L2.append(f"  {z.inst:12s} {z.set:7s} {z.logR:+7.3f} {z.sV1:6.3f} {abs(z.logR) / z.sV1 if z.sV1 > 0 else np.inf:11.2f}  {z.worse}/{z.better}"
              f"                    {z.dis:.3f}")
q = NZ[NZ.dis > 0]
L2.append(f"  instancias con log R > 0 (empeora): {(q.logR > 0).sum()}; de ellas con |log R| > s_V1: {((q.logR > 0) & (q.logR.abs() > q.sV1)).sum()}")
L2.append(f"  instancias con log R < 0 (mejora):  {(q.logR < 0).sum()}; de ellas con |log R| > s_V1: {((q.logR < 0) & (q.logR.abs() > q.sV1)).sum()}")
open(f"{OUT}/trees_summary.txt", "a").write("\n".join(L2) + "\n")
print("\n".join(L2))

# ------------------------------------------------------------------ part 4c: y share by depth (logged runs, different trees)
L3 = ["", "=== (4c) Cuota de y por franja de profundidad, V1 vs V2 (corridas con registro; árboles distintos)",
      "  Por instancia con dis > 0: cuota media de las 3 semillas; se cuentan las instancias con más y en V2, por franja."]
bands = ["d0-10", "d11-20", "d21-30", "d31-40", "d41-60", "d61-inf"]
inst_dis = set(FE.index[FE.dis > 0])
for b in bands:
    up = dn = eq = 0
    ws = []
    for (src, inst), q in M[M.inst.isin(inst_dis)].groupby(["src", "inst"]):
        a = q[q.arm == "V1"]
        c = q[q.arm == "V2"]
        if (a[f"n_{b}"].sum() < 30) or (c[f"n_{b}"].sum() < 30):
            continue
        y1 = (a[f"y_share_{b}"] * a[f"n_{b}"]).sum() / a[f"n_{b}"].sum()
        y2 = (c[f"y_share_{b}"] * c[f"n_{b}"]).sum() / c[f"n_{b}"].sum()
        ws.append(y2 - y1)
        up += y2 > y1 + 1e-12
        dn += y2 < y1 - 1e-12
        eq += abs(y2 - y1) <= 1e-12
    if ws:
        L3.append(f"  {b:8s} instancias {len(ws):2d}: V2 más y en {up}, menos en {dn}, igual en {eq}; Δ mediana {np.median(ws):+.3f}")
open(f"{OUT}/trees_summary.txt", "a").write("\n".join(L3) + "\n")
print("\n".join(L3))

# ------------------------------------------------------------------ part 4d: same-box x->y by depth, within instance
SD = pd.read_csv(f"{OUT}/samebox_depth.csv")
SD = SD[(SD.arm == "V1") & SD.inst.isin(inst_dis)]
SD["deep"] = ~SD.band.isin(["0-9", "10-19"])
g = SD.groupby(["inst", "deep"])[["n", "x2y", "x2x", "disagree"]].sum()
L4 = ["", "=== (4d) Misma caja (árboles de V1), dentro de cada instancia: cuota x->y y x->x' en profundidad < 20 frente a ≥ 20",
      "  (instancias con dis > 0 y ≥ 100 decisiones LP en cada lado)"]
rows = []
for inst in g.index.get_level_values(0).unique():
    try:
        a, b = g.loc[(inst, False)], g.loc[(inst, True)]
    except KeyError:
        continue
    if a.n < 100 or b.n < 100:
        continue
    rows.append(dict(inst=inst, y_sh=a.x2y / a.n, y_dp=b.x2y / b.n, x_sh=a.x2x / a.n, x_dp=b.x2x / b.n))
W = pd.DataFrame(rows)
L4.append(f"  instancias {len(W)}: x->y mayor en profundidad en {(W.y_dp > W.y_sh).sum()}, menor en {(W.y_dp < W.y_sh).sum()}; "
          f"x->x' mayor en profundidad en {(W.x_dp > W.x_sh).sum()}, menor en {(W.x_dp < W.x_sh).sum()}")
L4.append(f"  mediana x->y: {W.y_sh.median():.3f} (< 20) → {W.y_dp.median():.3f} (≥ 20); x->x': {W.x_sh.median():.3f} → {W.x_dp.median():.3f}")
open(f"{OUT}/trees_summary.txt", "a").write("\n".join(L4) + "\n")
print("\n".join(L4))

# ------------------------------------------------------------------ part 5d: is the bound-pressure "signal" stronger where V2 loses?
FNS = pd.read_csv(f"{OUT}/farnear_sampled.csv.gz")
FNS = FNS[(FNS.arm == "V1") & FNS.has_mu & FNS.source.isin(["DEV", "F42"])]
fd = FNS.groupby("inst").apply(lambda z: pd.Series(dict(nfn=len(z), dfn=(z.f_far - z.f_near).mean())), include_groups=False)
Z = NZ[NZ.dis > 0].merge(fd, left_on="inst", right_index=True, how="left")
Z = Z[Z.nfn >= 30]
L5 = ["", "=== (5d) Δ lejana-cercana de la variable bisecada con μ ≠ 0 (árboles de V1) frente a log R(V2/V1), por instancia",
      f"  instancias resueltas por ambos, dis > 0 y ≥ 30 bisecciones muestreadas con μ ≠ 0: {len(Z)}; "
      f"Spearman(Δ, log R) = {spearman(Z.dfn, Z.logR):+.3f}  (EXPLORATORIO)",
      "  " + ", ".join(f"{z.inst} Δ {z.dfn:+.2f} / logR {z.logR:+.2f}" for z in Z.sort_values('dfn').itertuples())]
open(f"{OUT}/trees_summary.txt", "a").write("\n".join(L5) + "\n")
print("\n".join(L5))
