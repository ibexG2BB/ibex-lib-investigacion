"""Referencia común (árbitro) para todos los análisis.

Desde 2026-12-23 el árbitro es ibex_best con la configuración `full` y el parche de Atanh
(`full-parche` en resultados/ibex_best.jsonl; ver README, sección 14). Se combina con el árbitro
anterior (ibexopt-ml, en corridas*.jsonl), que también es riguroso:
  obj  = el mejor punto factible verificado de los dos (cota superior válida),
  dual = la mejor cota inferior de los dos (cota inferior válida).
Si las cotas se contradicen (dual > obj), es un error de un árbitro: se detiene.
"""
import json, os

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.environ.get("AUD_ARBITRO", "full-parche")
TOL = 1e-7


def _lineas(f):
    p = os.path.join(AQUI, "resultados", f)
    return map(json.loads, open(p)) if os.path.exists(p) else []


def referencia(solo_anterior=False):
    ant = {}
    for f in ("corridas.jsonl", "corridas_escala.jsonl"):
        for r in _lineas(f):
            if r["solver"] == "ibex":
                ant[r["instancia"]] = r
    if solo_anterior:
        return ant
    nue = {r["instancia"]: r for r in _lineas("ibex_best.jsonl") if r["config"] == CONFIG}
    ref = {}
    for i in set(ant) | set(nue):
        a, n = ant.get(i, {}), nue.get(i, {})
        ubs = [v for v in (a.get("obj"), n.get("obj")) if v is not None]
        lbs = [v for v in (a.get("dual"), n.get("dual")) if v is not None]
        r = dict(instancia=i, solver="ibex", form="red", fuente=f"ibex_best:{CONFIG}" if n else "ibexopt-ml",
                 obj=min(ubs) if ubs else None, dual=max(lbs) if lbs else None,
                 time=n.get("time", a.get("time")), nodes=n.get("nodes", a.get("nodes")),
                 obj_anterior=a.get("obj"), dual_anterior=a.get("dual"))
        if r["obj"] is not None and r["dual"] is not None and r["dual"] > r["obj"] + TOL * max(1, abs(r["obj"])):
            raise SystemExit(f"árbitros contradictorios en {i}: dual {r['dual']} > obj {r['obj']}")
        inf = "infeasible" in (a.get("status"), n.get("status"))
        cerr = r["obj"] is not None and r["dual"] is not None and r["obj"] - r["dual"] <= 1e-8 * max(1, abs(r["obj"])) + 1e-8
        r["status"] = "infeasible" if inf and r["obj"] is None else "complete" if cerr or "complete" in (a.get("status"), n.get("status")) else "abierta"
        ref[i] = r
    return ref
