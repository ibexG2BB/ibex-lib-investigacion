#!/usr/bin/env python3
"""Comparación del piloto estándar en una misma máquina (resultados/estandar_<solver><sufijo>.jsonl;
la carpeta se cambia con AUD_SALIDA).

Por solver y formulación: veredictos sumando las tres escrituras de tanh, falsos veredictos contra el
árbitro (scripts/referencia.py), violación máxima / tolerancia, mediana de tiempo, y robustez a la
escritura: pares instancia×formulación cuyo veredicto o valor cambia entre f1, f2 y f3.
"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from referencia import referencia

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUF = sys.argv[1] if len(sys.argv) > 1 else "-wsl"
SOLV = ["scip", "maingo", "baron", "gurobi", "couenne"]
DIR = os.environ.get("AUD_SALIDA") or os.path.join(AQUI, "resultados")   # dónde están los .jsonl
ref = referencia()


def juicio(r):
    ub = ref[r["instancia"]]["obj"]; lb = ref[r["instancia"]]["dual"]
    v = r["veredicto"]
    if v == "infactible":
        return "FI"
    if v in ("caida", "falla", "sin_codigo"):
        return "caida"
    if v != "optimo":
        return "limite"
    val = r.get("obj_declarado", r.get("obj_en_x"))
    if val is not None and val - ub > 1e-4 * max(1, abs(ub)):
        return "FO"
    if r.get("viol") is not None and r["viol"] > 1e-6 and lb - r["obj_en_x"] > 1e-6:
        return "opt_infactible"   # el punto viola la red y su valor está bajo la cota del árbitro
    return "ok"


lineas = [f"{'solver':8s} {'form':5s} {'n':>4s} {'ok':>4s} {'lím':>4s} {'FO':>3s} {'FI':>3s} {'caída':>5s} {'ópt.inf':>7s} "
          f"{'viol/δ máx':>10s} {'t med':>6s} {'t med ok':>8s}  {'cambia con la escritura':>23s}"]
casos = []
for s in SOLV:
    p = os.path.join(DIR, f"estandar_{s}{SUF}.jsonl")
    if not os.path.exists(p):
        continue
    R = [json.loads(l) for l in open(p)]
    for form in [f for f in ("red", "arbol", "full") if any(r["form"] == f for r in R)]:
        G = [r for r in R if r["form"] == form]
        J = [juicio(r) for r in G]; c = collections.Counter(J)
        viol = [r["viol"] for r in G if r["veredicto"] == "optimo" and r.get("viol") is not None]
        tok = [r["wall"] for r, j in zip(G, J) if j == "ok"]
        porpar = collections.defaultdict(dict)
        for r, j in zip(G, J):
            porpar[r["instancia"]][r["expr"]] = (j, r.get("obj_en_x"))
        cambia = 0
        for inst, d in porpar.items():
            js = {v[0] for v in d.values()}
            vs = [v[1] for v in d.values() if v[0] == "ok" and v[1] is not None]
            if len(js) > 1 or (vs and max(vs) - min(vs) > 1e-4):
                cambia += 1
        lineas.append(f"{s:8s} {form:5s} {len(G):4d} {c['ok']:4d} {c['limite']:4d} {c['FO']:3d} {c['FI']:3d} {c['caida']:5d} "
                      f"{c['opt_infactible']:7d} {max(viol, default=0) / 1e-6:10.1f} {np.median([r['wall'] for r in G]):6.1f} "
                      f"{np.median(tok) if tok else float('nan'):8.2f}  {cambia:12d} de {len(porpar)}")
        for r, j in zip(G, J):
            if j in ("FO", "FI", "caida"):
                casos.append(f"{s:8s} {form:5s} {r['expr']} {j:5s} {r['instancia']:22s} declara {r.get('obj_declarado')} "
                             f"(árbitro {ref[r['instancia']]['obj']:.6g})" + (f" — {r.get('status') or r.get('msg', '')}"[:120] if j == "caida" else ""))
txt = "\n".join(lineas) + "\n\nFalsos veredictos y caídas:\n" + "\n".join(casos)
print(txt)
open(os.path.join(AQUI, "resultados", f"estandar_piloto{SUF}.txt"), "w").write(txt + "\n")
