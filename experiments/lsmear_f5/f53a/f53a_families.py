"""F5-3a, paso 1 (PREREG_F5-3a.md §3): familias de las candidatas de MINLPLib y exclusiones por vínculo con problemas
ya usados. Solo metadatos, bibliografía y texto de los modelos publicados en las páginas de minlplib.org: ninguna
corrida y ningún dato de rendimiento.

usage (from experiments/):
  python3 -I lsmear_f5/f53a/f53a_families.py <instancedata.csv> <dir de páginas> lsmear_f5/results/f53a

<dir de páginas>: las páginas <nombre>.html de las 575 instancias continuas, descargadas con fetch_minlplib.sh
(su MANIFEST.sha256 se copia a la salida). El CSV es la instantánea del equipo (sha256 en f53a_lib.CSV_SHA256).

Grafo de vínculos (nodos: instancias continuas de MINLPLib e instancias usadas de benchs/optim y COCONUT):
  nombre      regla de nombre de F5-3v (familia fina; para las usadas, también su familia de F4-2 / F5-2a);
  ref         referencia de clase T común (f53a_lib.KEY_CLASS); las de clase H no vinculan;
  conjunto    conjunto de prueba homogéneo sin referencia propia (f53a_lib.testset);
  texto       el mismo multiconjunto de restricciones en el modelo GAMS de la página (variante de datos o duplicado);
  optimo      señal adjudicada: primalbound (≠ 0) dentro del intervalo de una instancia usada (rel. 1e-6);
  constantes  señal adjudicada: Jaccard ≥ 0,25 y ≥ 5 constantes distintivas comunes con un archivo usado.
Familia principal = componente conexa. Una componente que contiene una instancia usada se excluye entera.

Escribe en <salida>: minlplib_bib.csv, links.csv, families.csv, st_study.csv, families.txt, pages_MANIFEST.sha256;
y en lsmear_f5/f53a/lists/: download_nl.txt, screen_candidates.txt, g2_converted.txt, g2_original.txt.
"""
import ast, collections, csv, glob, hashlib, html, itertools, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'f52a'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lsmear_f4', 'f42_design'))
import f53a_lib as M
import f52a_lib as C
import f42_lib as L

CSVF, PAGES, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
EXP = os.path.abspath(os.path.join(HERE, '..', '..'))
ROOT = os.path.abspath(os.path.join(EXP, '..'))
os.chdir(EXP)
os.makedirs(OUT, exist_ok=True)
LISTS = os.path.join(HERE, 'lists'); os.makedirs(LISTS, exist_ok=True)
sha_file = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()  # noqa: E731
assert sha_file(CSVF) == M.CSV_SHA256, 'instancedata.csv distinto de la instantánea del equipo'
F53V = 'lsmear_f5/results/f53v/minlplib_continuous.csv'
want = {l.split()[1]: l.split()[0] for l in open('lsmear_f5/results/f53v/SHA256SUMS')}
assert sha_file(F53V) == want['results/f53v/minlplib_continuous.csv'], 'minlplib_continuous.csv cambió'

rows = {x['name']: x for x in csv.DictReader(open(CSVF).read().splitlines(), delimiter=';')}
cont = {x['name']: x for x in csv.DictReader(open(F53V))}
CAND = sorted(n for n, x in cont.items() if x['candidate'] == 'True' and int(x['nvars']) <= 100)
assert len(CAND) == 194
keys = lambda n: ast.literal_eval(rows[n]['references'] or '[]')  # noqa: E731
for n in cont: assert M.fine_generic(n) == cont[n]['family_fine'] or n in L.inventory('../benchs/optim'), n

# ---------------- páginas: referencias, procedencia, aplicación, modelo GAMS ----------------
txt = lambda s: html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s))).strip()  # noqa: E731
NUM = r'(?<![A-Za-z_\d.])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?'


def norm(v):
    v = abs(float(v))
    if v == 0 or (v == int(v) and v <= 10): return None        # enteros pequeños: no distintivos
    return float(f'{v:.8g}')


def page(n):
    t = open(os.path.join(PAGES, n + '.html'), encoding='utf-8', errors='replace').read()
    f = {lab.strip(): body for lab, body in
         re.findall(r'<TD><span>([^<]+)<sup>.*?</TD>\s*<TD[^>]*>(.*?)</TD>', t, re.S | re.I)}
    refs = [txt(x) for x in re.split(r'<br\s*/?>', f.get('References', ''), flags=re.I) if txt(x)]
    m = re.search(r'<pre[^>]*>(.*?)</pre>', t, re.S | re.I)
    model = None
    if m:
        s = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).split('Model m')[0]
        eqs = {e: re.sub(r'\s+', '', b) for e, b in re.findall(r'^\s*(e\d+)\.\.(.*?);', s, re.S | re.M)}
        cons = sorted(v for v in eqs.values() if 'objvar' not in v)
        body = s[s.find('Equations'):] if 'Equations' in s else ''
        body = re.sub(r'\b[xbe]\d+\b|\*\*\s*\d+|objvar', ' ', body)
        consts = {x for x in map(norm, re.findall(NUM, body)) if x is not None}
        model = dict(cons=cons, consts=consts)
    return dict(refs=refs, source=txt(f.get('Source', '')), application=txt(f.get('Application', '')), model=model)


P = {n: page(n) for n in cont}
for n in cont: assert len(keys(n)) == len(P[n]['refs']), (n, keys(n), len(P[n]['refs']))
kmap = {}
for n in cont:
    for k, r in zip(keys(n), P[n]['refs']):
        assert kmap.setdefault(k, r) == r, ('cita distinta para la misma clave', k)

# ---------------- instancias usadas ----------------
inv = L.inventory('../benchs/optim')
coco = sorted(f[:-3] for f in os.listdir('../benchs/optim/coconutbenchmark-library2') if f.endswith('.nl'))
USED = set(inv) | set(coco)
repofam = lambda u: L.family(u) if u in inv else C.family(u)  # noqa: E731


def minform(name, v):
    return -v if rows.get(name, {}).get('objsense') == 'max' else v


num = lambda s: float(s) if s not in ('', 'inf', '-inf') else None  # noqa: E731
ref = collections.defaultdict(list)                     # intervalos del óptimo (forma de minimización)
for u in sorted(USED):
    if u in rows and num(rows[u]['primalbound']) is not None:
        v = minform(u, num(rows[u]['primalbound'])); ref[u].append((v, v, 'MINLPLib'))
for fn in sorted(glob.glob('**/results/**/*.tsv', recursive=True)):
    for line in open(fn):
        if not line.startswith('RESULT'): continue
        d = dict(kv.split('=', 1) for kv in line.rstrip('\n').split('\t')[1:] if '=' in kv)
        u = d.get('file', '').split('/')[-1][:-4]
        if u in USED and d.get('status') == 'SUCCESS':
            try: ref[u].append((float(d['uplo']), float(d['loup']), fn))
            except (KeyError, ValueError): pass


def nlconsts(p):
    S, seg = set(), ''
    for l in open(p, errors='replace').read().splitlines()[10:]:
        if l[:1].isalpha(): seg = l[0]
        if l.startswith('n'):
            x = norm(l[1:].split()[0])
            if x is not None: S.add(x)
        elif seg in 'JGbr' and not l[:1].isalpha():
            for tok in l.split()[1:]:
                try: x = norm(tok)
                except ValueError: continue
                if x is not None: S.add(x)
    return S


def bchconsts(p):
    s = open(p, errors='replace').read()
    s = re.sub(r'\b[A-Za-z_]\w*\b', ' ', s); s = re.sub(r'\^\s*\d+', ' ', s)
    return {x for x in map(norm, re.findall(NUM, s)) if x is not None}


UCONST = {}
for u in coco: UCONST['COCONUT:' + u] = (u, nlconsts(f'../benchs/optim/coconutbenchmark-library2/{u}.nl'))
for u, ds in inv.items(): UCONST[f'benchs/{ds[0]}:' + u] = (u, bchconsts(f'../benchs/optim/{ds[0]}/{u}.bch'))

# ---------------- grafo ----------------
adj = collections.defaultdict(list)
LINKS = []


def link(a, b, kind, ev, decision='vínculo'):
    adj[a].append((b, kind, ev)); adj[b].append((a, kind, ev))
    LINKS.append(dict(kind=kind, a=a, b=b, evidence=ev, decision=decision))


for n in cont:
    link('N:' + n, 'FAM:' + M.fine_generic(n), 'nombre', 'familia fina de F5-3v')
    for k in keys(n):
        if M.key_class(k) == 'T': link('N:' + n, 'REF:' + k, 'ref', kmap[k][:90])
    ts = M.testset(n, rows[n]['source'])
    if ts: link('N:' + n, 'SET:' + ts, 'conjunto', 'conjunto de prueba homogéneo del libro de BARON')
for u in sorted(USED):
    link('N:' + u, 'FAM:' + repofam(u), 'nombre', 'familia de F4-2 / F5-2a')
    link('N:' + u, 'FAM:' + M.fine_generic(u), 'nombre', 'familia fina de F5-3v')
# texto: el mismo multiconjunto de restricciones (no vacío)
bycons = collections.defaultdict(list)
for n in cont:
    if P[n]['model'] and P[n]['model']['cons']: bycons[tuple(P[n]['model']['cons'])].append(n)
for k, v in bycons.items():
    for a, b in zip(v, v[1:]):
        link('N:' + a, 'N:' + b, 'texto', f'mismas {len(k)} restricciones en el modelo GAMS')
# señales adjudicadas
FLAGS = []
for n in CAND:
    pb = num(rows[n]['primalbound'])
    if pb is not None and abs(pb) > 1e-6:
        v = minform(n, pb); t = 1e-6 * max(1.0, abs(v))
        hit = sorted(u for u, iv in ref.items() if u != n and any(lo - t <= v <= hi + t for lo, hi, _ in iv))
        if hit: FLAGS.append((n, 'optimo', hit, f'óptimo {v:.10g} dentro del intervalo de ' + ','.join(hit)))
    A = (P[n]['model'] or {}).get('consts', set())
    if len(A) >= 5:
        hit = sorted({u for f, (u, B) in UCONST.items() if B and len(A & B) >= 5 and len(A & B) / len(A | B) >= 0.25})
        if hit:
            best = max((len(A & B) / len(A | B), f, len(A & B)) for f, (u, B) in UCONST.items() if u in hit)
            FLAGS.append((n, 'constantes', hit, f'Jaccard máx. {best[0]:.2f} ({best[2]} de {len(A)}) con {best[1]}'))
missing = [(n, k) for n, k, _, _ in FLAGS if (n, k) not in M.ADJ]
assert not missing, f'señales sin adjudicar: {missing}'
unused_adj = [k for k in M.ADJ if k not in {(n, kk) for n, kk, _, _ in FLAGS}]
assert not unused_adj, f'adjudicaciones sin señal: {unused_adj}'
for n, kind, hit, ev in FLAGS:
    dec, why = M.ADJ[(n, kind)]
    for u in hit:
        if dec == 'vincular': link('N:' + n, 'N:' + u, kind, ev + '. ' + why)
        else: LINKS.append(dict(kind=kind, a='N:' + n, b='N:' + u, evidence=ev + '. ' + why, decision='descartada'))

# ---------------- componentes ----------------
def components():
    comp, cid = {}, 0
    for s in list(adj):
        if s in comp: continue
        stack = [s]; comp[s] = cid
        while stack:
            x = stack.pop()
            for y, _, _ in adj[x]:
                if y not in comp: comp[y] = cid; stack.append(y)
        cid += 1
    return comp


comp = components()
# señales entre dos candidatas de componentes distintas (f53a_lib.ADJ_CC)
FLAGS_CC = []
for a, b in itertools.combinations(CAND, 2):
    if comp['N:' + a] == comp['N:' + b]: continue
    pa, pb = num(rows[a]['primalbound']), num(rows[b]['primalbound'])
    if pa is not None and pb is not None and abs(pa) > 1e-6:
        va, vb = minform(a, pa), minform(b, pb)
        if abs(va - vb) <= 1e-6 * max(1.0, abs(va)): FLAGS_CC.append((a, b, f'mismo óptimo {va:.10g}'))
    A, B = P[a]['model']['consts'], P[b]['model']['consts']
    if A and B and len(A & B) >= 5 and len(A & B) / len(A | B) >= 0.25:
        FLAGS_CC.append((a, b, f'Jaccard {len(A & B) / len(A | B):.2f} ({len(A & B)} constantes)'))
assert {(a, b) for a, b, _ in FLAGS_CC} == set(M.ADJ_CC), ('señales entre candidatas sin adjudicar o sobrantes',
                                                           sorted({(a, b) for a, b, _ in FLAGS_CC} ^ set(M.ADJ_CC)))
for a, b, ev in FLAGS_CC:
    dec, w = M.ADJ_CC[(a, b)]
    if dec == 'vincular': link('N:' + a, 'N:' + b, 'candidatas', ev + '. ' + w)
    else: LINKS.append(dict(kind='candidatas', a='N:' + a, b='N:' + b, evidence=ev + '. ' + w, decision='descartada'))
comp = components()
members = collections.defaultdict(list)
for x, c in comp.items(): members[c].append(x)

def path_to_used(start):
    """Camino más corto desde una candidata hasta una instancia usada (BFS), como texto."""
    prev = {start: None}; q = collections.deque([start])
    while q:
        x = q.popleft()
        if x.startswith('N:') and x[2:] in USED:
            out = []
            while prev[x] is not None:
                p, kind, ev = prev[x]; out.append(f'{p} -[{kind}: {ev}]-> {x}'); x = p
            return list(reversed(out))
        for y, kind, ev in adj[x]:
            if y not in prev: prev[y] = (x, kind, ev); q.append(y)
    return None


fam, excl, why = {}, {}, {}
for n in CAND:
    c = comp['N:' + n]
    lab = [M.NODE_LABEL[x] for x in members[c] if x in M.NODE_LABEL]
    cmem = sorted(x[2:] for x in members[c] if x.startswith('N:') and x[2:] in CAND)
    fam[n] = min(lab) if lab else min(M.fine_generic(m) for m in cmem)
    p = path_to_used('N:' + n)
    excl[n] = p is not None
    why[n] = ' | '.join(p) if p else ''
assert len({(fam[n]) for n in CAND}) == len({comp['N:' + n] for n in CAND}), 'etiquetas de familia repetidas'
unclassified = sorted({k for x in comp if x.startswith('REF:') and x[4:] not in M.KEY_CLASS for k in [x[4:]]
                       if any(comp[x] == comp['N:' + n] for n in CAND)})

# diagnóstico de la clasificación H: qué candidatas para cribar comparten cada recopilación con una instancia usada
HDIAG = []
for k in sorted(kmap):
    if M.key_class(k) != 'H': continue
    users = [n for n in cont if k in keys(n)]
    used_u = sorted(n for n in users if n in USED)
    scr_u = sorted(n for n in users if n in CAND and not excl[n])
    HDIAG.append((k, kmap[k][:70], len(users), used_u, scr_u))

# agrupada: primer token del nombre; una familia principal nunca se divide (se toma el menor token de sus miembros)
s2fam = {}
for f in set(fam.values()):
    s2fam[f] = min(M.coarse(n) for n in CAND if fam[n] == f)

# ---------------- salidas ----------------
with open(os.path.join(OUT, 'minlplib_bib.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['name', 'source', 'application', 'key', 'class', 'citation'])
    for n in sorted(cont):
        for k, r in zip(keys(n), P[n]['refs']): w.writerow([n, P[n]['source'], P[n]['application'], k, M.key_class(k), r])
        if not keys(n): w.writerow([n, P[n]['source'], P[n]['application'], '', '', ''])
with open(os.path.join(OUT, 'links.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['kind', 'a', 'b', 'decision', 'evidence']); w.writeheader()
    for r in sorted(LINKS, key=lambda r: (r['kind'], r['a'], r['b'], r['decision'])):
        if r['kind'] == 'nombre' and not any(comp.get('N:' + n) == comp.get(r['a']) for n in CAND): continue
        w.writerow(r)
fields = ['name', 'nvars', 'ncons', 'probtype', 'op_class', 'family_f53v', 'family', 'family_s1', 'family_s2',
          'group', 'excluded', 'screen', 'reason']
with open(os.path.join(OUT, 'families.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
    for n in CAND:
        x = cont[n]
        w.writerow(dict(name=n, nvars=x['nvars'], ncons=x['ncons'], probtype=x['probtype'], op_class=x['op_class'],
                        family_f53v=x['family_fine'], family=fam[n], family_s1=M.s1(n, fam[n]), family_s2=s2fam[fam[n]],
                        group=M.group(n), excluded=excl[n], screen=not excl[n], reason=why[n]))

# estudio de st_*: todas las continuas st_* (candidatas o no)
st = sorted(n for n in cont if n.startswith('st_'))
with open(os.path.join(OUT, 'st_study.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['name', 'candidate_le100', 'subcollection', 'probtype', 'objtype', 'objcurvature', 'conscurvature',
                'nvars', 'ncons', 'keys', 'key_classes', 'origin_citation', 'links', 'family', 'excluded'])
    for n in st:
        x = rows[n]
        sub = ('misc' if 'misc/' in x['source'] else 'iqp' if 'iqp/' in x['source'] else 'input' if 'input/' in x['source']
               else 'glmp' if n.startswith('st_glmp_') else 'concave (Shectman-Sahinidis 1998)' if 'g00434' in keys(n)
               else 'miqp' if 'miqp' in n else 'otro')
        orig = [kmap[k] for k in keys(n) if M.key_class(k) == 'T']
        lk = sorted({f"{r['kind']}:{(r['b'] if r['a'] == 'N:' + n else r['a'])}" for r in LINKS
                     if 'N:' + n in (r['a'], r['b']) and r['kind'] != 'nombre' and r['decision'] == 'vínculo'})
        w.writerow([n, n in CAND, sub, x['probtype'], x['objtype'], x['objcurvature'], x['conscurvature'], x['nvars'],
                    x['ncons'], ' '.join(keys(n)), ' '.join(M.key_class(k) for k in keys(n)),
                    ' || '.join(o[:120] for o in orig), ' '.join(lk), fam.get(n, ''), excl.get(n, '')])

scr = [n for n in CAND if not excl[n]]
EXP_REL = os.path.relpath(HERE, ROOT)
open(os.path.join(LISTS, 'screen_candidates.txt'), 'w').write(
    '# F5-3a: candidatas de MINLPLib (<= 100 variables) no excluidas por la regla principal; cribado V1 si validadas\n'
    + '\n'.join(f'{EXP_REL}/bch/{n}.bch' for n in sorted(scr, key=M.sha)) + '\n')
# G2 análogo: compartidas por nombre con benchs/optim, mismo tamaño, operadores compatibles, <= 100 variables,
# con restricciones, y primalbound de MINLPLib dentro de nuestro intervalo previo del archivo de IBEX; 12 por sha256
sig = {}
for line in open('lsmear_f5/results/f52a/sig_benchs.tsv'):
    p = line.rstrip('\n').split('\t')
    try: sig[p[0].split('/')[-1][:-4]] = (int(p[1]), int(p[2]))
    except (ValueError, IndexError): pass


def g2_ok(n):
    x = cont[n]
    if not (n in inv and int(x['nvars']) <= 100 and x['op_class'] == 'compatible' and x['nl'] == 'True'
            and int(x['ncons']) > 0 and sig.get(n) == (int(x['nvars']), int(x['ncons']))): return False
    pb = num(rows[n]['primalbound'])
    if pb is None: return False
    v = minform(n, pb); t = 1e-6 * max(1.0, abs(v))
    return any(lo - t <= v <= hi + t for lo, hi, src in ref[n] if src != 'MINLPLib')


g2pool = sorted([n for n in cont if g2_ok(n)], key=M.g2_key)
G2 = g2pool[:12]
open(os.path.join(LISTS, 'g2_converted.txt'), 'w').write(
    '# F5-3a G2 análogo: convertidas de MINLPLib\n' + '\n'.join(f'{EXP_REL}/bch/{n}.bch' for n in G2) + '\n')
open(os.path.join(LISTS, 'g2_original.txt'), 'w').write(
    '# F5-3a G2 análogo: originales de benchs/optim\n' + '\n'.join(f'benchs/optim/{inv[n][0]}/{n}.bch' for n in G2) + '\n')
open(os.path.join(LISTS, 'download_nl.txt'), 'w').write('\n'.join(sorted(set(scr) | set(G2))) + '\n')

# §E: vínculos entre fuentes dentro del E/H congelado de F5-2 (misma comparación de constantes)
EH = [l.strip() for fn in ('F52_E', 'F52_H') for l in open(f'lsmear_f5/f52a/lists/{fn}.txt') if l.strip() and l[0] != '#']
EC = {}
for p in EH:
    n = os.path.basename(p)[:-4]
    EC[n] = nlconsts(f'../benchs/optim/coconutbenchmark-library2/{n}.nl') if '/f52a/bch/' in p else bchconsts('../' + p)
ehl = [(a, b, len(EC[a] & EC[b]), len(EC[a] & EC[b]) / len(EC[a] | EC[b])) for a, b in itertools.combinations(sorted(EC), 2)
       if EC[a] and EC[b] and len(EC[a] & EC[b]) >= 5 and len(EC[a] & EC[b]) / len(EC[a] | EC[b]) >= 0.25]
assert {(a, b) for a, b, _, _ in ehl} == {('hs101', 'hs102'), ('hs101', 'hs103'), ('hs102', 'hs103'), ('hs114', 'process')}

# informe
cnt = collections.Counter(excl[n] for n in CAND)
R = ['# F5-3a: familias de las candidatas de MINLPLib (<= 100 variables) y exclusiones (PREREG_F5-3a.md §3)', '',
     f'candidatas de F5-3v con <= 100 variables: {len(CAND)} en {len({cont[n]["family_fine"] for n in CAND})} familias finas de F5-3v',
     f'familias con la regla principal: {len(set(fam.values()))}',
     f'excluidas por vínculo con una instancia usada: {cnt[True]} instancias en {len({fam[n] for n in CAND if excl[n]})} familias',
     f'para cribar (si se validan): {len(scr)} instancias en {len({fam[n] for n in scr})} familias principales; '
     f'{len({M.s1(n, fam[n]) for n in scr})} con «hs y st_e unidas»; {len({s2fam[fam[n]] for n in scr})} agrupadas',
     f'G2 análogo: {len(g2pool)} compartidas elegibles; muestra de 12 (sha256 «F5-3|g2|»): {", ".join(G2)}',
     f'claves sin clasificar en componentes con candidatas (vinculan por prudencia): {unclassified or "ninguna"}',
     f'candidatas para cribar con < 5 constantes distintivas (la comparación de constantes no las cubre): {sum(len(P[n]["model"]["consts"]) < 5 for n in scr)} de {len(scr)}',
     '', '## Familias principales excluidas (camino más corto hasta una instancia usada)']
for f in sorted({fam[n] for n in CAND if excl[n]}):
    ms = [n for n in CAND if fam[n] == f]
    R.append(f'- {f} ({len(ms)}: {" ".join(ms)})')
    R.append(f'    {why[ms[0]]}')
R += ['', '## Familias principales para el cribado']
for f in sorted({fam[n] for n in scr}):
    ms = [n for n in scr if fam[n] == f]
    R.append(f'- {f:22s} {len(ms):2d}  S1={M.s1(ms[0], f):14s} S2={s2fam[f]:12s} {" ".join(ms)}')
R += ['', '## Señales de «mismo modelo» y su adjudicación (f53a_lib.ADJ)']
R += [f'- {n} [{k}] -> {",".join(h)}: {ev}. {M.ADJ[(n, k)][0].upper()}: {M.ADJ[(n, k)][1]}' for n, k, h, ev in FLAGS]
R += [f'- {a} ~ {b} [entre candidatas]: {ev}. {M.ADJ_CC[(a, b)][0].upper()}: {M.ADJ_CC[(a, b)][1]}' for a, b, ev in FLAGS_CC]
R += ['', '## Recopilaciones (clase H): instancias usadas y candidatas para cribar que las citan',
      '(si una recopilación se tratara como vínculo, estas candidatas quedarían excluidas o unidas)']
R += [f'- {k} «{c}»: {nu} instancias; usadas {len(u)} ({" ".join(u[:6])}{" ..." if len(u) > 6 else ""}); '
      f'para cribar {len(s)} ({" ".join(s[:8])}{" ..." if len(s) > 8 else ""})' for k, c, nu, u, s in HDIAG if s]
R += ['', '## Identidad de restricciones en el texto GAMS (vínculo automático)']
R += [f'- {" = ".join(v)} ({len(k)} restricciones)' for k, v in bycons.items() if len(v) > 1]
R += ['', '## §E. Vínculos entre fuentes dentro del E/H congelado de F5-2 (sin modificar las listas)']
R += [f'- {a} ~ {b}: {k} constantes comunes, Jaccard {j:.2f}' for a, b, k, j in ehl]
R += [f'  {k} -> {v[0]}: {v[1]}' for k, v in M.JOINT_E_MERGE.items()]
R += ['', 'sha256 de entradas:', f'  {sha_file(CSVF)}  instancedata.csv (instantánea del equipo)',
      f'  {sha_file(F53V)}  {F53V}',
      f'  {sha_file(os.path.join(PAGES, "MANIFEST.sha256"))}  MANIFEST.sha256 de las {len(cont)} páginas']
open(os.path.join(OUT, 'families.txt'), 'w').write('\n'.join(R) + '\n')
open(os.path.join(OUT, 'pages_MANIFEST.sha256'), 'w').write(open(os.path.join(PAGES, 'MANIFEST.sha256')).read())
print('\n'.join(R))
