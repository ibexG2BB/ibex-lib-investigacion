# usage: python3 -I struct_dups.py <path to benchs/optim>   (read-only; output: struct_dups.txt)
# Structural near-duplicate scan of IBEX .bch files (read-only).
# Signature 1: objective expression with identifiers renamed in order of appearance.
# Signature 2: (nvar, sorted multiset of variable bounds).
import re, sys, os, itertools, collections
FUN = {'sqrt','exp','log','ln','sin','cos','tan','abs','max','min','sqr','atan','asin','acos','cosh','sinh','tanh','sign','pow','inf','in','minimize','constraints','end'}
def parse(path):
    txt = open(path).read()
    txt = re.sub(r'//[^\n]*', '', txt)
    low = txt
    m = re.search(r'(?is)variables(.*?)minimize', low)
    vars_ = []
    if m:
        for vm in re.finditer(r'([A-Za-z_]\w*)\s*(\[[^\]]*\])?\s*in\s*\[\s*([^,\]]+)\s*,\s*([^\]]+)\]', m.group(1)):
            name, arr, lo, hi = vm.groups()
            size = 1
            if arr:
                try: size = eval(arr.strip('[]').replace(']', '').replace('[', '*'))
                except Exception: size = 1
            def num(s):
                s = s.strip().replace('oo', '1e300').replace('+1e300','1e300')
                try: return round(float(eval(s, {}, {})), 6)
                except Exception: return s
            vars_ += [(num(lo), num(hi))] * int(size)
    om = re.search(r'(?is)minimize(.*?);', low)
    obj = om.group(1) if om else ''
    obj = re.sub(r'\s+', '', obj)
    names = {}
    def ren(mm):
        w = mm.group(0)
        if w.lower() in FUN or re.fullmatch(r'\d.*', w): return w
        if w not in names: names[w] = 'v%d' % len(names)
        return names[w]
    nobj = re.sub(r'[A-Za-z_]\w*', ren, obj)
    nobj = re.sub(r'(\d)\.(\D|$)', r'\1\2', nobj)
    return len(vars_), tuple(sorted(map(str, vars_))), nobj
root = sys.argv[1]
dirs = ['easy','medium','hard','others','unsolved','blowup']
info = {}
for d in dirs:
    for f in sorted(os.listdir(os.path.join(root, d))):
        if f.endswith('.bch'):
            info[d + '/' + f[:-4]] = parse(os.path.join(root, d, f))
byobj = collections.defaultdict(list); bybnd = collections.defaultdict(list)
for k, (n, b, o) in info.items():
    if len(o) > 6: byobj[o].append(k)
    if n >= 3: bybnd[(n, b)].append(k)
print('== same normalized objective')
for o, ks in byobj.items():
    if len(ks) > 1: print(' ', ' | '.join(ks), '   obj=', o[:80])
print('== same nvar and same multiset of bounds')
for (n, b), ks in bybnd.items():
    if len(ks) > 1: print(' ', n, ' | '.join(ks))
