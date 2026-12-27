#!/usr/bin/env python3
"""Fase 1, confirmación en las 275 instancias: ¿la relajación afín sola
(--relax affine) le gana a X-Taylor + afín (--relax both)?

Pares comparados, corridos a la vez en la misma máquina (4 brazos en
paralelo, 60 s, experiments/componentes/scripts/brazos.sh):
  completo_affine vs completo_r2   (con Ipopt y cota lagrangiana)
  relax_affine    vs relax_r2      (sin Ipopt ni cota)
Además:
  - determinismo: completo_r2 / relax_r2 contra las corridas antiguas
    completo / relax (mismos nodos => la ablación anterior no quedó afectada
    por las corridas en paralelo);
  - rigor: los intervalos [lb, ub] de los cuatro brazos se intersectan.

Métrica de tiempo como experiments/componentes/scripts/comparar.py: media
geométrica de la razón de CPU sobre las instancias que ambos resuelven, piso
0.01 s, IC bootstrap 95%. Se reporta también restringida a instancias donde
algún brazo tarda > 1 s (las triviales diluyen la razón hacia 1).

    python3 scripts/confirmar_affine.py > resultados/confirmar_affine.md
"""
import os
import warnings

import numpy as np
import pandas as pd

warnings.simplefilter("ignore")
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.abspath(os.path.join(AQUI, "..", "..", "componentes", "resultados"))
rng = np.random.default_rng(1)
T = 60


def cargar(b):
    d = pd.read_csv(os.path.join(RES, b + ".csv"))
    for c in ["lb", "ub", "cpu", "nodos", "nvar", "nctr", "neq"]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["ok"] = d.estado == "resuelta"
    return d.set_index(["grupo", "instancia"])


def gm_ci(r, B=2000):
    r = np.asarray(r, float)
    r = r[np.isfinite(r) & (r > 0)]
    if len(r) < 2:
        return np.nan, np.nan, np.nan, len(r)
    l = np.log(r)
    boots = [np.exp(rng.choice(l, len(l)).mean()) for _ in range(B)]
    return float(np.exp(l.mean())), *np.percentile(boots, [2.5, 97.5]), len(r)


def comparar(a, b, filtro=None):
    """a: brazo nuevo, b: base. Devuelve dict de métricas sobre las instancias comunes."""
    idx = a.index.intersection(b.index)
    if filtro is not None:
        idx = idx[filtro(idx)]
    A, B_ = a.loc[idx], b.loc[idx]
    A = A[A.estado != "omitida"]; B_ = B_.loc[A.index]
    both = A.ok & B_.ok
    rt = np.maximum(A.cpu[both], 0.01) / np.maximum(B_.cpu[both], 0.01)
    rn = np.maximum(A.nodos[both], 1) / np.maximum(B_.nodos[both], 1)
    dificil = both & (np.maximum(A.cpu, B_.cpu) > 1)
    rtd = np.maximum(A.cpu[dificil], 0.01) / np.maximum(B_.cpu[dificil], 0.01)
    g = gm_ci(rt); gd = gm_ci(rtd)
    par2 = lambda X: np.where(X.ok, X.cpu, 2 * T).mean()
    return {
        "instancias": len(A),
        "resueltas (nuevo/base)": f"{int(A.ok.sum())} / {int(B_.ok.sum())}",
        "+/−": f"+{int((A.ok & ~B_.ok).sum())} / −{int((~A.ok & B_.ok).sum())}",
        "PAR2 (nuevo/base)": f"{par2(A):.1f} / {par2(B_):.1f}",
        "tiempo, ambas resueltas": f"{g[0]:.2f} [{g[1]:.2f}, {g[2]:.2f}] (n={g[3]})",
        "tiempo, alguna > 1 s": f"{gd[0]:.2f} [{gd[1]:.2f}, {gd[2]:.2f}] (n={gd[3]})",
        "más rápida/más lenta (>10%, > 1 s)": f"{int((rtd < 0.9).sum())} / {int((rtd > 1.1).sum())}",
        "nodos": f"{float(np.exp(np.log(rn).mean())):.2f}" if len(rn) else "nan",
    }


def main():
    br = {b: cargar(b) for b in ["completo_affine", "completo_r2", "relax_affine", "relax_r2",
                                 "completo", "relax"]}
    L = ["# Confirmación: relajación afín sola contra X-Taylor + afín (275 instancias, 60 s)\n"]

    # determinismo
    L.append("## Determinismo y corridas anteriores\n")
    for nuevo, viejo in [("completo_r2", "completo"), ("relax_r2", "relax")]:
        a, b = br[nuevo], br[viejo]
        idx = a.index.intersection(b.index)
        ok = a.loc[idx].ok & b.loc[idx].ok
        igual_n = (a.loc[idx].nodos[ok] == b.loc[idx].nodos[ok]).sum()
        igual_e = (a.loc[idx].estado == b.loc[idx].estado).sum()
        rt = np.maximum(a.loc[idx].cpu[ok], 0.01) / np.maximum(b.loc[idx].cpu[ok], 0.01)
        g = gm_ci(rt)
        L.append(f"- `{nuevo}` vs `{viejo}` (antigua): mismo estado {igual_e}/{len(idx)}; "
                 f"mismos nodos {igual_n}/{int(ok.sum())} resueltas por ambas; "
                 f"razón de tiempo {g[0]:.2f} [{g[1]:.2f}, {g[2]:.2f}].")
    L.append("")

    # comparación principal
    filas = []
    for nombre, (a, b) in {"con Ipopt y cota (completo)": ("completo_affine", "completo_r2"),
                           "sin Ipopt ni cota (relax)": ("relax_affine", "relax_r2")}.items():
        for sub, f in [("todas", None),
                       ("suites", lambda i: i.get_level_values(0) != "familias"),
                       ("familias", lambda i: i.get_level_values(0) == "familias")]:
            r = comparar(br[a], br[b], f)
            filas.append({"par": f"`{a}` / `{b}`", "conjunto": sub, **r})
    L.append("## `--relax affine` frente a `--relax both`\n")
    L.append(pd.DataFrame(filas).to_markdown(index=False) + "\n")

    # por suite
    filas = []
    for g in ["easy", "medium", "hard", "unsolved"]:
        r = comparar(br["completo_affine"], br["completo_r2"], lambda i, g=g: i.get_level_values(0) == g)
        filas.append({"suite": g, **r})
    L.append("### Por suite, con Ipopt y cota\n")
    L.append(pd.DataFrame(filas).to_markdown(index=False) + "\n")

    # instancias que cambian de estado
    a, b = br["completo_affine"], br["completo_r2"]
    idx = a.index.intersection(b.index)
    cambia = idx[(a.loc[idx].ok != b.loc[idx].ok)]
    if len(cambia):
        t = pd.DataFrame({"affine": a.loc[cambia].estado + " " + a.loc[cambia].cpu.round(1).astype(str),
                          "both": b.loc[cambia].estado + " " + b.loc[cambia].cpu.round(1).astype(str)})
        L.append("### Instancias que cambian de estado (`completo_affine` / `completo_r2`)\n")
        L.append(t.reset_index().to_markdown(index=False) + "\n")

    # familias: n máximo resuelto
    filas = []
    for b in ["completo_r2", "completo_affine", "relax_r2", "relax_affine"]:
        d = br[b].xs("familias", level=0).reset_index()
        d["fam"] = d.instancia.str.rsplit("_", n=1).str[0]
        d["n"] = d.instancia.str.rsplit("_", n=1).str[1].str.extract(r"(\d+)")[0].astype(float)
        nmax = d[d.ok].groupby("fam").n.max()
        filas.append({"brazo": b, **{f: int(v) for f, v in nmax.items()}})
    L.append("### Familias: n máximo resuelto\n")
    L.append(pd.DataFrame(filas).fillna("-").to_markdown(index=False) + "\n")

    # rigor
    malos = 0; total = 0
    todos = [br[b] for b in ["completo_affine", "completo_r2", "relax_affine", "relax_r2"]]
    idx = todos[0].index
    for i in idx:
        lbs = [d.loc[i].lb for d in todos if i in d.index and np.isfinite(d.loc[i].lb)]
        ubs = [d.loc[i].ub for d in todos if i in d.index and np.isfinite(d.loc[i].ub)]
        if lbs and ubs:
            total += 1
            tol = 1e-8 * (1 + abs(min(ubs)))
            if max(lbs) > min(ubs) + tol:
                malos += 1
    L.append(f"## Rigor\n\nInstancias con [lb, ub] contradictorios entre los 4 brazos: {malos} de {total}.\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
