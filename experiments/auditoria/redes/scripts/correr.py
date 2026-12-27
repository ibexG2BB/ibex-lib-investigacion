#!/usr/bin/env python3
"""Corre todas las instancias con SCIP/MAiNGO (red, full) e IbexOpt (árbitro).

Escribe resultados/corridas.jsonl (una línea por corrida; se puede reanudar).
    PY=venv/bin/python IBEX=ibexopt-ml python3 scripts/correr.py [--tlim 30] [--jobs 3]
"""
import argparse, glob, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = os.path.join(AQUI, "resultados", "corridas.jsonl")
IBEX_OPC = ["--solve", "--relax", "both", "-a", "1e-8", "-r", "1e-8", "--random-seed", "1"]


def una(tarea, tlim):
    inst, solver, form = tarea
    base = os.path.basename(inst)[:-4]
    try:
        if solver == "ibex":
            p = subprocess.run([os.environ["IBEX"], inst[:-4] + ".bch", "-t", str(tlim)] + IBEX_OPC
                               + (["--loup", "ipoptxn"] if base.endswith("_ctr") else []),  # tanh sin proyección interna
                               capture_output=True, text=True, timeout=tlim + 60)
            j = json.loads(p.stdout.strip().splitlines()[-1])
            r = dict(solver="ibex", form="red", status=j["status"], obj=j["loup"], dual=j["uplo"],
                     nodes=j["nodes"], time=j["time"])
        else:
            p = subprocess.run([os.environ.get("PY", sys.executable), os.path.join(AQUI, "scripts", "resolver.py"), inst, solver, form,
                                str(tlim)], capture_output=True, text=True, timeout=tlim + 120)
            r = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        r = dict(solver=solver, form=form, status="error:" + type(e).__name__)
    r["instancia"] = base
    return r


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tlim", type=float, default=30); ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--dir", default="instancias")
    ap.add_argument("--filtro", default="", help="solo instancias cuyo nombre contenga este texto (p. ej. _ctr)")
    ap.add_argument("--solvers", default="ibex:red,scip:red,scip:full,maingo:red,maingo:full,gurobi:red,gurobi:full",
                    help="lista solver:form separada por comas, p. ej. baron:red,baron:full,couenne:red,couenne:full"); ap.add_argument("--salida", default=SAL)
    a = ap.parse_args()
    SAL_ = a.salida
    hechos = set()
    if os.path.exists(SAL_):
        for l in open(SAL_):
            r = json.loads(l)
            if r["status"] not in ("limite_licencia",) and not r["status"].startswith("error"):
                hechos.add((r["instancia"], r["solver"], r["form"]))   # se reintentan errores y límites de licencia
    tareas = [(i, s, f) for i in sorted(glob.glob(os.path.join(AQUI, a.dir, "*.npz")))
              for s, f in (t.split(":") for t in a.solvers.split(","))
              if (os.path.basename(i)[:-4], s, f) not in hechos and a.filtro in os.path.basename(i)]
    print(len(tareas), "corridas pendientes", file=sys.stderr)
    with ThreadPoolExecutor(a.jobs) as ex, open(SAL_, "a") as fh:
        for r in ex.map(lambda t: una(t, a.tlim), tareas):
            fh.write(json.dumps(r) + "\n"); fh.flush()


if __name__ == "__main__":
    main()
