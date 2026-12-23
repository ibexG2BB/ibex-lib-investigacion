#!/usr/bin/env python3
"""Estabilidad entre semillas (escala, problemas ctr): semilla 0 = corrida base, 1–3 = AUD_SEMILLA.

Por configuración resolvedor:formulación y por instancia:
  veredicto inestable: en unas semillas declara óptimo y en otras no
  óptimos contradictorios: dos semillas declaran óptimo global con valores que difieren > 1e-4
      (al menos una de las dos es falsa, sin necesidad de árbitro)
  falso respecto de ub_Ibex: declara óptimo con valor > 1e-4 peor que ub verificado
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from referencia import referencia
import csv, json, os
import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R_ = lambda f: os.path.join(AQUI, "resultados", f)
CONF = ["scip:red", "scip:full", "gurobi:full"]
meta = {r["instancia"]: r for r in csv.DictReader(open(os.path.join(AQUI, "instancias_escala", "redes.csv")))}
base = [json.loads(l) for l in open(R_("corridas_escala.jsonl"))]
ibex = referencia()
filas = {0: base}
for k in (1, 2, 3):
    if os.path.exists(R_(f"semillas_escala_{k}.jsonl")):
        filas[k] = [json.loads(l) for l in open(R_(f"semillas_escala_{k}.jsonl"))]
ctr = sorted(i for i in meta if meta[i]["tipo"] == "ctr")
print(f"semillas: {sorted(filas)}; {len(ctr)} instancias ctr")
for conf in CONF:
    s, fm = conf.split(":")
    inest, contra, falso, opt_tot = [], [], [], 0
    for i in ctr:
        res = {}
        for k, F in filas.items():
            r = next((r for r in F if r["instancia"] == i and r["solver"] == s and r["form"] == fm), None)
            if r is not None:
                res[k] = r
        ops = {k: r["obj"] for k, r in res.items() if r["status"] == "optimal" and "obj" in r}
        opt_tot += len(ops)
        if 0 < len(ops) < len(res):
            inest.append(f"{i} ({len(ops)}/{len(res)})")
        if ops and max(ops.values()) - min(ops.values()) > 1e-4:
            contra.append(f"{i}: " + ", ".join(f"s{k}={v:.4f}" for k, v in sorted(ops.items())))
        ub = ibex[i].get("obj")
        for k, v in ops.items():
            if ub is not None and v - ub > 1e-4:
                falso.append(f"{i} s{k}: {v:.4f} vs ub {ub:.4f}")
    print(f"\n{conf}: {opt_tot} declaraciones de óptimo en {len(ctr)}×{len(filas)} corridas")
    print(f"  veredicto inestable entre semillas: {len(inest)}" + ("".join(f"\n    {c}" for c in inest)))
    print(f"  óptimos contradictorios (> 1e-4): {len(contra)}" + ("".join(f"\n    {c}" for c in contra)))
    print(f"  óptimo declarado > 1e-4 peor que ub_Ibex: {len(falso)}" + ("".join(f"\n    {c}" for c in falso)))
