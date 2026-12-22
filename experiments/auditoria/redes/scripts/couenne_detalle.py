#!/usr/bin/env python3
"""Experimentos detallados con Couenne (registro completo, variantes, formulaciones, semillas).

Llama al ejecutable `couenne` directamente (sin Pyomo.solve): escribe el modelo .nl con nombres
simbólicos, un couenne.opt por corrida, guarda el registro completo y lee el .sol a mano. Así una
caída (abort, segfault) queda registrada con su código de salida y su registro, en vez de perderse.

Uso (desde experiments/auditoria/redes, con el entorno donde está couenne):
    python scripts/couenne_detalle.py version                 # versión y prueba de opciones
    python scripts/couenne_detalle.py plan  --etapa E1        # lista las corridas, sin correr
    python scripts/couenne_detalle.py correr --etapa E1 [--jobs 2]
    python scripts/couenne_detalle.py resumen                 # tabla de todo lo corrido

Etapas (ver README, sección 12):
  E1  reproducción con registro detallado: 3 anomalías + controles, 2 repeticiones, 120 s
  E2  aislamiento de componentes (FBBT, OBBT, ABT, RCBT, heurística local, tolerancia), 120 s
  E3  escritura de tanh (f1, f2, f3) en los casos de E1, 120 s
  E4  semillas (random_generator_seed 1–3) y permutaciones del modelo (1–3); piloto ctr 30 s + casos 120 s
  E5  tolerancia nominal igual a la de los demás (feas_tolerance 1e-6): piloto 30 s y escala ctr 60 s
Resultados: resultados/couenne_detalle.jsonl (reanudable) y resultados/couenne_detalle_logs/<clave>.log.gz
Variables: COUENNE=ruta del ejecutable (por defecto, el que esté en el PATH o el de amplpy).
"""
import argparse, csv, glob, gzip, json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = os.path.join(AQUI, "resultados", "couenne_detalle.jsonl")
LOGS = os.path.join(AQUI, "resultados", "couenne_detalle_logs")

# Casos: las 3 anomalías vistas con el Couenne de AMPL (sección 7) y controles.
CASOS = [("instancias_escala", "rand_d6_w16_L3_s4_ctr", "red"),    # falso infactible
         ("instancias_escala", "rand_d6_w16_L3_s4_ctr", "full"),   # falso infactible
         ("instancias_escala", "rand_d4_w16_L3_s4_ctr", "full"),   # falso óptimo −1,96 (real −2,5109)
         ("instancias_escala", "styb_d4_w16_L2_ctr", "red"),       # terminó sin salida
         ("instancias_escala", "rand_d4_w16_L3_s4_ctr", "red"),    # control: mismo problema, otra formulación
         ("instancias_escala", "rand_d6_w8_L3_s4_ctr", "red"),     # control: falso óptimo de SCIP
         ("instancias_escala", "rand_d6_w8_L3_s4_ctr", "full"),
         ("instancias", "rand_L4_s4_r2_ctr", "red")]               # control: mal condicionado

BASE = ["allowable_gap 1e-9", "allowable_fraction_gap 1e-9", "display_stats yes"]
REGISTRO = ["boundtightening_print_level 1", "problem_print_level 1"]   # registro detallado (E1)
VARIANTES = {   # E2: una componente por vez; Couenne usa feas_tolerance 1e-5 por defecto
    "defecto": [],
    "feastol_1e-6": ["feas_tolerance 1e-6"],
    "feastol_1e-7": ["feas_tolerance 1e-7"],
    "feastol_1e-9": ["feas_tolerance 1e-9"],
    "sin_fbbt": ["feasibility_bt no"],
    "sin_obbt": ["optimality_bt no"],
    "sin_abt": ["aggressive_fbbt no"],
    "sin_rcbt": ["redcost_bt no"],
    "sin_branch_fbbt": ["branch_fbbt no"],
    "sin_heur_local": ["local_optimization_heuristic no"],
}
EXPR = {  # E3: tres escrituras equivalentes de tanh(a) (Couenne no tiene tanh)
    "f1": "1 - 2/(exp(2a)+1)",     # la usada hasta ahora
    "f2": "2/(1+exp(-2a)) - 1",
    "f3": "(exp(2a)-1)/(exp(2a)+1)",
}


def etapa(nombre):
    """Lista de corridas: dicts con dir, inst, form, expr, perm, semilla, variante, tlim, rep."""
    T = []
    c = lambda d, i, f, **k: T.append(dict(dict(dir=d, inst=i, form=f, expr="f1", perm=0, semilla=0,
                                                 variante="defecto", tlim=120, rep=0, registro=False), **k))
    if nombre == "E1":
        for d, i, f in CASOS:
            for rep in (0, 1):
                c(d, i, f, rep=rep, registro=True)
    elif nombre == "E2":
        for d, i, f in CASOS[:5]:
            for v in VARIANTES:
                if v != "defecto":
                    c(d, i, f, variante=v)
    elif nombre == "E3":
        for d, i, f in CASOS:
            for e in ("f2", "f3"):
                c(d, i, f, expr=e)
    elif nombre == "E4":
        piloto = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(AQUI, "instancias", "*_ctr.npz")))
        for i in piloto:
            for f in ("red", "full"):
                for k in (1, 2, 3):
                    c("instancias", i, f, semilla=k, tlim=30)
                    c("instancias", i, f, perm=k, tlim=30)
        for d, i, f in CASOS[:5]:
            for k in (1, 2, 3):
                c(d, i, f, semilla=k)
                c(d, i, f, perm=k)
    elif nombre == "E5":
        for d, tl in (("instancias", 30), ("instancias_escala", 60)):
            for p in sorted(glob.glob(os.path.join(AQUI, d, "*_ctr.npz"))):
                for f in ("red", "full"):
                    c(d, os.path.basename(p)[:-4], f, variante="feastol_1e-6", tlim=tl)
    else:
        sys.exit(f"etapa desconocida: {nombre}")
    return T


def clave(t):
    return (f"{t['inst']}__{t['form']}__{t['expr']}__p{t['perm']}__s{t['semilla']}__{t['variante']}"
            f"__t{int(t['tlim'])}__r{t['rep']}" + ("__log" if t["registro"] else ""))


def cargar(t):
    D = np.load(os.path.join(AQUI, t["dir"], t["inst"] + ".npz"))
    L = int(D["L"])
    return D, L, [D[f"W{k}"] for k in range(L + 1)], [D[f"b{k}"] for k in range(L + 1)]


def modelo(t):
    """Modelo Pyomo. perm>0 reordena entradas y neuronas de cada capa (modelo equivalente)."""
    import pyomo.environ as pyo
    D, L, Ws, Bs = cargar(t)
    d = Ws[0].shape[0]; tipo = str(D["tipo"]); q = float(D["q"])
    rng = np.random.default_rng(t["perm"])
    ordx = rng.permutation(d) if t["perm"] else np.arange(d)
    ords = [rng.permutation(W.shape[1]) if t["perm"] else np.arange(W.shape[1]) for W in Ws[:L]]
    m = pyo.ConcreteModel()
    m.x = pyo.Var(range(d), bounds=(-1, 1))
    if t["form"] == "full":
        m.z = pyo.Var([(k, j) for k in range(L) for j in range(Ws[k].shape[1])], bounds=(-1, 1))
        m.def_z = pyo.ConstraintList()
    # las variables se crean en orden permutado; los índices conservan su significado
    h = {i: m.x[i] for i in ordx}
    for k in range(L):
        nh = {}
        for j in ords[k]:
            a = sum(float(Ws[k][i, j]) * h[i] for i in h) + float(Bs[k][j])
            e = {"f1": lambda a: 1 - 2 / (pyo.exp(2 * a) + 1), "f2": lambda a: 2 / (1 + pyo.exp(-2 * a)) - 1,
                 "f3": lambda a: (pyo.exp(2 * a) - 1) / (pyo.exp(2 * a) + 1)}[t["expr"]](a)
            if t["form"] == "full":
                m.def_z.add(m.z[k, j] == e); nh[j] = m.z[k, j]
            else:
                nh[j] = e
        h = nh
    out = sum(float(Ws[L][i, 0]) * h[i] for i in h) + float(Bs[L][0])
    if tipo == "min":
        m.obj = pyo.Objective(expr=out)
    else:
        m.c = pyo.Constraint(expr=out <= q); m.obj = pyo.Objective(expr=sum(m.x[i] for i in ordx))
    return m, d, tipo, q


def nn(D, L, Ws, Bs, x):
    h = np.array(x, float)
    for k in range(L):
        h = np.tanh(h @ Ws[k] + Bs[k])
    return float((h @ Ws[L] + Bs[L])[0])


def leer_sol(path, cols):
    """Lee un .sol de AMPL: mensaje, valores primales (en el orden de .col) y solve_result_num."""
    lin = open(path).read().splitlines()
    i = 0; msg = []
    while i < len(lin) and lin[i].strip() != "Options":
        msg.append(lin[i]); i += 1
    i += 1; nopt = int(lin[i]); i += 1
    opts = [int(lin[i + j]) for j in range(nopt)]; i += nopt
    if nopt > 2 and opts[2] == 3:
        i += 1                                  # vbtol
    ncon, ndual, nvar, nprim = (int(lin[i + j]) for j in range(4)); i += 4
    i += ndual
    prim = [float(lin[i + j]) for j in range(nprim)]; i += nprim
    srn = None
    for l in lin[i:]:
        if l.startswith("objno"):
            srn = int(l.split()[2])
    return " ".join(s.strip() for s in msg if s.strip()), dict(zip(cols, prim)), srn


def parsear_log(txt):
    import re
    r = {}
    for k, pat in [("lb", r"Lower bound:\s*(\S+)"), ("ub", r"Upper bound:\s*(\S+)"),
                   ("nodes", r"Branch-and-bound nodes:\s*(\d+)"), ("t_couenne", r"Total solve time:\s*([\d.eE+-]+)s")]:
        mm = re.findall(pat, txt)
        if mm:
            try:
                r[k] = float(mm[-1])
            except ValueError:
                r[k] = mm[-1]
    for k in ("FBBT", "OBBT", "ABT"):
        mm = re.search(rf"Performance of\s+{k}:.*?(\d+) runs.*?infeas:\s*(\d+)", txt)
        if mm:
            r[f"{k}_runs"] = int(mm.group(1)); r[f"{k}_infeas"] = int(mm.group(2))
    r["aux"] = int(re.search(r"Auxiliaries:\s*(\d+)", txt).group(1)) if re.search(r"Auxiliaries:\s*(\d+)", txt) else None
    r["infactible_en_log"] = bool(re.search(r"infeasib", txt, re.I) and re.search(r"Lower bound:\s*inf|problem infeasible|infeasible problem", txt, re.I))
    return r


def exe_couenne():
    e = os.environ.get("COUENNE") or shutil.which("couenne")
    if e is None:
        try:
            from amplpy import modules
            modules.load(); e = shutil.which("couenne")
        except Exception:
            pass
    if e is None:
        sys.exit("no encuentro 'couenne': instálalo (python -m amplpy.modules install coin) o define COUENNE=ruta")
    return e


def una(t, exe):
    k = clave(t)
    os.makedirs(LOGS, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="cou_")
    m, d, tipo, q = modelo(t)
    m.write(os.path.join(tmp, "m.nl"), io_options={"symbolic_solver_labels": True})
    cols = open(os.path.join(tmp, "m.col")).read().split()
    # Los nombres se usan solo aquí para leer el .sol. Se borran antes de llamar a Couenne: el lector de
    # nombres de Bonmin (BonColReader.cpp) guarda punteros a strings de un vector que se realoja, y en la
    # compilación de AMPL (con assert activo) aborta con SIGABRT en modelos de más de unas pocas variables.
    for f in ("m.col", "m.row"):
        os.remove(os.path.join(tmp, f))
    opt = [f"time_limit {t['tlim']}"] + BASE + VARIANTES[t["variante"]] + (REGISTRO if t["registro"] else [])
    if t["semilla"]:
        opt.append(f"random_generator_seed {t['semilla']}")
    open(os.path.join(tmp, "couenne.opt"), "w").write("\n".join(opt) + "\n")
    t0 = time.perf_counter()
    try:
        p = subprocess.run([exe, "m.nl", "-AMPL"], cwd=tmp, capture_output=True, text=True,
                           timeout=t["tlim"] + 120, errors="replace")
        txt, code = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr.strip() else ""), p.returncode
    except subprocess.TimeoutExpired as e:
        txt, code = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout_externo"
    wall = time.perf_counter() - t0
    with gzip.open(os.path.join(LOGS, k + ".log.gz"), "wt") as fh:
        fh.write("# couenne.opt\n" + "\n".join(opt) + "\n# ---\n" + txt)
    r = dict(t, clave=k, codigo=code, wall=wall, opciones=opt, couenne=VERSION)
    r.update(parsear_log(txt))
    sol = os.path.join(tmp, "m.sol")
    if os.path.exists(sol):
        try:
            msg, val, srn = leer_sol(sol, cols)
            r.update(msg=msg[:300], srn=srn)
            x = [val.get(f"x[{i}]") for i in range(d)]
            if None not in x:
                D, L, Ws, Bs = cargar(t)
                xc = np.clip(x, -1, 1)
                r["x"] = list(map(float, x))
                r["obj_en_x"] = float(np.sum(x)) if tipo == "ctr" else nn(D, L, Ws, Bs, x)
                r["viol"] = nn(D, L, Ws, Bs, xc) - q if tipo == "ctr" else None
                r["fuera_caja"] = float(max(0.0, np.max(np.abs(x)) - 1))
        except Exception as e:  # noqa: BLE001
            r["msg"] = f"error leyendo .sol: {e}"
    else:
        r["msg"] = "sin archivo .sol"
    # veredicto: 0-99 resuelto, 200-299 infactible, 300-399 no acotado, 400-499 límite, 500+ falla
    srn = r.get("srn")
    r["veredicto"] = ("caida" if code not in (0,) and srn is None else
                      "optimo" if srn is not None and srn < 100 else
                      "infactible" if srn is not None and 200 <= srn < 300 else
                      "limite" if srn is not None and 400 <= srn < 500 else
                      "falla" if srn is not None and srn >= 500 else f"otro({srn})")
    shutil.rmtree(tmp, ignore_errors=True)
    return r


VERSION = None


def correr(args):
    global VERSION
    exe = exe_couenne()
    p = subprocess.run([exe, "-v"], capture_output=True, text=True)
    VERSION = f"{exe} | " + ((p.stdout + p.stderr).strip().splitlines() or ["?"])[0]
    hechos = set()
    if os.path.exists(SAL):
        hechos = {json.loads(l)["clave"] for l in open(SAL)}
    T = [t for t in etapa(args.etapa) if clave(t) not in hechos]
    print(f"{len(T)} corridas pendientes de {args.etapa} (couenne = {exe})", file=sys.stderr)
    with ThreadPoolExecutor(args.jobs) as ex, open(SAL, "a") as fh:
        for n, r in enumerate(ex.map(lambda t: una(t, exe), T), 1):
            fh.write(json.dumps(r) + "\n"); fh.flush()
            print(f"[{n}/{len(T)}] {r['clave']}: {r['veredicto']} obj_en_x={r.get('obj_en_x')} "
                  f"viol={r.get('viol')} {r['wall']:.1f}s", file=sys.stderr)


def version(args):
    exe = exe_couenne()
    p = subprocess.run([exe, "-v"], capture_output=True, text=True)
    print("ejecutable:", exe); print((p.stdout + p.stderr).strip().splitlines()[0])
    # prueba que cada opción sea aceptada (una opción desconocida hace abortar a Couenne)
    # instancia de escala: las del piloto son muy chicas para detectar algunos problemas de lectura
    t = dict(dir="instancias_escala", inst="rand_d6_w16_L3_s4_ctr", form="full", expr="f1", perm=0, semilla=0,
             variante="defecto", tlim=10, rep=0, registro=False)
    todas = sorted({o for v in VARIANTES.values() for o in v} | set(REGISTRO) | {"random_generator_seed 1"})
    malas = []
    for o in todas:
        tmp = tempfile.mkdtemp(prefix="cou_v_")
        m, *_ = modelo(t); m.write(os.path.join(tmp, "m.nl"))
        open(os.path.join(tmp, "couenne.opt"), "w").write("time_limit 10\n" + o + "\n")
        p = subprocess.run([exe, "m.nl", "-AMPL"], cwd=tmp, capture_output=True, text=True, timeout=60)
        ok = p.returncode == 0 and os.path.exists(os.path.join(tmp, "m.sol"))
        print(f"  {'ok ' if ok else 'MAL'} {o}")
        if not ok:
            malas.append(o)
        shutil.rmtree(tmp, ignore_errors=True)
    print("todas las opciones aceptadas" if not malas else f"opciones rechazadas: {malas}")


def resumen(args):
    R = [json.loads(l) for l in open(SAL)]
    ref = {}
    for f in ("corridas.jsonl", "corridas_escala.jsonl"):
        for l in open(os.path.join(AQUI, "resultados", f)):
            r = json.loads(l)
            if r["solver"] == "ibex":
                ref[r["instancia"]] = r
    print(f"{'clave':78s} {'veredicto':10s} {'obj_en_x':>11s} {'ub_Ibex':>10s} {'viol':>9s} {'lb':>11s} {'aux':>4s} {'t':>6s}")
    for r in R:
        ub = ref.get(r["inst"], {}).get("obj")
        alerta = ""
        if r["veredicto"] == "infactible" and ub is not None:
            alerta = "  <- FALSO INFACTIBLE (hay punto factible verificado)"
        elif r["veredicto"] == "optimo" and ub is not None and r.get("obj_en_x") is not None and r["obj_en_x"] - ub > 1e-4:
            alerta = f"  <- FALSO ÓPTIMO (+{r['obj_en_x'] - ub:.3g})"
        elif r["veredicto"] == "optimo" and r.get("viol") is not None and r["viol"] > 1e-6:
            lbI = ref.get(r["inst"], {}).get("dual")
            imp = f", {lbI - r['obj_en_x']:.3g} bajo la cota de Ibex" if lbI is not None and lbI - r["obj_en_x"] > 1e-6 else ""
            alerta = f"  <- ÓPTIMO CON PUNTO INFACTIBLE (viol {r['viol']:.2g}{imp})"
        elif r["veredicto"] in ("caida", "falla"):
            alerta = f"  <- {r['veredicto'].upper()} (código {r['codigo']})"
        f = lambda v, w, p: f"{v:{w}.{p}g}" if isinstance(v, (int, float)) else f"{str(v):>{w}s}"
        print(f"{r['clave']:78s} {r['veredicto']:10s} {f(r.get('obj_en_x'), 11, 7)} {f(ub, 10, 7)} "
              f"{f(r.get('viol'), 9, 2)} {f(r.get('lb'), 11, 7)} {f(r.get('aux'), 4, 4)} {r['wall']:6.1f}{alerta}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["version", "plan", "correr", "resumen"])
    ap.add_argument("--etapa", default="E1"); ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--salida", default=SAL, help="jsonl de resultados (los registros van a <salida>_logs/)")
    a = ap.parse_args()
    SAL = a.salida; LOGS = SAL[:-6] + "_logs" if SAL.endswith(".jsonl") else SAL + "_logs"
    if a.accion == "plan":
        T = etapa(a.etapa); [print(clave(t)) for t in T]; print(f"{len(T)} corridas, ≤ {sum(t['tlim'] for t in T) / 3600:.1f} h de CPU", file=sys.stderr)
    else:
        {"version": version, "correr": correr, "resumen": resumen}[a.accion](a)
