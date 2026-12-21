"""F5-2a, enmienda A3: resumen descriptivo de la población congelada (no selecciona ni cambia nada).

Lee lo que ya escribieron f52a_validate.py, f52a_select.py y f52a_source_cert.py:
- results/f52a/validation.csv;
- results/f52a/population.csv;
- results/f52a/screen_infeasible_cert.tsv.

Escribe results/f52a/population_summary.txt con:
- instancias y familias elegibles en R y D, por fuente (GLOBALLib = U1, COCONUT = U2), antes y después de la reserva;
- todas las exclusiones de COCONUT con su motivo (validación, duplicados, cribado y, para los INFEASIBLE, si el
  defecto del modelo fuente está certificado o no);
- familias completamente nuevas frente a familias relacionadas con desarrollo o con corridas previas de V2;
- composición de E y H;
- recuento de familias con las dos agrupaciones de Hock-Schittkowski (principal: cada problema es su familia;
  sensibilidad: todas en una familia «hs»).

usage (from experiments/):  python3 -I lsmear_f5/f52a/f52a_population_summary.py
"""
import collections, csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..', 'results', 'f52a')
val = list(csv.DictReader(open(os.path.join(R, 'validation.csv'))))
pop = list(csv.DictReader(open(os.path.join(R, 'population.csv'))))
cert = {}
p = os.path.join(R, 'screen_infeasible_cert.tsv')
if os.path.exists(p):
    for r in csv.DictReader(open(p), delimiter='\t'):
        if not r['constraint']: cert[r['inst']] = r['status']
L = ['# F5-2a: resumen de la población de F5-2 (descriptivo; la selección la hizo f52a_select.py)', '']

# ---- exclusions of COCONUT ----
L.append('## Exclusiones de COCONUT (98 archivos)')
cnt = collections.Counter()


def category(why):
    for pre, cat in (('SUCCESS con', 'resuelta con < 50 celdas'), ('SUCCESS, LP', 'resuelta con LP < 50 %'),
                     ('TIME_OUT, LP', 'TIME_OUT con LP < 50 %'), ('mismo grupo', 'otro representante del grupo'),
                     ('familia', 'tope por familia'), ('estado ', '')):
        if why.startswith(pre): return cat or why.split(';')[0]
    return why.split(';')[0]


for r in val:
    if r['use'].startswith('excluida'):
        L.append(f"  {r['inst']}: {r['use']}"); cnt['validación o duplicado'] += 1
    elif r['use'].startswith('validación'):
        L.append(f"  {r['inst']}: solo validación (compartida con GLOBALLib)"); cnt['solo validación'] += 1
for r in pop:
    if r['source'] != 'U2' or r['decision'] != 'fuera': continue
    why = r['reason']
    if r['status'] == 'INFEASIBLE':
        c = cert.get(r['inst'], 'sin evaluar')
        why += ('; defecto del modelo fuente CERTIFICADO (texto del .nl, aritmética exacta)' if c == 'CERTIFICADO'
                else f'; infactibilidad demostrada por IBEX sobre el .bch; certificado independiente del texto: {c}')
    L.append(f"  {r['inst']}: cribado -> {why}")
    cnt['cribado: ' + category(r['reason'])] += 1
L.append('  recuento: ' + ', '.join(f'{k} {v}' for k, v in sorted(cnt.items())))
L.append('')


def fam_kind(r):
    c = r['contact'].strip()
    if not c: return 'nueva'
    if 'desarrollo' in c or 'himmel16' in c: return 'relacionada con desarrollo'
    return 'contacto con V2 (F4-2 E)'


el = pre = [r for r in pop if r['decision'] in ('E', 'H')]
L.append('## Elegibles (tras representante por grupo y topes), antes de separar la reserva')
for src, name in (('U1', 'GLOBALLib'), ('U2', 'COCONUT'), (None, 'total')):
    rs = [r for r in pre if src is None or r['source'] == src]
    for s in ('R', 'D'):
        x = [r for r in rs if r['cls'] == s]
        L.append(f"  {name:9s} {s}: {len(x):3d} instancias, {len({(r['source'], r['family']) for r in x}):3d} familias "
                 f"(principal), {len({(r['source'], r['family_hs']) for r in x}):3d} (hs unidas)")
L.append('')

L.append('## Familias elegibles por tipo (principal)')
fams = {}
for r in pre: fams[(r['source'], r['family'])] = (fam_kind(r), r['decision'])
for k in ('nueva', 'relacionada con desarrollo', 'contacto con V2 (F4-2 E)'):
    fs = sorted(f for f, v in fams.items() if v[0] == k)
    L.append(f"  {k}: {len(fs)}: " + ', '.join(f'{f[1]} ({f[0]})' for f in fs))
L.append('')

for k in ('E', 'H'):
    rs = sorted([r for r in el if r['decision'] == k], key=lambda r: (r['cls'], r['source'], r['family'], r['inst']))
    L.append(f'## Conjunto {k}: {len(rs)} instancias')
    for s in ('R', 'D'):
        x = [r for r in rs if r['cls'] == s]
        by = collections.Counter(r['source'] for r in x)
        L.append(f"  {s}: {len(x)} instancias (GLOBALLib {by['U1']}, COCONUT {by['U2']}); familias: principal "
                 f"{len({(r['source'], r['family']) for r in x})}, hs unidas {len({(r['source'], r['family_hs']) for r in x})}; "
                 f"nuevas {len({(r['source'], r['family']) for r in x if fam_kind(r) == 'nueva'})}")
    for r in rs:
        L.append(f"    {r['cls']} {r['inst']:12s} {'GLOBALLib' if r['source'] == 'U1' else 'COCONUT':9s} "
                 f"familia={r['family']:12s} hs={r['family_hs']:10s} {fam_kind(r):27s} {r['status']:9s} "
                 f"celdas={r['cells']:>7s} t={float(r['time']):6.2f} LP={float(r['lp']):.2f}")
    L.append('')
er = [r for r in el if r['decision'] == 'E' and r['cls'] == 'R']
sizes = collections.Counter(collections.Counter((r['source'], r['family']) for r in er).values())
sizes_hs = collections.Counter(collections.Counter((r['source'], r['family_hs']) for r in er).values())
L.append(f"K (familias R en E): principal {len({(r['source'], r['family']) for r in er})}, tamaños {dict(sorted(sizes.items()))}; "
         f"hs unidas {len({(r['source'], r['family_hs']) for r in er})}, tamaños {dict(sorted(sizes_hs.items()))}")
# A3.5: an INFEASIBLE in the screen without an independent certificate leaves the population conditional
unexpl = sorted(r['inst'] for r in pop if r['source'] == 'U2' and r['status'] == 'INFEASIBLE'
                and cert.get(r['inst']) != 'CERTIFICADO')
L.insert(1, 'ESTADO DE LA POBLACIÓN: ' + (f"CONDICIONAL: {len(unexpl)} INFEASIBLE no explicado(s): {', '.join(unexpl)}; "
                                       'no se usa para F5-2 hasta que el equipo los revise (A3.5)' if unexpl
                                       else 'DEFINITIVA (ningún INFEASIBLE no explicado en el cribado; A3.5)'))
open(os.path.join(R, 'population_summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
