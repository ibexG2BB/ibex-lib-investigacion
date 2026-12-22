"""F5-3a: composición conjunta, regla de decisión, potencia revisada y presupuesto (PREREG_F5-3a.md §8-§9).
Solo lee la población congelada de F5-2 (results/f52a/population.csv, sin cambios) y la nueva de MINLPLib
(results/f53a/population.csv). No corre nada; ninguna corrida de V2. Escrito y con hash ANTES del cribado.

K = número de familias de E con al menos una instancia R (análisis principal de no inferioridad).
- Regla principal de F5-3a, aplicada a TODO el conjunto ampliado: familias de F5-2 más los vínculos de mismo modelo
  encontrados con la misma comparación de constantes dentro de E/H (f53a_lib.JOINT_E_MERGE: process ~ hs114 y
  hs101 ~ hs102 ~ hs103) y las familias principales de MINLPLib.
- S1 «hs y st_e unidas»: todos los hs*, s365*, genhs28 (y process, por su vínculo con hs114) en «hs»; st_e* en «st_e».
- S2 «agrupada»: primer token de la etiqueta de familia (st_* -> «st», ex8_* -> «ex8», ...).
- Referencia descriptiva: la regla F5-2 sin la fusión (base 15) y la familia fina de F5-3v para MINLPLib.
Una etiqueta nueva que coincide con una etiqueta de E se une a ella.

Regla de decisión (prerregistrada): K (regla principal) >= 20 -> proponer la evaluación conjunta de no inferioridad;
si no -> volver al diseño actual de F5-2 como estudio de estimación y robustez. 20 familias no garantizan potencia.

Potencia: el modelo de F5-3v (f53v_power.py, copiado sin cambios): IC t sobre medias de familia del log-cociente de
celdas, margen log(1,10), varianzas por escenario; R por familia = tamaños.
"""
import collections, csv, math, os, re, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f53a_lib as M

R = os.path.join(HERE, '..', 'results', 'f53a')
R52 = os.path.join(HERE, '..', 'results', 'f52a')
K_DECISION = 20

# ---------------- potencia (copiado sin cambios de f53v_power.py) ----------------
rng = np.random.default_rng(20261221)
SC_VAR = {'optimista': (0.18, 0.05, 0.13), 'central': (0.22, 0.05, 0.13), 'pesimista': (0.28, 0.10, 0.17)}
THETAS = {'θ = 0': 0.0, 'θ = -3,4 %': math.log(0.966)}
NI = math.log(1.10)


def t975(df, n=20001):
    lo, hi = 0.0, 50.0
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    for _ in range(70):
        x = (lo + hi) / 2
        g = np.linspace(0, x, n); f = c * (1 + g * g / df) ** (-(df + 1) / 2); h = x / (n - 1)
        cdf = 0.5 + h / 3 * (f[0] + f[-1] + 4 * f[1:-1:2].sum() + 2 * f[2:-1:2].sum())
        lo, hi = (x, hi) if cdf < 0.975 else (lo, x)
    return (lo + hi) / 2


T = {k: t975(k) for k in range(1, 200)}


def power(sizes, theta, var, reps=4000):
    K = len(sizes)
    if K < 2: return (0.0, 0.0, float('nan'))
    sdf, sdi, sds = SC_VAR[var]
    sd = np.sqrt(sdf ** 2 + (sdi ** 2 + sds ** 2 / 3) / np.asarray(sizes, float))
    m = theta + rng.normal(0, 1, (reps, K)) * sd
    hw = T[K - 1] * m.std(1, ddof=1) / math.sqrt(K)
    up = m.mean(1) + hw
    return (float(np.mean(up < NI)), float(np.mean(up < 0)), float(np.median(hw)))


# ---------------- composición ----------------
p52 = list(csv.DictReader(open(os.path.join(R52, 'population.csv'))))
p53 = list(csv.DictReader(open(os.path.join(R, 'population.csv'))))
byname52 = {r['inst']: r for r in p52}


def lab52(r, rule):
    n = r['inst']
    if rule == 'F5-2 (sin fusión)': return r['family']
    tgt = byname52[M.JOINT_E_MERGE[n][0]] if n in M.JOINT_E_MERGE else r
    if rule == 'principal': return tgt['family']
    if rule == 'S1': return tgt['family_hs']
    if rule == 'S2': return M.coarse(tgt['family_hs'])
    if rule == 'F5-3v fina': return r['family']


def lab53(r, rule):
    return {'F5-2 (sin fusión)': r['family'], 'principal': r['family'], 'S1': r['family_s1'], 'S2': r['family_s2'],
            'F5-3v fina': r['family_f53v']}[rule]


RULES = ['principal', 'S1', 'S2', 'F5-2 (sin fusión)', 'F5-3v fina']
comp = {}
for rule in RULES:
    c = {s: collections.Counter() for s in ('E', 'H')}
    cls = {s: collections.defaultdict(set) for s in ('E', 'H')}
    for r in p52:
        if r['decision'] in ('E', 'H'):
            c[r['decision']][('F52', lab52(r, rule))] += r['cls'] == 'R'; cls[r['decision']][('F52', lab52(r, rule))].add(r['cls'])
    for r in p53:
        if r['decision'] in ('E', 'H'):
            # una etiqueta nueva igual a una de E/H de F5-2 se une a ella
            key = ('F52', lab53(r, rule)) if ('F52', lab53(r, rule)) in cls[r['decision']] else ('F53', lab53(r, rule))
            c[r['decision']][key] += r['cls'] == 'R'; cls[r['decision']][key].add(r['cls'])
    comp[rule] = (c, cls)


def sizes(rule, s='E', src=None):
    c, _ = comp[rule]
    return sorted([v for k, v in c[s].items() if v > 0 and (src is None or k[0] == src)], reverse=True)


K = {rule: len(sizes(rule)) for rule in RULES}
decision = K['principal'] >= K_DECISION
new52 = sum(r['decision'] in ('E', 'H') for r in p53)

L = ['# F5-3a: composición conjunta, regla de decisión, potencia revisada y presupuesto (PREREG_F5-3a.md §8-§9)',
     '# Solo V1 (cribado). Ninguna corrida de V2. Las listas F52_E/F52_H no cambian.', '',
     f"DECISIÓN (regla principal, prerregistrada): K = {K['principal']} familias con R en E "
     f"({'>=' if decision else '<'} {K_DECISION}) -> " +
     ('PROPONER la evaluación conjunta de no inferioridad (V1 frente a V2) para decidir juntos' if decision else
      'VOLVER al diseño actual de F5-2 como estudio de estimación y robustez'),
     '(alcanzar 20 familias no garantiza potencia suficiente; ver §3)', '',
     '## 1. Familias por regla', '',
     f"{'regla':20s} {'K (E, con R)':>13s} {'de F5-2':>8s} {'nuevas':>7s} {'R en E':>7s} {'fam. E':>7s} {'fam. H':>7s} {'H con R':>8s}"]
for rule in RULES:
    c, cls = comp[rule]
    L.append(f"{rule:20s} {K[rule]:13d} {len(sizes(rule, src='F52')):8d} {len(sizes(rule, src='F53')):7d} "
             f"{sum(sizes(rule)):7d} {len(cls['E']):7d} {len(cls['H']):7d} {len(sizes(rule, 'H')):8d}")
L += ['', 'tamaños (instancias R por familia de E), regla principal: ' + str(sizes('principal')),
      'base de F5-2 con la regla principal de F5-3a: ' + str(sizes('principal', src='F52')) +
      ' (process y hs114 son el mismo modelo: 15 -> 14 familias)']

# ---------------- potencia ----------------
L += ['', '## 2. Potencia revisada (modelo de F5-3v; P(NI) = P(cota superior del IC 95 % < log 1,10))', '']
L.append(f"{'regla':20s} {'K':>3s} {'escenario':10s} " + ' '.join(f"{'P(NI) ' + t:>16s} {'P(sup) ' + t:>17s}" for t in THETAS)
         + f" {'semiancho (θ=0)':>16s}")
PWR = {}
for rule in RULES:
    for var in SC_VAR:
        res = {t: power(sizes(rule), th, var) for t, th in THETAS.items()}
        PWR[(rule, var)] = res
        L.append(f"{rule:20s} {K[rule]:3d} {var:10s} " + ' '.join(f"{res[t][0]:16.2f} {res[t][1]:17.2f}" for t in THETAS)
                 + f" {res['θ = 0'][2]:16.3f}")
L += ['', 'referencia (F5-2 sin MINLPLib, base 15 / 14): '
      + '; '.join(f"{nm}: P(NI, θ=0, central) = {power(sz, 0.0, 'central')[0]:.2f}"
                  for nm, sz in [('base 15', sizes('F5-2 (sin fusión)', src='F52')), ('base 14', sizes('principal', src='F52'))])]

# ---------------- presupuesto de la evaluación conjunta (solo E nueva; la parte de F5-2 ya estaba estimada) ----------------
E53 = [r for r in p53 if r['decision'] == 'E']
nR, nD = sum(r['cls'] == 'R' for r in E53), sum(r['cls'] == 'D' for r in E53)
tR = sum(min(float(r['time']), 300.0) for r in E53 if r['cls'] == 'R')
est_R, max_R, max_D = 6 * tR / 3600, 6 * 300 * nR / 3600, 6 * 300 * nD / 3600
logged = (max_D + est_R) / 4
L += ['', '## 3. Presupuesto de cómputo de la evaluación conjunta (V1 y V2 × semillas 2, 3, 4 × 300 s; solo E)', '',
      f'E nueva de MINLPLib: {len(E53)} instancias (R {nR}, D {nD})',
      f'- R cronometradas (secuenciales): ≈ {est_R:.2f} h (6 × tiempo de V1 con semilla 1), cota {max_R:.1f} h',
      f'- D cronometradas (secuenciales, ≤ 300 s): ≤ {max_D:.1f} h',
      f'- con registro (4 procesos): ≈ {logged:.1f} h',
      f'- parte de F5-2 (F5-2_DISENO.md §9): ≈ 11-12 h',
      f'- TOTAL conjunto: ≈ {11.5 + est_R + max_D + logged:.0f} h (cota {11.5 + max_R + max_D + (max_R + max_D) / 4:.0f} h), '
      'casi todo D']
L += ['', f'nuevas de MINLPLib en E o H: {new52}; la reserva H nueva no se corre en esta etapa']
open(os.path.join(R, 'power_budget.txt'), 'w').write('\n'.join(L) + '\n')
with open(os.path.join(R, 'power_budget.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['rule', 'K', 'scenario', 'theta', 'P_NI', 'P_SUP', 'halfwidth'])
    for (rule, var), res in PWR.items():
        for t, v in res.items(): w.writerow([rule, K[rule], var, t, f'{v[0]:.4f}', f'{v[1]:.4f}', f'{v[2]:.4f}'])
print('\n'.join(L))
