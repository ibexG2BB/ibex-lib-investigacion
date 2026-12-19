"""F5-2a: classify the V1-only screen of COCONUT and freeze the F5-2 population (PREREG_F5-2a.md sections 6-8).
Reads runner outputs only; runs nothing. Written and hashed BEFORE the screen was run.

usage (from experiments/):  python3 -I lsmear_f5/f52a/f52a_select.py
reads   lsmear_f5/results/f52a/validation.csv, screen_s1_t60.tsv
        lsmear_f5/results/f52_design/pool_reserve_v1info.csv     (U1: GLOBALLib reserve of F5-1, V1 screens only)
        existing V1 screens of GLOBALLib (D3 flag only)
writes  lsmear_f5/results/f52a/population.csv   one row per instance of U1 and per screened COCONUT instance
        lsmear_f5/results/f52a/population.txt   report (classes, groups, caps, holdout, D3 flags, sha256)
        lsmear_f5/f52a/lists/F52_E.txt, F52_H.txt  frozen paths (relative to the repository root), sha256 order
"""
import collections, csv, hashlib, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lsmear_f4', 'f42_design'))
import f52a_lib as C
import f42_lib as L

EXP = os.path.abspath(os.path.join(HERE, '..', '..'))
R = os.path.join(HERE, '..', 'results', 'f52a')
MIN_CELLS, MIN_LP = 50, 0.5                 # F4-2a rule (f42a_select.py)
MAX_PER_FAMILY, MAX_D_PER_FAMILY = 3, 2     # PREREG §8.3
os.chdir(EXP)
files = L.inventory('../benchs/optim')

# ---------------- U2: COCONUT ----------------
val = {r['inst']: r for r in csv.DictReader(open(os.path.join(R, 'validation.csv')))}
cand = [l.strip().split('/')[-1][:-4] for l in open(os.path.join(HERE, 'lists', 'screen_candidates.txt'))
        if l.strip() and not l.startswith('#')]
assert sorted(cand) == sorted(n for n, r in val.items() if r['use'] == 'candidata al cribado')
scr = L.parse(os.path.join(R, 'screen_s1_t60.tsv'))
assert set(scr) == set(cand), (set(cand) - set(scr), set(scr) - set(cand))
for d in scr.values():
    if d['status'] == 'CRASH': continue
    assert d['v2'] == '0' and d['v2n'] == '0', 'a V2/V2-N run in the screen'
    assert float(d['seed']) == 1 and float(d['timeout']) == 60
    assert int(d['lsm_v2n_act']) == 0 and int(d['lsm_v2_rc_fail']) == 0
    assert d['file'].startswith('experiments/lsmear_f5/f52a/bch/')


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
    d = scr[n]; c, why = classify(d)
    rows[n] = dict(inst=n, source='U2', path=f'experiments/lsmear_f5/f52a/bch/{n}.bch', group=C.group(n),
                   family=C.family(n), family_hs=C.family_hs_merged(n),
                   contact=C.CONTACT_FAMILIES.get(C.family(n), ''), status=d['status'],
                   cells=d.get('nb_cells', ''), time=d.get('time', ''),
                   lp=f"{L.lp_frac(d):.4f}" if d['status'] != 'CRASH' else '', nvar=d.get('nvar', ''),
                   nctr=d.get('nctr', ''), uplo=d.get('uplo', ''), loup=d.get('loup', ''),
                   cls=c, decision='fuera' if c == 'out' else '', reason=why, sha=C.sha(n))
# one representative per reformulation group among the qualifying files (unsuffixed name first, then sha256)
qual = collections.defaultdict(list)
for n, r in rows.items():
    if r['cls'] != 'out': qual[r['group']].append(n)
for g, ms in qual.items():
    ms = sorted(ms, key=lambda m: (C.suffixed(m), C.sha(m)))
    for m in ms[1:]: rows[m].update(decision='fuera', reason=f'mismo grupo ({g}) que {ms[0]}, que lo representa')

# ---------------- U1: GLOBALLib reserve (F4-2 rule on the existing V1 screens, as in f52_pool_count.py) -------
u1src = list(csv.DictReader(open('lsmear_f5/results/f52_design/pool_reserve_v1info.csv')))
u1 = []
for r in sorted(u1src, key=lambda r: (r['group'], r['suf'] == 'True', r['sha'])):
    if r['group_contact'] == 'True' or r['status'] == '': continue
    lp, cells = float(r['lp']), int(r['cells'])
    c = 'R' if (r['status'] == 'SUCCESS' and cells >= MIN_CELLS and lp >= MIN_LP) else \
        ('D' if (r['status'] == 'TIME_OUT' and lp >= MIN_LP) else 'out')
    if c == 'out' or any(x['group'] == r['group'] for x in u1): continue
    u1.append(dict(inst=r['inst'], source='U1', path=f"benchs/optim/{files[r['inst']][0]}/{r['inst']}.bch",
                   group=r['group'], family=r['family'], family_hs=r['family'],
                   contact=('desarrollo' if r['fam_dev'] == 'True' else '') +
                           (' contacto V2' if r['fam_contact'] == 'True' else ''),
                   status=r['status'], cells=r['cells'], time=r['time'], lp=f"{lp:.4f}", nvar=r['nvar'],
                   nctr=r['nctr'], uplo='', loup='', cls=c, decision='', reason=f"cribado {r['screen']}",
                   sha=L.sha(r['inst'])))
for r in u1: rows[r['inst']] = r
assert not set(r['inst'] for r in u1) & set(cand)

# ---------------- caps per family on U1 u U2 (PREREG §8.3), sha256 order ----------------
elig = [r for r in rows.values() if r['cls'] != 'out' and r['decision'] == '']
fam_n, fam_d = collections.Counter(), collections.Counter()
for r in sorted(elig, key=lambda r: (r['family'], r['sha'])):
    f = (r['source'], r['family'])
    if fam_n[f] >= MAX_PER_FAMILY:
        r.update(decision='fuera', reason=f"familia {r['family']} ya tiene {MAX_PER_FAMILY}")
    elif r['cls'] == 'D' and fam_d[f] >= MAX_D_PER_FAMILY:
        r.update(decision='fuera', reason=f"familia {r['family']} ya tiene {MAX_D_PER_FAMILY} en D")
    else:
        fam_n[f] += 1; fam_d[f] += r['cls'] == 'D'; r['decision'] = 'elegible'
elig = [r for r in elig if r['decision'] == 'elegible']

# ---------------- holdout H (PREREG §8.4) ----------------
fams = collections.defaultdict(list)
for r in elig: fams[(r['source'], r['family'])].append(r)
strata = collections.defaultdict(list)
for (src, f), rs in fams.items():
    if any(r['contact'] for r in rs): continue          # families with contact never go to H
    strata[(src, any(r['cls'] == 'R' for r in rs))].append(f)
H = set()
for key, fl in sorted(strata.items()):
    fl = sorted(fl, key=C.holdout_key)
    H.update((key[0], f) for f in fl[:math.floor(len(fl) / 3 + 0.5)])
for r in elig: r['decision'] = 'H' if (r['source'], r['family']) in H else 'E'

# ---------------- D3 flag: COCONUT optimum equal to a GLOBALLib optimum with the same nvar --------------------
glob = {}
for fn in ['lbhist/results/screen_base_s1_t30.tsv', 'lsmear_f2/results/screen_base_f2_s1_t30.tsv',
           'lsmear_f4/results/f42a_pool_s1_t60.tsv', 'lsmear_f4/results/f42a_IE_s1_t60.tsv']:
    for n, d in L.parse(fn).items():
        if d['status'] in ('SUCCESS', 'TIME_OUT', 'UNREACHED_PREC'): glob.setdefault(n, []).append(d)
d3 = []
for n in cand:
    d = scr[n]
    if d['status'] not in ('SUCCESS', 'TIME_OUT', 'UNREACHED_PREC') or not math.isfinite(float(d['loup'])): continue
    a = (float(d['uplo']), float(d['loup']))
    for m, ds in glob.items():
        for e in ds:
            nv = e.get('nvar') or (str(e['loup_point'].count(';') + 1) if e.get('loup_point') else '')
            if nv != d['nvar'] or not math.isfinite(float(e['loup'])): continue
            b = (float(e['uplo']), float(e['loup']))
            if max(a[0], b[0]) <= min(a[1], b[1]) and abs(a[1] - b[1]) <= 1e-6 * max(1.0, abs(a[1]), abs(b[1])):
                d3.append((n, m, a, b)); break
for n in {x[0] for x in d3}:
    rows[n]['reason'] = (rows[n]['reason'] + '; ' if rows[n]['reason'] else '') + 'D3: ' + \
        ','.join(sorted({x[1] for x in d3 if x[0] == n}))

# ---------------- outputs ----------------
cols = ['inst', 'source', 'path', 'group', 'family', 'family_hs', 'contact', 'status', 'cells', 'time', 'lp', 'nvar',
        'nctr', 'uplo', 'loup', 'cls', 'decision', 'reason', 'sha']
allrows = sorted(rows.values(), key=lambda r: (r['source'], r['inst']))
with open(os.path.join(R, 'population.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(allrows)
os.makedirs(os.path.join(HERE, 'lists'), exist_ok=True)
out = {}
for k in ('E', 'H'):
    ps = [r['path'] for r in sorted([r for r in elig if r['decision'] == k], key=lambda r: r['sha'])]
    txt = f'# F5-2 conjunto {k} (congelado por f52a_select.py; PREREG_F5-2a.md §8)\n' + '\n'.join(ps) + '\n'
    p = os.path.join(HERE, 'lists', f'F52_{k}.txt'); open(p, 'w').write(txt)
    out[k] = hashlib.sha256(txt.encode()).hexdigest()


def table(rs):
    return '\n'.join(f"  {r['inst']:12s} {r['source']} {r['cls']} fam={r['family']:12s} fam_hs={r['family_hs']:10s} "
                     f"{r['status']:9s} celdas={r['cells']:>7s} t={float(r['time']):7.2f} LP={r['lp']} "
                     f"nvar={r['nvar']} {('[' + r['contact'].strip() + ']') if r['contact'] else ''}" for r in rs)


L2 = ['# F5-2a: población de F5-2 (PREREG_F5-2a.md §6-§8). Solo V1; ninguna corrida de V2.',
      f'U2 (COCONUT): {len(cand)} candidatas cribadas', 'clases U2: ' +
      ', '.join(f'{k} {v}' for k, v in collections.Counter(rows[n]['cls'] for n in cand).items()),
      'motivos de exclusión en U2 (cribado):']
for n in cand:
    r = rows[n]
    if r['decision'] == 'fuera': L2.append(f"  {n}: {r['reason']}")
L2.append(f"U1 (GLOBALLib, reserva de F5-1): {len(u1)} representantes (R {sum(r['cls'] == 'R' for r in u1)}, "
          f"D {sum(r['cls'] == 'D' for r in u1)})")
for r in u1:
    if r['decision'] == 'fuera': L2.append(f"  {r['inst']}: {r['reason']}")
for k in ('E', 'H'):
    rs = sorted([r for r in elig if r['decision'] == k], key=lambda r: (r['source'], r['cls'], r['family'], r['sha']))
    nf = len({(r['source'], r['family']) for r in rs})
    nfh = len({(r['source'], r['family_hs']) for r in rs})
    L2.append(f"\n## {k}: {len(rs)} instancias (R {sum(r['cls'] == 'R' for r in rs)}, D "
              f"{sum(r['cls'] == 'D' for r in rs)}), {nf} familias (regla principal), {nfh} con hs unidas; "
              f"R: {len({(r['source'], r['family']) for r in rs if r['cls'] == 'R'})} familias; sha256 lista {out[k]}")
    L2.append(table(rs))
L2.append('\nestratos de la reserva (fuente, la familia tiene R): k familias sin contacto -> a H')
for key, fl in sorted(strata.items()):
    L2.append(f"  {key}: k={len(fl)} -> H={math.floor(len(fl) / 3 + 0.5)}: "
              f"{', '.join(f for f in sorted(fl, key=C.holdout_key)[:math.floor(len(fl) / 3 + 0.5)])}")
L2.append('\nD3 (bandera; óptimo de COCONUT igual al de una instancia GLOBALLib con el mismo nvar; se revisa a mano):')
L2 += [f"  {n} ~ {m}: COCONUT [{a[0]:.10g}, {a[1]:.10g}] GLOBALLib [{b[0]:.10g}, {b[1]:.10g}]"
       for n, m, a, b in d3] or ['  ninguna']
L2.append('\nsha256 de entradas:')
for p in [os.path.join(R, 'validation.csv'), os.path.join(R, 'screen_s1_t60.tsv'),
          'lsmear_f5/results/f52_design/pool_reserve_v1info.csv']:
    L2.append(f"  {hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {os.path.relpath(p, EXP)}")
open(os.path.join(R, 'population.txt'), 'w').write('\n'.join(L2) + '\n')
print('\n'.join(L2))
