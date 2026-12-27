#!/usr/bin/env python3
"""Métricas de error adicionales a partir de corridas ya hechas (sin correr solvers).

Notación: f* = óptimo verdadero; IbexOpt entrega [lb, ub] con lb <= f* <= ub.
  ub es el valor de un punto con factibilidad verificada (lado confiable del árbitro);
  lb depende de que no se haya podado mal (lado frágil). Cada métrica dice cuál usa.

B1 cota dual inválida   : dual_declarada > ub (+1e-9). Usa solo ub  => la prueba de
                          optimalidad del solver es falsa, aunque lb de Ibex estuviera mal.
B2 pérdida real         : f(x_rep) - ub > 1e-6, sobre puntos realmente factibles
                          (min: siempre; ctr: NN(x_rep) <= q). Usa solo ub. Es una cota
                          inferior de la pérdida: f(x_rep) - f* >= f(x_rep) - ub.
B3 exceso de confianza  : declara óptimo (brecha pedida 1e-9) y su objetivo declarado queda
                          fuera de [lb, ub] por más de 1e-6 (por abajo usa lb, por arriba ub).
A4 signo de la violación: en ctr, reparto de viol = NN(x_rep) - q: <=0, (0, 0.5 tol],
                          (0.5 tol, tol], > tol. Si se concentra en (0.5 tol, tol] el solver
                          está aprovechando el margen, no es ruido.
A5 saturación           : fracción de neuronas con |a| > 2 (tanh' < 0.07) en x_rep, y su
                          correlación con lambda (condicionamiento) en ctr.
Couenne no informa el objetivo: en min con red reducida el "declarado" es recalculado
y se excluye de B3.

    python3 scripts/metricas_extra.py
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from referencia import referencia
import csv, json, os
import numpy as np
from scipy.stats import spearmanr

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOL = 1e-6
OK = {"optimal", "RETCODE.GLOBALLY_OPTIMAL"}
SOLV = ["scip", "maingo", "gurobi", "ampl-gurobi", "ampl-baron", "ampl-couenne"]
CONJ = {"piloto": ("instancias", ["corridas.jsonl", "corridas_local.jsonl"]),
        "escala": ("instancias_escala", ["corridas_escala.jsonl", "corridas_escala_local.jsonl"])}


def capas(D, x):
    L = int(D["L"]); h = np.array(x, float); pre = []
    for k in range(L):
        a = h @ D[f"W{k}"] + D[f"b{k}"]; pre.append(a); h = np.tanh(a)
    return float((h @ D[f"W{L}"] + D[f"b{L}"])[0]), pre


def grad(D, x):
    L = int(D["L"]); hs = [np.array(x, float)]
    for k in range(L):
        hs.append(np.tanh(hs[-1] @ D[f"W{k}"] + D[f"b{k}"]))
    g = D[f"W{L}"][:, 0]
    for k in range(L - 1, -1, -1):
        g = D[f"W{k}"] @ (g * (1 - hs[k + 1] ** 2))
    return g


def cargar(dir_, archivos):
    R = {}
    for f in archivos:
        for r in map(json.loads, open(os.path.join(AQUI, "resultados", f))):
            k = (r["instancia"], r["solver"], r["form"])
            if k not in R or "x" in r or "x" not in R[k]:
                R[k] = r
    ib = referencia()
    filas = []
    for (inst, s, fo), r in R.items():
        if s == "ibex" or "x" not in r or inst not in ib:
            continue
        D = np.load(os.path.join(AQUI, dir_, inst + ".npz")); tipo = str(D["tipo"]); q = float(D["q"])
        x = np.clip(r["x"], -1, 1)
        out, pre = capas(D, x)
        a = np.concatenate(pre)
        f = float(np.sum(x)) if tipo == "ctr" else out
        viol = out - q if tipo == "ctr" else np.nan
        lb, ub = ib[inst]["dual"], ib[inst]["obj"]
        decl = r["status"] in OK
        obj_ok = not (r.get("obj_fuente") == "recalculado" and fo == "red" and tipo == "min")
        lam = np.nan
        if tipo == "ctr":
            g = grad(D, x); F = np.abs(x) < 1 - 1e-7
            if F.any() and np.linalg.norm(g[F]) > 0:
                lam = np.sqrt(F.sum()) / np.linalg.norm(g[F])
        filas.append(dict(inst=inst, solver=s, form=fo, tipo=tipo, decl=decl, obj=r.get("obj"), obj_ok=obj_ok,
                          dual=r.get("dual"), lb=lb, ub=ub, f=f, viol=viol, sat=float(np.mean(np.abs(a) > 2)), lam=lam,
                          fam=inst.split("_")[0]))
    return filas


def informe(nombre, filas):
    print(f"\n===== {nombre} =====")
    print(f"{'solver/form':18s} {'B1 dual inválida':>17s} {'B2 pérdida>tol':>15s} {'máx pérdida':>11s} "
          f"{'B3 fuera >tol':>14s} {'A4 ctr: <=0 | ≤½t | ½t–t | >t':>32s}")
    for s in SOLV:
        for fo in ["red", "full"]:
            F = [x for x in filas if x["solver"] == s and x["form"] == fo]
            if not F:
                continue
            Dd = [x for x in F if x["dual"] is not None and x["decl"]]
            b1 = sum(x["dual"] > x["ub"] + 1e-9 for x in Dd)
            fac = [x for x in F if x["tipo"] == "min" or x["viol"] <= 0]
            perd = [x["f"] - x["ub"] for x in fac]
            b2 = sum(p > TOL for p in perd)
            De = [x for x in F if x["decl"] and x["obj_ok"] and x["obj"] is not None]
            fuera = [max(x["lb"] - x["obj"], x["obj"] - x["ub"], 0) for x in De]
            b3 = sum(v > TOL for v in fuera)
            v = np.array([x["viol"] for x in F if x["tipo"] == "ctr"])
            a4 = [np.sum(v <= 0), np.sum((v > 0) & (v <= TOL / 2)), np.sum((v > TOL / 2) & (v <= TOL)), np.sum(v > TOL)]
            print(f"{s+'/'+fo:18s} {f'{b1}/{len(Dd)}':>17s} {f'{b2}/{len(fac)}':>15s} {max(perd, default=0):11.1e} "
                  f"{f'{b3}/{len(De)}':>14s} {' | '.join(f'{n:3d}' for n in a4):>32s}")
    C = [x for x in filas if x["tipo"] == "ctr" and np.isfinite(x["lam"])]
    if len(C) > 10:
        rho, p = spearmanr([x["sat"] for x in C], [x["lam"] for x in C])
        print(f"A5 saturación vs lambda (ctr, n={len(C)}): Spearman rho={rho:+.2f} (p={p:.1e}); "
              f"saturación mediana {np.median([x['sat'] for x in C]):.2f}")
        top = sorted(C, key=lambda x: -x["lam"])[:5]
        print("   mayores lambda:", ", ".join(f"{x['inst']}/{x['solver']} λ={x['lam']:.0f} sat={x['sat']:.2f}" for x in top))
    return filas


def main():
    todo = []
    for nombre, (d, fs) in CONJ.items():
        filas = informe(nombre, cargar(d, fs))
        for x in filas:
            x["conjunto"] = nombre
        todo += filas
    with open(os.path.join(AQUI, "resultados", "metricas_extra.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(todo[0])); w.writeheader(); w.writerows(todo)


if __name__ == "__main__":
    main()
