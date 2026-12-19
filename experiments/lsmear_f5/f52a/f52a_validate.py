"""F5-2a: applies the validation criteria of PREREG_F5-2a.md (sections 4 and 6) to the outputs of
run_f52a_convert.sh, without any optimization result.

usage (from experiments/):  python3 -I lsmear_f5/f52a/f52a_validate.py
writes lsmear_f5/results/f52a/validation.csv and validation_summary.txt
"""
import collections, csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from f52a_lib import SHARED_GLOBALLIB, group, family, family_hs_merged, CONTACT_FAMILIES, names, suffixed, sha

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
R = os.path.join(HERE, '..', 'results', 'f52a')
MAX_DISC, MIN_VALID = 1e-8, 30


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


sb, sc = sigs(os.path.join(R, 'sig_benchs.tsv')), sigs(os.path.join(R, 'sig_coconut.tsv'))
bench_all = [(n, s) for n, ss in sb.items() for s in ss]


def dup_status(n):
    """D2: 'confirmado' / 'posible' / '' against benchs/optim/*/*.bch, and the list of matches."""
    if n not in sc: return '', []
    s = sc[n][0]; conf, pos = [], []
    for m, t in bench_all:
        if (s['nvar'], s['dom'], s['ga'], s['gb']) == (t['nvar'], t['dom'], t['ga'], t['gb']):
            if (s['nctr'], s['neq'], s['cs']) == (t['nctr'], t['neq'], t['cs']): conf.append(m)
            else: pos.append(m)
    return ('confirmado' if conf else ('posible' if pos else '')), conf + pos


# D2 inside COCONUT (PREREG §6: "también se buscan duplicados dentro de COCONUT"): same number of variables,
# domains multiset and objective at both probe points -> one representative (unsuffixed name first, then sha256)
inner = collections.defaultdict(list)
for n, ss in sc.items():
    s = ss[0]; inner[(s['nvar'], s['dom'], s['ga'], s['gb'])].append(n)
inner_dups = [sorted(v) for v in inner.values() if len(v) > 1]
inner_rep = {}
for cl in inner_dups:
    cand = sorted([m for m in cl if m not in SHARED_GLOBALLIB], key=lambda m: (suffixed(m), sha(m)))
    for m in cand[1:]:
        s, t = sc[m][0], sc[cand[0]][0]
        kind = 'confirmado' if (s['nctr'], s['neq'], s['cs']) == (t['nctr'], t['neq'], t['cs']) else 'posible'
        inner_rep[m] = (kind, cand[0])

rows = []
for n in names(ROOT):
    conv = load(os.path.join(R, 'convert', n + '.json')) or {}
    cexit = open(os.path.join(R, 'convert', n + '.exit')).read().strip()
    chk = load(os.path.join(R, 'check', n + '.json'))
    kexit = open(os.path.join(R, 'check', n + '.exit')).read().strip() if os.path.exists(os.path.join(R, 'check', n + '.exit')) else ''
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
    shared = n in SHARED_GLOBALLIB
    if shared: use = 'validación (compartida con GLOBALLib)'
    elif not validated: use = 'excluida: ' + reason
    elif dstat: use = f'excluida: duplicado {dstat} de ' + ','.join(dm)
    elif n in inner_rep: use = f'excluida: duplicado {inner_rep[n][0]} de {inner_rep[n][1]} (dentro de COCONUT)'
    else: use = 'candidata al cribado'
    rows.append(dict(inst=n, group=group(n), family=family(n), family_hs=family_hs_merged(n),
                     contact=CONTACT_FAMILIES.get(family(n), ''), n_var=conv.get('n_var', ''), n_con=conv.get('n_con', ''),
                     n_eq=conv.get('n_eq', ''), n_range=conv.get('n_range', ''), n_defvar=conv.get('n_defvar', ''),
                     objtype=conv.get('objtype', ''), nl2bch_exit=cexit, nlcheck_exit=kexit,
                     max_disc=(chk or {}).get('max_disc', ''), min_valid=(chk or {}).get('min_valid', ''),
                     domain_mismatch=(chk or {}).get('domain_mismatch', ''), asl_err_ibex_ok=(chk or {}).get('asl_err_ibex_ok', ''),
                     validated=validated, dup=dstat, dup_with=','.join(dm), use=use))


with open(os.path.join(R, 'validation.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

c = collections.Counter(r['use'].split(':')[0] for r in rows)
L = ['# F5-2a: validación de la conversión de COCONUT (PREREG_F5-2a.md §4 y §6; enmienda A1)', '',
     f'archivos .nl: {len(rows)}', f"convertidos por nl2bch: {sum(r['nl2bch_exit'] == '0' for r in rows)}",
     f"VALIDADOS (V-a, V-b, V-c): {sum(r['validated'] for r in rows)}", '',
     'uso:'] + [f'  {k}: {v}' for k, v in c.most_common()] + ['', 'excluidas y motivo:']
L += [f"  {r['inst']}: {r['use']}" for r in rows if r['use'].startswith('excluida')]
L += ['', 'compartidas con GLOBALLib (solo validación):']
L += [f"  {r['inst']}: validada={r['validated']} max_disc={r['max_disc']} min_valid={r['min_valid']}" for r in rows if r['inst'] in SHARED_GLOBALLIB]
v = [r for r in rows if r['validated']]
L += ['', f"validadas: max_disc máximo {max(float(r['max_disc']) for r in v):.3g}; min_valid mínimo {min(int(r['min_valid']) for r in v)}",
      f"con rangos: {sum(int(r['n_range'] or 0) > 0 for r in v)}; con variables definidas: {sum(int(r['n_defvar'] or 0) > 0 for r in v)}; maximización: {sum(str(r['objtype']) == '1' for r in v)}; sin restricciones: {sum(str(r['n_con']) == '0' for r in v)}",
      '', 'firmas iguales dentro de COCONUT (se conserva un representante: primero el nombre sin variante, luego sha256):']
L += [f'  {d}' for d in inner_dups] or ['  ninguna']
open(os.path.join(R, 'validation_summary.txt'), 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
