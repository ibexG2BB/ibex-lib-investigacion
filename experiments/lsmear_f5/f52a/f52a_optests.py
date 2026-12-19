"""F5-2a: operator tests of the .nl -> .bch conversion, with three evaluators.

Each test model is written by Pyomo (an AMPL .nl writer independent of ASL and of IBEX). Then:
  1. nl2bch converts it (IBEX AmplInterface + System::minibex);
  2. nlcheck compares IBEX (the .bch, parsed as f4_run does) with ASL's own evaluator on the .nl;
  3. this script compares IBEX's values at the same points with Pyomo's evaluation of the model itself.
Negative tests: a model with integer variables must be EXCLUDED by nl2bch, and a model with an operator
the reader does not implement (if-then-else) must make the conversion fail, never produce a .bch.

usage: python f52a_optests.py <bin_dir> <work_dir> <out_report>   (run with a Python that has pyomo)
"""
import csv, json, math, os, random, subprocess, sys
import pyomo.environ as pe

BIN, WORK, OUT = sys.argv[1:4]
os.makedirs(WORK, exist_ok=True)


def m_arith():
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(0.5, 3)); m.y = pe.Var(bounds=(-2, 4)); m.z = pe.Var(bounds=(1, 5))
    m.o = pe.Objective(expr=m.x * m.y + m.x / m.z - 3 * m.x ** 2 + m.y ** 3 - m.z * m.y * m.x + 2.5)
    m.c1 = pe.Constraint(expr=m.x + m.y ** 2 <= 4)          # <=
    m.c2 = pe.Constraint(expr=m.x * m.y - m.z >= -1)        # >=
    m.c3 = pe.Constraint(expr=m.x - m.y / m.z == 0.5)       # =
    m.c4 = pe.Constraint(expr=-(m.x - m.y) * (m.z + 1) - m.x * m.z + m.y * m.y + m.z ** 2 <= 10)  # unary minus, sum list
    return m


def m_transc():
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(0.1, 0.9)); m.y = pe.Var(bounds=(0.2, 2.0)); m.z = pe.Var(bounds=(-1.5, 1.5))
    m.o = pe.Objective(expr=pe.exp(m.x) + pe.log(m.y) + pe.log10(m.y) + pe.sqrt(m.y) + pe.sin(m.z) + pe.cos(m.z))
    m.c1 = pe.Constraint(expr=pe.tan(m.x) + pe.sinh(m.z) <= 3)
    m.c2 = pe.Constraint(expr=pe.cosh(m.z) - pe.tanh(m.y) >= -2)
    m.c3 = pe.Constraint(expr=pe.asin(m.x) + pe.acos(m.x) * m.y + pe.atan(m.z) <= 5)
    m.c4 = pe.Constraint(expr=abs(m.z) + abs(m.x - m.y) >= 0.1)
    return m


def m_pow():
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(0.5, 2.5)); m.y = pe.Var(bounds=(0.3, 1.7)); m.z = pe.Var(bounds=(-2, 2))
    m.o = pe.Objective(expr=m.x ** 2.5 + m.y ** (-2) + m.x ** m.y + 2 ** m.z + m.z ** 3 + m.z ** 4)
    m.c1 = pe.Constraint(expr=m.x ** 0.5 + m.y ** 1.5 <= 6)
    m.c2 = pe.Constraint(expr=3.0 ** (m.x * m.y) - m.z ** 2 >= -10)
    return m


def m_range_max():
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(-3, 3)); m.y = pe.Var(bounds=(0, None)); m.z = pe.Var(bounds=(None, 4))
    m.w = pe.Var()   # free variable
    m.o = pe.Objective(expr=3 * m.x - 2 * m.y + 7 + m.w, sense=pe.maximize)   # linear objective with constant, maximize
    m.c1 = pe.Constraint(expr=pe.inequality(-1, m.x * m.y + m.z, 2))           # range
    m.c2 = pe.Constraint(expr=pe.inequality(-5, m.x + m.y - m.z + m.w, 5))      # linear range
    m.c3 = pe.Constraint(expr=m.x ** 2 + m.w ** 2 == 1.25)
    m.c4 = pe.Constraint(expr=2 * m.x - 3 * m.y <= 1)                          # purely linear
    return m


def m_defvar():
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(-1, 2)); m.y = pe.Var(bounds=(0.5, 3)); m.z = pe.Var(bounds=(-2, 2))
    m.e1 = pe.Expression(expr=m.x * m.y + 2 * m.z + pe.sin(m.x))           # shared nonlinear + linear part
    m.e2 = pe.Expression(expr=m.e1 ** 2 + 3 * m.x - m.e1)                  # defined variable used inside another
    m.e3 = pe.Expression(expr=4 * m.y - m.z + m.e1)                         # linear part referring to a defined variable
    m.o = pe.Objective(expr=m.e2 + m.e1 * m.z + m.e3 ** 2)
    m.c1 = pe.Constraint(expr=m.e1 + m.e2 <= 20)
    m.c2 = pe.Constraint(expr=m.e1 * m.e3 - m.y >= -30)
    m.c3 = pe.Constraint(expr=pe.inequality(-50, m.e3 + m.e2 * m.x, 50))
    return m


def m_unconstr():
    # amendment A1: a problem without constraints (System::minibex wrote a trailing "end" the parser rejects)
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(-3, 3)); m.y = pe.Var(bounds=(-1, 4))
    m.o = pe.Objective(expr=(m.x ** 2 + m.y - 11) ** 2 + (m.x + m.y ** 2 - 7) ** 2 + pe.log(m.y + 2))
    return m


def m_integer():
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(0, 3), domain=pe.Integers); m.y = pe.Var(bounds=(0, 2))
    m.o = pe.Objective(expr=m.x * m.y + m.y ** 2)
    m.c = pe.Constraint(expr=m.x + m.y >= 1)
    return m


def m_ifthen():
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(-2, 2)); m.y = pe.Var(bounds=(-2, 2))
    m.o = pe.Objective(expr=pe.Expr_if(IF=m.x >= 0, THEN=m.x ** 2, ELSE=-m.x) + m.y ** 2)
    m.c = pe.Constraint(expr=m.x + m.y <= 1)
    return m


POSITIVE = {'arith': m_arith, 'transc': m_transc, 'pow': m_pow, 'range_max': m_range_max, 'defvar': m_defvar,
            'unconstr': m_unconstr}
NEGATIVE = {'integer': (m_integer, 3), 'ifthen': (m_ifthen, None)}


def write_nl(m, name):
    nl = os.path.join(WORK, name + '.nl')
    m.write(nl, format='nl', io_options={'symbolic_solver_labels': True})
    cols = [l.strip() for l in open(nl[:-3] + '.col')]
    rows = [l.strip() for l in open(nl[:-3] + '.row')]
    return nl, cols, rows


def pyomo_eval(m, cols, rows, xs):
    """objective (sign for minimization) and the .bch constraint values (body - rhs, range -> two)"""
    comp = {v.name: v for v in m.component_data_objects(pe.Var)}
    for name, val in zip(cols, xs):
        comp[name].set_value(val, skip_validation=True)
    obj = list(m.component_data_objects(pe.Objective, active=True))[0]
    sgn = -1.0 if obj.sense == pe.maximize else 1.0
    out = [sgn * pe.value(obj.expr)]
    cons = {c.name: c for c in m.component_data_objects(pe.Constraint, active=True)}
    for r in rows:
        if r not in cons: continue   # objective label at the end of .row
        c = cons[r]; b = pe.value(c.body)
        lb = pe.value(c.lower) if c.has_lb() else None; ub = pe.value(c.upper) if c.has_ub() else None
        if lb is not None and ub is not None and lb == ub: out.append(b - lb)
        elif lb is not None and ub is not None: out += [b - lb, b - ub]
        elif lb is not None: out.append(b - lb)
        else: out.append(b - ub)
    return out


rep = {'positive': {}, 'negative': {}}
for name, mk in POSITIVE.items():
    m = mk(); nl, cols, rows = write_nl(m, name)
    bch, js = nl[:-3] + '.bch', nl[:-3] + '.conv.json'
    r1 = subprocess.run([os.path.join(BIN, 'nl2bch'), nl, bch, js], capture_output=True, text=True)
    res = {'nl2bch_exit': r1.returncode, 'conv': json.load(open(js)) if os.path.exists(js) else None}
    if r1.returncode == 0:
        cj, pc = nl[:-3] + '.check.json', nl[:-3] + '.points.csv'
        r2 = subprocess.run([os.path.join(BIN, 'nlcheck'), nl, bch, '300', '20261219', cj, pc], capture_output=True, text=True)
        res['nlcheck_exit'] = r2.returncode
        chk = json.load(open(cj)); res['nlcheck'] = {k: chk[k] for k in ('structural_ok', 'max_disc', 'min_valid', 'domain_mismatch', 'asl_err_ibex_ok', 'n_functions', 'ibex_nb_ctr')}
        # third evaluator: Pyomo on the model itself, at the same points
        n = len(cols); worst = 0.0; nval = 0; nmis = 0
        for row in csv.reader(open(pc)):
            xs = [float(v) for v in row[1:1 + n]]; iv = [float(v) for v in row[1 + n:]]
            try:
                pv = pyomo_eval(m, cols, rows, xs)
            except (ValueError, ZeroDivisionError, OverflowError):
                continue
            for k, v in enumerate(pv):
                lo, hi = iv[2 * k], iv[2 * k + 1]
                if not (math.isfinite(lo) and math.isfinite(hi)) or not math.isfinite(v):
                    nmis += 1; continue
                d = (lo - v if v < lo else (v - hi if v > hi else 0.0)) / max(1.0, abs(v))
                worst = max(worst, d); nval += 1
        res['pyomo_vs_ibex'] = {'values_compared': nval, 'not_comparable': nmis, 'max_disc': worst}
    else:
        res['stderr'] = r1.stderr[-300:]
    rep['positive'][name] = res

for name, (mk, want) in NEGATIVE.items():
    m = mk(); nl, cols, rows = write_nl(m, name)
    bch, js = nl[:-3] + '.bch', nl[:-3] + '.conv.json'
    if os.path.exists(bch): os.remove(bch)
    r1 = subprocess.run([os.path.join(BIN, 'nl2bch'), nl, bch, js], capture_output=True, text=True)
    ok = (r1.returncode == want) if want is not None else (r1.returncode not in (0, 3))
    rep['negative'][name] = {'nl2bch_exit': r1.returncode, 'bch_written': os.path.exists(bch) and os.path.getsize(bch) > 0,
                             'expected': 'exit 3 (EXCLUIDA)' if want == 3 else 'fallo del lector (sin .bch válido)', 'ok': ok,
                             'conv': json.load(open(js)) if os.path.exists(js) else None, 'stderr': r1.stderr.strip()[-200:]}

json.dump(rep, open(OUT, 'w'), indent=1, ensure_ascii=False)
print(json.dumps(rep, indent=1, ensure_ascii=False))
