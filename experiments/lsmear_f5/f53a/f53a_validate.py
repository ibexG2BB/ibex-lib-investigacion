"""F5-3a: aplica los criterios de validación de F5-2a (PREREG_F5-2a.md §4 y §6, sin cambios; PREREG_F5-3a.md §5) a
las salidas de run_f53a_convert.sh, sin ningún resultado de optimización.

- V-a: nl2bch termina con código 0 (código 3: operador no admitido, motivo en el .json).
- V-b: nlcheck structural_ok.
- V-c: 300 puntos, semilla 20261219; >= 30 válidos por función; max_disc <= 1e-8; domain_mismatch = 0;
       asl_err_ibex_ok = 0.
- D2 (duplicados): firma igual (nvar, multiconjunto de dominios, objetivo en los dos puntos de prueba) a un archivo de
  benchs/optim o de COCONUT ya convertido -> 'posible'; si además coinciden nctr, neq y la firma de restricciones ->
  'confirmado'. Ambos excluyen. Dentro de MINLPLib: se conserva un representante (nombre sin variante primero,
  luego sha256).
Las del G2 análogo (lists/g2_converted.txt) son duplicados esperados: se usan solo para validar.

usage (from experiments/):  python3 -I lsmear_f5/f53a/f53a_validate.py
escribe lsmear_f5/results/f53a/validation.csv, validation_summary.txt y lsmear_f5/f53a/lists/screen_validated.txt
"""
import collections, csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f53a_lib as M

R = os.path.join(HERE, '..', 'results', 'f53a')
R52 = os.path.join(HERE, '..', 'results', 'f52a')
MAX_DISC, MIN_VALID = 1e-8, 30
rd = lambda p: [l.strip() for l in open(p) if l.strip() and not l.startswith('#')]  # noqa: E731
NAMES = rd(os.path.join(HERE, 'lists', 'download_nl.txt'))
G2 = [os.path.basename(p)[:-4] for p in rd(os.path.join(HERE, 'lists', 'g2_converted.txt'))]
CAND = [os.path.basename(p)[:-4] for p in rd(os.path.join(HERE, 'lists', 'screen_candidates.txt'))]
assert sorted(NAMES) == sorted(set(G2) | set(CAND))
fam = {r['name']: r for r in csv.DictReader(open(os.path.join(R, 'families.csv')))}


def load(p):
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return None


def sigs(fn):
    out = {}
    for row in csv.reader(open(fn), delimiter='\t'):
        if len(row) < 9: continue
        n = os.path.basename(row[0])[:-4]
        out.setdefault(n, []).append(dict(path=row[0], nvar=row[1], nctr=row[2], neq=row[3], nineq=row[4],
                                          dom=row[5], ga=row[6], gb=row[7], cs=row[8]))
    return out


used = [(n, s) for fn in ('sig_benchs.tsv', 'sig_coconut.tsv') for n, ss in sigs(os.path.join(R52, fn)).items() for s in ss]
sm = sigs(os.path.join(R, 'sig_minlplib.tsv'))


def dup_status(n):
    """D2 frente a benchs/optim y COCONUT: 'confirmado' / 'posible' / '' y la lista de coincidencias."""
    if n not in sm: return '', []
    s = sm[n][0]; conf, pos = [], []
    for m, t in used:
        if (s['nvar'], s['dom'], s['ga'], s['gb']) == (t['nvar'], t['dom'], t['ga'], t['gb']):
            (conf if (s['nctr'], s['neq'], s['cs']) == (t['nctr'], t['neq'], t['cs']) else pos).append(m)
    return ('confirmado' if conf else ('posible' if pos else '')), conf + pos


rows = []
for n in NAMES:
    conv = load(os.path.join(R, 'convert', n + '.json')) or {}
    cexit = open(os.path.join(R, 'convert', n + '.exit')).read().strip()
    chk = load(os.path.join(R, 'check', n + '.json'))
    kp = os.path.join(R, 'check', n + '.exit')
    kexit = open(kp).read().strip() if os.path.exists(kp) else ''
    reason = ''
    if cexit == '3': reason = 'excluida por nl2bch: ' + conv.get('motivo', '')
    elif cexit != '0':
        err = open(os.path.join(R, 'convert', n + '.out')).read().strip().splitlines()
        reason = 'el lector falla: ' + (err[-1][:120] if err else f'código {cexit}')
    elif chk is None or kexit not in ('0',):
        reason = f'nlcheck no termina (código {kexit})' + (f": {chk.get('verdict')}" if chk else '')
    elif not chk.get('structural_ok'):
        reason = 'V-b: estructura distinta'
    else:
        per = chk['per_function']
        bad = []
        if min(p[0] for p in per) < MIN_VALID: bad.append(f"menos de {MIN_VALID} puntos válidos (mín {min(p[0] for p in per)})")
        if float(chk['max_disc']) > MAX_DISC: bad.append(f"max_disc {float(chk['max_disc']):.3g} > {MAX_DISC:g}")
        if chk['domain_mismatch'] > 0: bad.append(f"domain_mismatch {chk['domain_mismatch']}")
        if chk['asl_err_ibex_ok'] > 0: bad.append(f"asl_err_ibex_ok {chk['asl_err_ibex_ok']}")
        if bad: reason = 'V-c: ' + '; '.join(bad)
    validated = reason == ''
    dstat, dm = dup_status(n) if validated else ('', [])
    rows.append(dict(inst=n, g2=n in G2, group=M.group(n), family=fam[n]['family'] if n in fam else '',
                     n_var=conv.get('n_var', ''), n_con=conv.get('n_con', ''), n_eq=conv.get('n_eq', ''),
                     n_range=conv.get('n_range', ''), n_defvar=conv.get('n_defvar', ''), objtype=conv.get('objtype', ''),
                     nl2bch_exit=cexit, nlcheck_exit=kexit, max_disc=(chk or {}).get('max_disc', ''),
                     min_valid=(chk or {}).get('min_valid', ''), domain_mismatch=(chk or {}).get('domain_mismatch', ''),
                     asl_err_ibex_ok=(chk or {}).get('asl_err_ibex_ok', ''), validated=validated, reason=reason,
                     dup=dstat, dup_with=','.join(dm), use=''))

# D2 dentro de MINLPLib, entre candidatas validadas y sin duplicado externo
inner = collections.defaultdict(list)
for r in rows:
    if r['g2'] or not r['validated'] or r['dup'] or r['inst'] not in sm: continue
    s = sm[r['inst']][0]; inner[(s['nvar'], s['dom'], s['ga'], s['gb'])].append(r['inst'])
inner_rep = {}
for cl in inner.values():
    cl = sorted(cl, key=lambda m: (M.suffixed(m), M.sha(m)))
    for m in cl[1:]:
        s, t = sm[m][0], sm[cl[0]][0]
        inner_rep[m] = ('confirmado' if (s['nctr'], s['neq'], s['cs']) == (t['nctr'], t['neq'], t['cs']) else 'posible', cl[0])
for r in rows:
    n = r['inst']
    if r['g2']: r['use'] = 'validación (G2 análogo)'
    elif not r['validated']: r['use'] = 'excluida: ' + r['reason']
    elif r['dup']: r['use'] = f"excluida: duplicado {r['dup']} de {r['dup_with']}"
    elif n in inner_rep: r['use'] = f'excluida: duplicado {inner_rep[n][0]} de {inner_rep[n][1]} (dentro de MINLPLib)'
    else: r['use'] = 'candidata al cribado'

with open(os.path.join(R, 'validation.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
scr = sorted([r['inst'] for r in rows if r['use'] == 'candidata al cribado'], key=M.sha)
rel = os.path.relpath(HERE, os.path.join(HERE, '..', '..', '..'))
open(os.path.join(HERE, 'lists', 'screen_validated.txt'), 'w').write(
    '# F5-3a: candidatas VALIDADAS y sin duplicado (f53a_validate.py); se criban solo con V1\n'
    + '\n'.join(f'{rel}/bch/{n}.bch' for n in scr) + '\n')

c = collections.Counter(r['use'].split(':')[0] for r in rows)
L = ['# F5-3a: validación de la conversión de MINLPLib (criterios de F5-2a sin cambios; PREREG_F5-3a.md §5)', '',
     f'archivos .nl: {len(rows)} ({len(CAND)} candidatas, {len(G2)} del G2 análogo)',
     f"convertidos por nl2bch: {sum(r['nl2bch_exit'] == '0' for r in rows)}",
     f"VALIDADOS (V-a, V-b, V-c): {sum(r['validated'] for r in rows)}", '', 'uso:']
L += [f'  {k}: {v}' for k, v in c.most_common()]
L += ['', f"para cribar: {len(scr)} instancias en {len({fam[n]['family'] for n in scr})} familias principales", '',
      'excluidas y motivo:']
L += [f"  {r['inst']}: {r['use']}" for r in rows if r['use'].startswith('excluida')] or ['  ninguna']
L += ['', 'G2 análogo (solo validación):']
L += [f"  {r['inst']}: validada={r['validated']} max_disc={r['max_disc']} min_valid={r['min_valid']} D2={r['dup'] or '-'}"
      f" ({r['dup_with']})" for r in rows if r['g2']]
v = [r for r in rows if r['validated']]
if v:
    L += ['', f"validadas: max_disc máximo {max(float(r['max_disc']) for r in v):.3g}; min_valid mínimo "
          f"{min(int(r['min_valid']) for r in v)}",
          f"con rangos: {sum(int(r['n_range'] or 0) > 0 for r in v)}; con variables definidas: "
          f"{sum(int(r['n_defvar'] or 0) > 0 for r in v)}; maximización: {sum(str(r['objtype']) == '1' for r in v)}"]
open(os.path.join(R, 'validation_summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
