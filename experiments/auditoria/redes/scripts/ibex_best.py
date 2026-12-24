#!/usr/bin/env python3
"""IbexOpt de ibex_best (rilianx/ibex_best) como árbitro, frente a la referencia anterior (ibexopt-ml).

ibex_best es un repositorio privado: aquí solo se usa su binario, indicado con IBEX_BEST
(por defecto ~/ibex_best/build/bin/ibexopt), y se registra el commit con que se compiló.

    python scripts/ibex_best.py correr [--config full,defecto] [--conjunto piloto,escala] [--jobs 2]
    python scripts/ibex_best.py comparar

Configuraciones (ver ibex_best/experiments/ablation):
  full     --lin=art+x2 --arith=exact --hull=sc --loup=ipoptxn --cvx   (la mejor de la ablación)
  defecto  sin opciones (en ibex_best ya incluye Ipopt y la cota lagrangiana)
  clasico  --loup=default --no-cvx   (sin Ipopt: la cota superior solo con métodos de intervalos)
  full-parche  como full, con el binario corregido (IBEX_BEST_PARCHE): la rama auditoria/atanh-fix
           del fork ibexG2BB/ibex_best (commit bfee81b), o una copia con afin-tanh.patch.
           ibex_best trae el error de Atanh de la sección 1, y full usa la linealización afín.
En una máquina con el fork en ~/ibex_best (rama auditoria/atanh-fix):
    IBEX_BEST_PARCHE=~/ibex_best/build/bin/ibexopt python scripts/ibex_best.py correr --config full-parche
Precisión -a 1e-8 -r 1e-8 y semilla 1, como la referencia anterior.
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = os.path.join(AQUI, "resultados", "ibex_best.jsonl")
EXE = os.environ.get("IBEX_BEST", os.path.expanduser("~/ibex_best/build/bin/ibexopt"))
CONF = {"full": ["--lin=art+x2", "--arith=exact", "--hull=sc", "--loup=ipoptxn", "--cvx"],
        "defecto": [], "clasico": ["--loup=default", "--no-cvx"]}
CONF["full-parche"] = CONF["full"]       # mismas opciones, binario con afin-tanh.patch (IBEX_BEST_PARCHE)
EXE_PARCHE = os.environ.get("IBEX_BEST_PARCHE", os.path.expanduser("~/ibex_best_parche/build/bin/ibexopt"))
CONJ = {"piloto": ("instancias", 30), "escala": ("instancias_escala", 60)}
NUM = r"([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?|[-+]?inf)"


def commit(exe=EXE):
    """Commit del árbol con que se compiló exe (…/build/bin/ibexopt) y versión de Ipopt del sistema."""
    d = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(exe))))
    def run(c):
        try:
            return subprocess.run(c, capture_output=True, text=True).stdout.strip()
        except Exception:
            return ""
    c = run(["git", "-C", d, "rev-parse", "--short", "HEAD"]) or "?"
    ip = run(["pkg-config", "--modversion", "ipopt"]) or "?"
    return f"{c} ipopt {ip}"


def una(inst, conj, cfg, tlim, ver):
    tmp = tempfile.mkdtemp(prefix="ibb_")
    cmd = [EXE_PARCHE if cfg.endswith("-parche") else EXE, inst, "-t", str(tlim), "-a", "1e-8", "-r", "1e-8", "--random-seed", "1", "-o", os.path.join(tmp, "x.cov")] + CONF[cfg]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=tlim + 120, errors="replace")
        txt = re.sub(r"\x1b\[[0-9;]*m", "", p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        txt = "timeout_externo"
    r = dict(instancia=os.path.basename(inst)[:-4], conjunto=conj, config=cfg, opciones=" ".join(CONF[cfg]), tlim=tlim,
             ibex_best=ver)
    r["status"] = ("complete" if "optimization successful" in txt else "infeasible" if "infeasible problem" in txt
                   else "time_limit" if "time limit" in txt else "unreached" if "unreached precision" in txt else "error")
    m = re.search(r"f\* in\s*\[" + NUM + r"\s*,\s*" + NUM + r"\]", txt)
    if m:
        r["dual"], r["obj"] = float(m.group(1)), float(m.group(2))
    for k, pat in (("time", r"cpu time used:\s*" + NUM), ("nodes", r"number of cells:\s*(\d+)"),
                   ("t_ipopt", r"Ipopt time:\s*" + NUM)):
        m = re.search(pat, txt)
        if m:
            r[k] = float(m.group(1))
    m = re.search(r"x\* =\s*\(([^)]*)\)", txt)
    if m:
        r["x"] = [float(v) for v in m.group(1).split(";")]
    m = re.search(r"loup improvements:\s*(.*)", txt)
    if m:
        r["loup_por"] = m.group(1).strip()
    if r["status"] == "error":
        r["salida"] = txt[-500:]
    return r


def correr(a):
    ver = commit(EXE_PARCHE if a.config.endswith("-parche") else EXE)
    sal = a.salida or SAL
    hechos = {(r["instancia"], r["config"]) for r in map(json.loads, open(sal))} if os.path.exists(sal) else set()
    T = [(i, c, cfg, tl) for c in a.conjunto.split(",") for i in sorted(glob.glob(os.path.join(AQUI, CONJ[c][0], "*.bch")))
         for cfg in a.config.split(",") for tl in [a.tlim or CONJ[c][1]] if (os.path.basename(i)[:-4], cfg) not in hechos]
    print(f"{len(T)} corridas pendientes; {EXE} (ibex_best {ver})", file=sys.stderr)
    with ThreadPoolExecutor(a.jobs) as ex, open(sal, "a") as fh:
        for n, r in enumerate(ex.map(lambda t: una(*t, ver), T), 1):
            fh.write(json.dumps(r) + "\n"); fh.flush()
            print(f"[{n}/{len(T)}] {r['instancia']} {r['config']}: {r['status']} [{r.get('dual')}, {r.get('obj')}] "
                  f"{r.get('time')}s", file=sys.stderr)


def comparar(a):
    ref = {}
    for fn in ("corridas.jsonl", "corridas_escala.jsonl"):
        for l in open(os.path.join(AQUI, "resultados", fn)):
            r = json.loads(l)
            if r["solver"] == "ibex":
                ref[r["instancia"]] = r
    R = [json.loads(l) for l in open(SAL)]
    lineas = []
    for cfg in CONF:
        for conj in CONJ:
            G = [r for r in R if r["config"] == cfg and r["conjunto"] == conj]
            if not G:
                continue
            cerr = sum(r["status"] in ("complete", "infeasible") for r in G)
            cerr0 = sum(ref[r["instancia"]]["status"] in ("complete", "infeasible") for r in G)
            nuevas = [r["instancia"] for r in G if r["status"] == "complete" and ref[r["instancia"]]["status"] != "complete"]
            perd = [r["instancia"] for r in G if r["status"] != "complete" and ref[r["instancia"]]["status"] == "complete"]
            # contradicción entre árbitros: los intervalos [dual, obj] de ambos deben intersectarse
            contra = [r["instancia"] for r in G if "dual" in r and ref[r["instancia"]].get("dual") is not None
                      and (r["dual"] > ref[r["instancia"]]["obj"] + 1e-7 or ref[r["instancia"]]["dual"] > r["obj"] + 1e-7)]
            mejor_ub = [f"{r['instancia']} ({r['obj'] - ref[r['instancia']]['obj']:+.3g})" for r in G
                        if "obj" in r and ref[r["instancia"]].get("obj") is not None and r["obj"] < ref[r["instancia"]]["obj"] - 1e-6]
            T1 = [r["time"] for r in G if r["status"] == "complete" and ref[r["instancia"]]["status"] == "complete"]
            T0 = [ref[r["instancia"]]["time"] for r in G if r["status"] == "complete" and ref[r["instancia"]]["status"] == "complete"]
            import math
            gm = math.exp(sum(math.log(max(x, .01) / max(y, .01)) for x, y in zip(T1, T0)) / len(T1)) if T1 else float("nan")
            lineas += [f"{cfg:8s} {conj:7s} n={len(G):3d}  cerradas {cerr:3d} (antes {cerr0:3d})  cociente de tiempos (media geom., comunes) {gm:.2f}",
                       f"    nuevas cerradas: {', '.join(nuevas) or '-'}", f"    ya no cierra: {', '.join(perd) or '-'}",
                       f"    mejor punto factible que antes: {', '.join(mejor_ub) or '-'}",
                       f"    CONTRADICCIÓN con el árbitro anterior: {', '.join(contra) or 'ninguna'}"]
    txt = "\n".join(lineas); print(txt)
    open(os.path.join(AQUI, "resultados", "ibex_best.txt"), "w").write(txt + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("accion", choices=["correr", "comparar"])
    ap.add_argument("--config", default="full,defecto"); ap.add_argument("--conjunto", default="piloto,escala")
    ap.add_argument("--tlim", type=float); ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--salida", help="otro archivo de resultados, p. ej. resultados/ibex_best_wsl.jsonl (por máquina)")
    a = ap.parse_args(); {"correr": correr, "comparar": comparar}[a.accion](a)
