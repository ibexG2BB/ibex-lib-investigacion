#!/usr/bin/env python3
"""Barrido de tolerancia de factibilidad δ (10⁻⁶ por defecto → 10⁻⁷, 10⁻⁸, 10⁻⁹).

Pregunta: ¿el error escala con δ (es la tolerancia, explotada) o es estructural?
Por (conjunto, resolvedor:formulación, δ), en corridas que declaran óptimo:
  n_opt   corridas que declaran óptimo global
  viol/δ  máx. violación real NN(x)-q en ctr, en unidades de la propia tolerancia (amplificación)
  viol    máx. violación real absoluta
  bajo    máx. (lb_Ibex − obj declarado); >0 = declara algo imposible
  peor    máx. (f(x_rep) − ub_Ibex) en min (pérdida real)
  sobre   máx. (obj declarado − ub_Ibex): declara óptimo global un valor peor que un punto verificado (falso óptimo)
  t_med   tiempo mediano de todas las corridas
δ=10⁻⁶ sale de las corridas base (corridas.jsonl, corridas_escala.jsonl), con las mismas opciones.
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from referencia import referencia
import csv, json, os, statistics, sys
import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R_ = lambda f: os.path.join(AQUI, "resultados", f)
CONJ = {"piloto": ("instancias", "corridas.jsonl", {1e-7: "barrido_tol_1e-7.jsonl", 1e-8: "barrido_tol_1e-8.jsonl",
                                                    1e-9: "barrido_tol_1e-9.jsonl"}),
        "escala": ("instancias_escala", "corridas_escala.jsonl", {1e-9: "barrido_tol_escala_1e-9.jsonl"})}
CONF = ["scip:red", "scip:full", "gurobi:red", "gurobi:full", "maingo:red"]
OPT = ("optimal", "RETCODE.GLOBALLY_OPTIMAL")


def nn(D, x):
    L = int(D["L"]); h = np.array(x, float)
    for k in range(L):
        h = np.tanh(h @ D[f"W{k}"] + D[f"b{k}"])
    return float((h @ D[f"W{L}"] + D[f"b{L}"])[0])


def leer(f):
    return [json.loads(l) for l in open(R_(f))] if os.path.exists(R_(f)) else []


filas = []
for nom, (dir_, base, barr) in CONJ.items():
    meta = {r["instancia"]: r for r in csv.DictReader(open(os.path.join(AQUI, dir_, "redes.csv")))}
    B = leer(base); ibex = referencia()
    fuentes = {1e-6: [r for r in B if r["solver"] != "ibex"]} | {t: leer(f) for t, f in barr.items()}
    cache = {}
    for t, rows in fuentes.items():
        for conf in CONF:
            s, fm = conf.split(":")
            F = [r for r in rows if r["solver"] == s and r["form"] == fm]
            if not F:
                continue
            vr, bajo, peor, sobre = [], [], [], []
            for r in F:
                if r["status"] not in OPT or "x" not in r:
                    continue
                i = r["instancia"]; m = meta[i]; ib = ibex[i]
                D = cache.setdefault(i, np.load(os.path.join(AQUI, dir_, i + ".npz")))
                x = np.clip(r["x"], -1, 1)
                if m["tipo"] == "ctr":
                    vr.append(nn(D, x) - float(m["q"]))
                elif ib.get("obj") is not None:
                    peor.append(nn(D, x) - ib["obj"])
                if ib.get("dual") is not None:
                    bajo.append(ib["dual"] - r["obj"])
                if ib.get("obj") is not None:
                    sobre.append(r["obj"] - ib["obj"])
            filas.append(dict(conjunto=nom, conf=conf, delta=t, n=len(F), n_opt=sum(r["status"] in OPT for r in F),
                              viol_max=max(vr, default=np.nan), A_delta=max(vr, default=np.nan) / t,
                              bajo_max=max(bajo, default=np.nan), peor_max=max(peor, default=np.nan), sobre_max=max(sobre, default=np.nan),
                              t_med=statistics.median([r.get("time") or 0 for r in F])))

with open(R_("barrido_tol.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
print(f"{'conjunto':8s} {'conf':12s} {'δ':>6s} {'n_opt':>7s} {'viol máx':>10s} {'viol/δ':>8s} {'bajo máx':>10s} {'peor máx':>10s} {'sobre máx':>10s} {'t med':>7s}")
for f in sorted(filas, key=lambda f: (f["conjunto"] != "piloto", CONF.index(f["conf"]), -f["delta"])):
    print(f"{f['conjunto']:8s} {f['conf']:12s} {f['delta']:6.0e} {f['n_opt']:3d}/{f['n']:<3d} {f['viol_max']:10.2e} "
          f"{f['A_delta']:8.1f} {f['bajo_max']:10.2e} {f['peor_max']:10.2e} {f['sobre_max']:10.2e} {f['t_med']:7.2f}")
