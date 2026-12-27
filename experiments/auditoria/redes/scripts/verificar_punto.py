#!/usr/bin/env python3
"""Verificación independiente (sin Ibex) de un falso óptimo en problemas ctr: min sum x s.a. NN(x) <= q, x en [-1,1]^d.

Toma el mejor punto devuelto por cualquier corrida, lo mueve un paso mínimo según -∇NN (proyectado en la caja)
hasta que NN(x') <= q - 1e-12 evaluado con mpmath a 40 dígitos, y reporta sum x'. Si sum x' < obj declarado
por un resolvedor que dijo "óptimo global", ese óptimo es falso, con certeza (salvo error de mpmath).
    python scripts/verificar_punto.py DIR INSTANCIA corridas1.jsonl[,corridas2.jsonl...]
"""
import json, os, sys
import mpmath as mp
import numpy as np

mp.mp.dps = 40
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dir_, inst, fuentes = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
D = np.load(os.path.join(AQUI, dir_, inst + ".npz")); L = int(D["L"]); q = mp.mpf(float(D["q"]))
W = [D[f"W{k}"] for k in range(L + 1)]; B = [D[f"b{k}"] for k in range(L + 1)]


def nn_mp(x):
    h = [mp.mpf(float(v)) for v in x]
    for k in range(L):
        h = [mp.tanh(mp.mpf(float(B[k][j])) + mp.fsum(mp.mpf(float(W[k][i, j])) * h[i] for i in range(len(h))))
             for j in range(W[k].shape[1])]
    return mp.mpf(float(B[L][0])) + mp.fsum(mp.mpf(float(W[L][i, 0])) * h[i] for i in range(len(h)))


def grad(x, e=1e-7):
    f = lambda y: float(nn_mp(y))
    return np.array([(f(x + e * np.eye(len(x))[i]) - f(x - e * np.eye(len(x))[i])) / (2 * e) for i in range(len(x))])


runs = [json.loads(l) for f in fuentes for l in open(os.path.join(AQUI, "resultados", f))]
runs = [r for r in runs if r.get("instancia") == inst and "x" in r and r["solver"] != "ibex"]
mejor = None
for r in sorted(runs, key=lambda r: sum(np.clip(r["x"], -1, 1))):
    x = np.clip(np.array(r["x"], float), -1, 1)
    g = grad(x); d = -g
    d[(x <= -1) & (d < 0)] = 0; d[(x >= 1) & (d > 0)] = 0
    t = 1e-10
    while t < 1e-2:
        y = np.clip(x + t * d / np.linalg.norm(d), -1, 1)
        if nn_mp(y) <= q - mp.mpf("1e-12"):
            mejor = (r, y); break
        t *= 2
    if mejor:
        break
r, y = mejor
print(f"{inst}: punto de {r['solver']}:{r['form']} reparado; NN(x')-q = {mp.nstr(nn_mp(y) - q, 5)} (40 dígitos)")
print(f"  sum x' = {mp.nstr(mp.fsum(mp.mpf(float(v)) for v in y), 12)}   x' = {list(map(float, y))}")
