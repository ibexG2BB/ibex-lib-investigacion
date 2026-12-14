# F4-2a: classify the V1-only screen and freeze the final instance lists (PREREG_F4-2.md section 4).
# Reads runner outputs only; runs nothing. Written and hashed BEFORE the screen was run.
#
# usage (from experiments/):
#   python3 -I lsmear_f4/f42_design/f42a_select.py <pool_screen.tsv> <IE_screen.tsv> <outdir>
# writes in <outdir>:
#   frozen_F42a.tsv          one row per screened instance (58 pool + 16 E): V1 result, class, decision, reason
#   frozen_F42a.txt          human-readable report (lists, counts, I-E control, sha256 of inputs and outputs)
#   instances_E_final.txt    stratum E for stage 2: the 16 + additions (paths)
#   instances_D2.txt         stratum D2 for stage 2 (paths), in sha256 order
import os, sys, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f42_lib import sha, inventory, suffixed, group, family, development, parse, lp_frac, read_list

POOL_TSV, IE_TSV, OUT = sys.argv[1:4]
HERE = 'lsmear_f4/f42_design'
MAX_D2, D2_PER_FAMILY = 8, 1
MAX_E_ADD, E_PER_FAMILY = 8, 3
MIN_CELLS, MIN_LP = 50, 0.5

inventory('../benchs/optim')
DEV, DEV_GROUPS, DEV_FAMS = development()
POOL = [l.strip() for l in open(f'{HERE}/instances_F42a_pool.txt') if l.strip() and not l.startswith('#')]
E16P = [l.strip() for l in open(f'{HERE}/instances_E16.txt') if l.strip() and not l.startswith('#')]
name = lambda p: p.split('/')[-1][:-4]
path = {name(p): p for p in POOL + E16P}
pool, e16 = [name(p) for p in POOL], [name(p) for p in E16P]
assert len(set(pool)) == 58 and len(set(e16)) == 16 and not set(pool) & set(e16)
assert not any(group(n) in DEV_GROUPS for n in pool + e16), 'development group in the lists'

scr, ie = parse(POOL_TSV), parse(IE_TSV)
f2 = parse('lsmear_f2/results/screen_base_f2_s1_t30.tsv')     # V1 screen used to select E (seed 1, 30 s)
e1 = parse('lbhist/results/screen_base_s1_t30.tsv')            # V1 screen of E1
assert set(scr) == set(pool), f'pool screen: missing {set(pool) - set(scr)}, extra {set(scr) - set(pool)}'
assert set(ie) == set(e16), f'I-E screen: missing {set(e16) - set(ie)}, extra {set(ie) - set(e16)}'
# only V1 may appear: no V2, no V2-N, seed 1, 60 s (a CRASH line carries only file and status)
for d in list(scr.values()) + list(ie.values()):
    if d['status'] == 'CRASH': continue
    assert d['v2'] == '0' and d['v2n'] == '0', 'a V2/V2-N run in the screen'
    assert float(d['seed']) == 1 and float(d['timeout']) == 60
    assert int(d['lsm_v2n_act']) == 0 and int(d['lsm_v2_rc_fail']) == 0

def classify(d):
    st = d['status']
    if st == 'TIME_OUT':
        return ('D2', '') if lp_frac(d) >= MIN_LP else ('out', f'TIME_OUT, LP {lp_frac(d):.2f} < {MIN_LP}')
    if st == 'SUCCESS':
        if int(d['nb_cells']) < MIN_CELLS: return ('out', f"SUCCESS con {d['nb_cells']} < {MIN_CELLS} celdas")
        if lp_frac(d) < MIN_LP: return ('out', f'SUCCESS, LP {lp_frac(d):.2f} < {MIN_LP}')
        return ('E+', '')
    return ('out', f'estado {st}')   # INFEASIBLE, NO_FEASIBLE_FOUND, UNBOUNDED_OBJ, UNREACHED_PREC, CRASH, ...

cls = {n: classify(scr[n]) for n in pool}
decision = {n: ('fuera', cls[n][1]) for n in pool if cls[n][0] == 'out'}

# one representative per reformulation group among the qualifying files (unsuffixed name first, then sha256)
qual = collections.defaultdict(list)
for n in pool:
    if cls[n][0] != 'out': qual[group(n)].append(n)
reps = []
for g, ms in qual.items():
    ms = sorted(ms, key=lambda n: (suffixed(n), sha(n)))
    reps.append(ms[0])
    for m in ms[1:]: decision[m] = ('fuera', f'mismo grupo ({g}) que {ms[0]}, que lo representa')

# D2: sha256 order, at most D2_PER_FAMILY per family, at most MAX_D2
D2, fam_d2 = [], collections.Counter()
for n in sorted([r for r in reps if cls[r][0] == 'D2'], key=sha):
    f = family(n)
    if fam_d2[f] >= D2_PER_FAMILY: decision[n] = ('fuera', f'familia {f} ya representada en D2')
    elif len(D2) >= MAX_D2: decision[n] = ('fuera', f'D2 completo ({MAX_D2})')
    else: D2.append(n); fam_d2[f] += 1; decision[n] = ('D2', '')

# additions to E: sha256 order, at most E_PER_FAMILY per family counting the 16, at most MAX_E_ADD
EADD, fam_e = [], collections.Counter(family(n) for n in e16)
for n in sorted([r for r in reps if cls[r][0] == 'E+'], key=sha):
    f = family(n)
    if fam_e[f] >= E_PER_FAMILY: decision[n] = ('fuera', f'familia {f} ya tiene {E_PER_FAMILY} en E')
    elif len(EADD) >= MAX_E_ADD: decision[n] = ('fuera', f'adiciones a E completas ({MAX_E_ADD})')
    else: EADD.append(n); fam_e[f] += 1; decision[n] = ('E (adición)', '')
assert set(decision) == set(pool)

# I-E control: the 16 reproduce the F2 screen exactly (same tree): status, cells, uplo, loup
ie_bad = []
for n in e16:
    a, b = ie[n], f2[n]
    if not (a['status'] == 'SUCCESS' and all(a[k] == b[k] for k in ('status', 'nb_cells', 'uplo', 'loup'))):
        ie_bad.append(n)
for n in e16: decision[n] = ('E', '') if n not in ie_bad else ('E', 'I-E NO reproduce el cribado F2')

prior = lambda n: 'sí' if (n in f2 or n in e1) else 'no'   # V1 runs/logs before F4-2 (E1, F1 aggregate, F2)
os.makedirs(OUT, exist_ok=True)
cols = ['instancia', 'ruta', 'grupo', 'familia', 'familia_dev', 'contacto_V1_previo', 'estado', 'celdas', 'tiempo_s',
        'LP', 'uplo', 'loup', 'clase', 'decision', 'motivo', 'sha256_12']
with open(f'{OUT}/frozen_F42a.tsv', 'w') as fh:
    fh.write('\t'.join(cols) + '\n')
    for n in e16 + sorted(pool, key=sha):
        d = ie[n] if n in ie else scr[n]
        c = 'E (seleccionada en el diseño)' if n in ie else cls[n][0]
        row = [n, path[n], group(n), family(n), 'sí' if family(n) in DEV_FAMS else 'no', prior(n), d['status'],
               d.get('nb_cells', ''), d.get('time', ''), f"{lp_frac(d):.3f}" if 'lsm_vtb' in d else '',
               d.get('uplo', ''), d.get('loup', ''), c, decision[n][0], decision[n][1], sha(n)[:12]]
        fh.write('\t'.join(map(str, row)) + '\n')
with open(f'{OUT}/instances_E_final.txt', 'w') as fh:
    fh.write('# F4-2 stratum E (frozen after F4-2a): 16 from the design + additions from F4-2a\n')
    for n in e16 + EADD: fh.write(path[n] + '\n')
with open(f'{OUT}/instances_D2.txt', 'w') as fh:
    fh.write('# F4-2 stratum D2 (frozen after F4-2a), sha256 order\n')
    for n in D2: fh.write(path[n] + '\n')

def h(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
with open(f'{OUT}/frozen_F42a.txt', 'w') as fh:
    w = lambda s='': fh.write(s + '\n')
    w('# F4-2a: V1-only screen, classification and frozen lists (f42a_select.py)')
    w(f'pool screened: {len(pool)}; status counts: {dict(collections.Counter(scr[n]["status"] for n in pool))}')
    w(f'classes: {dict(collections.Counter(cls[n][0] for n in pool))}; qualifying groups: {len(reps)}')
    w(f'I-E control (16 E reproduce the F2 screen: status, cells, uplo, loup): '
      f"{'PASS 16/16' if not ie_bad else 'FAIL ' + ','.join(ie_bad)}")
    w()
    w(f'stratum E final: {len(e16) + len(EADD)} = 16 + {len(EADD)} additions')
    for n in EADD: w(f'  + {path[n]}  family={family(n)}  cells={scr[n]["nb_cells"]}  LP={lp_frac(scr[n]):.2f}')
    w(f'stratum D2: {len(D2)}')
    for n in D2: w(f'  {path[n]}  family={family(n)}  dev_family={"yes" if family(n) in DEV_FAMS else "no"}  '
                   f'cells@60s={scr[n]["nb_cells"]}  LP={lp_frac(scr[n]):.2f}  sha={sha(n)[:12]}')
    w()
    w('sha256:')
    for p in (POOL_TSV, IE_TSV, f'{OUT}/frozen_F42a.tsv', f'{OUT}/instances_E_final.txt', f'{OUT}/instances_D2.txt',
              f'{HERE}/f42a_select.py', f'{HERE}/f42_lib.py'):
        w(f'  {h(p)}  {p}')
print(open(f'{OUT}/frozen_F42a.txt').read())
