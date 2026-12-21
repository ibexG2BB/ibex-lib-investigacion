"""F5-2a, enmienda A3: pruebas del certificado de defecto del modelo fuente (f52a_source_cert.py).

Pyomo escribe modelos .nl de texto con la respuesta conocida:
- positivos: infactibles con operadores admitidos (=, <=, >=, rango y variable definida);
- negativos:
  - factibles, sin certificado;
  - infactible por una diferencia menor que la holgura;
  - infactible solo vía un operador no admitido (exp), sin certificado.

usage: <python con pyomo> -I f52a_source_cert_tests.py <work_dir> <out_report.txt>
"""
import os
import sys

import pyomo.environ as pe

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from f52a_source_cert import certify  # noqa: E402

WORK, OUT = sys.argv[1], sys.argv[2]
os.makedirs(WORK, exist_ok=True)


def model(kind):
    m = pe.ConcreteModel()
    m.x = pe.Var(bounds=(0.25, 0.3)); m.y = pe.Var(bounds=(2.5, 4)); m.z = pe.Var(bounds=(0, 10))
    m.o = pe.Objective(expr=m.x + m.y + m.z)
    if kind == 'eq_launch':      # like launch smf1: max of body 4.25 < 20
        m.c = pe.Constraint(expr=m.x * m.y + 20 * m.x - m.y - m.z == 20)
    elif kind == 'le':           # min of body 3.5 > 1
        m.c = pe.Constraint(expr=m.y * m.y - m.x * 10 + 0.5 <= 1)
    elif kind == 'ge':           # max of x/y 0.12 < 1
        m.c = pe.Constraint(expr=m.x / m.y >= 1)
    elif kind == 'range':        # body in [2.75, 4.3] vs range [5, 6]
        m.c = pe.Constraint(expr=pe.inequality(5, m.x + m.y, 6))
    elif kind == 'defvar':       # common subexpression (Pyomo Expression -> defined variable in the .nl)
        m.e = pe.Expression(expr=m.x * m.y + 1)
        m.c = pe.Constraint(expr=m.e + m.e * m.e >= 40)
    elif kind == 'feasible':
        m.c = pe.Constraint(expr=m.x * m.y + m.z == 5)
    elif kind == 'tiny_gap':     # infeasible by 1e-9, below the margin: no certificate
        m.c = pe.Constraint(expr=m.x <= 0.25 - 1e-9)
    elif kind == 'transc':       # infeasible only through exp: not evaluable, no certificate
        m.c = pe.Constraint(expr=pe.exp(m.x) >= 100)
    return m


CASES = {'eq_launch': 'CERTIFICADO', 'le': 'CERTIFICADO', 'ge': 'CERTIFICADO', 'range': 'CERTIFICADO',
         'defvar': 'CERTIFICADO', 'feasible': 'SIN_CERTIFICADO', 'tiny_gap': 'SIN_CERTIFICADO',
         'transc': 'SIN_CERTIFICADO'}
lines, ok_all = ['# pruebas de f52a_source_cert.py (Pyomo escribe el .nl de texto)'], True
for k, want in CASES.items():
    p = os.path.join(WORK, f'cert_{k}.nl')
    model(k).write(p, format='nl', io_options={'symbolic_solver_labels': False})
    st, rows, ne, nc = certify(p)
    ok = st == want; ok_all &= ok
    lines.append(f'{k}: esperado {want}, obtenido {st} ({ne}/{nc} evaluables) -> {"ok" if ok else "FALLA"}'
                 + (f'; envolvente [{float(rows[0][4]):.6g}, {float(rows[0][5]):.6g}]' if rows else ''))
lines.insert(1, f"resultado: {'TODAS PASAN' if ok_all else 'HAY FALLOS'}")
open(OUT, 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
sys.exit(0 if ok_all else 1)
