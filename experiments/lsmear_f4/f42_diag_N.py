#!/usr/bin/env python3
"""F4-2, post hoc and descriptive: where alarm N of f42_analyze.py comes from.

Not preregistered. It reads the same logged runs as f42_analyze.py (data/f42) and changes nothing in the
official verdict. It is written after seeing the result, to explain the alarm, not to reinterpret it.

For each instance and arm with an x (not the goal y) that is linear at the decision (lin_r = 1) and has
V2 > eps in the sampled rows (.v2nvar), it reports:
  - rows checked and rows above eps;
  - quantiles of V2/eps and of rho/(u*S*(R+2)) in those rows. For a linear x with c_j = 0, V2/w equals the
    stationarity residual |c_j - pi_j - r_j - sum_r pi_r A_rj| up to rounding, so V2 > eps means that the LP
    duals do not satisfy stationarity to the precision that eps assumes;
  - quantiles of S_j in those rows (S_j tiny means that every multiplier in column j is near zero);
  - rows where V2 = w*S exactly (V2/eps = 1/K): one term carries all the magnitude.
It also counts, over all decisions (.v2n), the pairs (decision, x with lin_r = 1) above eps and the V2-N
rescues, and how many rescues chose a linear x.

usage (from experiments/):  python3 -I lsmear_f4/f42_diag_N.py lsmear_f4/data/f42 > lsmear_f4/results/f42b/diag_alarma_N.txt
"""
import glob
import gzip
import json
import os
import sys

import numpy as np
import pandas as pd

U = 2.0 ** -53
base = sys.argv[1]
ARMS = [("V1", "v1"), ("V2", "v2"), ("V2N", "v2n")]


def inst_of(path):
    return os.path.basename(path).split("__")[1]


insts = sorted({inst_of(p) for p in glob.glob(f"{base}/v1/dual/*.v2n.csv.gz")})
print("F4-2: diagnóstico POST HOC de la alarma N (descriptivo; no forma parte del prerregistro y no cambia el veredicto)")
print("Fuente: registros con --dual-log de data/f42 (las mismas corridas que usa f42_analyze.py).")
print()
rows = []
for inst in insts:
    for A, a in ARMS:
        tot = dict(dec=0, linr_pairs=0, linr_above=0, rows=0, above=0, single=0, rescues=0, rescues_linr=0)
        rat, rho, S = [], [], []
        for f in sorted(glob.glob(f"{base}/{a}/dual/*__{inst}__s*.v2n.csv.gz")):
            v = pd.read_csv(f, usecols=["dec", "m", "R", "act_case", "n2_win", "n_x_linr", "n_x_linr_above",
                                        "n2_win_linr"])
            tot["dec"] += len(v)
            tot["linr_pairs"] += int(v.n_x_linr.sum())
            tot["linr_above"] += int(v.n_x_linr_above.sum())
            if A == "V2N":
                res = v[v.act_case.isin([1, 2]) & (v.n2_win >= 0)]
                tot["rescues"] += len(res)
                tot["rescues_linr"] += int((res.n2_win_linr == 1).sum())
            with gzip.open(f.replace(".v2n.csv.gz", ".raw.jsonl.gz"), "rt") as fh:
                g = json.loads(fh.readline())["goal_var"]
            vv = pd.read_csv(f.replace(".v2n.", ".v2nvar."), usecols=["dec", "j", "elig", "V2", "S", "eps",
                                                                     "ratio", "linr", "rho_u"])
            q = vv[(vv.linr == 1) & (vv.elig == 1) & (vv.j != g)]
            tot["rows"] += len(q)
            ab = q[q.V2 > q.eps].join(v.set_index("dec")[["m", "R"]], on="dec")
            if len(ab):
                K = (2 * ab.m + ab.R + 10) * U
                tot["above"] += len(ab)
                tot["single"] += int(np.isclose(ab.ratio * K, 1.0, rtol=1e-6).sum())
                rat += list(ab.ratio)
                rho += list(ab.rho_u / (ab.R + 2))
                S += list(ab.S)
        if tot["linr_above"] == 0 and tot["above"] == 0:
            continue
        r = dict(inst=inst, arm=A, **tot)
        for nm, x in (("ratio", rat), ("rho_R2", rho), ("S", S)):
            x = np.array(x)
            r[f"{nm}_q10"] = np.quantile(x, .1) if len(x) else np.nan
            r[f"{nm}_q50"] = np.median(x) if len(x) else np.nan
            r[f"{nm}_q90"] = np.quantile(x, .9) if len(x) else np.nan
            r[f"{nm}_max"] = x.max() if len(x) else np.nan
        rows.append(r)

D = pd.DataFrame(rows)
print("Instancias con alguna x lineal (lin_r = 1, distinta de y) por encima de ε:", ", ".join(sorted(D.inst.unique())))
print("Las demás instancias de E y D2: 0 pares por encima de ε en los tres brazos.")
print()
for _, r in D.iterrows():
    print(f"{r.inst:10s} {r.arm:4s} decisiones {r.dec}; pares (decisión, x lineal) {r.linr_pairs}, sobre ε {r.linr_above}"
          + (f"; rescates V2-N {r.rescues}, con x lineal {r.rescues_linr}" if r.arm == "V2N" else ""))
    print(f"{'':15s} filas muestreadas de x lineal {r.rows}, sobre ε {r.above} ({r.above / max(r.rows, 1):.2%}); "
          f"con V2 = w·S exacto: {r.single}")
    print(f"{'':15s} V2/ε          q10 {r.ratio_q10:.3g}  q50 {r.ratio_q50:.3g}  q90 {r.ratio_q90:.3g}  máx {r.ratio_max:.3g}")
    print(f"{'':15s} ρ/(u·S·(R+2)) q10 {r.rho_R2_q10:.3g}  q50 {r.rho_R2_q50:.3g}  q90 {r.rho_R2_q90:.3g}  máx {r.rho_R2_max:.3g}")
    print(f"{'':15s} S_j           q10 {r.S_q10:.3g}  q50 {r.S_q50:.3g}  q90 {r.S_q90:.3g}  máx {r.S_max:.3g}")
print()
print("Lectura (descriptiva):")
print("- Para una x lineal con c_j = 0, V2_j/w_j es el residuo de estacionariedad del LP con las duales que devuelve")
print("  SoPlex. Que supere ε significa que esas duales no cumplen la estacionariedad con la precisión que supone ε.")
print("- El cálculo es pasivo y aparece igual en V1, V2 y V2-N: es una propiedad del LP de estas instancias, no de las")
print("  decisiones de V2-N. Ningún rescate de V2-N eligió una x lineal.")
print("- La parte demostrada de ε es 2(m+4)·u·w·S; el término (R+2) para SoPlex es una ESTIMACIÓN. Aquí la estimación")
print("  falla: el residuo supera (R+2)·u·S por factores de cientos (prolog) o unidades a decenas (water-abs), y por")
print("  factores enormes cuando S_j es casi cero (todas las duales de la columna son ruido de SoPlex).")
