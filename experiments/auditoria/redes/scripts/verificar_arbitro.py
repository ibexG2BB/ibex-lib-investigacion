#!/usr/bin/env python3
"""Verifica la cota inferior de IbexOpt con una grilla densa (d=2).

Para cada instancia evalúa NN en una grilla de 2001x2001 sobre [-1,1]^2 (float64)
y toma el mejor punto con margen claro (NN <= q - 1e-9 en ctr). Si ese valor queda
por debajo de la cota inferior 'certificada' de IbexOpt, el árbitro se equivocó.
    python3 scripts/verificar_arbitro.py [corridas.jsonl]  -> resultados/arbitro.csv
"""
import csv, json, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "resultados", "corridas.jsonl")
R = {r["instancia"]: r for r in map(json.loads, open(src)) if r["solver"] == "ibex"}
g = np.linspace(-1, 1, 2001); X = np.stack(np.meshgrid(g, g), -1).reshape(-1, 2)
filas = []
for inst, r in sorted(R.items()):
    D = np.load(os.path.join(AQUI, "instancias", inst + ".npz")); L = int(D["L"]); q = float(D["q"])
    h = X
    for k in range(L):
        h = np.tanh(h @ D[f"W{k}"] + D[f"b{k}"])
    out = (h @ D[f"W{L}"] + D[f"b{L}"])[:, 0]
    if str(D["tipo"]) == "min":
        i = out.argmin(); best = out[i]
    else:
        ok = out <= q - 1e-9; s = X.sum(1); s[~ok] = np.inf; i = s.argmin(); best = s[i]
    filas.append(dict(instancia=inst, ibex_lb=r["dual"], ibex_ub=r["obj"], grilla=best, x1=X[i, 0], x2=X[i, 1],
                      exceso=r["dual"] - best, ibex_malo=r["dual"] - best > 1e-9))
out = os.path.join(AQUI, "resultados", "arbitro.csv") if len(sys.argv) < 3 else sys.argv[2]
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
malos = [f for f in filas if f["ibex_malo"]]
print(f"{len(malos)}/{len(filas)} instancias con cota de Ibex por encima de un punto factible de la grilla")
for f in sorted(malos, key=lambda f: -f["exceso"]):
    print(f"  {f['instancia']:22s} lb={f['ibex_lb']:.8f} grilla={f['grilla']:.8f} exceso={f['exceso']:.2e} x=({f['x1']:.4f},{f['x2']:.4f})")
