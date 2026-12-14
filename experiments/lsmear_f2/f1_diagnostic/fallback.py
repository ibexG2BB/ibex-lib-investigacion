# Read-only characterisation of LSmear fallbacks from existing E1 logs (no new runs).
import pandas as pd, numpy as np, glob, sys, os
grp = sys.argv[1]   # A or B
meta = {}
for line in open(sys.argv[2] if len(sys.argv)>2 else f'results/expon_{grp}.tsv'):
    d = dict(kv.split('=', 1) for kv in line.strip().split('\t')[1:] if '=' in kv)
    meta[(d['file'].split('/')[-1].replace('.bch', ''), int(float(d['seed'])))] = (int(d['nvar']), int(d['nctr']), d['status'], int(d['nb_cells']), float(d['time']))
def cause(d):
    c = np.full(len(d), 'other', dtype=object)
    c[d['path'] == 1] = 'LP'
    c[d['path'] == 2] = 'SSR_unbounded_box'
    p3 = d['path'] == 3
    c[p3 & (d['lp_nb_mult'] == 0)] = 'SSR_k0'
    c[p3 & (d['lp_nb_mult'] == 1)] = 'SSR_k1'
    for s, n in [(2, 'Infeasible'), (4, 'Unbounded'), (5, 'Timeout'), (6, 'MaxIter'), (7, 'Unknown')]:
        c[p3 & (d['lp_nb_mult'] < 0) & (d['lp_status'] == s)] = 'SSR_LP_' + n
    c[d['path'] == 4] = 'SSR_no_lvar'
    c[d['path'] == 5] = 'LF_inf_deriv'
    c[d['path'] == 6] = 'LF_no_var'
    return c
out = []
for f in sorted(glob.glob(f'data/{grp}/*.csv.gz')):
    b = os.path.basename(f)[:-7]; _, inst, s = b.split('__'); seed = int(s[1:])
    d = pd.read_csv(f, usecols=['path', 'lp_status', 'lp_nb_mult', 'var', 'y_lb', 'loup'])
    if len(d) == 0: continue
    nvar, nctr, st, cells, t = meta[(inst, seed)]
    d['cause'] = cause(d); d['is_y'] = d['var'] == nvar
    g = d.groupby('cause').agg(n=('cause', 'size'), y=('is_y', 'mean'), ub=('loup', lambda x: np.isfinite(x).mean()))
    for c, r in g.iterrows():
        out.append(dict(inst=inst, seed=seed, nvar=nvar, nctr=nctr, status=st, cause=c, n=r.n, frac_y=r.y, frac_finiteUB=r.ub, rows=len(d)))
o = pd.DataFrame(out)
o.to_csv(f'/tmp/claude-0/s/058930962787/scratchpad/f1/fallback_{grp}.csv', index=False)
pooled = o.groupby('cause').n.sum(); print('== pooled share (%)'); print((100 * pooled / pooled.sum()).round(3).sort_values(ascending=False).to_string())
o['share'] = o.n / o.rows
macro = o.groupby(['inst', 'cause']).share.mean().unstack(fill_value=0)
print('== per instance (mean over seeds, % of bisections)')
info = o.groupby('inst')[['nvar', 'nctr']].first()
info['rows'] = o.groupby(['inst', 'seed']).rows.first().groupby('inst').mean().round(0)
print(pd.concat([info, (100 * macro).round(1)], axis=1).sort_values('nctr').to_string())
print('== frac y chosen / finite UB by cause (pooled)')
o['ny'] = o.n * o.frac_y; o['nub'] = o.n * o.frac_finiteUB
gg = o.groupby('cause')[['n', 'ny', 'nub']].sum(); print((gg[['ny', 'nub']].div(gg.n, axis=0)).round(3).to_string())
