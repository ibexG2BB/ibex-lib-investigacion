#!/usr/bin/env python3
"""Investiga el falso óptimo de SCIP en espacio completo (rand_d4_w16_L3_s4_ctr).

Corre el mismo modelo que resolver.py con variantes de parámetros de SCIP y reporta
estado, óptimo declarado, cota dual y valor real/violación en el punto devuelto.
    python scripts/caso_scip.py [instancia.npz] [--log]
"""
import json, sys
import numpy as np
from pyscipopt import Model, exp

inst = next((a for a in sys.argv[1:] if a.endswith(".npz")), "instancias_escala/rand_d4_w16_L3_s4_ctr.npz")
D = np.load(inst); L = int(D["L"]); q = float(D["q"])
Ws = [D[f"W{k}"] for k in range(L + 1)]; Bs = [D[f"b{k}"] for k in range(L + 1)]; d = Ws[0].shape[0]


def red(x):
    h = np.array(x, float)
    for k in range(L):
        h = np.tanh(h @ Ws[k] + Bs[k])
    return float((h @ Ws[L] + Bs[L])[0])


def correr(params, form="full", tlim=120, log=False, corte=None):
    m = Model()
    if not log:
        m.hideOutput()
    m.setParam("limits/time", tlim); m.setParam("limits/gap", 1e-9); m.setParam("limits/absgap", 1e-9)
    for k, v in params.items():
        if k == "_emph_presolve_off":
            from pyscipopt import SCIP_PARAMSETTING
            m.setPresolve(SCIP_PARAMSETTING.OFF)
        elif k == "_emph_sep_off":
            from pyscipopt import SCIP_PARAMSETTING
            m.setSeparating(SCIP_PARAMSETTING.OFF)
        elif k == "_emph_heur_off":
            from pyscipopt import SCIP_PARAMSETTING
            m.setHeuristics(SCIP_PARAMSETTING.OFF)
        else:
            m.setParam(k, v)
    x = [m.addVar(f"x{i}", lb=-1, ub=1) for i in range(d)]
    h = x
    for k in range(L):
        nh = []
        for j in range(Ws[k].shape[1]):
            a = sum(float(Ws[k][i, j]) * h[i] for i in range(len(h))) + float(Bs[k][j])
            t = 1 - 2 / (exp(2 * a) + 1)
            if form == "full":
                z = m.addVar(f"z{k}_{j}", lb=-1, ub=1); m.addCons(z == t); nh.append(z)
            else:
                nh.append(t)
        h = nh
    out = sum(float(Ws[L][i, 0]) * h[i] for i in range(len(h))) + float(Bs[L][0])
    m.addCons(out <= q); m.setObjective(sum(x))
    if corte is not None:  # corte objetivo: sum x <= corte
        m.addCons(sum(x) <= corte)
    m.optimize()
    r = dict(status=m.getStatus(), dual=m.getDualbound(), nodos=m.getNNodes(), t=round(m.getSolvingTime(), 2))
    if m.getNSols():
        xs = np.clip([m.getVal(v) for v in x], -1, 1)
        r.update(obj=m.getObjVal(), viol=red(xs) - q)
    return r


VARIANTES = {
    "defecto": {},
    "feastol 1e-9": {"numerics/feastol": 1e-9},
    "sin presolve": {"_emph_presolve_off": 1},
    "sin separación": {"_emph_sep_off": 1},
    "sin heurísticas": {"_emph_heur_off": 1},
    "sin propagación": {"propagating/maxrounds": 0, "propagating/maxroundsroot": 0},
    "semilla 1": {"randomization/randomseedshift": 1},
    "semilla 2": {"randomization/randomseedshift": 2},
    "permutación 1": {"randomization/permutationseed": 1, "randomization/permutevars": True},
}
# Aislamiento de componentes (límite 60 s)
AISLAR = {
    "sin prop. nonlinear": {"constraints/nonlinear/maxproprounds": 0},
    "sin propauxvars": {"constraints/nonlinear/propauxvars": False},
    "sin OBBT": {"propagating/obbt/freq": -1},
    "sin pseudoobj": {"propagating/pseudoobj/freq": -1},
    "sin redcost": {"propagating/redcost/freq": -1},
    "sin nlhdlr quotient": {"nlhdlr/quotient/enabled": False},
    "sin nlhdlr convex": {"nlhdlr/convex/enabled": False},
    "sin nlhdlr concave": {"nlhdlr/concave/enabled": False},
    "sin nlhdlr perspective": {"nlhdlr/perspective/enabled": False},
    "sin nlhdlr signomial": {"nlhdlr/signomial/enabled": False},
    "sin tightenlpfeastol": {"constraints/nonlinear/tightenlpfeastol": False},
    "sin conflictos": {"conflict/enable": False},
    "sin restarts": {"presolving/maxrestarts": 0},
}
CORTES = (-2.3577, -2.3578, -2.36, -2.38, -2.40, -2.50)

if __name__ == "__main__":
    if "--log" in sys.argv:
        print(correr({}, log=True)); sys.exit()
    print(f"{inst}: q={q:.6f}")
    for nombre, p in VARIANTES.items():
        r = correr(p)
        print(f"  {nombre:18s} {json.dumps(r)}", flush=True)
    print("aislamiento (60 s):")
    for nombre, p in AISLAR.items():
        print(f"  {nombre:24s} {json.dumps(correr(p, tlim=60))}", flush=True)
    print("corte explícito sum x <= c (defecto, 60 s):")
    for c in CORTES:
        print(f"  c={c:<8} {json.dumps(correr({}, tlim=60, corte=c))}", flush=True)
