#!/usr/bin/env python3
"""Control A2: Gurobi (gurobipy) con tanh nativa vs la forma 1 - 2/(exp(2a)+1).

Aísla el efecto de cómo se escribe tanh (la forma exp es la que reciben BARON/Couenne/Gurobi vía AMPL)
manteniendo fijos el resolvedor, el driver y las opciones.
  nativa: resultados/corridas.jsonl, corridas_escala.jsonl            (solver gurobi)
  exp:    resultados/corridas_gurobi_exp.jsonl, corridas_escala_gurobi_exp.jsonl  (AUD_TANH=exp)
Métricas por (conjunto, forma de tanh, formulación), sobre corridas que declaran óptimo:
  A      = max violación real NN(x)-q en ctr, en unidades de 1e-6
  peor   = max (f(x_rep) - ub_Ibex): cuánto peor que el mejor punto factible verificado
  bajo   = max (lb_Ibex - obj declarado)
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from referencia import referencia
import csv, json, os, statistics
import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONJ = {"piloto": ("instancias", "corridas.jsonl", "corridas_gurobi_exp.jsonl"),
        "escala": ("instancias_escala", "corridas_escala.jsonl", "corridas_escala_gurobi_exp.jsonl")}


def nn(D, x):
    L = int(D["L"]); h = np.array(x, float)
    for k in range(L):
        h = np.tanh(h @ D[f"W{k}"] + D[f"b{k}"])
    return float((h @ D[f"W{L}"] + D[f"b{L}"])[0])


def leer(f):
    return [json.loads(l) for l in open(os.path.join(AQUI, "resultados", f))]


salida = []
for nom, (dir_, f_nat, f_exp) in CONJ.items():
    meta = {r["instancia"]: r for r in csv.DictReader(open(os.path.join(AQUI, dir_, "redes.csv")))}
    base = leer(f_nat)
    ibex = referencia()
    for etiqueta, filas in (("nativa", [r for r in base if r["solver"] == "gurobi"]), ("exp", leer(f_exp))):
        for form in ("red", "full"):
            F = [r for r in filas if r["form"] == form]
            est = {}
            for r in F:
                est[r["status"]] = est.get(r["status"], 0) + 1
            A, peor, bajo, tiempos, casos = [], [], [], [], []
            for r in F:
                if r["status"] != "optimal" or "x" not in r:
                    continue
                m = meta[r["instancia"]]; D = np.load(os.path.join(AQUI, dir_, r["instancia"] + ".npz"))
                x = np.clip(r["x"], -1, 1); ib = ibex[r["instancia"]]
                if m["tipo"] == "ctr":
                    v = nn(D, x) - float(m["q"]); A.append(v / 1e-6); f = float(np.sum(x))
                else:
                    f = nn(D, x)
                if ib.get("obj") is not None:
                    peor.append(f - ib["obj"])
                    if f - ib["obj"] > 1e-4:
                        casos.append(f"{r['instancia']} ({f - ib['obj']:.3g})")
                if ib.get("dual") is not None:
                    bajo.append(ib["dual"] - r["obj"])
                tiempos.append(r.get("time") or 0)
            salida.append(dict(conjunto=nom, tanh=etiqueta, form=form, estados=est,
                               A_max=max(A, default=float("nan")), peor_max=max(peor, default=float("nan")),
                               bajo_max=max(bajo, default=float("nan")),
                               t_med=statistics.median(tiempos) if tiempos else float("nan"), peor_1e4=casos))

for s in salida:
    print(f"{s['conjunto']:6s} {s['tanh']:6s} {s['form']:4s}  A_max={s['A_max']:8.3g}  peor_max={s['peor_max']:9.3g}  "
          f"bajo_max={s['bajo_max']:9.3g}  t_med={s['t_med']:6.2f}s  {s['estados']}")
    for c in s["peor_1e4"]:
        print(f"{'':20s}peor que ub_Ibex > 1e-4: {c}")
