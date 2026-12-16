#!/usr/bin/env python3
"""Verifica la cota inferior 'certificada' de IbexOpt buscando puntos factibles mejores.

d=2: grilla 2001x2001 en float64. d>2: 2e6 puntos aleatorios + L-BFGS-B/SLSQP desde los
50 mejores. Un punto con margen claro (NN <= q - 1e-9 en ctr) cuyo objetivo queda por
debajo de la cota de Ibex muestra que el árbitro se equivocó (luego confirmar en alta precisión).
    python3 scripts/verificar_arbitro.py [jsonl] [salida.csv] [dir_instancias]
"""
import csv, json, os, sys
import numpy as np
from scipy.optimize import minimize
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "resultados", "corridas.jsonl")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "resultados", "arbitro.csv")
DIR = sys.argv[3] if len(sys.argv) > 3 else "instancias"
R = {r["instancia"]: r for r in map(json.loads, open(src)) if r["solver"] == "ibex" and "dual" in r}


def red(D, X):
    L = int(D["L"]); h = X
    for k in range(L):
        h = np.tanh(h @ D[f"W{k}"] + D[f"b{k}"])
    return (h @ D[f"W{L}"] + D[f"b{L}"])[..., 0]


filas = []
for inst, r in sorted(R.items()):
    D = np.load(os.path.join(AQUI, DIR, inst + ".npz")); q = float(D["q"]); tipo = str(D["tipo"])
    d = D["W0"].shape[0]
    if d == 2:
        g = np.linspace(-1, 1, 2001); X = np.stack(np.meshgrid(g, g), -1).reshape(-1, 2)
    else:
        X = np.random.default_rng(0).uniform(-1, 1, size=(2_000_000, d))
    o = red(D, X)
    val = o.copy() if tipo == "min" else np.where(o <= q - 1e-9, X.sum(1), np.inf)
    i = int(np.argmin(val)); best, xb = float(val[i]), X[i]
    if d > 2:  # refinamiento local
        if tipo == "min":
            cand = X[np.argsort(o)[:50]]
            for x0 in cand:
                rr = minimize(lambda z: red(D, z[None])[0], x0, bounds=[(-1, 1)] * d, method="L-BFGS-B")
                if rr.fun < best:
                    best, xb = float(rr.fun), rr.x
        else:
            cand = X[np.argsort(np.where(o <= q, X.sum(1), np.inf))[:50]]
            for x0 in cand:
                rr = minimize(lambda z: z.sum(), x0, bounds=[(-1, 1)] * d, method="SLSQP",
                              constraints=[dict(type="ineq", fun=lambda z: q - 1e-9 - red(D, z[None])[0])])
                z = np.clip(rr.x, -1, 1)
                if red(D, z[None])[0] <= q - 1e-9 and z.sum() < best:
                    best, xb = float(z.sum()), z
    filas.append(dict(instancia=inst, ibex_lb=r["dual"], ibex_ub=r["obj"], ibex_status=r["status"], mejor=best,
                      exceso=r["dual"] - best, ibex_malo=r["dual"] - best > 1e-9, x=" ".join(f"{v:.6f}" for v in xb)))
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
malos = [f for f in filas if f["ibex_malo"]]
print(f"{len(malos)}/{len(filas)} instancias con cota de Ibex por encima de un punto factible encontrado")
for f in sorted(malos, key=lambda f: -f["exceso"]):
    print(f"  {f['instancia']:24s} lb={f['ibex_lb']:.8f} mejor={f['mejor']:.8f} exceso={f['exceso']:.2e}")
