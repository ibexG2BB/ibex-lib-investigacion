#!/usr/bin/env python3
"""Fase 1: oráculo de componentes por subárbol.

Pregunta: si en cada región del árbol pudiéramos elegir la mejor
configuración de componentes, ¿cuánto se ganaría frente a usar siempre la
misma (la configuración completa)?

1) muestrear: corre la configuración de referencia (completo) con --collect y
   dives triviales, y guarda la caja y el UB (loup) de nodos muestreados de su
   trayectoria. El nodo 0 de cada instancia es la raíz (caja completa, sin UB):
   da el oráculo *por instancia*, para comparar.
2) correr: para cada nodo y cada brazo, resuelve el subárbol de ese nodo
   (ibexopt-ml --solve --box <caja> --initial-loup <loup>) y anota estado,
   nodos y tiempo. El subárbol está cerrado con cualquier estado que no sea
   timeout (no_feasible_found = no hay nada mejor que el UB en la región).

La decisión se mantiene en todo el subárbol (no solo en el nodo): es el
margen de un selector perfecto *por región*. Requiere el parche
parches/ibexopt-ml-box.patch (opción --box).

    python3 scripts/oraculo.py muestrear [--jobs 3]
    python3 scripts/oraculo.py correr    [--jobs 3]
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
BIN = os.environ.get("BIN", "/home/user/wt-ml/build-fix/bin/ibexopt-ml")
NODOS = os.path.join(AQUI, "resultados", "nodos")
SALIDA = os.path.join(AQUI, "resultados", "oraculo.csv")

COMUN = "--random-seed 1 --bisector lsmear-lffix"
IPOPT = "--loup ipoptxn --ipopt-diam=1e8"
CVX = "--cvx-close --cvx-backoff=64 --cvx-test 2"
BRAZOS = {
    "completo":      f"{COMUN} --relax both {IPOPT} {CVX}",
    "xtaylor":       f"{COMUN} --relax xtaylor {IPOPT} {CVX}",
    "affine":        f"{COMUN} --relax affine {IPOPT} {CVX}",
    "sin_cvx":       f"{COMUN} --relax both {IPOPT}",
    "sin_ipopt_cvx": f"{COMUN} --relax both",   # la cota usa los multiplicadores de Ipopt
    # réplica exacta de completo: mide cuánto "gana" el oráculo solo por ruido
    # de tiempo al tomar el mínimo entre brazos
    "completo_rep":  f"{COMUN} --relax both {IPOPT} {CVX}",
}
REF = "completo"
CAMPOS = ["instancia", "nodo", "profundidad", "loup", "brazo", "estado", "nodos", "tiempo"]


def correr_en_tmp(cmd, timeout):
    """Cada corrida en su directorio: Ipopt escribe ipopt.out en el actual."""
    d = tempfile.mkdtemp()
    try:
        p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=timeout)
        return p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "", "timeout externo"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def instancias():
    with open(os.path.join(AQUI, "scripts", "instancias.txt")) as f:
        return [l.strip() for l in f if l.strip()]


def muestrear_una(bch, a):
    inst = os.path.basename(bch)[:-4]
    meta = os.path.join(NODOS, inst + ".json")
    if os.path.exists(meta):
        return
    out = os.path.join(NODOS, inst + ".jsonl")
    cmd = [BIN, os.path.join(REPO, bch), "--collect", "-o", out,
           "--budget", "1", "--budget-start", "1", "--topk", "1",
           "--sample-prob", str(a.prob), "--max-samples", str(a.max_muestras),
           "-t", str(a.t_muestreo)] + BRAZOS[REF].split()
    correr_en_tmp(cmd, a.t_muestreo + 60)
    nodos = [{"nodo": 0, "profundidad": 0, "loup": None, "caja": None}]
    if os.path.exists(out):
        for k, l in enumerate(open(out), 1):
            n = json.loads(l)["node"]
            caja = [[v["lb"], v["ub"]] for v in n["vars"] if not v["is_goal"]]
            loup = n["loup"] if n["loup"] is not None and abs(n["loup"]) < 1e300 else None
            nodos.append({"nodo": k, "profundidad": n["depth"], "loup": loup, "caja": caja})
        os.remove(out)
    with open(meta, "w") as f:
        json.dump({"bch": bch, "nodos": nodos}, f)
    print(f"[muestreo] {inst}: {len(nodos) - 1} nodos + raíz", flush=True)


def tarea(inst, bch, n, brazo, a):
    cmd = [BIN, os.path.join(REPO, bch), "--solve"] + BRAZOS[brazo].split()
    t = a.t_raiz if n["nodo"] == 0 else a.t_nodo
    cmd += ["-t", str(t)]
    d = None
    if n["caja"] is not None:
        d = tempfile.NamedTemporaryFile("w", suffix=".box", delete=False)
        d.write("".join(f"{lo!r} {hi!r}\n" for lo, hi in n["caja"]))
        d.close()
        cmd += ["--box", d.name]
    if n["loup"] is not None:
        cmd += [f"--initial-loup={n['loup']!r}"]
    out, err = correr_en_tmp(cmd, t + 60)
    if d:
        os.remove(d.name)
    try:
        r = json.loads(out.strip().splitlines()[-1])
        est, nod, tie = r["status"], r["nodes"], r["time"]
    except Exception:
        est, nod, tie = "error", "", ""
    return {"instancia": inst, "nodo": n["nodo"], "profundidad": n["profundidad"],
            "loup": n["loup"], "brazo": brazo, "estado": est, "nodos": nod, "tiempo": tie}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paso", choices=["muestrear", "correr"])
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--prob", type=float, default=0.3)
    ap.add_argument("--max-muestras", type=int, default=8)
    ap.add_argument("--t-muestreo", type=float, default=120)
    ap.add_argument("--t-nodo", type=float, default=30)
    ap.add_argument("--t-raiz", type=float, default=60)
    a = ap.parse_args()
    os.makedirs(NODOS, exist_ok=True)

    if a.paso == "muestrear":
        with ThreadPoolExecutor(a.jobs) as ex:
            list(ex.map(lambda b: muestrear_una(b, a), instancias()))
        return

    hechas = set()
    if os.path.exists(SALIDA):
        for r in csv.DictReader(open(SALIDA)):
            hechas.add((r["instancia"], int(r["nodo"]), r["brazo"]))
    trabajos = []
    for bch in instancias():
        inst = os.path.basename(bch)[:-4]
        meta = json.load(open(os.path.join(NODOS, inst + ".json")))
        for n in meta["nodos"]:
            for brazo in BRAZOS:
                if (inst, n["nodo"], brazo) not in hechas:
                    trabajos.append((inst, bch, n, brazo))
    print(f"{len(trabajos)} corridas pendientes", flush=True)
    nuevo = not os.path.exists(SALIDA)
    with open(SALIDA, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if nuevo:
            w.writeheader()
        with ThreadPoolExecutor(a.jobs) as ex:
            for k, r in enumerate(ex.map(lambda t: tarea(*t, a), trabajos), 1):
                w.writerow(r); f.flush()
                if k % 50 == 0:
                    print(f"{k}/{len(trabajos)}", flush=True)


if __name__ == "__main__":
    main()
