"""F5-2: potencia recalculada con la composición final del conjunto de evaluación E (después del cribado F5-2a).

Run from experiments/:
  python3 -I lsmear_f5/f52_power_final.py lsmear_f5/results/f52_design

Lee:
- lsmear_f5/results/f52a/population.csv (f52a_select.py): estrato R de E, con sus familias reales;
- lsmear_f4/results/f42b/per_seed.csv: F4-2 E, para los componentes de varianza (como f52_power.py) y para la
  evidencia acumulada secundaria.

No ejecuta IBEX ni V2. Los escenarios son los de f52_power.py y se fijaron antes del cribado; aquí solo cambian K y los
tamaños de familia, que ahora son los reales en vez de sorteados.

1. Composición de E-R: K y tamaños de familia con la regla principal (cada problema HS es su familia) y con las hs
   unidas.
2. Potencia por Monte Carlo del análisis principal (IC t, K-1 gl, sobre medias de familia), con los tamaños reales:
   - tres escenarios (optimista, central, pesimista);
   - tres efectos verdaderos θ: 0, -3,4 % (F4-2 E) y +3 %.
3. Probabilidad de cada veredicto de la matriz de F5-2_DISENO.md §4, solo en lo que depende del IC de ρ.
4. Efecto mínimo detectable con el K real.
5. Evidencia acumulada F4-2 E + F5-2 (secundaria): potencia **condicional** a los datos ya observados de F4-2 E.
   - Las familias compartidas se funden: su valor es la media de las dos medias de familia.
   - No puede ser análisis principal: F4-2 E influyó en la elección de V2.

Limitación declarada: la simulación no modela las penalizaciones por fallos (fallo nuevo de V2 → log ≥ log 2). Cada
fallo así añade varianza y sesgo contra V2, de modo que la potencia real es, como mucho, la calculada aquí.
"""
import collections
import math
import os
import sys

import numpy as np
import pandas as pd

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261221)
REPS = 10000
NI, SUP = math.log(1.10), 0.0
SC = {'optimista': (0.18, 0.05, 0.13), 'central': (0.22, 0.05, 0.13), 'pesimista': (0.28, 0.10, 0.17)}
THETAS = [(0.0, 'θ = 0'), (math.log(0.966), 'θ = -3,4 %'), (math.log(1.03), 'θ = +3 %')]
SEEDS = 3


def t_cdf(x, df, n=20001):
    """Student t CDF for x >= 0 by Simpson integration of the density (no scipy)."""
    if x <= 0: return 0.5
    g = np.linspace(0, x, n)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    f = c * (1 + g * g / df) ** (-(df + 1) / 2)
    h = x / (n - 1)
    return 0.5 + h / 3 * (f[0] + f[-1] + 4 * f[1:-1:2].sum() + 2 * f[2:-1:2].sum())


def t975(df):
    lo, hi = 0.0, 50.0
    for _ in range(80):
        mid = (lo + hi) / 2
        (lo, hi) = (mid, hi) if t_cdf(mid, df) < 0.975 else (lo, mid)
    return (lo + hi) / 2


assert abs(t975(2) - 4.303) < 2e-3 and abs(t975(10) - 2.228) < 2e-3 and abs(t975(30) - 2.042) < 2e-3

pop = pd.read_csv('lsmear_f5/results/f52a/population.csv', dtype=str, keep_default_na=False)
er = pop[(pop.decision == 'E') & (pop.cls == 'R')]
L = ['# F5-2: potencia con la composición final de E (cribado F5-2a hecho; ninguna corrida de V2)', '']

# ---- 1. composition ----
L.append('## 1. Estrato R del conjunto de evaluación E')
comp = {}
for rule, col in (('principal', 'family'), ('hs unidas', 'family_hs')):
    fam = collections.Counter(zip(er.source, er[col]))
    sizes = sorted(fam.values(), reverse=True)
    comp[rule] = (fam, sizes)
    by = collections.Counter(s for s, _ in fam)
    L.append(f"  {rule}: K = {len(fam)} familias (GLOBALLib {by['U1']}, COCONUT {by['U2']}), {len(er)} instancias; "
             f"tamaños {dict(sorted(collections.Counter(sizes).items()))}")
    L.append('    ' + ', '.join(f'{f} ({s}, {n})' for (s, f), n in sorted(fam.items())))
K = len(comp['principal'][0])
L.append(f"  Regla de interpretación (PREREG A3.7, fijada antes del cribado): K = {K} -> "
         + ('K >= 20: evaluación de no inferioridad' if K >= 20 else
            'K < 20: estudio de estimación y robustez (sin esperar necesariamente demostrar no inferioridad)'))
L.append('')


def sim_means(sizes, theta, sdf, sdi, sds, reps):
    """reps x K matrix of simulated family means of log(cells V2/V1) for the given family sizes."""
    sizes = np.asarray(sizes)
    Kk = len(sizes)
    fam = theta + rng.normal(0, sdf, (reps, Kk))
    out = np.empty((reps, Kk))
    for j, n in enumerate(sizes):
        inst = fam[:, j:j + 1] + rng.normal(0, sdi, (reps, n)) + rng.normal(0, sds / math.sqrt(SEEDS), (reps, n))
        out[:, j] = inst.mean(axis=1)
    return out


def verdicts(m):
    """Probabilities of the CI-dependent cells of the verdict matrix (F5-2_DISENO.md §4)."""
    Kk = m.shape[1]
    mu, s = m.mean(axis=1), m.std(axis=1, ddof=1)
    hw = t975(Kk - 1) * s / math.sqrt(Kk)
    lo, up = mu - hw, mu + hw
    return dict(SUP=np.mean(up < SUP), NI_sin_dif=np.mean((lo < 0) & (up >= SUP) & (up < NI)),
                NI_perdida_sig=np.mean((lo >= 0) & (up < NI)), INCONCLUSO=np.mean((lo < NI) & (up >= NI)),
                INF=np.mean((lo >= 0) & (up >= NI)), INF_margen=np.mean(lo >= NI), NI_total=np.mean(up < NI),
                sig_peor=np.mean(lo > 0), hw_med=float(np.median(hw)))


rows = []
for rule in ('principal', 'hs unidas'):
    sizes = comp[rule][1]
    if len(sizes) < 2:
        L.append(f'## 2. Potencia ({rule}): K = {len(sizes)} < 2, no hay IC t posible'); L.append(''); continue
    L.append(f'## 2. Potencia del análisis principal ({rule}: K = {len(sizes)}, tamaños reales {sizes}; '
             f'{REPS} réplicas)')
    L.append('  P(NI) = P(U < 1,10); P(SUP) = P(U < 1); «sig. peor» = P(L > 1); semiancho = mediana de t·s/√K en log')
    for sc, (sdf, sdi, sds) in SC.items():
        L.append(f'  escenario {sc} (sd familia {sdf}, instancia {sdi}, semilla {sds}):')
        for th, lab in THETAS:
            v = verdicts(sim_means(sizes, th, sdf, sdi, sds, REPS))
            rows.append(dict(regla=rule, K=len(sizes), escenario=sc, theta=lab, **v))
            L.append(f"    {lab:11s} P(NI) {v['NI_total']:.2f}  P(SUP) {v['SUP']:.2f}  P(INCONCLUSO) "
                     f"{v['INCONCLUSO']:.2f}  P(sig. peor) {v['sig_peor']:.2f}  P(INF) {v['INF'] + v['INF_margen']:.2f}  "
                     f"semiancho ±{v['hw_med']:.3f} (factor ×{math.exp(v['hw_med']):.3f})")
    L.append('')
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'power_final_mc.csv'), index=False)

# ---- 4. MDE ----
L.append('## 4. Efecto mínimo detectable con el K real (superioridad, potencia 0,80, sd de medias de familia)')
for rule in ('principal', 'hs unidas'):
    Kk = len(comp[rule][1])
    if Kk < 2: continue
    L.append(f'  {rule} (K = {Kk}): ' + ', '.join(
        f'sd {sd}: {1 - math.exp(-(t975(Kk - 1) + 0.84) * sd / math.sqrt(Kk)):.1%}' for sd in (0.20, 0.24, 0.28)))
    L.append(f'    margen de NI alcanzable con potencia 0,80 si θ = 0 (sd 0,24): '
             f'{math.exp((t975(Kk - 1) + 0.84) * 0.24 / math.sqrt(Kk)) - 1:.1%} (el prerregistrado es 10 %)')
L.append('')

# ---- 5. cumulative, conditional on observed F4-2 E ----
d = pd.read_csv('lsmear_f4/results/f42b/per_seed.csv')
e = d[d.stratum.str.startswith('E')].copy()
e['y'] = np.log(e.V2_cells / e.V1_cells)
f4 = e.groupby('inst').agg(y=('y', 'mean'), fam=('family', 'first')).groupby('fam').y.mean()
ALIAS = {'dualc': 'dualc1'}                  # COCONUT family name -> F4-2 E family name (f52a_lib.CONTACT_FAMILIES)
L.append('## 5. Evidencia acumulada F4-2 E + F5-2 (secundaria), potencia condicional a F4-2 E observado')
L.append(f'  F4-2 E: {len(f4)} familias, media de log {f4.mean():+.4f} (ρ = {math.exp(f4.mean()):.3f}), '
         f'sd {f4.std(ddof=1):.3f}')
for rule in ('principal', 'hs unidas'):
    fam = comp[rule][0]
    keys = [ALIAS.get(f, f) for _, f in sorted(fam)]
    if rule == 'hs unidas': keys = ['hs071' if k == 'hs' else k for k in keys]
    shared = [k for k in keys if k in f4.index]
    sizes = [fam[k] for k in sorted(fam)]
    Kc = len(f4) + len(keys) - len(shared)
    L.append(f'  {rule}: familias compartidas {shared or "ninguna"} (se funden: media de las dos medias); '
             f'K acumulado = {Kc}')
    for sc, (sdf, sdi, sds) in SC.items():
        parts = []
        for th, lab in THETAS:
            m = sim_means(sizes, th, sdf, sdi, sds, REPS)
            old = np.tile(f4.values, (REPS, 1))
            cols = []
            for j, k in enumerate(keys):
                if k in f4.index: old[:, list(f4.index).index(k)] = (f4[k] + m[:, j]) / 2
                else: cols.append(m[:, j:j + 1])
            allm = np.hstack([old] + cols)
            v = verdicts(allm)
            parts.append(f"{lab}: NI {v['NI_total']:.2f} SUP {v['SUP']:.2f}")
        L.append(f'    {sc:9s} ' + ' | '.join(parts))
L.append(f'  Advertencia: el término F4-2 está fijo (ya observado, ρ de medias de familia {math.exp(f4.mean()):.3f}). '
         'Por eso la potencia acumulada es alta')
L.append('  incluso con pocas familias nuevas: hereda el resultado de F4-2, que no es independiente de la elección de V2.')
L.append('')
L.append('Limitación: la simulación no incluye las penalizaciones por fallo (§3 del diseño); la potencia real es, como')
L.append('mucho, la calculada aquí.')
open(os.path.join(OUT, 'power_final.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
