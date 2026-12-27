#!/usr/bin/env python3
"""Fase 1, verificación dentro del árbol real: ¿se pierde tiempo en Ipopt una
vez encontrado el UB? Corre cada instancia completa con la configuración
completa y con variantes del calendario de Ipopt y de la relajación, y anota
tiempo, nodos y tiempo dentro de Ipopt.

    python3 scripts/verificar_ipopt.py [--jobs 3]
"""
import argparse, csv, json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oraculo import BIN, REPO, AQUI, BRAZOS, correr_en_tmp, instancias

VARIANTES = {
    "completo":       BRAZOS["completo"],
    "ipopt_adapt":    BRAZOS["completo"] + " --ipopt-adaptive=100 --ipopt-call-limit=1",
    "ipopt_freq1000": BRAZOS["completo"] + " --ipopt-freq 1000",
    "affine":         BRAZOS["affine"],
}
SALIDA = os.path.join(AQUI, "resultados", "verificar_ipopt.csv")

def una(bch, v):
    out, _ = correr_en_tmp([BIN, os.path.join(REPO, bch), "--solve", "-t", "60"] + VARIANTES[v].split(), 120)
    try:
        r = json.loads(out.strip().splitlines()[-1])
    except Exception:
        r = {"status": "error"}
    return {"instancia": os.path.basename(bch)[:-4], "variante": v, "estado": r.get("status"),
            "nodos": r.get("nodes"), "tiempo": r.get("time"), "t_ipopt": r.get("ipopt_time"),
            "t_corr": r.get("ipopt_corr_time"), "t_cvx": r.get("cvx_time"),
            "loup_final_t": r.get("loup_final_time")}

ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=3); a = ap.parse_args()
trab = [(b, v) for b in instancias() for v in VARIANTES]
with ThreadPoolExecutor(a.jobs) as ex, open(SALIDA, "w", newline="") as f:
    w = None
    for r in ex.map(lambda t: una(*t), trab):
        if w is None:
            w = csv.DictWriter(f, fieldnames=list(r)); w.writeheader()
        w.writerow(r); f.flush()
