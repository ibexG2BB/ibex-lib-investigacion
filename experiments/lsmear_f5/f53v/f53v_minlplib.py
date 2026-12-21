"""F5-3v: viabilidad de MINLPLib como fuente adicional para F5-2, solo con metadatos (instancedata.csv).

No descarga modelos, no ejecuta IBEX, no ejecuta V1 ni V2. Lee:
- el archivo instancedata.csv de MINLPLib (ruta como argumento; su sha256 debe coincidir con CSV_SHA256);
- datos ya presentes en el repositorio:
  - nombres de benchs/optim (GLOBALLib en IBEX);
  - los 98 archivos de COCONUT (results/f52a/validation.csv);
  - sus tamaños (results/f52a/sig_*.tsv);
  - las líneas RESULT de corridas anteriores (óptimos de referencia para posibles duplicados);
  - las listas congeladas de F5-2 (f52a/lists/F52_E.txt, F52_H.txt).

usage (from experiments/):
  python3 -I lsmear_f5/f53v/f53v_minlplib.py <instancedata.csv> lsmear_f5/results/f53v

Escribe:
- provenance.txt: procedencia, versión y hash del CSV;
- minlplib_continuous.csv: una fila por instancia continua: nombre, tipo, tamaño, sentido del objetivo y nuestras
  clasificaciones (no copia los valores curados de MINLPLib: cotas, gap, referencias);
- candidate_families.csv: familias candidatas nuevas (entrada de f53v_power.py);
- viability.txt: resumen.

Todas las reglas se fijaron mirando solo los nombres y metadatos de MINLPLib, nunca resultados de V1 o V2 sobre
MINLPLib (no existen).
"""
import collections
import csv
import glob
import hashlib
import os
import re
import sys

sys.path.insert(0, 'lsmear_f4/f42_design')
sys.path.insert(0, 'lsmear_f5/f52a')
import f42_lib as L    # noqa: E402
import f52a_lib as C   # noqa: E402

CSV_SHA256 = '8df52de79f503bca9add58ad68105b27878c2ddbd80019e1a68292308b310d0c'
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
raw = open(SRC, 'rb').read()
sha = hashlib.sha256(raw).hexdigest()
if sha != CSV_SHA256:
    sys.exit(f'sha256 del CSV {sha} != {CSV_SHA256}: no es el archivo analizado')
rows = list(csv.DictReader(raw.decode('ascii').splitlines(), delimiter=';'))

# ---------------- 0. provenance ----------------
P = ['# F5-3v: procedencia del archivo de metadatos de MINLPLib',
     'archivo: instancedata.csv, entregado por el equipo como el archivo de metadatos de MINLPLib',
     '         (https://www.minlplib.org). Este entorno no puede acceder a minlplib.org (DNS): ni la URL ni la fecha de',
     '         descarga pudieron verificarse aquí. Recibido en esta sesión de trabajo el 2026-12-21.',
     f'sha256: {sha}', f'bytes: {len(raw)}', f'filas (instancias): {len(rows)}', f'columnas: {len(rows[0])}',
     f'fecha de alta (adddate): mínima {min(r["adddate"] for r in rows)}, máxima {max(r["adddate"] for r in rows)}',
     '  -> la instantánea es del 2026-03-18 o posterior (MINLPLib no numera versiones; la fecha de alta más reciente',
     '     es el mejor indicador de versión que contiene el propio archivo; con el sha256 identifica el archivo exacto).',
     'separador: «;»; formatos por instancia en la columna «formats».',
     'condiciones de uso: según búsquedas web (no verificado en el sitio, inaccesible desde aquí), las páginas de',
     '  MINLPLib declaran licencia CC-BY 4.0; algunas instancias proceden de otras colecciones que pueden tener sus',
     '  propias condiciones. El CSV no se redistribuye en el repositorio; solo se registra su hash.']
open(os.path.join(OUT, 'provenance.txt'), 'w').write('\n'.join(P) + '\n')

num = lambda r, c: float(r[c]) if r[c] not in ('', 'inf', '-inf') else None  # noqa: E731

# ---------------- 1. continuous ----------------
DISC = ['nbinvars', 'nintvars', 'nsemi', 'nsos1', 'nsos2']
for r in rows:
    r['_cont'] = all(int(r[c]) == 0 for c in DISC)
cont = [r for r in rows if r['_cont']]
assert all(r['probtype'] in ('NLP', 'QCP', 'QCQP', 'QP') for r in cont)
assert all(r['probtype'] not in ('NLP', 'QCP', 'QCQP', 'QP') for r in rows if not r['_cont'])

# ---------------- 2. IBEX compatibility (metadata) ----------------
# reader of F5-2a (f52a/ibex_AmplInterface.cpp:459-560): + - * / pow x^c c^x sqr min max sumlist abs neg sqrt exp log
# log10 cos sin tan cosh sinh tanh acos asin atan atan2. Not: OPREM (mod), function calls (erf, gamma), if-then-else.
OPS_NO = {'operrorf': 'erf (llamada a función externa en .nl)', 'opgamma': 'gamma (llamada a función externa)',
          'opmod': 'mod (OPREM, no implementado)'}
OPS_DOUBT = {'opvcpower': 'x^c real: IBEX lo define como exp(c·log x), indefinido en 0 (como concon/mconcon, V-c)',
             'oprpower': 'x^y real: exp(y·log x), indefinido para x ≤ 0',
             'opsignpower': 'signpower: su traducción a .nl es desconocida',
             'opcentropy': 'centropy: su traducción a .nl es desconocida'}
OPS_OK = ['opabs', 'opcos', 'opcvpower', 'opdiv', 'opexp', 'oplog', 'oplog10', 'opmin', 'opmul', 'oppower', 'opsin',
          'opsqr', 'opsqrt', 'optanh']
for r in cont:
    r['_ops'] = ' '.join(o[2:] for o in OPS_OK + list(OPS_NO) + list(OPS_DOUBT) if r[o] == 'True')
    if any(r[o] == 'True' for o in OPS_NO): r['_opclass'] = 'incompatible'
    elif any(r[o] == 'True' for o in OPS_DOUBT): r['_opclass'] = 'dudoso'
    else: r['_opclass'] = 'compatible'
    r['_nl'] = "'nl'" in r['formats']

BINS = [(1, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, 500), (501, 10 ** 9)]
binlab = lambda v: next(f'{a}-{b}' if b < 10 ** 9 else f'>{a - 1}' for a, b in BINS if a <= v <= b)  # noqa: E731

# ---------------- 3. repository data: names, sizes, reference optima ----------------
inv = L.inventory('../benchs/optim')                      # GLOBALLib in IBEX (6 dirs, 209 names)
coco = [r['inst'] for r in csv.DictReader(open('lsmear_f5/results/f52a/validation.csv'))]
uncon = {f[:-4] for f in os.listdir('../benchs/optim/benchs-unconstrainedoptim') if f.endswith('.bch')}
repo = set(inv) | set(coco)


def rsig(fn):
    s = {}
    for line in open(fn):
        p = line.rstrip('\n').split('\t')
        try: s[p[0].split('/')[-1][:-4]] = (int(p[1]), int(p[2]))
        except ValueError: pass
    return s


size = {**rsig('lsmear_f5/results/f52a/sig_benchs.tsv'), **rsig('lsmear_f5/results/f52a/sig_coconut.tsv')}
byname = {r['name']: r for r in rows}
ref = collections.defaultdict(list)                        # repo name -> [(lo, hi)] enclosures of the optimum
for n in repo:
    if n in byname and num(byname[n], 'primalbound') is not None:
        v = num(byname[n], 'primalbound'); ref[n].append((v, v))
for fn in sorted(glob.glob('**/results/**/*.tsv', recursive=True)):
    for line in open(fn):
        if not line.startswith('RESULT'): continue
        d = dict(kv.split('=', 1) for kv in line.rstrip('\n').split('\t')[1:] if '=' in kv)
        n = d.get('file', '').split('/')[-1][:-4]
        if n in repo and d.get('status') == 'SUCCESS':
            try: ref[n].append((float(d['uplo']), float(d['loup'])))
            except (KeyError, ValueError): pass

# families of the repository (all conventions) and the frozen F5-2 lists
f52e = [l.strip().split('/')[-1][:-4] for l in open('lsmear_f5/f52a/lists/F52_E.txt') if l.strip() and l[0] != '#']
f52h = [l.strip().split('/')[-1][:-4] for l in open('lsmear_f5/f52a/lists/F52_H.txt') if l.strip() and l[0] != '#']
repofam = lambda n: L.family(n) if n in inv else C.family(n)  # noqa: E731

# ---------------- 4. family rules for MINLPLib names (fixed from names only) ----------------
VARIANT = r'[_\-](exp|tanh|qcqp|pl|log|cent|fixedcc|varcc|full\d*|red\d*)$'
OWN = r'^(hs\d+|st_e\d+|qplib_\d+)$'          # collections of distinct test problems: each name is its own family


def fine(n):
    """Principal rule: like F4-2 (exC_S; reformulations and data variants of one model = one family)."""
    if n in repo: return repofam(n)
    return fine_generic(n)


def fine_generic(n):
    """The same rule without the repository lookup; applied also to repository names (e.g. polygon25 -> polygon)."""
    m = re.match(r'^(ex\d+_\d+)_', n)
    if m: return m.group(1)
    if re.match(OWN, n): return n
    s, prev = n.lower(), None
    while s != prev:
        prev = s
        s = re.sub(VARIANT, '', s)
        s = re.sub(r'(\d+)(pq|stp|tp)$', r'\1', s)   # pooling formulations
        s = re.sub(r'[_\-]?\d+[a-z]?$', '', s)        # trailing size / instance number (+ variant letter)
        s = re.sub(r'[_\-][a-z]$', '', s)              # trailing single-letter variant
        s = re.sub(r'[_\-]$', '', s)
    return s or n


def coarse(n):
    """Sensitivity rule (like «hs unidas»): first alphabetic token; exC for Floudas chapters."""
    m = re.match(r'^(ex\d+)_', n)
    if m: return m.group(1)
    return re.split(r'[_\-\d]', n)[0] or n


used_fine = {fine_generic(n) for n in repo} | {repofam(n) for n in repo}
used_coarse = {coarse(n) for n in repo}
h_fams = {repofam(n) for n in f52h} | {fine_generic(n) for n in f52h}
e_fams = {repofam(n) for n in f52e} | {fine_generic(n) for n in f52e}
in_used = lambda n, S: fine(n) in S or fine_generic(n) in S  # noqa: E731

# relation through the bibliographic keys of MINLPLib (column «references»), only for repository instances that are
# also in MINLPLib. Keys g<digits> are generic book/library entries and are ignored.
refs = lambda r: [k for k in re.findall(r"'([^']+)'", r['references']) if not re.match(r'^g\d+$', k)]  # noqa: E731
used_first, used_any, used_opt = set(), collections.defaultdict(set), collections.defaultdict(list)
for n in repo:
    if n in byname:
        k = refs(byname[n])
        if k: used_first.add(k[0])
        for x in k: used_any[x].add(n)

# ---------------- 5. overlap with GLOBALLib and COCONUT ----------------
GLOBALLIB_SRC = ("'Floudas e.a. handbook'", "'BARON book'")
for r in cont:
    n = r['name']
    r['_fine'], r['_coarse'] = fine(n), coarse(n)
    r['_glob_origin'] = n in inv or any(s in r['sourceids'] for s in GLOBALLIB_SRC)
    r['_name_dup'] = 'benchs/optim' if n in inv else ('COCONUT' if n in coco else '')
    pb = num(r, 'primalbound')
    hits, weak = [], []
    if not r['_name_dup']:
        for m, (nv, nc) in size.items():
            if m in uncon or abs(nv - int(r['nvars'])) > 1 or abs(nc - int(r['ncons'])) > 2: continue
            if pb is None or not ref.get(m): continue
            tol = 1e-6 * max(1.0, abs(pb))
            if any(lo - tol <= pb <= hi + tol for lo, hi in ref[m]):
                (weak if abs(pb) <= 1e-6 else hits).append(m)
    r['_meta_dup'] = ','.join(sorted(hits))
    r['_meta_weak'] = ','.join(sorted(weak))
    k = refs(r)
    shared = sorted({u for x in k for u in used_any.get(x, ())})
    same_opt = [u for u in shared if pb is not None and abs(pb) > 1e-6 and any(
        lo - 1e-6 * max(1, abs(pb)) <= pb <= hi + 1e-6 * max(1, abs(pb)) for lo, hi in ref.get(u, []))]
    r['_rel_same'] = ','.join(same_opt) if same_opt else (('ref:' + k[0]) if k and k[0] in used_first else '')
    r['_rel_ref'] = ','.join(shared)
    r['_fam_used'] = in_used(n, used_fine) or bool(r['_rel_same'] and not r['_name_dup'])
    r['_fam_used_coarse'] = r['_coarse'] in used_coarse
    r['_fam_H'] = in_used(n, h_fams)
    r['_fam_E'] = in_used(n, e_fams)
    g = num(r, 'gap')
    r['_solved'] = 'sí' if g is not None and g <= 1e-4 else ('no' if g is not None else 'desconocido')

# ---------------- 6. funnel to candidates ----------------
steps = []
cur = cont
steps.append(('instancias continuas (sin variables binarias, enteras, semicontinuas ni SOS)', cur))
cur = [r for r in cur if r['_nl']]; steps.append(('con archivo .nl publicado', cur))
cur = [r for r in cur if r['_opclass'] != 'incompatible']; steps.append(('sin operadores incompatibles (erf, gamma, mod)', cur))
cur = [r for r in cur if int(r['ncons']) > 0]; steps.append(('con restricciones (sin ellas LSmear no usa la LP: 5/5 en el cribado F5-2a)', cur))
cur = [r for r in cur if not r['_name_dup']]; steps.append(('no duplicadas por nombre de benchs/optim ni de COCONUT', cur))
cur = [r for r in cur if not r['_meta_dup']]; steps.append(('sin posible duplicado por metadatos (tamaño ±1/±2 y óptimo dentro del intervalo [uplo, loup])', cur))
cur = [r for r in cur if not r['_fam_H']]; steps.append(('fuera de las familias de la reserva H de F5-2 (para no contaminarla)', cur))
pre_new = cur
cur = [r for r in cur if not r['_fam_used']]; steps.append(('en familias nuevas (regla principal): ni en benchs/optim ni en COCONUT, ni reformulación probable (referencia de origen u óptimo compartidos)', cur))
cand = cur
for r in cont:
    r['_candidate'] = r in cand

# ---------------- 7. outputs ----------------
# Only identifiers, size and our own derived classification are written: the CSV itself is not redistributed (its
# licence could not be verified from here), so MINLPLib's curated values (bounds, gap, references) stay out.
cols = ['name', 'probtype', 'nvars', 'ncons', 'objsense']
with open(os.path.join(OUT, 'minlplib_continuous.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(cols + ['size_bin', 'nl', 'op_class', 'ops', 'globallib_origin', 'name_dup', 'meta_dup', 'meta_weak_opt0',
                       'family_fine', 'family_coarse', 'family_used_fine', 'family_used_coarse', 'family_in_H',
                       'family_in_E', 'rel_same_problem', 'rel_shared_ref', 'solved_gap', 'candidate'])
    for r in sorted(cont, key=lambda r: r['name']):
        w.writerow([r[c] for c in cols] + [binlab(int(r['nvars'])), r['_nl'], r['_opclass'], r['_ops'], r['_glob_origin'],
                                          r['_name_dup'], r['_meta_dup'], r['_meta_weak'], r['_fine'], r['_coarse'],
                                          r['_fam_used'], r['_fam_used_coarse'], r['_fam_H'], r['_fam_E'], r['_rel_same'], r['_rel_ref'], r['_solved'],
                                          r['_candidate']])

fams = collections.defaultdict(list)
for r in cand: fams[r['_fine']].append(r)
with open(os.path.join(OUT, 'candidate_families.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['family_fine', 'family_coarse', 'coarse_used', 'n_inst', 'min_nvars', 'min_bin', 'n_doubtful_only',
                'n_le100', 'globallib_origin', 'related_ref', 'all_doubtful', 'members'])
    for k in sorted(fams):
        v = fams[k]
        mn = min(int(r['nvars']) for r in v)
        cs = sorted({r['_coarse'] for r in v})
        w.writerow([k, '|'.join(cs), any(r['_fam_used_coarse'] for r in v), len(v), mn, binlab(mn),
                    sum(r['_opclass'] == 'dudoso' for r in v), sum(int(r['nvars']) <= 100 for r in v),
                    any(r['_glob_origin'] for r in v), any(r['_rel_ref'] for r in v),
                    all(r['_opclass'] == 'dudoso' for r in v), ' '.join(sorted(r['name'] for r in v))])

# ---------------- 8. summary ----------------
S = ['# F5-3v: viabilidad de MINLPLib (solo metadatos; ningún modelo descargado ni ejecutado)', '',
     f'CSV sha256 {sha}; {len(rows)} instancias; ver provenance.txt', '']
S.append('## 1. Tipo de problema (columna probtype; continuas = sin variables discretas)')
pt = collections.Counter(r['probtype'] for r in rows)
S.append('  todas: ' + ', '.join(f'{k} {v}' for k, v in pt.most_common()))
S.append(f'  continuas: {len(cont)} (' + ', '.join(f'{k} {v}' for k, v in collections.Counter(r["probtype"] for r in cont).most_common()) + ')')
S.append(f'  con variables discretas (IbexOpt no las admite): {len(rows) - len(cont)}')
S.append('')
S.append('## 2. Embudo de candidatas (metadatos)')
for lab, x in steps:
    S.append(f'  {len(x):4d}  {lab}   [{len({r["_fine"] for r in x})} familias principales, '
             f'{len({r["_coarse"] for r in x})} agrupadas]')
S.append('')
S.append('## 3. Compatibilidad con IBEX por operadores (continuas)')
for k in ('compatible', 'dudoso', 'incompatible'):
    x = [r for r in cont if r['_opclass'] == k]
    S.append(f'  {k}: {len(x)}' + (': ' + ', '.join(f"{r['name']} ({r['_ops']})" for r in x) if k != 'compatible' and len(x) <= 30 else ''))
S.append('  frecuencia de operadores en las continuas: ' + ', '.join(
    f'{o[2:]} {sum(r[o] == "True" for r in cont)}' for o in OPS_OK + list(OPS_NO) + list(OPS_DOUBT)))
S.append(f'  sin .nl publicado: {", ".join(r["name"] for r in cont if not r["_nl"])}')
S.append(f'  sin restricciones (ncons = 0): {sum(int(r["ncons"]) == 0 for r in cont)}')
S.append('')
S.append('## 4. Solapamiento con GLOBALLib y COCONUT (continuas)')
S.append(f"  mismo nombre que benchs/optim (GLOBALLib en IBEX): {sum(r['_name_dup'] == 'benchs/optim' for r in cont)}")
S.append(f"  mismo nombre que COCONUT (98 archivos): {sum(r['_name_dup'] == 'COCONUT' for r in cont)}: "
         + ', '.join(r['name'] for r in cont if r['_name_dup'] == 'COCONUT'))
S.append(f"  origen GLOBALLib probable (nombre en benchs/optim o sourceids Floudas / BARON book): "
         f"{sum(r['_glob_origin'] for r in cont)}")
md = [r for r in cont if r['_meta_dup']]
S.append(f'  posible duplicado o reformulación por metadatos (sin coincidencia de nombre): {len(md)}: '
         + ', '.join(f"{r['name']}~{r['_meta_dup']}" for r in md))
mw = [r for r in cont if r['_meta_weak'] and not r['_meta_dup']]
S.append(f'  coincidencia débil (óptimo ≈ 0 y mismo tamaño; no se excluye): {len(mw)}: '
         + ', '.join(f"{r['name']}~{r['_meta_weak']}" for r in mw))
rs = [r for r in cont if r['_rel_same'] and not r['_name_dup']]
S.append(f'  reformulación probable de un problema usado (misma referencia de origen, o referencia y óptimo compartidos): '
         f'{len(rs)}: ' + ', '.join(f"{r['name']}~{r['_rel_same']}" for r in rs))
rr = [r for r in cont if r['_rel_ref'] and not r['_rel_same'] and not r['_name_dup']]
S.append(f'  relacionadas por una referencia compartida (problema distinto; se trata como «relacionada»): {len(rr)}: '
         + ', '.join(sorted({r['_fine'] + '~' + r['_rel_ref'] for r in rr})))
S.append(f"  en familias ya usadas (regla principal): {sum(r['_fam_used'] for r in cont)}; "
         f"de ellas en familias de H: {sum(r['_fam_H'] for r in cont)} "
         f"({', '.join(sorted(r['name'] for r in cont if r['_fam_H']))}); en familias de E: {sum(r['_fam_E'] for r in cont)}")
S.append('')
S.append('## 5. Tamaño y características')
for lab, x in (('continuas', cont), ('candidatas', cand)):
    b = collections.Counter(binlab(int(r['nvars'])) for r in x)
    S.append(f'  {lab} por nvars: ' + ', '.join(f'{a}-{c}: {b.get(f"{a}-{c}" if c < 10 ** 9 else f">{a - 1}", 0)}'
                                                for a, c in BINS))
    S.append(f'  {lab} por tipo: ' + ', '.join(f'{k} {v}' for k, v in collections.Counter(r['probtype'] for r in x).most_common())
             + '; resueltas globalmente (gap ≤ 1e-4): ' + ', '.join(f'{k} {v}' for k, v in collections.Counter(r['_solved'] for r in x).most_common())
             + '; convexas según MINLPLib: ' + str(sum(r['convex'] == 'True' for r in x))
             + '; maximización: ' + str(sum(r['objsense'] == 'max' for r in x)))
S.append(f'  referencia: en los cribados F4-2a (pool) y COCONUT, ninguna instancia de R tuvo más de 65 variables, y ninguna '
         'instancia cribada tenía más de 100.')
S.append('')
S.append('## 6. Familias nuevas candidatas (regla principal; las agrupadas entre corchetes)')
fb = collections.Counter(binlab(min(int(r['nvars']) for r in v)) for v in fams.values())
S.append(f'  {len(fams)} familias principales [{len({r["_coarse"] for r in cand})} agrupadas]; por nvars mínimo de la familia: '
         + ', '.join(f'{k} {v}' for k, v in sorted(fb.items(), key=lambda kv: int(re.sub(r"[^0-9].*", "", kv[0].lstrip(">")) or 0))))
small = {k: v for k, v in fams.items() if min(int(r['nvars']) for r in v) <= 100}
S.append(f'  con alguna instancia de ≤ 100 variables: {len(small)} familias principales '
         f'[{len({r["_coarse"] for v in small.values() for r in v})} agrupadas]; '
         f'{sum(len(v) for v in small.values())} instancias')
S.append(f'  agrupadas cuya etiqueta coincide con una ya usada: '
         + ', '.join(sorted({r['_coarse'] for r in cand if r['_fam_used_coarse']})))
for k in sorted(small, key=lambda k: min(int(r['nvars']) for r in small[k])):
    v = small[k]
    S.append(f"    {k:28s} [{v[0]['_coarse']}] n={len(v):2d} nvars_min={min(int(r['nvars']) for r in v):4d} "
             f"tipos={','.join(sorted({r['probtype'] for r in v}))} "
             f"{'origen GLOBALLib ' if any(r['_glob_origin'] for r in v) else ''}"
             f"{'(operadores dudosos) ' if all(r['_opclass'] == 'dudoso' for r in v) else ''}"
             f"{'[relacionada: ' + ','.join(sorted({r['_rel_ref'] for r in v if r['_rel_ref']})) + '] ' if any(r['_rel_ref'] for r in v) else ''}"
             f": {' '.join(sorted(r['name'] for r in v))[:150]}")
open(os.path.join(OUT, 'viability.txt'), 'w').write('\n'.join(S) + '\n')
print('\n'.join(S))
