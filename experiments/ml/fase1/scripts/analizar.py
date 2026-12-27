#!/usr/bin/env python3
"""Fase 1: análisis del oráculo de componentes.

Para cada nodo (subárbol) hay una corrida por brazo. Métricas:
  - costo: tiempo de CPU con piso PISO s; timeout o error = PAR2 (2 x límite).
    También se repite todo con nodos (determinista, sin ruido).
  - oráculo: el mejor brazo en ese nodo. Regret de una política =
    costo(política) / costo(oráculo).
  - políticas comparadas: completo (la referencia), el mejor brazo fijo
    (el que minimiza la media geométrica sobre todos los nodos internos) y el
    oráculo por instancia (el mejor brazo en la raíz, usado en toda la
    instancia).
  - control de ruido: completo_rep es idéntico a completo. El "oráculo" entre
    {completo, completo_rep} mide cuánto se gana solo por ruido de tiempo.
Se agrega por instancia (media geométrica) y luego entre instancias.

    python3 scripts/analizar.py > resultados/resumen.md
"""
import math
import os
import warnings

import numpy as np
import pandas as pd

warnings.simplefilter("ignore")
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PISO = 0.01
T_NODO, T_RAIZ = 30, 60
REF, REP = "completo", "completo_rep"


def geo(x):
    x = np.asarray(list(x), dtype=float)
    return float(np.exp(np.log(x).mean())) if len(x) else float("nan")


def cargar():
    d = pd.read_csv(os.path.join(AQUI, "resultados", "oraculo.csv"))
    lim = np.where(d.nodo == 0, T_RAIZ, T_NODO)
    ok = ~d.estado.isin(["timeout", "error"])
    d["cerrado"] = ok
    d["t"] = np.where(ok, np.maximum(pd.to_numeric(d.tiempo, errors="coerce"), PISO), 2 * lim)
    nodos = pd.to_numeric(d.nodos, errors="coerce").fillna(0)
    d["n"] = np.where(ok, np.maximum(nodos, 1), 2 * nodos.clip(lower=1))
    return d


def por_instancia_luego_global(serie_por_nodo):
    """serie indexada por (instancia, nodo) -> geo por instancia -> geo global."""
    g = serie_por_nodo.groupby(level=0).apply(geo)
    return geo(g), g


def analizar(d, met, brazos, titulo):
    out = []
    p = d.pivot_table(index=["instancia", "nodo"], columns="brazo", values=met, aggfunc="first")
    p = p.dropna(subset=brazos)
    raiz = p.xs(0, level="nodo")[brazos]
    intn = p[p.index.get_level_values("nodo") > 0][brazos]

    orac = intn.min(axis=1)
    fijo_geo = {b: por_instancia_luego_global(intn[b] / orac)[0] for b in brazos}
    mejor_fijo = min(fijo_geo, key=fijo_geo.get)
    inst_mejor = raiz.idxmin(axis=1)          # oráculo por instancia (elegido en la raíz)
    pol_inst = intn.apply(lambda r: r[inst_mejor[r.name[0]]], axis=1)

    out.append(f"\n### {titulo}\n")
    out.append(f"{len(intn)} nodos internos en {intn.index.get_level_values(0).nunique()} instancias "
               f"(más {len(raiz)} raíces).\n")
    out.append("| política | regret vs oráculo por región (geo) | elige el mejor (±10%) |")
    out.append("|---|---|---|")
    def fila(nombre, serie):
        r, _ = por_instancia_luego_global(serie / orac)
        acierto = float(((serie / orac) <= 1.10).mean())
        out.append(f"| {nombre} | {r:.2f} | {100*acierto:.0f}% |")
    fila(f"siempre `{REF}` (referencia)", intn[REF])
    fila(f"mejor brazo fijo (`{mejor_fijo}`)", intn[mejor_fijo])
    fila("oráculo por instancia (mejor brazo en la raíz)", pol_inst)
    out.append("| oráculo por región | 1.00 | 100% |")

    out.append("\nRegret de cada brazo fijo (geo) y cuántas veces es el mejor (±10%):\n")
    out.append("| brazo | regret | mejor en |")
    out.append("|---|---|---|")
    for b in brazos:
        out.append(f"| `{b}` | {fijo_geo[b]:.2f} | {100*float(((intn[b]/orac) <= 1.10).mean()):.0f}% |")
    return out, intn, orac


def main():
    d = cargar()
    brazos_todos = [b for b in ["completo", "xtaylor", "affine", "sin_cvx", "sin_ipopt_cvx"]
                    if b in set(d.brazo)]
    L = ["# Fase 1: oráculo de componentes por subárbol\n"]
    est = d.groupby("brazo").cerrado.mean()
    L.append("Subárboles cerrados por brazo: " +
             ", ".join(f"`{b}` {100*v:.0f}%" for b, v in est.items()) + "\n")

    for met, nom in [("t", "Tiempo de CPU (piso 0.01 s, timeout = 2x límite)"),
                     ("n", "Nodos (determinista)")]:
        o, intn, orac = analizar(d, met, brazos_todos, nom)
        L += o

    # control de ruido
    if REP in set(d.brazo):
        p = d.pivot_table(index=["instancia", "nodo"], columns="brazo", values="t", aggfunc="first")
        p = p[p.index.get_level_values("nodo") > 0].dropna(subset=[REF, REP])
        orac_ruido = p[[REF, REP]].min(axis=1)
        r, _ = por_instancia_luego_global(p[REF] / orac_ruido)
        dif = geo(np.maximum(p[REF], p[REP]) / np.minimum(p[REF], p[REP]))
        L.append("\n### Control de ruido de tiempo\n")
        L.append(f"`{REF}` contra su réplica exacta en {len(p)} nodos: el 'oráculo' entre las dos "
                 f"gana {r:.2f}x solo por ruido (diferencia típica entre corridas: {dif:.2f}x). "
                 f"Todo regret de tiempo por debajo de este nivel no es margen real.\n")

    # por tamaño del subárbol (los triviales dominan el ruido)
    p = d.pivot_table(index=["instancia", "nodo"], columns="brazo", values="t", aggfunc="first")
    p = p[p.index.get_level_values("nodo") > 0].dropna(subset=brazos_todos)
    grande = p[REF] >= 0.1
    if grande.any():
        q = p[grande][brazos_todos]
        r, g = por_instancia_luego_global(q[REF] / q.min(axis=1))
        L.append(f"\nSolo subárboles donde `{REF}` tarda ≥ 0.1 s ({int(grande.sum())} nodos, "
                 f"{q.index.get_level_values(0).nunique()} instancias): regret de `{REF}` = {r:.2f}.\n")
        L.append("Instancias con más margen (regret geo de la referencia):\n")
        L.append("| instancia | nodos | regret |")
        L.append("|---|---|---|")
        cuenta = q.groupby(level=0).size()
        for inst, v in g.sort_values(ascending=False).head(8).items():
            L.append(f"| {inst} | {cuenta[inst]} | {v:.2f} |")
    print("\n".join(L))


if __name__ == "__main__":
    main()
