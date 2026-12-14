# F4-2: shared definitions (reformulation groups, families, development set, sha256 order, RESULT parsing).
# Used by select_pool.py (design) and f42a_select.py (F4-2a freeze). Paths are relative to experiments/.
import os, re, hashlib

DIRS = ['easy', 'medium', 'hard', 'others', 'unsolved', 'blowup']

def sha(name):
    """Ordering / tie-break rule fixed before any data: sha256 of the file name, e.g. 'haverly.bch'."""
    return hashlib.sha256((name + '.bch').encode()).hexdigest()

ALL_NAMES = set()      # filled by inventory()

def inventory(root):
    """{instance name: [directories]} for the .bch files of DIRS; also fills ALL_NAMES."""
    files = {}
    for d in DIRS:
        for f in sorted(os.listdir(os.path.join(root, d))):
            if f.endswith('.bch'):
                files.setdefault(f[:-4], []).append(d)
    ALL_NAMES.update(files)
    return files

# ---------- reformulation groups ----------
def base_name(n):
    # '-<digits>' and '-abs' are always reformulation suffixes; 'bis', 'ter', 'fact' only if the stripped name is
    # itself a benchmark file (so that e.g. 'water' is not read as 'wa' + 'ter').
    prev = None
    while prev != n:
        prev = n
        n = re.sub(r'-\d+$', '', n)
        n = re.sub(r'-abs$', '', n)
        m = re.match(r'(.+?)(bis|ter|fact)$', n)
        if m and m.group(1) in ALL_NAMES: n = m.group(1)
    return n

def suffixed(n):
    return base_name(n) != n

# by structure, verified by reading the files (F4-2_DISENO.md section 4): key -> other members
STRUCT = {
    'ex7_2_3': ['ex3_1_1'],          # ex3_1_1 = ex7_2_3 with the GP constraints multiplied by their denominators
    'ex8_1_7': ['m4wd'],             # same objective and constraints; m4wd has bounds [-1e8,1e8] instead of [-5,5]
    'ex5_2_2_case1': ['haverly'],    # Haverly pooling problem, case 1, in two formulations (optimum -400)
    'ex8_5_2': ['ex8_5_2_1'],        # identical except lower bounds 1e-10 vs 1e-8
    'water': ['water1'],             # same objective; water1(-abs) has the bounds of water-abs/water: one group
    'hhfair': ['hhfair1'],           # same objective (and name): one group
}

def group(n):
    b = base_name(n)
    for k, ms in STRUCT.items():
        if b == k or b in ms: return k
    return b

# ---------- families ----------
# GLOBALLib names exC_S_k come from Floudas et al. (1999), chapter C, section S: family = exC_S.
# Other names: their reformulation group, except the explicit cases below.
FAM_EXTRA = {'ex5_2_2_case1': 'ex5_2', 'ex8_1_7': 'ex8_1', 'qp1': 'qp', 'qp2': 'qp', 'abel': 'abel',
             'schwefel5': 'schwefel5'}

def family(n):
    g = group(n)
    if g in FAM_EXTRA: return FAM_EXTRA[g]
    m = re.match(r'(ex\d+_\d+)_', g)
    return m.group(1) if m else g

# ---------- development set ----------
def read_list(p):
    return [l.strip().split('/')[-1][:-4] for l in open(p) if l.strip() and not l.startswith('#')]

def development():
    """(DEV instances, DEV groups, DEV families). A u B of F2a; F3/F4-1 instances are a subset."""
    dev = set(read_list('lsmear_f2/instances_A.txt') + read_list('lsmear_f2/instances_B.txt'))
    f34 = set(read_list('lsmear_f4/instances_H.txt') + read_list('lsmear_f4/instances_L.txt')
              + read_list('lsmear_f4/instances_D.txt'))
    assert f34 <= dev
    return dev, {group(n) for n in dev}, {family(n) for n in dev}

# ---------- RESULT lines ----------
def parse(fn):
    """{instance name: {key: value}} from the RESULT lines of a runner output (one line per instance)."""
    out = {}
    for line in open(fn):
        if line.startswith('RESULT'):
            d = dict(kv.split('=', 1) for kv in line.rstrip('\n').split('\t')[1:] if '=' in kv)
            out[d['file'].split('/')[-1][:-4]] = d
    return out

def lp_frac(d):
    v = int(d.get('lsm_vtb', 0) or 0)
    return int(d.get('lsm_lp_used', 0) or 0) / v if v else 0.0
