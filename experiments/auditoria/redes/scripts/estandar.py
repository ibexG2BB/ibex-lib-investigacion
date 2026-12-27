#!/usr/bin/env python3
"""Estándar de formulación y protocolo común para comparar resolvedores (v1).

Idea: todos los resolvedores reciben EXACTAMENTE los mismos bytes (un archivo AMPL .nl por modelo,
generado una vez y versionado con su sha256), con el mismo protocolo de opciones, y se juzgan con la
misma lectura (.sol → veredicto uniforme) y la misma verificación independiente del punto devuelto.

Modelos (estandar/modelos/<conjunto>/<inst>__<form>__<expr>.nl.gz, nombres en .nombres):
  form  red   espacio reducido como DAG: cada neurona es una expresión compartida (variable definida
              del .nl), no un árbol que la repite en cada uso
        full  espacio completo: variable z∈[-1,1] e igualdad z = tanh(a) por neurona
        arbol espacio reducido sin variables definidas: cada neurona se escribe en línea en cada uso
              (mismo modelo que red; existe porque Couenne 0.5.8 lee mal las variables definidas
              anidadas, ver resultados/couenne_nl_dag.txt). MAiNGO lo arma igual que red.
  expr  f1 = 1 - 2/(exp(2a)+1),  f2 = 2/(1+exp(-2a)) - 1,  f3 = (exp(2a)-1)/(exp(2a)+1)
        (no hay tanh nativa común: SCIP no la acepta en .nl y Couenne la reescribe con exp)
Protocolo: límite T, 1 hilo, brecha abs. y rel. 1e-9, tolerancia de factibilidad 1e-6 fijada
explícitamente (Couenne usa 1e-5 por defecto), semilla k cuando el resolvedor la tiene.
Veredicto: códigos solve_result_num de AMPL (0–99 óptimo, 200–299 infactible, 400–499 límite,
500+ falla; sin .sol y código ≠ 0 = caída); SCIP vía pyscipopt se traduce a los mismos nombres.

Uso (desde experiments/auditoria/redes):
  python scripts/estandar.py generar                       # una vez (ya versionado en el repo)
  python scripts/estandar.py comprobar                     # sha256 de los modelos vs manifiesto
  python scripts/estandar.py verificar --solver baron      # versión y opciones aceptadas
  python scripts/estandar.py correr --solver baron --conjunto piloto [--tipo ctr] [--expr f1,f2,f3]
                                    [--form red,full,arbol] [--tlim 30] [--semilla 0] [--jobs 2]
  python scripts/estandar.py analizar                      # tabla común de todos los resolvedores
Resolvedores: scip (pyscipopt), maingo (maingopy; no lee .nl: el mismo modelo se arma desde el .npz), couenne, baron, gurobi, scip-ampl (drivers AMPL; ejecutable en el
PATH, en amplpy, o en la variable COUENNE/BARON/GUROBI/SCIP).
"""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
from referencia import referencia
import argparse, csv, glob, gzip, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EST = os.path.join(AQUI, "estandar")
MAN = os.path.join(EST, "manifiesto.csv")
CONJ = {"piloto": "instancias", "escala": "instancias_escala"}
EXPRS = ("f1", "f2", "f3")
FEASTOL, GAP = 1e-6, 1e-9


# ---------------------------------------------------------------- modelos
FORMS = ("red", "full", "arbol")


def construir(D, form, expr):
    import pyomo.environ as pyo
    L = int(D["L"]); W = [D[f"W{k}"] for k in range(L + 1)]; B = [D[f"b{k}"] for k in range(L + 1)]
    tipo = str(D["tipo"]); q = float(D["q"]); d = W[0].shape[0]
    T = {"f1": lambda a: 1 - 2 / (pyo.exp(2 * a) + 1), "f2": lambda a: 2 / (1 + pyo.exp(-2 * a)) - 1,
         "f3": lambda a: (pyo.exp(2 * a) - 1) / (pyo.exp(2 * a) + 1)}[expr]
    m = pyo.ConcreteModel()
    m.x = pyo.Var(range(d), bounds=(-1, 1))
    idx = [(k, j) for k in range(L) for j in range(W[k].shape[1])]
    if form == "full":
        m.z = pyo.Var(idx, bounds=(-1, 1)); m.def_z = pyo.Constraint(idx)
    elif form == "red":
        m.h = pyo.Expression(idx)                     # expresiones compartidas (DAG)
    h = [m.x[i] for i in range(d)]
    for k in range(L):
        nh = []
        for j in range(W[k].shape[1]):
            a = sum(float(W[k][i, j]) * h[i] for i in range(len(h))) + float(B[k][j])
            if form == "full":
                m.def_z[k, j] = m.z[k, j] == T(a); nh.append(m.z[k, j])
            elif form == "red":
                m.h[k, j] = T(a); nh.append(m.h[k, j])
            else:                                     # arbol: la expresión se repite en cada uso
                nh.append(T(a))
        h = nh
    out = sum(float(W[L][i, 0]) * h[i] for i in range(len(h))) + float(B[L][0])
    if tipo == "min":
        m.obj = pyo.Objective(expr=out)
    else:
        m.c = pyo.Constraint(expr=out <= q); m.obj = pyo.Objective(expr=sum(m.x[i] for i in range(d)))
    return m


def generar(a):
    filas = []
    for conj, dir_ in CONJ.items():
        os.makedirs(os.path.join(EST, "modelos", conj), exist_ok=True)
        for p in sorted(glob.glob(os.path.join(AQUI, dir_, "*.npz"))):
            inst = os.path.basename(p)[:-4]; D = np.load(p)
            for form in FORMS:
                for expr in EXPRS:
                    tmp = tempfile.mkdtemp()
                    construir(D, form, expr).write(os.path.join(tmp, "m.nl"), io_options={"symbolic_solver_labels": True})
                    b = open(os.path.join(tmp, "m.nl"), "rb").read()
                    base = os.path.join(EST, "modelos", conj, f"{inst}__{form}__{expr}")
                    with gzip.GzipFile(base + ".nl.gz", "wb", mtime=0) as fh:   # mtime=0: gzip reproducible
                        fh.write(b)
                    shutil.copy(os.path.join(tmp, "m.col"), base + ".nombres")
                    nv, nc = (int(v) for v in b.decode().splitlines()[1].split()[:2])
                    filas.append(dict(conjunto=conj, instancia=inst, tipo=str(D["tipo"]), form=form, expr=expr,
                                      sha256=hashlib.sha256(b).hexdigest(), bytes=len(b), nvars=nv, ncons=nc))
                    shutil.rmtree(tmp)
    with open(MAN, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    print(f"{len(filas)} modelos en {EST}/modelos; manifiesto {MAN}")


def manifiesto():
    return list(csv.DictReader(open(MAN)))


def comprobar(a):
    malos = 0
    for f in manifiesto():
        b = gzip.open(os.path.join(EST, "modelos", f["conjunto"], f"{f['instancia']}__{f['form']}__{f['expr']}.nl.gz")).read()
        if hashlib.sha256(b).hexdigest() != f["sha256"]:
            malos += 1; print("DISTINTO:", f["instancia"], f["form"], f["expr"])
    print(f"{len(manifiesto())} modelos, {malos} con sha256 distinto")


# ---------------------------------------------------------------- resolvedores
def exe(solver):
    nombre = {"scip-ampl": "scip"}.get(solver, solver)
    e = os.environ.get(nombre.upper()) or shutil.which(nombre)
    if e is None:
        try:
            from amplpy import modules
            modules.load(); e = shutil.which(nombre)
        except Exception:
            pass
    return e


def opciones(solver, tlim, semilla):
    """Protocolo común traducido a cada resolvedor. Devuelve (variables de entorno, archivos)."""
    if solver == "couenne":
        o = [f"time_limit {tlim}", f"allowable_gap {GAP}", f"allowable_fraction_gap {GAP}", f"feas_tolerance {FEASTOL}",
             "display_stats yes"] + ([f"random_generator_seed {semilla}"] if semilla else [])
        return {}, {"couenne.opt": "\n".join(o) + "\n"}
    if solver == "baron":   # BARON no tiene semilla: las semillas se reemplazan por permutaciones (pendiente)
        return {"baron_options": f"maxtime={tlim} epsa={GAP} epsr={GAP} absconfeastol={FEASTOL} threads=1"}, {}
    if solver == "gurobi":
        o = (f"lim:time={tlim} mip:gap={GAP} mip:gapabs={GAP} alg:feastol={FEASTOL} threads=1 "
             f"alg:optimalitytarget=0 pre:funcnonlinear=1" + (f" seed={semilla}" if semilla else ""))
        return {"gurobi_options": o}, {}
    if solver == "scip-ampl":
        return {"scip_options": f"lim:time={tlim} lim:gap={GAP} lim:absgap={GAP}"}, {}
    raise ValueError(solver)


MAINGO_HIJO = r'''
import json, sys, numpy as np, maingopy as mg
npz, form, expr, tlim = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
D = np.load(npz); L = int(D["L"]); W = [D[f"W{k}"] for k in range(L + 1)]; B = [D[f"b{k}"] for k in range(L + 1)]
tipo = str(D["tipo"]); q = float(D["q"]); d = W[0].shape[0]
T = {"f1": lambda a: 1 - 2 / (mg.exp(2 * a) + 1), "f2": lambda a: 2 / (1 + mg.exp(-2 * a)) - 1,
     "f3": lambda a: (mg.exp(2 * a) - 1) / (mg.exp(2 * a) + 1)}[expr]
class P(mg.MAiNGOmodel):
    def __init__(s):
        super().__init__()
    def get_variables(s):
        v = [mg.OptimizationVariable(mg.Bounds(-1, 1), f"x[{i}]") for i in range(d)]
        if form == "full":
            v += [mg.OptimizationVariable(mg.Bounds(-1, 1), f"z[{k},{j}]") for k in range(L) for j in range(W[k].shape[1])]
        return v
    def evaluate(s, v):
        r = mg.EvaluationContainer(); eq = []; h = list(v[:d]); pos = d
        for k in range(L):
            nh = []
            for j in range(W[k].shape[1]):
                a = float(B[k][j])
                for i in range(len(h)):
                    a = a + float(W[k][i, j]) * h[i]
                if form == "full":
                    z = v[pos]; pos += 1; eq.append(z - T(a)); nh.append(z)
                else:
                    nh.append(T(a))   # la misma expresión se reutiliza aguas abajo (DAG)
            h = nh
        out = float(B[L][0])
        for i in range(len(h)):
            out = out + float(W[L][i, 0]) * h[i]
        if tipo == "min":
            r.objective = out
        else:
            o = v[0]
            for i in range(1, d):
                o = o + v[i]
            r.objective = o; r.ineq = [out - q]
        if eq:
            r.eq = eq
        return r
modelo = P(); m = mg.MAiNGO(modelo)   # mantener la referencia: si no, Python libera el modelo
for k, val in [("outstreamVerbosity", 0), ("writeLog", 0), ("epsilonA", %g), ("epsilonR", %g), ("maxTime", tlim),
               ("deltaIneq", %g), ("deltaEq", %g)]:
    m.set_option(k, val)
st = str(m.solve()); r = dict(status=st)
try:
    r["obj"] = m.get_objective_value(); r["vals"] = dict(zip([f"x[{i}]" for i in range(d)], list(m.get_solution_point())[:d]))
except Exception:
    pass
for k, f in (("dual", "get_final_LBD"), ("nodes", "get_iterations"), ("t", "get_cpu_solution_time")):
    try:
        r[k] = getattr(m, f)()
    except Exception:
        pass
try:
    import importlib.metadata as im; r["version"] = "MAiNGO " + im.version("maingopy")
except Exception:
    r["version"] = "MAiNGO ?"
print("@@" + json.dumps(r))
''' % (GAP, GAP, FEASTOL, FEASTOL)


SCIP_HIJO = r'''
import json, sys, pyscipopt
nl, tlim, sem = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
m = pyscipopt.Model()
m.setParam("limits/time", tlim); m.setParam("limits/gap", %g); m.setParam("limits/absgap", %g)
m.setParam("numerics/feastol", %g); m.setParam("parallel/maxnthreads", 1)
if sem: m.setParam("randomization/randomseedshift", sem)
m.readProblem(nl); m.optimize()
r = dict(status=m.getStatus(), dual=m.getDualbound(), nodes=m.getNNodes(), t=m.getSolvingTime(), version=str(m.version()))
if m.getNSols():
    r["obj"] = m.getObjVal(); r["vals"] = {v.name: m.getVal(v) for v in m.getVars()}
print("@@" + json.dumps(r))
''' % (GAP, GAP, FEASTOL)


def leer_sol(path, cols):
    lin = open(path).read().splitlines(); i = 0; msg = []
    while i < len(lin) and lin[i].strip() != "Options":
        msg.append(lin[i]); i += 1
    i += 1; nopt = int(lin[i]); i += 1
    opts = [int(lin[i + j]) for j in range(nopt)]; i += nopt
    if nopt > 2 and opts[2] == 3:
        i += 1
    ncon, ndual, nvar, nprim = (int(lin[i + j]) for j in range(4)); i += 4 + ndual
    prim = [float(lin[i + j]) for j in range(nprim)]; i += nprim
    srn = next((int(l.split()[2]) for l in lin[i:] if l.startswith("objno")), None)
    return " ".join(s.strip() for s in msg if s.strip()), dict(zip(cols, prim)), srn


def nn(D, x):
    L = int(D["L"]); h = np.array(x, float)
    for k in range(L):
        h = np.tanh(h @ D[f"W{k}"] + D[f"b{k}"])
    return float((h @ D[f"W{L}"] + D[f"b{L}"])[0])


def una(f, solver, e, tlim, semilla, logs):
    conj, inst, form, expr = f["conjunto"], f["instancia"], f["form"], f["expr"]
    base = os.path.join(EST, "modelos", conj, f"{inst}__{form}__{expr}")
    clave = f"{solver}__{inst}__{form}__{expr}__s{semilla}__t{int(tlim)}"
    tmp = tempfile.mkdtemp(prefix="est_")
    b = gzip.open(base + ".nl.gz").read()
    open(os.path.join(tmp, "m.nl"), "wb").write(b)
    cols = open(base + ".nombres").read().split()
    r = dict(clave=clave, solver=solver, conjunto=conj, instancia=inst, tipo=f["tipo"], form=form, expr=expr,
             semilla=semilla, tlim=tlim, sha256=hashlib.sha256(b).hexdigest(), sha256_ok=hashlib.sha256(b).hexdigest() == f["sha256"])
    t0 = time.perf_counter(); vals = {}
    if solver == "maingo":   # no lee .nl: mismo modelo y protocolo, construido desde el .npz (fuera de los bytes comunes)
        open(os.path.join(tmp, "hijo.py"), "w").write(MAINGO_HIJO)
        npz = os.path.join(AQUI, CONJ[conj], inst + ".npz")
        try:
            p = subprocess.run([sys.executable, "hijo.py", npz, form, expr, str(tlim)], cwd=tmp, capture_output=True,
                               text=True, timeout=tlim + 120, errors="replace")
            txt, code = p.stdout + "\n--- stderr ---\n" + p.stderr, p.returncode
        except subprocess.TimeoutExpired:
            txt, code = "", "timeout_externo"
        j = next((json.loads(l[2:]) for l in txt.splitlines() if l.startswith("@@")), None)
        r["lectura"] = "api (npz)"
        if j:
            vals = j.pop("vals", {}); r.update(j)
            st = j["status"]
            r["veredicto"] = ("optimo" if "GLOBALLY_OPTIMAL" in st else "infactible" if "INFEASIBLE" in st
                              else "limite" if ("FEASIBLE_POINT" in st or "NO_FEASIBLE_POINT_FOUND" in st) else st)
            r["obj_declarado"] = j.get("obj"); r["dual_declarado"] = j.get("dual")
        else:
            r["veredicto"] = "caida"
    elif solver == "scip":
        shutil.copy(base + ".nombres", os.path.join(tmp, "m.col"))   # SCIP lee los nombres (sin el error de Bonmin)
        open(os.path.join(tmp, "hijo.py"), "w").write(SCIP_HIJO)
        try:
            p = subprocess.run([sys.executable, "hijo.py", "m.nl", str(tlim), str(semilla)], cwd=tmp, capture_output=True,
                               text=True, timeout=tlim + 120, errors="replace")
            txt, code = p.stdout + "\n--- stderr ---\n" + p.stderr, p.returncode
        except subprocess.TimeoutExpired:
            txt, code = "", "timeout_externo"
        j = next((json.loads(l[2:]) for l in txt.splitlines() if l.startswith("@@")), None)
        if j:
            vals = j.pop("vals", {}); r.update(j); r["version"] = "SCIP " + j.get("version", "?")
            r["veredicto"] = {"optimal": "optimo", "infeasible": "infactible", "timelimit": "limite"}.get(j["status"], j["status"])
            r["obj_declarado"] = j.get("obj"); r["dual_declarado"] = j.get("dual")
        else:
            r["veredicto"] = "caida"
    else:
        env_o, archivos = opciones(solver, tlim, semilla)
        for nom, cont in archivos.items():
            open(os.path.join(tmp, nom), "w").write(cont)
        env = dict(os.environ, **env_o)
        try:
            p = subprocess.run([e, "m.nl", "-AMPL"], cwd=tmp, capture_output=True, text=True, env=env,
                               timeout=tlim + 120, errors="replace")
            txt, code = p.stdout + ("\n--- stderr ---\n" + p.stderr if p.stderr.strip() else ""), p.returncode
        except subprocess.TimeoutExpired:
            txt, code = "", "timeout_externo"
        r["opciones"] = env_o or archivos
        sol = os.path.join(tmp, "m.sol")
        if os.path.exists(sol):
            msg, vals, srn = leer_sol(sol, cols)
            r.update(msg=msg[:300], srn=srn)
            r["veredicto"] = ("optimo" if srn is not None and srn < 100 else "optimo_dudoso" if srn is not None and srn < 200
                              else "infactible" if srn is not None and srn < 300 else "no_acotado" if srn is not None and srn < 400
                              else "limite" if srn is not None and srn < 500 else "falla" if srn is not None else "sin_codigo")
            mo = re.findall(r"objective\s*[=:]?\s*([-+]?\d[\d.]*(?:[eE][-+]?\d+)?)", msg, re.I)
            if mo:
                r["obj_declarado"] = float(mo[-1])
            for k, pat in (("dual_declarado", r"Lower bound:\s*(\S+)"), ("obj_declarado", r"Upper bound:\s*(\S+)")):
                mm = re.findall(pat, txt)
                if mm and k not in r:
                    try:
                        r[k] = float(mm[-1])
                    except ValueError:
                        pass
        else:
            r["veredicto"] = "caida"; r["msg"] = "sin .sol"
    r["codigo"] = code; r["wall"] = time.perf_counter() - t0
    # avisos de opciones no reconocidas (algunos drivers las ignoran sin abortar)
    # (solo drivers AMPL: en pyscipopt/maingopy un parámetro desconocido lanza una excepción)
    patron = (r"(unknown|invalid|unrecogni[sz]ed|not recogni[sz]ed|unsupported)\s+(option|keyword|parameter|name)"
              r"|ignor(ed|ing)\s+(option|keyword|parameter)|option\b.*\b(unknown|invalid|ignored|not recogni)")
    r["avisos"] = [] if solver in ("scip", "maingo") else \
        [l.strip()[:150] for l in txt.splitlines() if re.search(patron, l, re.I)][:5]
    D = np.load(os.path.join(AQUI, CONJ[conj], inst + ".npz")); d = D["W0"].shape[0]
    x = [vals.get(f"x[{i}]") for i in range(d)]
    if None not in x:
        x = np.array(x, float); xc = np.clip(x, -1, 1)
        r["x"] = x.tolist(); r["fuera_caja"] = float(max(0.0, np.max(np.abs(x)) - 1))
        r["obj_en_x"] = float(np.sum(x)) if f["tipo"] == "ctr" else nn(D, x)
        r["viol"] = nn(D, xc) - float(D["q"]) if f["tipo"] == "ctr" else None
    os.makedirs(logs, exist_ok=True)
    with gzip.open(os.path.join(logs, clave + ".log.gz"), "wt") as fh:
        fh.write(json.dumps(r.get("opciones", {})) + "\n# ---\n" + txt)
    shutil.rmtree(tmp, ignore_errors=True)
    return r


def filtrar(a):
    F = manifiesto()
    sel = lambda campo, val: val is None or campo in val.split(",")
    return [f for f in F if sel(f["conjunto"], a.conjunto) and sel(f["tipo"], a.tipo) and sel(f["form"], a.form)
            and sel(f["expr"], a.expr) and (a.filtro is None or a.filtro in f["instancia"])]


def salida(etiqueta):
    # AUD_SALIDA: otra carpeta de resultados (p. ej. para no escribir en el repositorio mientras corre)
    base = os.environ.get("AUD_SALIDA") or os.path.join(AQUI, "resultados")
    return os.path.join(base, f"estandar_{etiqueta}.jsonl"), os.path.join(base, "estandar_logs", etiqueta)


def correr(a):
    e = None if a.solver in ("scip", "maingo") else exe(a.solver)
    if a.solver not in ("scip", "maingo") and e is None:
        sys.exit(f"no encuentro el ejecutable de {a.solver}")
    etq = a.etiqueta or a.solver
    sal, logs = salida(etq)
    hechos = {json.loads(l)["clave"] for l in open(sal)} if os.path.exists(sal) else set()
    T = []
    for f in filtrar(a):
        tl = a.tlim or (30 if f["conjunto"] == "piloto" else 60)
        if f"{a.solver}__{f['instancia']}__{f['form']}__{f['expr']}__s{a.semilla}__t{int(tl)}" not in hechos:
            T.append((f, tl))
    print(f"{len(T)} corridas pendientes ({a.solver}, ejecutable {e or 'pyscipopt'})", file=sys.stderr)
    with ThreadPoolExecutor(a.jobs) as ex, open(sal, "a") as fh:
        for n, r in enumerate(ex.map(lambda t: una(t[0], a.solver, e, t[1], a.semilla, logs), T), 1):
            r["etiqueta"] = etq
            fh.write(json.dumps(r) + "\n"); fh.flush()
            print(f"[{n}/{len(T)}] {r['clave']}: {r['veredicto']} obj_en_x={r.get('obj_en_x')} viol={r.get('viol')} "
                  f"{r['wall']:.1f}s", file=sys.stderr)


def verificar(a):
    """Versión, opciones aceptadas y lectura correcta en un modelo chico y uno de escala."""
    e = None if a.solver in ("scip", "maingo") else exe(a.solver)
    print("ejecutable:", e or ("pyscipopt" if a.solver == "scip" else "maingopy"))
    if e:
        p = subprocess.run([e, "-v"], capture_output=True, text=True, timeout=60)
        print("versión:", ((p.stdout + p.stderr).strip().splitlines() or ["?"])[0])
    if a.solver not in ("scip", "maingo"):
        print("opciones:", opciones(a.solver, 10, 1))
    M = {(f["instancia"], f["form"], f["expr"]): f for f in manifiesto()}
    ok = True
    for key in [("rand_L2_s2_r1_ctr", "red", "f1"), ("rand_d6_w16_L3_s4_ctr", "full", "f1"), ("rand_d6_w16_L3_s4_ctr", "red", "f2")]:
        for sem in (0, 1):
            r = una(M[key], a.solver, e, 10, sem, os.path.join(tempfile.mkdtemp(), "logs"))
            bien = r["veredicto"] not in ("caida", "falla", "sin_codigo") and "x" in r and r["sha256_ok"]
            ok &= bien
            bien &= not r["avisos"]
            ok &= bien
            print(f"  {'ok ' if bien else 'MAL'} {key} semilla={sem}: {r['veredicto']} codigo={r['codigo']} "
                  f"msg={r.get('msg', r.get('status', ''))[:90]!r} obj_en_x={r.get('obj_en_x')}"
                  + (f"\n      avisos: {r['avisos']}" if r["avisos"] else ""))
    print("todo bien" if ok else "hay problemas: revisar opciones (una opción desconocida suele abortar o ignorarse con aviso)")


# ---------------------------------------------------------------- análisis
def analizar(a):
    ref = referencia()
    R = []
    for p in sorted(glob.glob(os.path.join(AQUI, "resultados", "estandar_*.jsonl"))):
        R += [json.loads(l) for l in open(p)]
    filas = []
    for r in R:
        r.setdefault("etiqueta", r["solver"])
    grupos = sorted({(r["etiqueta"], r["conjunto"], r["form"], r["expr"]) for r in R})
    for g in grupos:
        G = [r for r in R if (r["etiqueta"], r["conjunto"], r["form"], r["expr"]) == g]
        c = lambda v: sum(r["veredicto"] == v for r in G)
        fi = fo = 0; vmax = 0.0; casos = []
        for r in G:
            ub = ref.get(r["instancia"], {}).get("obj")
            if r["veredicto"] == "infactible" and ub is not None:
                fi += 1; casos.append(f"FI {r['instancia']}")
            if r["veredicto"] == "optimo" and ub is not None:
                v = r.get("obj_declarado", r.get("obj_en_x"))
                if v is not None and v - ub > 1e-4:
                    fo += 1; casos.append(f"FO {r['instancia']} ({v - ub:+.3g})")
                if r.get("viol") is not None:
                    vmax = max(vmax, r["viol"])
        filas.append(dict(solver=g[0], conjunto=g[1], form=g[2], expr=g[3], n=len(G), optimo=c("optimo"), limite=c("limite"),
                          infactible=c("infactible"), caida=c("caida") + c("falla"), falso_infactible=fi, falso_optimo=fo,
                          viol_max_sobre_tol=vmax / FEASTOL, t_med=float(np.median([r["wall"] for r in G])), casos="; ".join(casos)))
    with open(os.path.join(AQUI, "resultados", "estandar_resumen.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    print(f"{'resolvedor':16s} {'conj':6s} {'form':4s} {'expr':4s} {'n':>4s} {'ópt':>4s} {'lím':>4s} {'inf':>4s} {'caída':>5s} "
          f"{'F.inf':>5s} {'F.ópt':>5s} {'viol/δ':>7s} {'t med':>6s}")
    for f in filas:
        print(f"{f['solver']:16s} {f['conjunto']:6s} {f['form']:4s} {f['expr']:4s} {f['n']:4d} {f['optimo']:4d} {f['limite']:4d} "
              f"{f['infactible']:4d} {f['caida']:5d} {f['falso_infactible']:5d} {f['falso_optimo']:5d} "
              f"{f['viol_max_sobre_tol']:7.1f} {f['t_med']:6.1f}" + (f"   {f['casos']}" if f["casos"] else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["generar", "comprobar", "verificar", "correr", "analizar"])
    ap.add_argument("--solver", choices=["scip", "maingo", "couenne", "baron", "gurobi", "scip-ampl"])
    ap.add_argument("--conjunto"); ap.add_argument("--tipo"); ap.add_argument("--form"); ap.add_argument("--expr")
    ap.add_argument("--filtro"); ap.add_argument("--tlim", type=float); ap.add_argument("--semilla", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--etiqueta", help="nombre del archivo de resultados (por defecto el del resolvedor), p. ej. couenne-servidor")
    a = ap.parse_args()
    {"generar": generar, "comprobar": comprobar, "verificar": verificar, "correr": correr, "analizar": analizar}[a.accion](a)
