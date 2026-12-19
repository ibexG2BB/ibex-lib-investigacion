"""F5-2a, diagnóstico posterior a G2 (no prerregistrado; no selecciona nada): comprueba, leyendo SOLO el texto del
archivo .nl (sin la ASL y sin IBEX), si las restricciones de igualdad C1-C3 de launch.nl de COCONUT son satisfacibles
dentro de las cotas de las variables.

Cada una tiene la forma v_u * v_v + parte lineal = rhs. El máximo del cuerpo en la caja se alcanza en un vértice
para el término bilineal y, en la parte lineal, en la cota que indica el signo del coeficiente.

usage (from the repository root): python3 -I experiments/lsmear_f5/f52a/diag_launch_nl.py
"""
import re

L = open('benchs/optim/coconutbenchmark-library2/launch.nl').read().split('\n')
idx = lambda pat: next(i for i, l in enumerate(L) if re.match(pat, l))
first = lambda l: l.split('#')[0].split()
nv = int(first(L[1])[0])
b = idx(r'^b\s'); bounds = [tuple(map(float, first(l)[1:3])) for l in L[b + 1:b + 1 + nv]]
r = idx(r'^r\s'); rhs = [first(l) for l in L[r + 1:r + 1 + int(first(L[1])[1])]]
for k in (1, 2, 3):
    j = idx(rf'^J{k}\s'); n = int(first(L[j])[1])
    lin = [(int(a), float(c)) for a, c in (first(l) for l in L[j + 1:j + 1 + n])]
    c = idx(rf'^C{k}\s'); nl = [first(l)[0] for l in L[c + 1:c + 4]]
    assert nl[0] == 'o2', nl
    u, v = int(nl[1][1:]), int(nl[2][1:])
    best = -1e300
    for a in bounds[u]:
        for bb in bounds[v]:
            val = a * bb
            for (i, co) in lin:
                if i == u: val += co * a
                elif i == v: val += co * bb
                else: val += co * (bounds[i][1] if co > 0 else bounds[i][0])
            best = max(best, val)
    kind = {'4': '=', '1': '<=', '2': '>=', '0': 'rango'}[rhs[k][0]]
    print(f'C{k}: v{u}*v{v} + lineal {lin} {kind} {rhs[k][1:]}; v{u} en {bounds[u]}, v{v} en {bounds[v]}; '
          f'máximo del cuerpo en la caja = {best:.6g} -> {"INFACTIBLE" if kind == "=" and best < float(rhs[k][1]) else "posible"}')
