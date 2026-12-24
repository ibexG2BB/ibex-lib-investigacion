#!/usr/bin/env python3
"""P1a: relajación por instancia en las familias con redes embebidas.

Para cada instancia (red de profundidad L, ancho w, dimensión d) hay una
corrida por brazo: both (= completo), affine, xtaylor. Se reporta, por eje
de tamaño, estado, tiempo y nodos de cada brazo, y el techo de elegir la
relajación por instancia: oráculo = mejor brazo, regret de both = t(both)/t(oráculo).
Tiempo con piso 0.01 s; timeout = PAR2 (2 x límite).

    python3 scripts/analizar_p1a.py > resultados/resumen_p1a.md
"""
import os

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAZOS = ["both", "affine", "xtaylor"]
T = 60


def geo(x):
    x = np.asarray(list(x), float)
    return float(np.exp(np.log(x).mean())) if len(x) else float("nan")


def cargar():
    meta = pd.read_csv(os.path.join(AQUI, "instancias", "redes.csv")).set_index("instancia")
    t, n, e = {}, {}, {}
    for b in BRAZOS:
        p = os.path.join(AQUI, "resultados", b + ".csv")
        if not os.path.exists(p):
            continue
        d = pd.read_csv(p).set_index("instancia")
        ok = d.estado == "resuelta"
        t[b] = np.where(ok, np.maximum(pd.to_numeric(d.cpu, errors="coerce"), 0.01), 2 * T)
        t[b] = pd.Series(t[b], index=d.index)
        n[b] = pd.to_numeric(d.nodos, errors="coerce")
        e[b] = d.estado
    return meta, pd.DataFrame(t), pd.DataFrame(n), pd.DataFrame(e)


def main():
    meta, t, n, e = cargar()
    br = [b for b in BRAZOS if b in t]
    t = t.dropna(subset=br); idx = t.index
    m = meta.loc[idx]
    L = ["# P1a: relajación por instancia en redes embebidas\n",
         f"{len(idx)} instancias con los brazos {', '.join(br)} (60 s).\n"]

    L.append("## Resueltas y tiempo por brazo\n")
    filas = []
    for b in br:
        ok = e[b].loc[idx] == "resuelta"
        filas.append({"brazo": b, "resueltas": int(ok.sum()),
                      "tiempo vs both (geo, PAR2)": f"{geo(t[b] / t['both']):.2f}",
                      "nodos vs both (ambas resueltas)": f"{geo((n[b].clip(lower=1) / n['both'].clip(lower=1))[ok & (e['both'].loc[idx] == 'resuelta')]):.2f}"})
    L.append(pd.DataFrame(filas).to_markdown(index=False) + "\n")

    orac = t[br].min(axis=1)
    L.append("## Techo de elegir la relajación por instancia, según el tamaño\n")
    L.append("Regret = t(brazo fijo) / t(mejor brazo en esa instancia). PAR2 con timeouts.\n")
    for eje, base in [("L", {"d": 2, "w": 8}), ("w", {"d": 2, "L": 2}), ("d", {"L": 2, "w": 8})]:
        sel = m[(m[list(base)] == pd.Series(base)).all(axis=1)]
        filas = []
        for (fun, tipo, v), g in sel.groupby(["fun", "tipo", eje]):
            i = g.index
            fila = {"función": fun, "tipo": tipo, eje: v}
            for b in br:
                fila[b] = (f"{t[b][i].iloc[0]:.2f}s/{int(n[b][i].iloc[0]) if pd.notna(n[b][i].iloc[0]) else '-'}"
                           if e[b][i].iloc[0] == "resuelta" else "TO")
            fila["mejor"] = t[br].loc[i].idxmin(axis=1).iloc[0]
            fila["regret both"] = f"{(t['both'][i] / orac[i]).iloc[0]:.2f}"
            filas.append(fila)
        L.append(f"### Eje {eje} (fijo: {base})\n")
        L.append("Celdas: tiempo/nodos, o TO.\n")
        L.append(pd.DataFrame(filas).to_markdown(index=False) + "\n")

    # resumen global del techo
    dif = (t[br].max(axis=1) > 1)
    L.append("## Resumen del techo por instancia\n")
    for b in br:
        L.append(f"- `{b}` fijo: regret {geo(t[b] / orac):.2f} en todas; "
                 f"{geo((t[b] / orac)[dif]):.2f} en las {int(dif.sum())} donde algún brazo tarda > 1 s.")
    print("\n".join(L))


if __name__ == "__main__":
    main()
