# F4-2 design: which earlier phase touched each candidate instance, and how (read-only).
# usage (from experiments/): python3 -I lsmear_f4/f42_design/contact_audit.py <instance names...>
# Prints one row per instance; a column is the number of files/rows of that source naming the instance.
# Sources and what they contain:
#   E1scr   lbhist/results/screen_base_s1_t30.tsv       V1 run, seed 1, 30 s (status, cells)
#   E1log   lbhist/data/**                               V1 per-bisection log: path, LP status, top-5 *V1* LSmear scores
#   F1agg   lsmear_f2/f1_diagnostic/fallback_*.csv      F1: aggregated V1 fallback causes (from E1log)
#   F2scr   lsmear_f2/results/screen_base_f2_s1_t30.tsv V1 run, seed 1, 30 s (status, cells, LSmear counters)
#   F2c1    lsmear_f2/results/screen_c1_unaffected_*    run with C1 on (C1 never triggered: identical tree)
#   F2a     lsmear_f2/data/** , results/f2a*            dual log: PASSIVE V2 scores          <- contact with V2
#   F2b     lsmear_f2/results/f2b*                       C1 timing / diagnostic runs
#   E2      lbhist_e2/data/**, results/**                near-tie counterfactual pilot (V1 probe)
#   F3      lsmear_f3/data/**, results/**, post_guard    V2 active runs / analyses           <- contact with V2
#   F4      lsmear_f4/data/**, results/**                V1/V2/V2-N runs                     <- contact with V2, V2-N
#   MLB     lsmear_f2/f1_diagnostic/mlb_all.csv          external table (other rules), not produced by us
import os, re, sys, glob, gzip
names = sys.argv[1:]
def files(pattern):
    return [f for f in glob.glob(pattern, recursive=True) if os.path.isfile(f)]
def hits_in_names(paths, n):
    rx = re.compile(r'(^|/|__)' + re.escape(n) + r'(\.bch|__)')
    return sum(1 for p in paths if rx.search(p))
def hits_in_text(paths, n):
    rx = re.compile(r'(^|[/,\t=])' + re.escape(n) + r'(\.bch|\.nl)?([,\t\s]|$)', re.M)
    c = 0
    for p in paths:
        op = gzip.open if p.endswith('.gz') else open
        try:
            with op(p, 'rt', errors='replace') as fh:
                c += len(rx.findall(fh.read()))
        except Exception:
            pass
    return c
src = {
 'E1scr': ('text', files('lbhist/results/screen_base_s1_t30.tsv')),
 'E1log': ('name', files('lbhist/data/**/*')),
 'F1agg': ('text', files('lsmear_f2/f1_diagnostic/fallback_*.csv')),
 'F2scr': ('text', files('lsmear_f2/results/screen_base_f2_s1_t30.tsv')),
 'F2c1':  ('text', files('lsmear_f2/results/screen_c1_unaffected_*')),
 'F2a':   ('both', files('lsmear_f2/data/**/*') + files('lsmear_f2/results/f2a*') + files('lsmear_f2/results/f2a*/**/*')),
 'F2b':   ('text', files('lsmear_f2/results/f2b*') + files('lsmear_f2/results/f2b/**/*')),
 'E2':    ('both', files('lbhist_e2/data/**/*') + [f for f in files('lbhist_e2/results/**/*') if not f.endswith('.gz')] + files('lbhist_e2/plan/**/*')),
 'F3':    ('both', files('lsmear_f3/data/**/*') + [f for f in files('lsmear_f3/results/**/*') if not f.endswith('.gz')] + files('lsmear_f3/post_guard/**/*.csv')),
 'F4':    ('both', files('lsmear_f4/data/**/*') + [f for f in files('lsmear_f4/results/**/*') if not f.endswith('.gz')]),
 'MLB':   ('text', files('lsmear_f2/f1_diagnostic/mlb_all.csv')),
}
# text search only in plain-text result files (not the big .gz logs) to keep it fast; names cover logs
print('instance\t' + '\t'.join(src))
for n in names:
    row = []
    for k, (mode, paths) in src.items():
        if mode == 'name': c = hits_in_names(paths, n)
        elif mode == 'text': c = hits_in_text(paths, n)
        else: c = hits_in_names(paths, n) + hits_in_text([p for p in paths if not p.endswith('.gz')], n)
        row.append(str(c))
    print(n + '\t' + '\t'.join(row))
