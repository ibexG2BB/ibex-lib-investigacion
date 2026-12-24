#!/usr/bin/env python3
"""Separa los dos mecanismos de error en las corridas que declaran óptimo global.

Problemas ctr (min c.x s.a. NN(x) <= q):  bajo ~= lambda * viol
  lambda = ||c_F|| / ||grad NN_F|| en x_rep (F = coordenadas libres, no en la caja):
           condicionamiento, cuánto objetivo se gana por unidad de violación.
  A      = viol / 1e-6: amplificación, cuántas tolerancias viola de verdad la red.
Problemas min: A = |f(x_rep) - obj| / 1e-6 (cuánto difiere el valor declarado del real).
    python3 scripts/mecanismos.py [dir] [auditoria.csv]
"""
import csv, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = sys.argv[1] if len(sys.argv) > 1 else "instancias"
SRC = sys.argv[2] if len(sys.argv) > 2 else "auditoria.csv"
import json
X = {}
import glob
SOLVERS = ["scip", "maingo", "gurobi", "ampl-gurobi", "ampl-baron", "ampl-couenne"]
for p in sorted(glob.glob(os.path.join(AQUI, "resultados", "corridas*.jsonl"))):
    if True:  # todos los archivos corridas*.jsonl (servidor y locales)
        for r in map(json.loads, open(p)):
            if "x" in r:
                X[(r["instancia"], r["solver"], r["form"])] = r["x"]


def grad(D, x):
    L = int(D["L"]); hs = [np.array(x, float)]
    for k in range(L):
        hs.append(np.tanh(hs[-1] @ D[f"W{k}"] + D[f"b{k}"]))
    g = D[f"W{L}"][:, 0]
    for k in range(L - 1, -1, -1):
        g = D[f"W{k}"] @ (g * (1 - hs[k + 1] ** 2))
    return g


A = list(csv.DictReader(open(os.path.join(AQUI, "resultados", SRC))))
filas = []
for r in A:
    if r["declara_opt"] != "True":
        continue
    D = np.load(os.path.join(AQUI, DIR, r["instancia"] + ".npz"))
    x = np.clip(X[(r["instancia"], r["solver"], r["form"])], -1, 1)
    if r["tipo"] == "ctr":
        g = grad(D, x); F = np.abs(x) < 1 - 1e-7
        lam = np.sqrt(F.sum()) / np.linalg.norm(g[F]) if F.any() and np.linalg.norm(g[F]) > 0 else np.inf
        viol = float(r["viol"]); amp = max(viol, 0) / 1e-6
    else:
        lam = np.nan; amp = abs(float(r["mal"])) / 1e-6
    filas.append(dict(r, lam=lam, amp=amp))
print(f"{'resolvedor':13s} {'tipo':4s} {'n':>3s} {'A med':>7s} {'A p90':>7s} {'A max':>7s} {'lam med':>8s} {'lam max':>8s}")
for s in SOLVERS:
    for fo in ["red", "full"]:
        for t in ["ctr", "min"]:
            F = [f for f in filas if f["solver"] == s and f["form"] == fo and f["tipo"] == t]
            if not F:
                continue
            a = np.array([f["amp"] for f in F]); l = np.array([f["lam"] for f in F])
            ls = f"{np.nanmedian(l):8.1f} {np.nanmax(l[np.isfinite(l)]) if np.isfinite(l).any() else np.nan:8.0f}" if t == "ctr" else ""
            print(f"{s+'/'+fo:13s} {t:4s} {len(F):3d} {np.median(a):7.2f} {np.percentile(a,90):7.1f} {a.max():7.1f} {ls}")
# ¿bajo ~ lambda*viol? en ctr
C = [f for f in filas if f["tipo"] == "ctr" and float(f["bajo"]) > 1e-6 and np.isfinite(f["lam"]) and float(f["viol"]) > 0]
r = np.array([float(f["bajo"]) / (f["lam"] * float(f["viol"])) for f in C])
print(f"\nctr con bajo > 1e-6 (n={len(C)}): bajo / (lambda*viol) mediana {np.median(r):.2f}, p10-p90 [{np.percentile(r,10):.2f}, {np.percentile(r,90):.2f}]")
out = os.path.join(AQUI, "resultados", SRC.replace("auditoria", "mecanismos"))
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
