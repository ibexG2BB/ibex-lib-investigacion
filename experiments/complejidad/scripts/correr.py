#!/usr/bin/env python3
"""Corre ibexopt sobre un conjunto de instancias y guarda una fila CSV por corrida.

Uso:
  correr.py --grupo easy --timeout 60 --salida resultados/suites.csv benchs/optim/easy/*.bch
  correr.py --grupo familias --timeout 60 --corte 2 --salida resultados/familias.csv instancias/*.bch

--corte K: para instancias con nombre <familia>_<n>, deja de correr tamaños mayores
de una familia después de K timeouts consecutivos (se registran como 'omitida').

Las corridas son secuenciales (una a la vez), como recomienda la metodología mínima.
Si el CSV de salida ya tiene la instancia (mismo grupo y mismas opciones), se salta:
el script se puede interrumpir y reanudar.
"""
import argparse
import csv
import json
import os
import re
import subprocess
import tempfile
import time

ANSI = re.compile(r"\x1b\[[0-9;]*m")
NUM = r"([-+0-9.eE]+|-?inf|[-+]?oo)"

CAMPOS = ["grupo", "instancia", "opciones", "timeout", "estado", "lb", "ub",
          "cpu", "nodos", "wall", "nvar", "nctr", "neq", "dag_obj", "dag_ctrs"]


def estado_de(salida):
    if "optimization successful" in salida:
        return "resuelta"
    if "time limit" in salida:
        return "timeout"
    if "infeasible problem" in salida:
        return "infactible"
    if "no feasible point found" in salida:
        return "sin_factible"
    if "possibly unbounded" in salida:
        return "no_acotada"
    if "unreached precision" in salida:
        return "precision_no_alcanzada"
    return "error"


def parsear(salida):
    s = ANSI.sub("", salida)
    r = {"estado": estado_de(s), "lb": "", "ub": "", "cpu": "", "nodos": ""}
    m = re.search(r"f\* in\s*\[" + NUM + "," + NUM + r"\]", s)
    if m:
        r["lb"], r["ub"] = m.group(1), m.group(2)
    m = re.search(r"cpu time used:\s*" + NUM, s)
    if m:
        r["cpu"] = m.group(1)
    m = re.search(r"number of cells:\s*(\d+)", s)
    if m:
        r["nodos"] = m.group(1)
    return r


ESTADOS_JSON = {"complete": "resuelta", "timeout": "timeout", "infeasible": "infactible",
                "no_feasible_found": "sin_factible", "unbounded_obj": "no_acotada",
                "unreached_prec": "precision_no_alcanzada"}


def parsear_json(salida):
    """Salida de ibexopt-ml --solve: una línea JSON al final."""
    r = {"estado": "error", "lb": "", "ub": "", "cpu": "", "nodos": ""}
    for linea in reversed(salida.strip().splitlines()):
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        r["estado"] = ESTADOS_JSON.get(d.get("status"), d.get("status", "error"))
        r["lb"], r["ub"] = d.get("uplo", ""), d.get("loup", "")
        r["cpu"], r["nodos"] = d.get("time", ""), d.get("nodes", "")
        break
    return r


def features(binario, archivo):
    try:
        out = subprocess.run([binario, archivo], capture_output=True, text=True, timeout=120)
        return dict(zip(["nvar", "nctr", "neq", "dag_obj", "dag_ctrs"], out.stdout.strip().split(",")))
    except Exception:
        return {}


def familia_y_n(nombre):
    m = re.match(r"(.+)_(\d+)$", nombre)
    return (m.group(1), int(m.group(2))) if m else (None, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grupo", required=True)
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--ibexopt", default="ibexopt")
    ap.add_argument("--features", default=None, help="binario de features.cpp")
    ap.add_argument("--opciones", default="", help="opciones extra para ibexopt, ej. '-r 1e-6'")
    ap.add_argument("--corte", type=int, default=0)
    ap.add_argument("--formato", choices=["texto", "json"], default="texto",
                    help="texto: reporte de ibexopt; json: ibexopt-ml --solve")
    ap.add_argument("--kkt-auto", action="store_true",
                    help="agrega --kkt si la instancia no tiene restricciones (como hace ibexopt por defecto)")
    ap.add_argument("archivos", nargs="+")
    a = ap.parse_args()

    hechas = set()
    if os.path.exists(a.salida):
        with open(a.salida) as fh:
            for row in csv.DictReader(fh):
                hechas.add((row["grupo"], row["instancia"], row["opciones"]))
    nuevo = not os.path.exists(a.salida)
    fh = open(a.salida, "a", newline="")
    w = csv.DictWriter(fh, fieldnames=CAMPOS)
    if nuevo:
        w.writeheader()

    archivos = sorted(a.archivos, key=lambda p: (familia_y_n(os.path.basename(p)[:-4])[0] or p,
                                                 familia_y_n(os.path.basename(p)[:-4])[1] or 0))
    timeouts_seguidos = {}
    tmpdir = tempfile.mkdtemp(prefix="ibexcov_")
    for path in archivos:
        nombre = os.path.basename(path)[:-4]
        fam, _ = familia_y_n(nombre)
        clave = (a.grupo, nombre, a.opciones)
        fila = {"grupo": a.grupo, "instancia": nombre, "opciones": a.opciones, "timeout": a.timeout}
        if a.features:
            fila.update(features(a.features, path))
        if a.corte and fam and timeouts_seguidos.get(fam, 0) >= a.corte:
            if clave not in hechas:
                fila["estado"] = "omitida"
                w.writerow(fila); fh.flush()
            continue
        if clave in hechas:
            continue
        if a.formato == "json":
            cmd = [a.ibexopt, path, "--solve", "--timeout", str(a.timeout)] + a.opciones.split()
        else:
            cmd = [a.ibexopt, path, "-t", str(a.timeout), "-o", os.path.join(tmpdir, "out.cov")] + a.opciones.split()
        if a.kkt_auto and str(fila.get("nctr", "")) == "0":
            cmd.append("--kkt")
        t0 = time.time()
        try:
            # cwd propio del proceso: Ipopt escribe ipopt.out en el directorio
            # actual y varios brazos en paralelo se pisarían el archivo
            cmd[1] = os.path.abspath(cmd[1])
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=a.timeout * 2 + 60, cwd=tmpdir)
            fila.update(parsear_json(p.stdout) if a.formato == "json" else parsear(p.stdout + p.stderr))
        except subprocess.TimeoutExpired:
            fila["estado"] = "colgada"
        fila["wall"] = f"{time.time() - t0:.3f}"
        w.writerow(fila); fh.flush()
        if fam:
            timeouts_seguidos[fam] = timeouts_seguidos.get(fam, 0) + 1 if fila["estado"] in ("timeout", "colgada") else 0
        print(f"{a.grupo:10s} {nombre:28s} {fila['estado']:12s} cpu={fila.get('cpu','')} nodos={fila.get('nodos','')}", flush=True)


if __name__ == "__main__":
    main()
