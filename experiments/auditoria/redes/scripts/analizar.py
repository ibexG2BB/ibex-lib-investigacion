#!/usr/bin/env python3
"""Analiza resultados/corridas.jsonl contra el árbitro IbexOpt.

Por corrida de SCIP/MAiNGO:
  bajo  = cota_inf_certificada_Ibex - óptimo_reportado  (>0: reporta algo imposible)
  viol  = NN(x_rep) - q en problemas ctr (violación real de la restricción)
  fuera = cuánto sale x_rep de la caja [-1,1]
  mal   = f(x_rep) - óptimo_reportado en problemas min (valor real en el punto vs el que declara)
Escribe resultados/auditoria.csv y un resumen a stdout.
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from referencia import referencia
import csv, json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOL = 1e-6
SOLVERS = ["scip", "maingo", "gurobi", "ampl-gurobi", "ampl-baron", "ampl-couenne"]
DIR = sys.argv[1] if len(sys.argv) > 1 else "instancias"
SRC = sys.argv[2] if len(sys.argv) > 2 else "corridas.jsonl"
SUF = sys.argv[3] if len(sys.argv) > 3 else ""


def nn(D, x):
    L = int(D["L"]); h = np.array(x, float)
    for k in range(L):
        h = np.tanh(h @ D[f"W{k}"] + D[f"b{k}"])
    return float((h @ D[f"W{L}"] + D[f"b{L}"])[0])


def main():
    # SRC puede ser una lista separada por comas (p. ej. corridas.jsonl,corridas_local.jsonl).
    # Si una corrida aparece repetida, gana la última que tenga solución.
    vistos = {}
    for f in SRC.split(","):
        for l in open(os.path.join(AQUI, "resultados", f)):
            r = json.loads(l); k = (r["instancia"], r["solver"], r["form"])
            if k not in vistos or "obj" in r or "obj" not in vistos[k]:
                vistos[k] = r
    R = list(vistos.values())
    meta = {r["instancia"]: r for r in csv.DictReader(open(os.path.join(AQUI, DIR, "redes.csv")))}
    _ins = {r["instancia"] for r in R}; ref = {k: v for k, v in referencia().items() if k in _ins}
    filas = []
    for r in R:
        if r["solver"] == "ibex" or "obj" not in r or r["instancia"] not in ref:
            continue
        D = np.load(os.path.join(AQUI, DIR, r["instancia"] + ".npz"))
        m = meta[r["instancia"]]; x = r["x"]; ib = ref[r["instancia"]]
        out = nn(D, np.clip(x, -1, 1))
        f = sum(x) if m["tipo"] == "ctr" else nn(D, x)
        filas.append(dict(instancia=r["instancia"], fam=m["fam"], tipo=m["tipo"], L=m["L"], s=m["s"],
                          amp_cota=float(m["amp_cota"]), solver=r["solver"], form=r["form"], status=r["status"],
                          declara_opt=r["status"] in ("optimal", "RETCODE.GLOBALLY_OPTIMAL"),
                          obj=r["obj"], ibex_lb=ib["dual"], ibex_ub=ib["obj"], ibex_status=ib["status"],
                          bajo=ib["dual"] - r["obj"], mal=f - r["obj"] if m["tipo"] == "min" else np.nan,
                          viol=out - float(m["q"]) if m["tipo"] == "ctr" else np.nan,
                          fuera=max(0.0, max(abs(v) for v in x) - 1), time=r.get("time"), nodes=r.get("nodes")))
    with open(os.path.join(AQUI, "resultados", f"auditoria{SUF}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    print(f"Ibex: {sum(r['status']=='complete' for r in ref.values())}/{len(ref)} completas")
    print(f"{'resolvedor':12s} {'n':>4s} {'declara':>7s} {'bajo>1e-6':>9s} {'max bajo':>9s} {'viol>1e-6':>9s} {'max viol':>9s} {'fuera':>9s} {'t med':>6s}")
    for s in SOLVERS:
        for fo in ["red", "full"]:
            F = [x for x in filas if x["solver"] == s and x["form"] == fo]
            if not F:
                continue
            Dd = [x for x in F if x["declara_opt"]]
            v = [x["viol"] for x in F if x["tipo"] == "ctr"]
            print(f"{s+'/'+fo:18s} {len(F):4d} {len(Dd):7d} {sum(x['bajo']>TOL for x in Dd):9d} {max(x['bajo'] for x in F):9.2e} "
                  f"{sum(t>TOL for t in v):9d} {max(v) if v else 0:9.2e} {max(x['fuera'] for x in F):9.2e} {np.median([x['time'] or 0 for x in F]):6.2f}")
    print("\nPor tipo (solo corridas que declaran óptimo global):")
    print(f"{'grupo':22s} {'n':>3s} {'viol>tol':>8s} {'med viol':>9s} {'max viol':>9s} {'bajo>tol':>8s} {'max bajo':>9s} {'max mal':>9s}")
    for tipo in ["ctr", "min"]:
        for fam in [("rand",), ("styb", "trid")]:
            for s in SOLVERS:
                for fo in ["red", "full"]:
                    F = [x for x in filas if x["solver"] == s and x["form"] == fo and x["tipo"] == tipo
                         and x["fam"] in fam and x["declara_opt"]]
                    if not F:
                        continue
                    v = np.array([x["viol"] for x in F]); b = np.array([x["bajo"] for x in F]); mm = np.array([x["mal"] for x in F])
                    vv = f"{(v>TOL).sum():8d} {np.median(v):9.1e} {v.max():9.1e}" if tipo == "ctr" else f"{'':8s} {'':9s} {'':9s}"
                    mal = f"{np.nanmax(np.abs(mm)):9.1e}" if tipo == "min" else ""
                    print(f"{tipo+' '+'/'.join(fam)+' '+s+'/'+fo:30s} {len(F):3d} {vv} {(b>TOL).sum():8d} {b.max():9.1e} {mal}")
    from scipy.stats import spearmanr
    print("\nViolación real vs cota de amplificación (ctr, declaran óptimo):")
    for s in SOLVERS:
        for fo in ["red", "full"]:
            F = [x for x in filas if x["solver"] == s and x["form"] == fo and x["tipo"] == "ctr" and x["declara_opt"]]
            if len(F) > 5:
                rho, pv = spearmanr([x["amp_cota"] for x in F], [x["viol"] for x in F])
                print(f"  {s}/{fo:4s} n={len(F):2d} Spearman rho={rho:+.2f} (p={pv:.3f})")
    print("\nIbex árbitro: los peores casos (declara óptimo, error sobre tolerancia):")
    for x in sorted(filas, key=lambda x: -max(x["bajo"], np.nan_to_num(x["viol"])))[:12]:
        if x["declara_opt"]:
            print(f"  {x['instancia']:22s} {x['solver']}/{x['form']:4s} obj={x['obj']:.8f} ibex=[{x['ibex_lb']:.8f},{x['ibex_ub']:.8f}] bajo={x['bajo']:.1e} viol={x['viol']:.1e}")


if __name__ == "__main__":
    main()
