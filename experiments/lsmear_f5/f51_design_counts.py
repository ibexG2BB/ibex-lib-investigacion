#!/usr/bin/env python3
"""F5-1 design support (existing logs only, nothing is run): size of the population of boxes where V1 and V2
disagree, per instance, tree (V1 / V2 logged runs of F4-1 and F4-2), seed and transition type, plus the cost per
cell of the timed runs. Used only to size the sample and the budget of the F5-1 design (DISENO_F5-1.md).

usage (from experiments/): python3 -I lsmear_f5/f51_design_counts.py lsmear_f5/results/f51_design
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f50_lib import EXP, EXCLUDED, runs, goal_var, transition  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rows = []
for r in runs():
    if r["source"] not in ("DEV", "F42") or r["arm"] not in ("V1", "V2"):
        continue
    g = goal_var(r["dual"])
    if g is None:
        continue
    d = pd.read_csv(r["dual"] + ".dec.csv.gz", usecols=["dec", "bis", "rc_ok", "v1_win", "v2_win", "y_lb"])
    e = pd.read_csv(r["e1"], usecols=["row", "depth", "path", "loup"])
    m = d.merge(e, left_on="bis", right_on="row")
    # path 1 = LSmear decided with its LP; path 4 = LP optimal but no LSmear winner (SSR). On a V2 tree,
    # x->none / y->none boxes are path 4 (V2 had no winner, V1 had one); they are disagreements too.
    m = m[m.path.isin([1, 4]) & (m.rc_ok == 1)]
    m["t"] = transition(m, g)
    dis = m[m.t != "agree"]
    rows.append(dict(source=r["source"], stratum=r["stratum"], inst=r["inst"], tree=r["arm"], seed=r["seed"],
                     e1_rows=len(e), lp_dec=len(m), dis=len(dis),
                     xx=int((dis.t == "x->x'").sum()), xy=int((dis.t == "x->y").sum()),
                     xn=int((dis.t == "x->none").sum()), yn=int((dis.t == "y->none").sum()),
                     dis_ub=int(np.isfinite(dis.loup).sum()),
                     dis_depth_med=float(dis.depth.median()) if len(dis) else np.nan,
                     last_dis_row=int(dis.bis.max()) if len(dis) else -1))
C = pd.DataFrame(rows)
C.to_csv(f"{OUT}/population_runs.csv", index=False)

# cost per cell (timed runs): F4-2 per_seed and F4-1 per_seed
P2 = pd.read_csv(f"{EXP}/lsmear_f4/results/f42b/per_seed.csv")
P1 = pd.read_csv(f"{EXP}/lsmear_f4/results/f4/per_seed.csv")
P1["inst"] = P1.inst.str.replace(r".*/", "", regex=True)
cost = {}
for inst, q in P2.groupby("inst"):
    cost[inst] = float(np.median(q.V1_time_per_cell_ms))
for inst, q in P1.groupby("inst"):
    cost[inst] = float(np.median(1000 * q.V1_time / q.V1_nb_cells))

I = C.groupby(["inst", "tree"]).agg(source=("source", "first"), stratum=("stratum", "first"), seeds=("seed", "nunique"),
                                    lp_dec=("lp_dec", "sum"), dis=("dis", "sum"), xx=("xx", "sum"), xy=("xy", "sum"),
                                    xn=("xn", "sum"), yn=("yn", "sum"), dis_ub=("dis_ub", "sum"),
                                    seeds_with_dis=("dis", lambda s: int((s > 0).sum())),
                                    max_last_row=("last_dis_row", "max")).reset_index()
I["ms_per_cell_V1"] = I.inst.map(cost)
I = I[~I.inst.isin(EXCLUDED)]
I.to_csv(f"{OUT}/population_instances.csv", index=False)

L = ["F5-1 (diseño): población de cajas con V1 ≠ V2 en los árboles con registro de F4-1 y F4-2 (bearing excluido)",
     "Decisiones con LP óptimo y costos reducidos leídos (rc_ok): camino 1 (LSmear decide) y camino 4 (SSR porque el brazo",
     "no tiene ganador; en árboles de V2 son los x→none / y→none). Conteos sumados sobre las semillas.",
     "",
     f"{'instancia':12s} {'árbol':5s} {'fuente':6s} {'sem':>3s} {'dec LP':>8s} {'V1≠V2':>7s} {'x→x´':>6s} {'x→y':>6s} {'x→none':>6s} "
     f"{'y→none':>6s} {'con UB':>7s} {'sem>0':>5s} {'ms/celda':>8s}"]
for z in I.sort_values(["inst", "tree"]).itertuples():
    if z.dis == 0:
        continue
    L.append(f"{z.inst:12s} {z.tree:5s} {z.source:6s} {z.seeds:3d} {z.lp_dec:8d} {z.dis:7d} {z.xx:6d} {z.xy:6d} {z.xn:6d} "
             f"{z.yn:6d} {z.dis_ub:7d} {z.seeds_with_dis:5d} {z.ms_per_cell_V1:8.2f}")
J = I[I.dis > 0]
L += ["",
      f"instancias con algún desacuerdo: {J.inst.nunique()} (árbol V1: {J[J.tree == 'V1'].inst.nunique()}, árbol V2: {J[J.tree == 'V2'].inst.nunique()})",
      f"instancias con ≥ 30 cajas V1≠V2 en el árbol de V1: {(I[(I.tree == 'V1')].dis >= 30).sum()}; en el árbol de V2: {(I[(I.tree == 'V2')].dis >= 30).sum()}",
      f"total de cajas V1≠V2: árbol V1 {int(J[J.tree == 'V1'].dis.sum())}, árbol V2 {int(J[J.tree == 'V2'].dis.sum())}"]

# ------------------------------------------------------------------ budget of the F5-1 design (estimates)
QXX, QXY, QNONE, R1, R2, K, FORK_MS = 40, 20, 20, 8, 4, 16, 1.0   # quotas per (instance, tree), split over the 3 seeds
T1 = pd.read_csv(f"{EXP}/lsmear_f4/results/f42b/per_seed.csv")
T0 = pd.read_csv(f"{EXP}/lsmear_f4/results/f4/per_seed.csv")
T0["inst"] = T0.inst.str.replace(r".*/", "", regex=True)
tmax = {}
for inst, q in T1.groupby("inst"):
    tmax[(inst, "V1")], tmax[(inst, "V2")] = float(q.V1_time.sum()), float(q.V2_time.sum())
for inst, q in T0.groupby("inst"):
    tmax[(inst, "V1")], tmax[(inst, "V2")] = float(q.V1_time.sum()), float(q.V2_time.sum())
B = J.copy()
B["n_xx"] = np.minimum(QXX, B.xx)
B["n_xy"] = np.minimum(QXY, B.xy)
B["n_none"] = np.minimum(QNONE, B.xn + B.yn)
B["n_box"] = B.n_xx + B.n_xy + B.n_none
B["replay_s"] = [tmax.get((i, t), np.nan) * 1.5 for i, t in zip(B.inst, B.tree)]   # +50 %: logging and probe bookkeeping
B["lvl1_s"] = B.n_box * (2 * 2 * R1 * 1.1) * (B.ms_per_cell_V1 + FORK_MS) / 1000
B["lvl2_s"] = B.n_box * (2 * R2 * K * 3) * B.ms_per_cell_V1 / 1000          # per bisection: LP + 2 children
B.to_csv(f"{OUT}/budget.csv", index=False)
L += ["",
      f"=== Presupuesto estimado (cuotas por instancia y árbol: x→x´ {QXX}, x→y {QXY}, V2 sin ganador {QNONE}; censo si hay menos;",
      f"    nivel 1: 2 decisiones × 2 hijas × {R1} repeticiones +10 % reejecución; nivel 2: 2 decisiones × {R2} repeticiones × {K} "
      f"bisecciones; costo por contracción ≈ ms/celda de V1 + {FORK_MS:.0f} ms de fork; reproducción ≤ 1,5 × tiempo cronometrado)",
      f"  cajas: {int(B.n_box.sum())} (x→x´ {int(B.n_xx.sum())}, x→y {int(B.n_xy.sum())}, sin ganador {int(B.n_none.sum())}; "
      f"árboles de V1 {int(B[B.tree == 'V1'].n_box.sum())}, de V2 {int(B[B.tree == 'V2'].n_box.sum())})",
      f"  CPU: reproducción {B.replay_s.sum() / 3600:.2f} h; nivel 1 {B.lvl1_s.sum() / 3600:.2f} h; nivel 2 {B.lvl2_s.sum() / 3600:.2f} h; "
      f"total {(B.replay_s.sum() + B.lvl1_s.sum() + B.lvl2_s.sum()) / 3600:.2f} h",
      "  instancias más caras (total CPU, h): " + ", ".join(
          f"{i} {v / 3600:.2f}" for i, v in (B.assign(tot=B.replay_s + B.lvl1_s + B.lvl2_s).groupby("inst").tot.sum()
                                                .sort_values(ascending=False).head(6)).items())]
for t in ("V1", "V2"):
    s_ = B[B.tree == t]
    L += [f"  árbol {t}: instancias con ≥ 20 cajas x→x´: {(s_.n_xx >= 20).sum()} ({', '.join(sorted(s_[s_.n_xx >= 20].inst))});",
          f"            con ≥ 10 cajas x→y: {(s_.n_xy >= 10).sum()} ({', '.join(sorted(s_[s_.n_xy >= 10].inst))});",
          f"            con ≥ 10 cajas sin ganador de V2: {', '.join(sorted(s_[s_.n_none >= 10].inst))}"]
open(f"{OUT}/population_summary.txt", "w").write("\n".join(L) + "\n")
print("\n".join(L))
