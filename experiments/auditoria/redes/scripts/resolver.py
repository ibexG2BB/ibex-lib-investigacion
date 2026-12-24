#!/usr/bin/env python3
"""Resuelve una instancia .npz con un resolvedor y escribe una línea JSON.

    resolver.py inst.npz {scip,maingo,gurobi,baron,couenne,ampl-<solver>} {red,full} TLIM [--escribir ARCHIVO]

ampl-<solver> (p. ej. ampl-baron, ampl-couenne, ampl-gurobi, ampl-scip): usa el driver de AMPL
instalado con `python -m amplpy.modules install <solver>`, vía Pyomo y archivos .nl.

red : espacio reducido (la red como expresión anidada; sin variables auxiliares).
full: espacio completo (una variable z por neurona y una igualdad z = tanh(a)).
Tolerancias por defecto de cada resolvedor (factibilidad 1e-6); brechas de
optimalidad ajustadas a 1e-9 para que el error no se confunda con la brecha.
"""
import json, os, sys
import numpy as np

inst, solver, form, tlim = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
D = np.load(inst)
L = int(D["L"]); tipo = str(D["tipo"]); q = float(D["q"])
Ws = [D[f"W{k}"] for k in range(L + 1)]; Bs = [D[f"b{k}"] for k in range(L + 1)]
d = Ws[0].shape[0]
res = dict(solver=solver, form=form)
# AUD_FEASTOL: tolerancia de factibilidad (barrido); AUD_SEMILLA: semilla aleatoria (estabilidad). Solo scip/gurobi/maingo.
FEASTOL = float(os.environ["AUD_FEASTOL"]) if os.environ.get("AUD_FEASTOL") else None
SEMILLA = int(os.environ["AUD_SEMILLA"]) if os.environ.get("AUD_SEMILLA") else None
if FEASTOL is not None:
    res["feastol"] = FEASTOL
if SEMILLA is not None:
    res["semilla"] = SEMILLA

if solver == "scip":
    from pyscipopt import Model, exp
    m = Model(); m.hideOutput()
    m.setParam("limits/time", tlim); m.setParam("limits/gap", 1e-9); m.setParam("limits/absgap", 1e-9)
    if FEASTOL is not None:
        m.setParam("numerics/feastol", FEASTOL)
    if SEMILLA is not None:
        m.setParam("randomization/randomseedshift", SEMILLA)
    x = [m.addVar(f"x{i}", lb=-1, ub=1) for i in range(d)]
    h = x
    for k in range(L):
        nh = []
        for j in range(Ws[k].shape[1]):
            a = sum(float(Ws[k][i, j]) * h[i] for i in range(len(h))) + float(Bs[k][j])
            t = 1 - 2 / (exp(2 * a) + 1)                     # tanh(a)
            if form == "full":
                z = m.addVar(f"z{k}_{j}", lb=-1, ub=1); m.addCons(z == t); nh.append(z)
            else:
                nh.append(t)
        h = nh
    out = sum(float(Ws[L][i, 0]) * h[i] for i in range(len(h))) + float(Bs[L][0])
    if tipo == "min":
        tv = m.addVar("t", lb=-1e4, ub=1e4); m.addCons(out - tv <= 0); m.setObjective(tv)
    else:
        m.addCons(out <= q); m.setObjective(sum(x))
    m.optimize()
    res["status"] = m.getStatus()
    res["dual"] = m.getDualbound()
    if m.getNSols():
        res["obj"] = m.getObjVal(); res["x"] = [m.getVal(v) for v in x]
    res["nodes"] = m.getNNodes(); res["time"] = m.getSolvingTime()
elif solver == "gurobi":
    import gurobipy as gp
    from gurobipy import nlfunc
    TANH_EXP = os.environ.get("AUD_TANH") == "exp"
    if TANH_EXP:
        res["tanh"] = "exp"
    m = gp.Model(); m.Params.OutputFlag = 0; m.Params.TimeLimit = tlim; m.Params.Threads = 1
    m.Params.MIPGap = 1e-9; m.Params.MIPGapAbs = 1e-9
    if FEASTOL is not None:
        m.Params.FeasibilityTol = FEASTOL
    if SEMILLA is not None:
        m.Params.Seed = SEMILLA
    x = [m.addVar(lb=-1, ub=1, name=f"x{i}") for i in range(d)]
    h = x
    for k in range(L):
        nh = []
        for j in range(Ws[k].shape[1]):
            a = gp.quicksum(float(Ws[k][i, j]) * h[i] for i in range(len(h))) + float(Bs[k][j])
            # AUD_TANH=exp: misma forma 1 - 2/(exp(2a)+1) que se entrega a los solvers AMPL (control A2)
            t = 1 - 2 / (nlfunc.exp(2 * a) + 1) if TANH_EXP else nlfunc.tanh(a)
            if form == "full":
                z = m.addVar(lb=-1, ub=1, name=f"z{k}_{j}"); m.addGenConstrNL(z, t); nh.append(z)
            else:
                nh.append(t)
        h = nh
    out = sum(float(Ws[L][i, 0]) * h[i] for i in range(len(h))) + float(Bs[L][0])
    if form == "red":
        o = m.addVar(lb=-1e4, ub=1e4, name="out"); m.addGenConstrNL(o, out)
    else:
        o = m.addVar(lb=-1e4, ub=1e4, name="out"); m.addConstr(o == out)
    if tipo == "min":
        m.setObjective(o)
    else:
        m.addConstr(o <= q); m.setObjective(gp.quicksum(x))
    try:
        m.optimize()
    except gp.GurobiError as e:  # licencia restringida de pip: <= 2000 variables/restricciones
        print(json.dumps(dict(res, status="limite_licencia" if "size-limited" in str(e) else "error_gurobi")))
        sys.exit(0)
    res["status"] = {2: "optimal", 9: "timelimit", 3: "infeasible"}.get(m.Status, str(m.Status))
    try:
        res["dual"] = m.ObjBound
    except Exception:
        pass
    if m.SolCount:
        res["obj"] = m.ObjVal; res["x"] = [v.X for v in x]
    res["nodes"] = m.NodeCount; res["time"] = m.Runtime
elif solver in ("baron", "couenne") or solver.startswith("ampl-"):
    # Vía Pyomo; los ejecutables 'baron' y 'couenne' deben estar en el PATH.
    # tanh se escribe 1 - 2/(exp(2a)+1) (Couenne no tiene tanh; para BARON se usa la misma forma).
    import os, tempfile
    import pyomo.environ as pyo
    m = pyo.ConcreteModel()
    m.x = pyo.Var(range(d), bounds=(-1, 1))
    h = [m.x[i] for i in range(d)]
    nz = [Ws[k].shape[1] for k in range(L)]
    if form == "full":
        m.z = pyo.Var([(k, j) for k in range(L) for j in range(nz[k])], bounds=(-1, 1))
        m.def_z = pyo.ConstraintList()
    for k in range(L):
        nh = []
        for j in range(nz[k]):
            a = sum(float(Ws[k][i, j]) * h[i] for i in range(len(h))) + float(Bs[k][j])
            t = 1 - 2 / (pyo.exp(2 * a) + 1)
            if form == "full":
                m.def_z.add(m.z[k, j] == t); nh.append(m.z[k, j])
            else:
                nh.append(t)
        h = nh
    out = sum(float(Ws[L][i, 0]) * h[i] for i in range(len(h))) + float(Bs[L][0])
    if tipo == "min":
        m.obj = pyo.Objective(expr=out)
    else:
        m.c = pyo.Constraint(expr=out <= q); m.obj = pyo.Objective(expr=sum(m.x[i] for i in range(d)))
    if "--escribir" in sys.argv:  # solo escribe el modelo (prueba sin el solver)
        f = sys.argv[sys.argv.index("--escribir") + 1]
        m.write(f, format="bar" if solver == "baron" else "nl"); print(json.dumps(dict(res, status="escrito", archivo=f))); sys.exit(0)
    os.chdir(tempfile.mkdtemp(prefix=f"{solver}_"))
    if solver.startswith("ampl-"):
        nombre = solver[5:]
        try:
            from amplpy import modules
            modules.load()                      # agrega al PATH los solvers instalados con amplpy
        except Exception:
            pass
        if nombre == "couenne":
            with open("couenne.opt", "w") as fh:
                fh.write(f"time_limit {tlim}\nallowable_gap 1e-9\nallowable_fraction_gap 1e-9\n")
        OPC = {  # opciones de los drivers AMPL; tolerancias de factibilidad por defecto
            "baron": dict(maxtime=tlim, epsa=1e-9, epsr=1e-9),
            # optimalitytarget=0: óptimo global (por defecto -1 automático, puede dar un óptimo local);
            # funcnonlinear=1: funciones no lineales exactas (por defecto 0 automático, puede aproximar por tramos)
            "gurobi": {"lim:time": tlim, "mip:gap": 1e-9, "mip:gapabs": 1e-9, "threads": 1,
                       "alg:optimalitytarget": 0, "pre:funcnonlinear": 1},
            "scip": {"lim:time": tlim, "lim:gap": 1e-9, "lim:absgap": 1e-9},
            "couenne": {},
        }
        import shutil
        exe = shutil.which(nombre)
        if exe is None:
            print(json.dumps(dict(res, status="error_sin_ejecutable", msg=f"'{nombre}' no está en el PATH (python -m amplpy.modules install {nombre})")))
            sys.exit(0)
        opt = pyo.SolverFactory("asl", executable=exe)
        opt.options.solver = exe        # sin esto Pyomo falla con TypeError (options.solver = None)
        opt.options.update(OPC.get(nombre, {}))
        if os.environ.get("AUD_VERBOSE"):              # AUD_VERBOSE=1: muestra el registro del driver
            opt.options.update({"gurobi": {"tech:outlev": 1}, "baron": {"outlev": 1}}.get(nombre, {}))
    elif solver == "baron":
        opt = pyo.SolverFactory("baron")
        opt.options.update(dict(MaxTime=tlim, EpsA=1e-9, EpsR=1e-9))   # AbsConFeasTol/RelConFeasTol por defecto (1e-6)
    else:
        with open("couenne.opt", "w") as fh:   # Couenne lee couenne.opt del directorio actual
            fh.write(f"time_limit {tlim}\nallowable_gap 1e-9\nallowable_fraction_gap 1e-9\n")
        opt = pyo.SolverFactory("couenne")
    import time as _t
    t0 = _t.perf_counter()
    try:
        r = opt.solve(m, load_solutions=False, tee=bool(os.environ.get("AUD_VERBOSE")))
    except Exception as e:  # noqa: BLE001
        print(json.dumps(dict(res, status="error_" + type(e).__name__, msg=str(e)[:200]))); sys.exit(0)
    tc = str(r.solver.termination_condition)
    res["status"] = {"optimal": "optimal", "globallyOptimal": "optimal", "maxTimeLimit": "timelimit",
                     "licensingProblems": "limite_licencia"}.get(tc, tc)
    msg = str(getattr(r.solver, "message", "") or "")
    if "time limit" in msg.lower() or "maxtime" in msg.lower():   # BARON vía AMPL informa maxIterations
        res["status"] = "timelimit"
    if "demo" in msg.lower() or "licen" in msg.lower():
        res["status"] = "limite_licencia"; res["msg"] = msg[:200]
    try:
        lb = r.problem.lower_bound
        if lb is not None and abs(float(lb)) < 1e20:  # float() falla con UndefinedData: se omite
            res["dual"] = float(lb)
    except Exception:
        pass
    if len(r.solution) > 0:
        m.solutions.load_from(r)
        res["x"] = [pyo.value(m.x[i]) for i in range(d)]
        res["obj_en_x"] = pyo.value(m.obj)        # objetivo recalculado en el punto devuelto
        # Objetivo DECLARADO por el solver: los drivers AMPL lo informan en el mensaje
        # (p. ej. "optimal solution; objective -1.5305400872"); el archivo .sol no lo trae.
        import re
        mo = re.findall(r"objective\s*[=:]?\s*([-+]?\d[\d.]*(?:[eE][-+]?\d+)?)", msg, flags=re.I)
        if mo:
            res["obj"] = float(mo[-1]); res["obj_fuente"] = "solver"
        else:
            res["obj"] = res["obj_en_x"]; res["obj_fuente"] = "recalculado"
    def _num(v):
        try:
            return float(v)
        except Exception:  # Pyomo deja UndefinedData si el driver no informa el dato
            return None
    res["time"] = (_num(getattr(r.solver, "wallclock_time", None)) or _num(getattr(r.solver, "time", None))
                   or _t.perf_counter() - t0)
else:
    import maingopy as mg

    class P(mg.MAiNGOmodel):
        def __init__(s):
            super().__init__()

        def get_variables(s):
            v = [mg.OptimizationVariable(mg.Bounds(-1, 1), f"x{i}") for i in range(d)]
            if form == "full":
                for k in range(L):
                    v += [mg.OptimizationVariable(mg.Bounds(-1, 1), f"z{k}_{j}") for j in range(Ws[k].shape[1])]
            return v

        def evaluate(s, v):
            r = mg.EvaluationContainer(); eq = []
            h = list(v[:d]); pos = d
            for k in range(L):
                nh = []
                for j in range(Ws[k].shape[1]):
                    a = float(Bs[k][j])
                    for i in range(len(h)):
                        a = a + float(Ws[k][i, j]) * h[i]
                    if form == "full":
                        z = v[pos]; pos += 1; eq.append(z - mg.tanh(a)); nh.append(z)
                    else:
                        nh.append(mg.tanh(a))
                h = nh
            out = float(Bs[L][0])
            for i in range(len(h)):
                out = out + float(Ws[L][i, 0]) * h[i]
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

    p = P(); m = mg.MAiNGO(p)
    for k, val in [("outstreamVerbosity", 0), ("writeLog", 0), ("epsilonA", 1e-9), ("epsilonR", 1e-9),
                   ("maxTime", tlim)] + ([("deltaIneq", FEASTOL), ("deltaEq", FEASTOL)] if FEASTOL is not None else []):
        m.set_option(k, val)
    st = m.solve()
    res["status"] = str(st)
    try:
        res["obj"] = m.get_objective_value(); res["x"] = list(m.get_solution_point())[:d]
    except Exception:
        pass
    try:
        res["dual"] = m.get_final_LBD()
    except Exception:
        pass
    try:
        res["nodes"] = m.get_iterations(); res["time"] = m.get_cpu_solution_time()
    except Exception:
        pass
print(json.dumps(res, default=lambda o: None))
