"""F5-3a, G2 análogo (PREREG_F5-3a.md §6, decisivo): el criterio de F5-2a (f52a_g2.py) sin cambios, aplicado a las 12
instancias de MINLPLib que también están en benchs/optim (lists/g2_converted.txt, g2_original.txt). Para cada una,
la corrida de V1 sobre el .bch convertido y la corrida de V1 sobre el .bch original terminan con intervalos
[uplo, loup] que contienen el mínimo global; los dos intervalos deben cortarse. Una corrida sin punto factible usa
[uplo, +inf). Una corrida sin RESULT (CRASH), o INFEASIBLE en un archivo y con intervalo finito en el otro, falla.

usage (from experiments/):  python3 -I lsmear_f5/f53a/f53a_g2.py
lee results/f53a/g2_conv_s1_t60.tsv, g2_orig_s1_t60.tsv; escribe results/f53a/g2_report.txt (primera línea
'G2: PASA' o 'G2: FALLA') y g2.csv. Escrito y con hash ANTES de las corridas.
"""
import csv, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lsmear_f4', 'f42_design'))
from f42_lib import parse

R = os.path.join(HERE, '..', 'results', 'f53a')
rd = lambda p: [os.path.basename(l.strip())[:-4] for l in open(p) if l.strip() and not l.startswith('#')]  # noqa: E731
G2 = rd(os.path.join(HERE, 'lists', 'g2_converted.txt'))
assert G2 == rd(os.path.join(HERE, 'lists', 'g2_original.txt')) and len(G2) == 12
conv = parse(os.path.join(R, 'g2_conv_s1_t60.tsv'))
orig = parse(os.path.join(R, 'g2_orig_s1_t60.tsv'))
assert set(conv) == set(orig) == set(G2), (set(conv), set(orig))


def interval(d):
    if d['status'] == 'CRASH': return None
    assert d['v2'] == '0' and d['v2n'] == '0' and float(d['seed']) == 1 and float(d['timeout']) == 60
    lo = float(d['uplo'])
    hi = float(d['loup']) if d['status'] not in ('NO_FEASIBLE_FOUND', 'INFEASIBLE') else math.inf
    return lo, hi


rows, ok_all = [], True
for n in G2:
    a, b = interval(conv[n]), interval(orig[n])
    if a is None or b is None: ok, why = False, 'CRASH'
    elif conv[n]['status'] == 'INFEASIBLE' or orig[n]['status'] == 'INFEASIBLE':
        ok = conv[n]['status'] == orig[n]['status']; why = 'ambas INFEASIBLE' if ok else 'INFEASIBLE en una sola'
    else:
        ok = max(a[0], b[0]) <= min(a[1], b[1]); why = 'los intervalos se cortan' if ok else 'intervalos disjuntos'
    ok_all &= ok
    rows.append(dict(inst=n, ok=ok, motivo=why,
                     conv_status=conv[n]['status'], conv_uplo=conv[n].get('uplo', ''), conv_loup=conv[n].get('loup', ''),
                     conv_cells=conv[n].get('nb_cells', ''), conv_time=conv[n].get('time', ''),
                     orig_status=orig[n]['status'], orig_uplo=orig[n].get('uplo', ''), orig_loup=orig[n].get('loup', ''),
                     orig_cells=orig[n].get('nb_cells', ''), orig_time=orig[n].get('time', '')))
with open(os.path.join(R, 'g2.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
lines = [f"G2: {'PASA' if ok_all else 'FALLA'}",
         '# F5-3a G2 análogo (PREREG §6): V1, semilla 1, 60 s; [uplo, loup] del convertido frente al original']
for r in rows:
    lines.append(f"{r['inst']}: {'ok' if r['ok'] else 'FALLA'} ({r['motivo']}); convertido {r['conv_status']} "
                 f"[{r['conv_uplo']}, {r['conv_loup']}] {r['conv_cells']} celdas {r['conv_time']} s; original "
                 f"{r['orig_status']} [{r['orig_uplo']}, {r['orig_loup']}] {r['orig_cells']} celdas {r['orig_time']} s")
open(os.path.join(R, 'g2_report.txt'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
