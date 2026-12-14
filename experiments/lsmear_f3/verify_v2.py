#!/usr/bin/env python3
"""
F3 verification of the active V2 scores (PREREG_F3.md section 4, V-a and V-b).

usage: python3 -I verify_v2.py <v2_dual_dir> <v2_e1_dir> <f2a_dual_dir>[,<f2a_dual_dir>...] <out.txt>

V-a (same box, same LP): in every LP decision of the V2 runs (dual log .dec rows),
    the active choice lvar equals the passive V2 winner v2_win, and for the decisions
    taken with the LP (E1 path 1) the active top score (E1 column s1) equals the
    passive top V2 score v2_s1 bit for bit (both written with 17 significant digits),
    and the E1 variable equals lvar.
V-b (boxes of F2a): the .dec rows of the V2 run equal the .dec rows of the F2a run
    (same instance and seed, original LSmear) up to the first decision d* where F2a
    recorded v1_win != v2_win; at d* every column but lvar is equal and lvar(V2 run)
    equals v2_win(F2a). Without any such decision, the common prefix must be equal.
"""
import sys, os, glob, gzip

v2_dual, v2_e1, f2a_dirs, out = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4]
lines = []
def say(s=""):
    print(s); lines.append(s)

def read_csv_gz(path):
    with gzip.open(path, "rt") as f:
        rows = f.read().splitlines()
    return rows[0].split(","), rows[1:]

tot = dict(dec=0, lvar_ok=0, lp=0, score_ok=0, var_ok=0)
vb_ok = vb_n = 0
for f in sorted(glob.glob(os.path.join(v2_dual, "*.dec.csv.gz"))):
    base = os.path.basename(f)[:-len(".dec.csv.gz")]
    hdr, rows = read_csv_gz(f)
    ix = {c: i for i, c in enumerate(hdr)}
    e1hdr, e1rows = read_csv_gz(os.path.join(v2_e1, base + ".csv.gz"))
    e1x = {c: i for i, c in enumerate(e1hdr)}
    e1 = {int(r.split(",")[e1x["row"]]): r.split(",") for r in e1rows}
    n = lv = lp = sc = vv = 0
    for r in rows:
        c = r.split(",")
        n += 1
        if c[ix["lvar"]] == c[ix["v2_win"]]: lv += 1
        e = e1.get(int(c[ix["bis"]]))
        if e is not None and e[e1x["path"]] == "1":
            lp += 1
            if e[e1x["s1"]] == c[ix["v2_s1"]]: sc += 1
            if e[e1x["var"]] == c[ix["lvar"]]: vv += 1
    for k, v in zip(["dec", "lvar_ok", "lp", "score_ok", "var_ok"], [n, lv, lp, sc, vv]): tot[k] += v
    # V-b against F2a
    ref = None
    for d in f2a_dirs:
        p = os.path.join(d, base + ".dec.csv.gz")
        if os.path.exists(p): ref = p
    vb = "no F2a log"
    if ref:
        rh, rr = read_csv_gz(ref)
        rx = {c: i for i, c in enumerate(rh)}
        dstar = None
        for i, r in enumerate(rr):
            c = r.split(",")
            if c[rx["v1_win"]] != c[rx["v2_win"]]: dstar = i; break
        lim = min(len(rr), len(rows)) if dstar is None else dstar + 1
        ok = True; why = ""
        if dstar is not None and dstar >= len(rows): ok = False; why = "V2 run shorter than d*"
        for i in range(min(lim, len(rows))):
            a, b = rows[i].split(","), rr[i].split(",")
            if dstar is not None and i == dstar:
                a2 = [x for k, x in enumerate(a) if k != ix["lvar"]]; b2 = [x for k, x in enumerate(b) if k != rx["lvar"]]
                if a2 != b2: ok = False; why = f"row d*={i} differs"; break
                if a[ix["lvar"]] != b[rx["v2_win"]]: ok = False; why = f"lvar(V2)={a[ix['lvar']]} != v2_win(F2a)={b[rx['v2_win']]} at d*"; break
            elif a != b: ok = False; why = f"row {i} differs before d*"; break
        vb_n += 1; vb_ok += ok
        vb = (f"d*={dstar} (F2a first V1!=V2 winner)" if dstar is not None else f"no V1!=V2 in F2a, common prefix {lim} rows") + \
             (f": OK (lvar(V2)={rows[dstar].split(',')[ix['lvar']]} = v2_win(F2a))" if ok and dstar is not None else (": OK" if ok else f": FAIL {why}"))
    say(f"{base:32s} decisions {n:7d}  V-a lvar==v2_win {lv}/{n}  LP-path {lp}: score bitwise {sc}/{lp}, E1 var {vv}/{lp}  | V-b {vb}")

say()
say(f"V-a TOTAL: lvar == passive v2_win in {tot['lvar_ok']}/{tot['dec']} decisions; "
    f"active top score == passive v2_s1 (bitwise) in {tot['score_ok']}/{tot['lp']} LP decisions; E1 var == lvar in {tot['var_ok']}/{tot['lp']}")
say(f"V-b TOTAL: {vb_ok}/{vb_n} runs consistent with the F2a boxes")
open(out, "w").write("\n".join(lines) + "\n")
