#!/usr/bin/env python3
"""Modo "verificar afirmación": en vez de resolver hasta 10⁻⁸, el árbitro juzga una afirmación concreta.

Afirmación: "v es el óptimo global con tolerancia ε" (f* ≥ v − ε). Ibex la confirma si, con
--initial-loup = v − ε, termina la búsqueda sin hallar un punto mejor ("no feasible point found"):
todas las cajas quedan descartadas, lo que demuestra f* ≥ v − ε. Si se acaba el tiempo, la afirmación
queda sin decidir, pero lo demostrado es f* ≥ cota inferior final.
Refutar es más barato: basta un punto factible verificado mejor que v − ε.

v se toma como el mejor valor verificado que se conoce: el punto de Ibex o un punto devuelto por un
resolvedor, evaluado aparte con 40 dígitos (en `ctr` se exige además NN(x) ≤ q con margen).

    python scripts/verificar_afirmacion.py correr [--tlim 300] [--jobs 4] [--eps 1e-3,1e-2,1e-1]
    python scripts/verificar_afirmacion.py resumen
"""
import argparse, csv, glob, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = os.path.join(AQUI, "resultados", "verificar_afirmacion.jsonl")
EXE = os.environ.get("IBEX_BEST_PARCHE", os.path.expanduser("~/ibex_best/build/bin/ibexopt"))
OPC = ["--lin=art+x2", "--arith=exact", "--hull=sc", "--loup=ipoptxn", "--cvx", "--random-seed", "1"]
NUM = r"([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[-+]?inf)"


def nn_mp(D, x):
    from mpmath import mp, mpf, tanh
    mp.dps = 40
    L = int(D["L"]); h = [mpf(float(v)) for v in x]
    for k in range(L):
        W, b = D[f"W{k}"], D[f"b{k}"]
        h = [tanh(sum(mpf(float(W[i, j])) * h[i] for i in range(len(h))) + mpf(float(b[j]))) for j in range(W.shape[1])]
    W = D[f"W{L}"]
    return sum(mpf(float(W[i, 0])) * h[i] for i in range(len(h))) + mpf(float(D[f"b{L}"][0]))


def casos():
    """Instancias de escala que el árbitro no cierra en 60 s, con su caracterización y afirmaciones."""
    meta = {r["instancia"]: r for r in csv.DictReader(open(os.path.join(AQUI, "instancias_escala", "redes.csv")))}
    A = {r["instancia"]: r for r in map(json.loads, open(os.path.join(AQUI, "resultados", "ibex_best.jsonl")))
         if r["config"] == "full-parche" and r["conjunto"] == "escala"}
    pend = sorted(i for i, r in A.items() if r["status"] != "complete")
    fuentes = [f for f in glob.glob(os.path.join(AQUI, "resultados", "*escala*.jsonl")) if "ibex" not in os.path.basename(f)]
    out = []
    for i in pend:
        D = np.load(os.path.join(AQUI, "instancias_escala", i + ".npz")); tipo = str(D["tipo"]); q = float(D["q"])
        mejor = (A[i]["obj"], "ibex_best")
        afirm = []
        for f in fuentes:
            for r in map(json.loads, open(f)):
                if r.get("instancia") != i or r.get("solver") == "ibex" or not r.get("x"):
                    continue
                x = np.clip(np.array(r["x"], float), -1, 1)
                val = float(sum(x)) if tipo == "ctr" else float(nn_mp(D, x))
                fact = tipo == "min" or float(nn_mp(D, x)) - q < -1e-9
                afirm.append(dict(fuente=f"{os.path.basename(f)}:{r['solver']}/{r.get('form')}", status=str(r.get("status")),
                                  declara=r.get("obj"), valor_verificado=val if fact else None))
                if fact and val < mejor[0]:
                    mejor = (val, afirm[-1]["fuente"])
        m = meta[i]
        out.append(dict(instancia=i, fam=m["fam"], tipo=tipo, d=int(m["d"]), w=int(m["w"]), L=int(m["L"]), s=float(m["s"]),
                        neuronas=int(m["w"]) * int(m["L"]), amp_cota=float(m["amp_cota"]),
                        ibex_lb=A[i]["dual"], ibex_ub=A[i]["obj"], ibex_nodos=A[i].get("nodes"),
                        v=mejor[0], v_fuente=mejor[1], afirmaciones=afirm))
    return out


def una(c, eps, tlim):
    v = c["v"]; corte = v - eps * max(1.0, abs(v))
    tmp = tempfile.mkdtemp(prefix="va_")
    cmd = [EXE, os.path.join(AQUI, "instancias_escala", c["instancia"] + ".bch"), "-t", str(tlim), "-a", "1e-8", "-r", "1e-8",
           f"--initial-loup={corte!r}", "-o", os.path.join(tmp, "x.cov")] + OPC
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=tlim + 120, errors="replace")
    txt = re.sub(r"\x1b\[[0-9;]*m", "", p.stdout + p.stderr)
    r = dict(instancia=c["instancia"], eps=eps, corte=corte, v=v, tlim=tlim)
    m = re.search(r"f\* in\s*\[" + NUM + r"\s*,\s*" + NUM + r"\]", txt)
    if m:
        r["lb"], r["ub"] = float(m.group(1)), float(m.group(2))
    for k, pat in (("time", r"cpu time used:\s*" + NUM), ("nodes", r"number of cells:\s*(\d+)")):
        mm = re.search(pat, txt)
        if mm:
            r[k] = float(mm.group(1))
    if "no feasible point found" in txt and "time limit" not in txt:
        r["resultado"] = "confirmada"          # búsqueda completa sin puntos < corte: f* ≥ v − ε
    elif "optimization successful" in txt or ("ub" in r and r["ub"] < corte):
        r["resultado"] = "refutada"            # hay un punto factible verificado mejor que v − ε
    else:
        r["resultado"] = "sin_decidir"         # tiempo agotado; demostrado f* ≥ lb
    return r


def correr(a):
    C = casos()
    json.dump(C, open(os.path.join(AQUI, "resultados", "verificar_afirmacion_casos.json"), "w"), indent=1)
    hechos = {(r["instancia"], r["eps"]) for r in map(json.loads, open(SAL))} if os.path.exists(SAL) else set()
    T = [(c, e) for e in map(float, a.eps.split(",")) for c in C if (c["instancia"], e) not in hechos]
    print(f"{len(T)} corridas; árbitro {EXE}", file=sys.stderr)
    with ThreadPoolExecutor(a.jobs) as ex, open(SAL, "a") as fh:
        for n, r in enumerate(ex.map(lambda t: una(t[0], t[1], a.tlim), T), 1):
            fh.write(json.dumps(r) + "\n"); fh.flush()
            print(f"[{n}/{len(T)}] {r['instancia']} ε={r['eps']:g}: {r['resultado']} lb={r.get('lb')} {r.get('time')}s", file=sys.stderr)


def resumen(a):
    C = {c["instancia"]: c for c in json.load(open(os.path.join(AQUI, "resultados", "verificar_afirmacion_casos.json")))}
    R = collections_defaultdict()
    for r in map(json.loads, open(SAL)):
        R[r["instancia"]][r["eps"]] = r
    eps = sorted({e for d in R.values() for e in d})
    L = [f"{'instancia':24s} {'tipo':4s} {'d':>2s} {'w':>3s} {'L':>2s} {'s':>3s} {'amp':>7s} {'árbitro 60 s [lb, ub]':>24s} {'v':>10s}  "
         + "  ".join(f"ε={e:g}".rjust(20) for e in eps)]
    for i, c in sorted(C.items(), key=lambda t: (t[1]["d"], t[1]["w"], t[1]["L"], t[0])):
        cel = []
        for e in eps:
            r = R[i].get(e)
            cel.append("-".rjust(20) if r is None else
                       (f"{r['resultado'][:10]} {r.get('time', 0):5.0f}s" if r["resultado"] != "sin_decidir"
                        else f"lb {r.get('lb', float('nan')):+.4f}").rjust(20))
        L.append(f"{i:24s} {c['tipo']:4s} {c['d']:2d} {c['w']:3d} {c['L']:2d} {c['s']:3g} {c['amp_cota']:7.0f} "
                 f"[{c['ibex_lb']:+.3f}, {c['ibex_ub']:+.4f}] {c['v']:+10.5f}  " + "  ".join(cel))
    txt = "\n".join(L); print(txt)
    open(os.path.join(AQUI, "resultados", "verificar_afirmacion.txt"), "w").write(txt + "\n")


def collections_defaultdict():
    import collections
    return collections.defaultdict(dict)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("accion", choices=["correr", "resumen", "casos"])
    ap.add_argument("--tlim", type=float, default=300); ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--eps", default="1e-3,1e-2,1e-1")
    a = ap.parse_args()
    if a.accion == "casos":
        for c in casos():
            print(c["instancia"], c["v"], c["v_fuente"], len(c["afirmaciones"]))
    else:
        {"correr": correr, "resumen": resumen}[a.accion](a)
