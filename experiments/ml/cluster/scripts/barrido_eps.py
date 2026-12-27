#!/usr/bin/env python3
"""Diagnóstico del efecto cluster.
(1) Barrido de precisión: nodos de la configuración completa para eps = 1e-2..1e-7 (-r y -a iguales).
    Con cotas de primer orden y un mínimo no degenerado se espera nodos ~ eps^(-n/2); con cotas de
    segundo orden, nodos ~ constante.
(2) Volcado por nodo (IBEX_NODE_DUMP, binario instrumentado) a eps por defecto, para ubicar las cajas.
Uso: python3 barrido_eps.py BIN [-j 3]"""
import sys, os, json, subprocess, tempfile, argparse, csv
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
OPC = "--random-seed 1 --bisector lsmear-lffix --relax both --loup ipoptxn --ipopt-diam=1e8 --cvx-close --cvx-backoff=64 --cvx-test 2".split()
EPS = [1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7]
ap = argparse.ArgumentParser(); ap.add_argument('bin'); ap.add_argument('-j', type=int, default=3); ap.add_argument('-t', type=float, default=120)
a = ap.parse_args()
res = os.path.join(R, 'experiments/ml/cluster/resultados')
d = pd.read_csv(os.path.join(R, 'experiments/componentes/resultados/completo_fix.csv')).drop_duplicates('instancia', keep='last')
sel = d[(d.estado == 'resuelta') & (d.nodos >= 300) & (d.cpu <= 20)]
def ruta(g, i):
    return os.path.join(R, 'experiments/complejidad/instancias' if g == 'familias' else f'benchs/optim/{g}', i + '.bch')
def correr(job):
    g, i, e, dump = job
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ)
        cmd = [a.bin, ruta(g, i), '--solve', '-t', str(a.t)] + OPC
        if e is not None: cmd += ['-r', str(e), '-a', str(e)]
        if dump: env['IBEX_NODE_DUMP'] = os.path.join(res, 'nodos', i + '.txt')
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp, env=env, timeout=a.t * 2 + 60)
            j = json.loads(p.stdout.strip().splitlines()[-1])
        except Exception as ex:
            j = {'status': 'error:' + type(ex).__name__}
    return dict(grupo=g, instancia=i, eps='def' if e is None else e, estado=j.get('status'), nodos=j.get('nodes'),
                tiempo=j.get('time'), loup=j.get('loup'), uplo=j.get('uplo'), nvar=None)
os.makedirs(os.path.join(res, 'nodos'), exist_ok=True)
jobs = [(r.grupo, r.instancia, None, True) for r in sel.itertuples()] + [(r.grupo, r.instancia, e, False) for r in sel.itertuples() for e in EPS]
out = os.path.join(res, 'barrido_eps.csv')
with ThreadPoolExecutor(a.j) as ex, open(out, 'w', newline='') as f:
    w = None
    for r in ex.map(correr, jobs):
        r['nvar'] = int(sel.set_index('instancia').loc[r['instancia'], 'nvar'])
        if w is None: w = csv.DictWriter(f, fieldnames=list(r)); w.writeheader()
        w.writerow(r); f.flush(); print(r['instancia'], r['eps'], r['estado'], r['nodos'], flush=True)
