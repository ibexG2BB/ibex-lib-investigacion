"""F5-3a: clasifica el cribado solo con V1 de MINLPLib y congela la parte nueva de la población (PREREG_F5-3a.md §7).
Lee salidas del runner; no corre nada. Escrito y con hash ANTES del cribado. Las reglas son las de F5-2a
(f52a_select.py) sin cambios; solo cambian la fuente (U3 = MINLPLib) y la familia (regla principal de F5-3a).

usage (from experiments/):  python3 -I lsmear_f5/f53a/f53a_select.py
lee     lsmear_f5/results/f53a/validation.csv, families.csv, screen_s1_t60.tsv
        cribados V1 existentes de GLOBALLib y COCONUT (solo para la bandera D3)
escribe lsmear_f5/results/f53a/population.csv, population.txt
        lsmear_f5/f53a/lists/F53_E.txt, F53_H.txt (rutas desde la raíz del repositorio, orden sha256)
Las listas F52_E.txt y F52_H.txt de F5-2 no se tocan.
"""
import collections, csv, hashlib, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lsmear_f4', 'f42_design'))
import f53a_lib as M
import f42_lib as L

EXP = os.path.abspath(os.path.join(HERE, '..', '..'))
R = os.path.join(HERE, '..', 'results', 'f53a')
MIN_CELLS, MIN_LP = 50, 0.5                 # regla de F4-2a y F5-2a
MAX_PER_FAMILY, MAX_D_PER_FAMILY = 3, 2     # PREREG_F5-2a §8.3
os.chdir(EXP)
F52 = {'lsmear_f5/f52a/lists/F52_E.txt': 'afed1fada6a1fa23eb7e36e15785cb1b5ea9aee3ced5eacc372f90f53e15ae15',
       'lsmear_f5/f52a/lists/F52_H.txt': '3ac93264aa8c687f923718eb38bf145aa56cba6797761594b74400eb3cf4fa8e'}
for p, h in F52.items():
    assert hashlib.sha256(open(p, 'rb').read()).hexdigest() == h, f'{p} cambió'

val = {r['inst']: r for r in csv.DictReader(open(os.path.join(R, 'validation.csv')))}
fam = {r['name']: r for r in csv.DictReader(open(os.path.join(R, 'families.csv')))}
cand = [l.strip().split('/')[-1][:-4] for l in open(os.path.join(HERE, 'lists', 'screen_validated.txt'))
        if l.strip() and not l.startswith('#')]
assert sorted(cand) == sorted(n for n, r in val.items() if r['use'] == 'candidata al cribado')
scr = L.parse(os.path.join(R, 'screen_s1_t60.tsv'))
assert set(scr) == set(cand), (set(cand) - set(scr), set(scr) - set(cand))
for d in scr.values():
    if d['status'] == 'CRASH': continue
    assert d['v2'] == '0' and d['v2n'] == '0', 'a V2/V2-N run in the screen'
    assert float(d['seed']) == 1 and float(d['timeout']) == 60
    assert int(d['lsm_v2n_act']) == 0 and int(d['lsm_v2_rc_fail']) == 0
    assert d['file'].startswith('experiments/lsmear_f5/f53a/bch/')


def classify(d):
    st = d['status']
    if st == 'TIME_OUT':
        return ('D', '') if L.lp_frac(d) >= MIN_LP else ('out', f'TIME_OUT, LP {L.lp_frac(d):.2f} < {MIN_LP}')
    if st == 'SUCCESS':
        if int(d['nb_cells']) < MIN_CELLS: return ('out', f"SUCCESS con {d['nb_cells']} < {MIN_CELLS} celdas")
        if L.lp_frac(d) < MIN_LP: return ('out', f'SUCCESS, LP {L.lp_frac(d):.2f} < {MIN_LP}')
        return ('R', '')
    return ('out', f'estado {st}')


rows = {}
for n in cand:
    d = scr[n]; c, why = classify(d); f = fam[n]
    rows[n] = dict(inst=n, source='U3', path=f'experiments/lsmear_f5/f53a/bch/{n}.bch', group=M.group(n),
                   family=f['family'], family_s1=f['family_s1'], family_s2=f['family_s2'], family_f53v=f['family_f53v'],
                   status=d['status'], cells=d.get('nb_cells', ''), time=d.get('time', ''),
                   lp=f"{L.lp_frac(d):.4f}" if d['status'] != 'CRASH' else '', nvar=d.get('nvar', ''),
                   nctr=d.get('nctr', ''), uplo=d.get('uplo', ''), loup=d.get('loup', ''),
                   cls=c, decision='fuera' if c == 'out' else '', reason=why, sha=M.sha(n))
# un representante por grupo de reformulación entre las que califican (sin variante primero, luego sha256)
qual = collections.defaultdict(list)
for n, r in rows.items():
    if r['cls'] != 'out': qual[r['group']].append(n)
for g, ms in qual.items():
    ms = sorted(ms, key=lambda m: (M.suffixed(m), M.sha(m)))
    for m in ms[1:]: rows[m].update(decision='fuera', reason=f'mismo grupo ({g}) que {ms[0]}, que lo representa')

# topes por familia (orden sha256)
elig = [r for r in rows.values() if r['cls'] != 'out' and r['decision'] == '']
fam_n, fam_d = collections.Counter(), collections.Counter()
for r in sorted(elig, key=lambda r: (r['family'], r['sha'])):
    f = r['family']
    if fam_n[f] >= MAX_PER_FAMILY: r.update(decision='fuera', reason=f"familia {f} ya tiene {MAX_PER_FAMILY}")
    elif r['cls'] == 'D' and fam_d[f] >= MAX_D_PER_FAMILY:
        r.update(decision='fuera', reason=f"familia {f} ya tiene {MAX_D_PER_FAMILY} en D")
    else:
        fam_n[f] += 1; fam_d[f] += r['cls'] == 'D'; r['decision'] = 'elegible'
elig = [r for r in elig if r['decision'] == 'elegible']

# reserva H: todas las familias de U3 son nuevas (sin contacto); estratos por «la familia tiene R»
fams = collections.defaultdict(list)
for r in elig: fams[r['family']].append(r)
strata = collections.defaultdict(list)
for f, rs in fams.items(): strata[any(r['cls'] == 'R' for r in rs)].append(f)
H = set()
for key, fl in sorted(strata.items()):
    fl = sorted(fl, key=M.holdout_key)
    H.update(fl[:math.floor(len(fl) / 3 + 0.5)])
for r in elig: r['decision'] = 'H' if r['family'] in H else 'E'

# D3 (bandera para revisión manual): óptimo igual al de una instancia ya cribada de GLOBALLib o COCONUT, mismo nvar
prev = {}
for fn in ['lbhist/results/screen_base_s1_t30.tsv', 'lsmear_f2/results/screen_base_f2_s1_t30.tsv',
           'lsmear_f4/results/f42a_pool_s1_t60.tsv', 'lsmear_f4/results/f42a_IE_s1_t60.tsv',
           'lsmear_f5/results/f52a/screen_s1_t60.tsv']:
    for n, d in L.parse(fn).items():
        if d['status'] in ('SUCCESS', 'TIME_OUT', 'UNREACHED_PREC'): prev.setdefault(n, []).append(d)
d3 = []
for n in cand:
    d = scr[n]
    if d['status'] not in ('SUCCESS', 'TIME_OUT', 'UNREACHED_PREC') or not math.isfinite(float(d['loup'])): continue
    a = (float(d['uplo']), float(d['loup']))
    for m, ds in prev.items():
        for e in ds:
            nv = e.get('nvar') or (str(e['loup_point'].count(';') + 1) if e.get('loup_point') else '')
            if nv != d['nvar'] or not math.isfinite(float(e['loup'])): continue
            b = (float(e['uplo']), float(e['loup']))
            if max(a[0], b[0]) <= min(a[1], b[1]) and abs(a[1] - b[1]) <= 1e-6 * max(1.0, abs(a[1]), abs(b[1])):
                d3.append((n, m, a, b)); break
for n in {x[0] for x in d3}:
    rows[n]['reason'] = (rows[n]['reason'] + '; ' if rows[n]['reason'] else '') + 'D3: ' + \
        ','.join(sorted({x[1] for x in d3 if x[0] == n}))

# salidas
cols = ['inst', 'source', 'path', 'group', 'family', 'family_s1', 'family_s2', 'family_f53v', 'status', 'cells', 'time',
        'lp', 'nvar', 'nctr', 'uplo', 'loup', 'cls', 'decision', 'reason', 'sha']
allrows = sorted(rows.values(), key=lambda r: r['inst'])
with open(os.path.join(R, 'population.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(allrows)
out = {}
for k in ('E', 'H'):
    ps = [r['path'] for r in sorted([r for r in elig if r['decision'] == k], key=lambda r: r['sha'])]
    txt = f'# F5-3a: parte nueva (MINLPLib) del conjunto {k} (congelada por f53a_select.py; PREREG_F5-3a.md §7)\n' + \
        '\n'.join(ps) + '\n'
    p = os.path.join(HERE, 'lists', f'F53_{k}.txt'); open(p, 'w').write(txt)
    out[k] = hashlib.sha256(txt.encode()).hexdigest()


def table(rs):
    return '\n'.join(f"  {r['inst']:28s} {r['cls']} fam={r['family']:16s} S1={r['family_s1']:12s} S2={r['family_s2']:10s} "
                     f"{r['status']:9s} celdas={r['cells']:>7s} t={float(r['time'] or 0):6.2f} LP={r['lp']} nvar={r['nvar']}"
                     for r in rs)


T = ['# F5-3a: población nueva de MINLPLib (PREREG_F5-3a.md §7). Solo V1; ninguna corrida de V2.',
     f'U3 (MINLPLib): {len(cand)} candidatas validadas cribadas en '
     f"{len({rows[n]['family'] for n in cand})} familias principales",
     'clases: ' + ', '.join(f'{k} {v}' for k, v in sorted(collections.Counter(rows[n]['cls'] for n in cand).items())),
     'estados: ' + ', '.join(f'{k} {v}' for k, v in sorted(collections.Counter(rows[n]['status'] for n in cand).items())),
     f"familias con al menos una R (antes de reserva): {len({r['family'] for r in elig if r['cls'] == 'R'})}; "
     f"solo D: {len({r['family'] for r in elig}) - len({r['family'] for r in elig if r['cls'] == 'R'})}",
     '', 'exclusiones en el cribado y la selección:']
T += [f"  {n}: {rows[n]['reason']}" for n in sorted(cand) if rows[n]['decision'] == 'fuera']
for k in ('E', 'H'):
    rs = sorted([r for r in elig if r['decision'] == k], key=lambda r: (r['cls'], r['family'], r['sha']))
    T.append(f"\n## {k} nueva: {len(rs)} instancias (R {sum(r['cls'] == 'R' for r in rs)}, D "
             f"{sum(r['cls'] == 'D' for r in rs)}), {len({r['family'] for r in rs})} familias; R: "
             f"{len({r['family'] for r in rs if r['cls'] == 'R'})} familias; sha256 lista {out[k]}")
    T.append(table(rs))
T.append('\nestratos de la reserva (la familia tiene R): k familias -> a H, orden sha256("F5-3|holdout|" + familia)')
for key, fl in sorted(strata.items()):
    T.append(f"  {key}: k={len(fl)} -> H={math.floor(len(fl) / 3 + 0.5)}: "
             f"{', '.join(sorted(fl, key=M.holdout_key)[:math.floor(len(fl) / 3 + 0.5)])}")
T.append('\nD3 (bandera; mismo óptimo y nvar que una instancia ya cribada; se revisa leyendo los dos modelos):')
T += [f"  {n} ~ {m}: MINLPLib [{a[0]:.10g}, {a[1]:.10g}] previa [{b[0]:.10g}, {b[1]:.10g}]" for n, m, a, b in d3] or ['  ninguna']
T.append('\nsha256 de entradas:')
for p in [os.path.join(R, 'validation.csv'), os.path.join(R, 'families.csv'), os.path.join(R, 'screen_s1_t60.tsv')]:
    T.append(f"  {hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {os.path.relpath(p, EXP)}")
open(os.path.join(R, 'population.txt'), 'w').write('\n'.join(T) + '\n')
print('\n'.join(T))
