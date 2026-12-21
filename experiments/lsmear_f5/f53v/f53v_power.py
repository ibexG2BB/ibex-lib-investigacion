"""F5-3v: cuántas familias nuevas podría aportar MINLPLib y qué potencia tendría F5-2 con ellas (solo metadatos).

usage (from experiments/):
  python3 -I lsmear_f5/f53v/f53v_power.py lsmear_f5/results/f53v

Lee lsmear_f5/results/f53v/candidate_families.csv (de f53v_minlplib.py) y los cribados anteriores con V1 (semilla 1,
60 s), que son la única base empírica:
- F4-2a, pool abierto de GLOBALLib: lsmear_f4/results/f42a_pool_s1_t60.tsv;
- COCONUT: lsmear_f5/results/f52a/screen_s1_t60.tsv.

Se excluye el cribado «F4-2a IE»: 16 instancias de F4-2 E preseleccionadas, todas en R.

No cambia ningún criterio:
- elegibilidad solo con V1 (R: SUCCESS, ≥ 50 celdas, LP ≥ 0,5);
- margen del 10 %;
- reserva de un tercio de las familias sin contacto, por estrato (fuente × «tiene R»; floor(k/3 + 0,5) a H);
- IC t sobre medias de familia;
- escenarios de varianza de F5-2_DISENO.md §6.

Modelo de elegibilidad: por familia, P(la familia tiene alguna instancia en R) según el tramo de nvars de su instancia
más pequeña. Se usan tasas empíricas por familia, contraídas hacia la tasa global (prior Beta de peso 4).
- Por encima de 100 variables no hay datos: se asume.
- Las tasas se multiplican por:
  - la tasa de conversión y validación (COCONUT: 93 de 98);
  - un factor para familias con solo operadores dudosos.
- Escenarios de elegibilidad:
  - optimista: tasas × 1,5 (con tope 0,8); > 100 variables: 0,05; validación 1,0; dudosas × 1;
  - central: tasas × 1; > 100 variables: 0,02; validación 0,95; dudosas × 0,5;
  - pesimista: tasas × 0,5; > 100 variables: 0; validación 0,85; dudosas × 0; familias «relacionadas» × 0;
  - estrés: 8 % plano para toda familia de ≤ 100 variables, el rendimiento por familia de la reserva de F5-1 (el resto
    de benchs/optim: 4 instancias en R en 50 familias; F5-2_PROPUESTA.md §4c); > 100 variables: 0; validación 0,85;
    dudosas y relacionadas × 0.

Regla de familias (la reserva se sortea siempre con la regla principal, como en F5-2a; después se reagrupa E):
- principal (familia_fine): cada hs<n> y cada st_e<n> es su propia familia, como en el análisis principal de F5-2;
- «hs y st_e unidas»: el análogo de la regla secundaria de F5-2 («hs unidas», K actual = 9); hs62 se funde con hs y
  todas las st_e<n> forman una sola familia;
- agrupada (familia_coarse, primer token del nombre): cota inferior; p. ej. las 43 familias st_* son una sola.
  Una familia reagrupada cuya etiqueta ya es una familia de E (hs, ex8) se funde con ella y no suma K.
"""
import collections
import math
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, 'lsmear_f4/f42_design')
sys.path.insert(0, 'lsmear_f5/f52a')
import f42_lib as L   # noqa: E402
import f52a_lib as C  # noqa: E402

OUT = sys.argv[1]
rng = np.random.default_rng(20261221)
L.inventory('../benchs/optim')

# ---------------- empirical family rates ----------------
fam = collections.defaultdict(list)
for fn, src in (('lsmear_f4/results/f42a_pool_s1_t60.tsv', 'U1'), ('lsmear_f5/results/f52a/screen_s1_t60.tsv', 'U2')):
    for n, d in L.parse(fn).items():
        st = d['status']
        if st == 'CRASH': c, nv = 'out', None
        else:
            nv, lp = int(d['nvar']), L.lp_frac(d)
            c = 'R' if st == 'SUCCESS' and int(d['nb_cells']) >= 50 and lp >= 0.5 else (
                'D' if st == 'TIME_OUT' and lp >= 0.5 else 'out')
        fam[(src, L.family(n) if src == 'U1' else C.family(n))].append((c, nv))
BINS = [(1, 5), (6, 10), (11, 20), (21, 50), (51, 100)]
lab = lambda a, b: f'{a}-{b}'  # noqa: E731
emp = {}
tot_r = sum(any(c == 'R' for c, _ in v) for v in fam.values())
tot_n = len(fam)
base = tot_r / tot_n
for a, b in BINS:
    fs = [v for v in fam.values() if a <= min((x for _, x in v if x), default=10 ** 9) <= b]
    r = sum(any(c == 'R' for c, _ in v) for v in fs)
    dd = sum(any(c == 'D' for c, _ in v) and not any(c == 'R' for c, _ in v) for v in fs)
    emp[lab(a, b)] = dict(n=len(fs), R=r, Donly=dd, p=(r + 4 * base) / (len(fs) + 4),
                          pD=(dd + 4 * 24 / 95) / (len(fs) + 4))
SC_ELIG = {'optimista': dict(mult=1.5, big=0.05, val=1.0, doubt=1.0, related=1.0),
           'central': dict(mult=1.0, big=0.02, val=0.95, doubt=0.5, related=1.0),
           'pesimista': dict(mult=0.5, big=0.0, val=0.85, doubt=0.0, related=0.0),
           # stress: the family-level yield of the F5-1 reserve (4 R families of 50), flat for every family <= 100 vars
           'estrés': dict(flat=0.08, big=0.0, val=0.85, doubt=0.0, related=0.0)}

cf = pd.read_csv('lsmear_f5/results/f53v/candidate_families.csv', keep_default_na=False)


def bin_of(v):
    for a, b in BINS:
        if a <= v <= b: return lab(a, b)
    return '>100'


def p_family(row, sc):
    s = SC_ELIG[sc]
    bn = bin_of(int(row['min_nvars']))
    p = s['big'] if bn == '>100' else (s['flat'] if 'flat' in s else min(0.8, emp[bn]['p'] * s['mult']))
    p *= s['val']
    if str(row['all_doubtful']) == 'True': p *= s['doubt']
    if str(row['related_ref']) == 'True': p *= s['related']
    return p


def p_family_D(row, sc):
    s = SC_ELIG[sc]
    bn = bin_of(int(row['min_nvars']))
    pd_ = {'optimista': 0.35, 'central': 0.25, 'pesimista': 0.15, 'estrés': 0.15}[sc] if bn == '>100' else emp[bn]['pD']
    pd_ *= s['val']
    if str(row['all_doubtful']) == 'True': pd_ *= s['doubt']
    if str(row['related_ref']) == 'True': pd_ *= s['related']
    return pd_


# ---------------- power (same model as f52_power_final.py; closed-form family-mean variance) ----------------
SC_VAR = {'optimista': (0.18, 0.05, 0.13), 'central': (0.22, 0.05, 0.13), 'pesimista': (0.28, 0.10, 0.17)}
THETAS = {'θ = 0': 0.0, 'θ = -3,4 %': math.log(0.966)}
NI = math.log(1.10)
EXIST = [2, 2] + [1] * 13          # sizes of the 15 R families of the frozen E (principal rule)
EXIST_HS = [7, 2, 2] + [1] * 6     # the same with hs merged (results/f52_design/power_final.txt)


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
PW = {}


def power(sizes, theta, var, reps=4000):
    key = (tuple(sizes), theta, var)
    if key in PW: return PW[key]
    K = len(sizes)
    if K < 2: PW[key] = (0.0, 0.0, float('nan')); return PW[key]
    sdf, sdi, sds = SC_VAR[var]
    sd = np.sqrt(sdf ** 2 + (sdi ** 2 + sds ** 2 / 3) / np.asarray(sizes, float))
    m = theta + rng.normal(0, 1, (reps, K)) * sd
    hw = T[K - 1] * m.std(1, ddof=1) / math.sqrt(K)
    up = m.mean(1) + hw
    PW[key] = (float(np.mean(up < NI)), float(np.mean(up < 0)), float(np.median(hw)))
    return PW[key]


# ---------------- simulation of the screening of MINLPLib (eligibility only) ----------------
# The holdout is drawn with the principal rule (as in F5-2a: H is chosen per fine family); the E families are then
# regrouped with each analysis rule. A regrouped family whose label is an existing F5-2 E family merges into it and
# adds nothing to K.
NSIM = 4000
fine = cf.family_fine.tolist()
RULES = {
    'principal': (EXIST, [(f, False) for f in fine]),
    'hs y st_e unidas': (EXIST_HS, [('hs', True) if re.fullmatch(r'hs\d+', f) else
                                    (('st_e', False) if re.fullmatch(r'st_e\d+', f) else (f, False)) for f in fine]),
    'agrupada': (EXIST_HS, [(g, u) for g, u in zip(cf.family_coarse, cf.coarse_used.astype(str).eq('True'))]),
}


def regroup(idx, rule):
    labs = RULES[rule][1]
    return len({labs[j][0] for j in idx if not labs[j][1]})


rows = []
L_ = ['# F5-3v: familias nuevas esperadas de MINLPLib y potencia de F5-2 (modelo; nada se ha cribado)', '']
L_.append('## 1. Base empírica: familias de los cribados abiertos con V1 (F4-2a pool + COCONUT), por nvars mínimo')
L_.append(f'  {tot_n} familias, {tot_r} con R ({base:.0%}). Tasa contraída = (R + 4·{base:.3f}) / (n + 4)')
for k, v in emp.items():
    L_.append(f"  {k:7s}: n={v['n']:3d}  R={v['R']:2d}  solo D={v['Donly']:2d}  P(R) contraída={v['p']:.2f}  "
              f"P(solo D)={v['pD']:.2f}")
L_.append('  > 100 variables: sin datos (ninguna instancia cribada antes tenía más de 100); se asume por escenario.')
L_.append('  Escenarios de elegibilidad (multiplicador de la tasa, P(R) si > 100 variables, validación, dudosas, relacionadas):')
for k, v in SC_ELIG.items():
    L_.append(f'    {k:9s}: {v}')
L_.append('')
L_.append(f'## 2. Familias candidatas de MINLPLib (metadatos): {len(cf)} principales, '
          f'{cf.family_coarse.nunique()} agrupadas; con alguna instancia ≤ 100 variables: '
          f'{(cf.min_nvars <= 100).sum()} principales')
L_.append(f'  st_*: {sum(f.startswith("st") for f in fine)} familias principales (de ellas st_e<n>: '
          f'{sum(bool(re.fullmatch(r"st_e[0-9]+", f)) for f in fine)}); con la regla agrupada son una sola («st»).')
L_.append('')
L_.append(f'## 3. Familias nuevas con R esperadas, reserva y K ({NSIM} simulaciones del cribado por escenario)')
L_.append('  k_R = familias principales nuevas con R; H = floor(k_R/3 + 0,5) de ellas a la reserva (regla principal);')
L_.append('  E_R = familias nuevas en E-R tras reagrupar con la regla de análisis; K_conj = K actual + E_R')
L_.append('  (K actual: 15 con la regla principal, 9 con hs unidas). Media [percentiles 10-90].')
dist = {}
q = lambda x: f'{np.mean(x):5.1f} [{np.quantile(x, 0.1):.0f}-{np.quantile(x, 0.9):.0f}]'  # noqa: E731
for sc in SC_ELIG:
    p = np.array([p_family(r, sc) for _, r in cf.iterrows()])
    pdd = np.array([p_family_D(r, sc) for _, r in cf.iterrows()])
    hit = rng.random((NSIM, len(cf))) < p
    hitD = (~hit) & (rng.random((NSIM, len(cf))) < pdd)
    kR = hit.sum(1)
    ER = {r: np.zeros(NSIM, int) for r in RULES}
    ED = np.zeros(NSIM, int)
    for s_ in range(NSIM):
        idx = np.flatnonzero(hit[s_])
        h = int(math.floor(len(idx) / 3 + 0.5))
        e = rng.permutation(idx)[h:]
        for r in RULES: ER[r][s_] = regroup(e, r)
        nd = int(hitD[s_].sum()); ED[s_] = nd - int(math.floor(nd / 3 + 0.5))
    for r in RULES:
        K0 = len(RULES[r][0])
        dist[(r, sc)] = ER[r]
        L_.append(f'  {r:17s} {sc:9s}: k_R {q(kR)}  E_R {q(ER[r])}  K_conj {q(K0 + ER[r])}  '
                  f'P(K_conj ≥ 20) {np.mean(K0 + ER[r] >= 20):.2f}  P(K_conj ≥ 30) {np.mean(K0 + ER[r] >= 30):.2f}')
        rows.append(dict(tabla='K', regla=r, elegibilidad=sc, kR_media=float(np.mean(kR)), ER_media=float(np.mean(ER[r])),
                         ER_p10=float(np.quantile(ER[r], .1)), ER_p90=float(np.quantile(ER[r], .9)),
                         P_Kconj_ge20=float(np.mean(K0 + ER[r] >= 20)), P_Kconj_ge30=float(np.mean(K0 + ER[r] >= 30)),
                         ED_media=float(np.mean(ED))))
    L_.append(f'  {"":17s} {sc:9s}: familias nuevas solo-D en E, tras la reserva {q(ED)}')
L_.append('')


def avg_power(rule, sc, th, var, alone=False):
    ER = dist[(rule, sc)]
    vals, cnt = np.unique(ER, return_counts=True)
    w = cnt / cnt.sum()
    base_ = [] if alone else RULES[rule][0]
    res = [power(base_ + [1] * int(k), th, var) for k in vals]
    return tuple(sum(wi * x[i] for wi, x in zip(w, res)) for i in range(3))


L_.append('## 4. Potencia P(NI) [P(SUP)] {semiancho mediano del IC95 en log}; varianza central; promedio sobre K')
L_.append('  A = F5-2 ahora con la población actual. B = ampliar primero y evaluación conjunta (K actual + E_R).')
L_.append('  C = A ahora + evaluación independiente posterior solo con MINLPLib (columna «C sola» = E_R familias).')
for th_lab, th in THETAS.items():
    L_.append(f'  {th_lab}:')
    for r in RULES:
        a = power(RULES[r][0], th, 'central')
        L_.append(f'    {r:17s} A: {a[0]:.2f} [{a[1]:.2f}] {{{a[2]:.3f}}}')
        for sc in SC_ELIG:
            b = avg_power(r, sc, th, 'central'); c = avg_power(r, sc, th, 'central', alone=True)
            L_.append(f'      {sc:9s}: B {b[0]:.2f} [{b[1]:.2f}] {{{b[2]:.3f}}}   C sola {c[0]:.2f} [{c[1]:.2f}]')
            rows.append(dict(tabla='potencia', regla=r, elegibilidad=sc, theta=th_lab, var='central', P_A=a[0],
                             P_A_sup=a[1], hw_A=a[2], P_B=b[0], P_B_sup=b[1], hw_B=b[2], P_Csola=c[0]))
L_.append('')
L_.append('  Sensibilidad a la varianza (regla principal, elegibilidad central): P(NI) A / B')
for var in SC_VAR:
    for th_lab, th in THETAS.items():
        a = power(EXIST, th, var); b = avg_power('principal', 'central', th, var)
        L_.append(f'    varianza {var:9s} {th_lab:11s}: A {a[0]:.2f}  B {b[0]:.2f}')
L_.append('')
L_.append('## 5. Referencia: P(NI) con varianza central en función de K (15 familias actuales + nuevas de tamaño 1)')
for K in (15, 20, 25, 30, 35, 40, 50, 60):
    L_.append(f'  K = {K:2d}: θ = 0: {power(EXIST + [1] * (K - 15), 0.0, "central")[0]:.2f}   '
              f'θ = -3,4 %: {power(EXIST + [1] * (K - 15), math.log(0.966), "central")[0]:.2f}   '
              f'semiancho {power(EXIST + [1] * (K - 15), 0.0, "central")[2]:.3f}')
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'power_scenarios.csv'), index=False)
open(os.path.join(OUT, 'power_scenarios.txt'), 'w').write('\n'.join(L_) + '\n')
print('\n'.join(L_))
