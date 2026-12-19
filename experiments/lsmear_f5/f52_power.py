"""F5-2 (revisión del diseño): margen de no inferioridad y potencia con dependencia dentro de las familias.

Run from experiments/:
  python3 -I lsmear_f5/f52_power.py lsmear_f5/results/f52_design

Solo lee datos ya publicados de F4-2: lsmear_f4/results/f42b/per_seed.csv, estrato E, 24 instancias, 16 familias,
semillas 1-3, V1 y V2 resueltas en todas. No ejecuta IBEX ni V2.

1. Componentes de varianza de y = log(celdas V2 / celdas V1) por semilla:
   - semilla dentro de instancia;
   - instancia dentro de familia;
   - familia.
   Se estiman por momentos (ANOVA anidada, no balanceada).
2. Variabilidad de V1 frente a sí mismo con otra semilla: es la referencia para justificar el margen.
3. Potencia por Monte Carlo del análisis principal propuesto:
   - media de log R por instancia sobre 3 semillas;
   - media por familia;
   - media de las K familias;
   - IC del 95 % con t de Student (K-1 gl) sobre las medias de familia;
   - no inferioridad si el extremo superior < log(1,10); superioridad si < 0.
   Se simulan:
   - K familias con 1-3 instancias, con la distribución de tamaños indicada;
   - sd de familia, de instancia y de semilla tomadas de F4-2 E, en tres escenarios (optimista, central, pesimista);
   - efecto verdadero θ.
"""
import os
import sys

import numpy as np
import pandas as pd

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261219)
d = pd.read_csv('lsmear_f4/results/f42b/per_seed.csv')
e = d[d.stratum.str.startswith('E')].copy()
assert (e.V1_status == 'SUCCESS').all() and (e.V2_status == 'SUCCESS').all()
e['y'] = np.log(e.V2_cells / e.V1_cells)
e['v1'] = np.log(e.V1_cells)
L = ['# F5-2: margen y potencia (datos de F4-2 E; ninguna corrida nueva)', '']

# ---- 1. variance components ----
g = e.groupby('inst')
df_w = int((g.size() - 1).sum())
s2_seed = float(((e.y - g.y.transform('mean')) ** 2).sum() / df_w)
im = g.agg(y=('y', 'mean'), fam=('family', 'first'))
fm = im.groupby('fam')
K, N, ni = fm.ngroups, len(im), fm.size().values
msb = float((fm.size() * (fm.y.mean() - im.y.mean()) ** 2).sum() / (K - 1))
msw = float(((im.y - fm.y.transform('mean')) ** 2).sum() / (N - K))
n0 = (N - (ni ** 2).sum() / N) / (K - 1)
s2_fam = max(0.0, (msb - msw) / n0)
s2_inst = max(0.0, msw - s2_seed / 3)
sd_fam_means = float(fm.y.mean().std(ddof=1))
L += ['## 1. Componentes de varianza de log(celdas V2/V1), F4-2 E',
      f'{N} instancias, {K} familias ({int((ni > 1).sum())} con más de una instancia), 3 semillas',
      f'sd semilla (dentro de instancia): {np.sqrt(s2_seed):.3f}',
      f'sd instancia dentro de familia: {np.sqrt(s2_inst):.3f} (estimación por momentos; truncada en 0 si es negativa)',
      f'sd familia: {np.sqrt(s2_fam):.3f}',
      f'ICC de familia sobre medias de instancia: {s2_fam / (s2_fam + msw):.2f}',
      f'sd de las medias de familia (lo que entra en el IC principal): {sd_fam_means:.3f}',
      'Lectura: casi toda la variación entre instancias es variación entre familias. Las instancias de una misma',
      'familia se comportan casi igual, así que la unidad de información efectiva es la familia, no la instancia.',
      f'Con {K} familias, solo {int((ni > 1).sum())} con más de una instancia, esta estimación es imprecisa; '
      'por eso se usan escenarios.', '']

# ---- 2. V1 against itself ----
s2_v1 = float(((e.v1 - g.v1.transform('mean')) ** 2).sum() / df_w)
pairs = np.array([b - a for _, x in e.groupby('inst') for i, a in enumerate(x.sort_values('seed').v1.values)
                  for b in x.sort_values('seed').v1.values[i + 1:]])
nul = np.array([x.set_index('seed').v1.loc[[2, 3]].mean() - x.set_index('seed').v1.loc[1]
                for _, x in e.groupby('inst')])
L += ['## 2. V1 frente a V1 con otra semilla (referencia para el margen)',
      f'sd semilla de log(celdas V1): {np.sqrt(s2_v1):.3f}',
      f'|log(V1_s / V1_t)| entre dos semillas de una instancia: mediana {np.median(np.abs(pairs)):.3f} '
      f'(factor {np.exp(np.median(np.abs(pairs))):.3f}), p90 {np.quantile(np.abs(pairs), 0.9):.3f} '
      f'(factor {np.exp(np.quantile(np.abs(pairs), 0.9)):.2f}), máximo {np.abs(pairs).max():.3f}',
      f'pares con el mismo número de celdas: {np.mean(pairs == 0):.3f}',
      f'«V1 contra V1» por instancia (media de las semillas 2-3 frente a la semilla 1): sd {nul.std(ddof=1):.3f}',
      'Lectura: cambiar solo la semilla de V1 mueve el número de celdas de una instancia típica en un ~12 %.',
      'Una diferencia media del 10 % es, por tanto, del orden del ruido de V1 consigo mismo en una sola instancia,',
      'aunque al promediar muchas familias ese ruido se reduce.', '']

# ---- 3. power ----
TH = {'NI': np.log(1.10), 'SUP': 0.0}
# (sd familia, sd instancia, sd semilla). Central: reproduce la sd observada de las medias de familia (~0,24) con
# instancias sueltas; optimista ~0,20; pesimista ~0,31 (familias nuevas de otra fuente pueden ser más heterogéneas).
SC = {'optimista': (0.18, 0.05, 0.13), 'central': (0.22, 0.05, 0.13), 'pesimista': (0.28, 0.10, 0.17)}
SIZES = np.array([1, 1, 1, 2, 3])          # family sizes drawn from this list (mostly singletons, caps at 3)


def power(K, theta, sdf, sdi, sds, reps=4000, seeds=3):
    """P(upper CI bound < log 1.10) and P(upper < 0) for K families; family-mean t interval."""
    t975 = T975[K]
    ni_hit = sup_hit = 0
    for _ in range(reps):
        sizes = rng.choice(SIZES, K)
        fam_eff = theta + rng.normal(0, sdf, K)
        fmeans = np.empty(K)
        for j in range(K):
            inst = fam_eff[j] + rng.normal(0, sdi, sizes[j])
            fmeans[j] = (inst + rng.normal(0, sds / np.sqrt(seeds), sizes[j])).mean()
        m, s = fmeans.mean(), fmeans.std(ddof=1)
        up = m + t975 * s / np.sqrt(K)
        ni_hit += up < TH['NI']; sup_hit += up < TH['SUP']
    return ni_hit / reps, sup_hit / reps


# Student t 0.975 quantiles (K-1 df), from tables (no scipy dependency)
T975 = {4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262, 12: 2.201, 14: 2.160, 16: 2.131,
        18: 2.110, 20: 2.093, 25: 2.064, 30: 2.045, 35: 2.032, 40: 2.023, 50: 2.010, 60: 2.001}
KS = [4, 6, 8, 10, 12, 14, 16, 20, 25, 30, 40, 50, 60]
THETAS = [(0.0, 'θ = 0'), (np.log(0.966), 'θ = -3,4 % (F4-2 E)'), (np.log(1.03), 'θ = +3 %')]
L += ['## 3. Potencia del análisis principal (IC t sobre medias de familia; 4000 réplicas por celda)',
      'K = número de familias del estrato R en E. Tamaños de familia tomados de {1,1,1,2,3}.', '']
rows = []
for sc, (sdf, sdi, sds) in SC.items():
    L.append(f'escenario {sc}: sd familia {sdf}, sd instancia {sdi}, sd semilla {sds}')
    L.append('   K | ' + ' | '.join(f'{lab}: P(NI) P(SUP)' for _, lab in THETAS))
    for K in KS:
        cells = []
        for th, lab in THETAS:
            pn, ps = power(K, th, sdf, sdi, sds)
            rows.append(dict(escenario=sc, K=K, theta=lab, P_NI=pn, P_SUP=ps))
            cells.append(f'{pn:.2f} {ps:.2f}')
        L.append(f'  {K:2d} | ' + ' | '.join(f'{c:>{len(lab) + 10}s}' for c, (_, lab) in zip(cells, THETAS)))
    L.append('')
pd.DataFrame(rows).to_csv(os.path.join(OUT, 'power_mc.csv'), index=False)

# minimum detectable effect (superiority, 80 % power), central scenario, analytic approximation on family means
L += ['## 4. Efecto mínimo detectable (superioridad, potencia 0,80, aproximación con sd de medias de familia)']
for sdF in (0.20, 0.24, 0.28):
    L.append('  sd ' + f'{sdF}: ' + ', '.join(f'K={K}: {1 - np.exp(-(T975[K] + 0.84) * sdF / np.sqrt(K)):.1%}'
                                           for K in (8, 12, 16, 20, 30, 40)))
open(os.path.join(OUT, 'power.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
