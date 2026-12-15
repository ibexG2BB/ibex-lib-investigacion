#!/usr/bin/env python3
"""
F4-2 stage 2 (PREREG_F4-2.md section 5 and 8bis.3, item 1): list of the E instances whose timed triples are
repeated (V1 took < 1 s in its screen). Mechanical, from the frozen F4-2a table; written BEFORE any V2/V2-N run.

usage (from experiments/): python3 -I lsmear_f4/f42_design/f42b_lists.py
  reads  lsmear_f4/f42_design/frozen/{instances_E_final.txt, frozen_F42a.tsv}, lsmear_f2/results/screen_base_f2_s1_t30.tsv
  writes lsmear_f4/f42_design/frozen/instances_E_short.txt (same order as instances_E_final.txt)

Screen time: column tiempo_s of frozen_F42a.tsv (F4-2a, V1, seed 1). For the 16 E-design instances it asserts that
the F2 screen (the one used to select them) puts each instance on the same side of 1 s, so either source gives the
same list.
"""
import csv, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from f42_lib import parse

D = 'lsmear_f4/f42_design/frozen'
E = [l.strip() for l in open(f'{D}/instances_E_final.txt') if l.strip() and not l.startswith('#')]
tab = {r['ruta']: r for r in csv.DictReader(open(f'{D}/frozen_F42a.tsv'), delimiter='\t')}
f2 = parse('lsmear_f2/results/screen_base_f2_s1_t30.tsv')
short = []
for p in E:
    r = tab[p]
    t = float(r['tiempo_s'])
    assert r['estado'] == 'SUCCESS', p
    n = r['instancia']
    if n in f2:
        assert (float(f2[n]['time']) < 1.0) == (t < 1.0), f'{n}: F2 and F4-2a screens disagree on the 1 s side'
    if t < 1.0:
        short.append(p)
with open(f'{D}/instances_E_short.txt', 'w') as fh:
    fh.write('# F4-2 stage 2: E instances whose timed triples are repeated (V1 < 1 s in the screen, frozen_F42a.tsv)\n')
    fh.write(''.join(p + '\n' for p in short))
print(f'{len(short)} of {len(E)} E instances are short')
