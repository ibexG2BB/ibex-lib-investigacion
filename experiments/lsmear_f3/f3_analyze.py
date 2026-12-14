#!/usr/bin/env python3
"""
F3 analysis (pre-registered in PREREG_F3.md section 7): LSmear V2 (canonical) vs original V1,
from the sequential interleaved timing runs of the pilot.

usage: python3 -I f3_analyze.py <out_dir> H=<tsv> L=<tsv> D=<tsv> verif=<tsv>[,<tsv>...]
                                 v2_e1=<dir> v1_e1=<dir>[,<dir>...]

Writes <out_dir>/{summary.txt, per_instance.csv, per_seed.csv, runs.csv, mechanism.csv}.
"""
import sys, os, glob
import numpy as np
import pandas as pd

out = sys.argv[1]
args = dict(a.split("=", 1) for a in sys.argv[2:])
os.makedirs(out, exist_ok=True)
lines = []
def say(s=""):
    print(s); lines.append(s)

BAD = {"TIME_OUT", "CRASH"}

def load(path, block):
    rows = []
    for line in open(path):
        if not line.startswith("RESULT"): continue
        d = dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)
        d["block"] = block; rows.append(d)
    df = pd.DataFrame(rows)
    for c in ["seed", "v2", "nb_cells", "time", "uplo", "loup", "gap", "lsm_vtb", "lsm_lp_used", "lsm_v2_rc_fail", "pair", "order", "load1"]:
        if c in df: df[c] = pd.to_numeric(df[c], errors="coerce")
    df["inst"] = df.file.str.replace("benchs/optim/", "", regex=False).str.replace(".bch", "", regex=False)
    df["term"] = ~df.status.isin(BAD)
    df["rel_gap"] = df.gap / df.loup.abs()
    return df

R = pd.concat([load(args[b], b) for b in ["H", "L", "D"]], ignore_index=True)
R.to_csv(os.path.join(out, "runs.csv"), index=False)

def gm(x):
    x = np.asarray(list(x), dtype=float)
    return float(np.exp(np.mean(np.log(x)))) if len(x) else float("nan")

PS, PI = [], []
for (blk, inst), g in R.groupby(["block", "inst"], sort=False):
    a = g[g.v2 == 0].set_index("seed"); b = g[g.v2 == 1].set_index("seed")
    seeds = sorted(set(a.index) & set(b.index))
    rc, rt, worse = [], [], []
    for s in seeds:
        both = a.loc[s, "term"] and b.loc[s, "term"]
        r_c = b.loc[s, "nb_cells"] / a.loc[s, "nb_cells"] if both and a.loc[s, "nb_cells"] > 0 else np.nan
        r_t = b.loc[s, "time"] / a.loc[s, "time"] if both and a.loc[s, "time"] > 0 else np.nan
        tpc = (b.loc[s, "time"] / b.loc[s, "nb_cells"]) / (a.loc[s, "time"] / a.loc[s, "nb_cells"]) if a.loc[s, "nb_cells"] > 0 and b.loc[s, "nb_cells"] > 0 else np.nan
        if both: rc.append(r_c); rt.append(r_t)
        worse.append(bool((a.loc[s, "term"] and not b.loc[s, "term"]) or (both and r_c > 1.5)))
        PS.append(dict(block=blk, inst=inst, seed=s, v1_status=a.loc[s, "status"], v2_status=b.loc[s, "status"],
                       v1_cells=int(a.loc[s, "nb_cells"]), v2_cells=int(b.loc[s, "nb_cells"]), r_cells=r_c,
                       v1_time=a.loc[s, "time"], v2_time=b.loc[s, "time"], r_time=r_t, r_time_per_cell=tpc,
                       v1_uplo=a.loc[s, "uplo"], v2_uplo=b.loc[s, "uplo"], v1_loup=a.loc[s, "loup"], v2_loup=b.loc[s, "loup"],
                       v1_gap=a.loc[s, "gap"], v2_gap=b.loc[s, "gap"], v1_rel_gap=a.loc[s, "rel_gap"], v2_rel_gap=b.loc[s, "rel_gap"],
                       v1_lp_share=a.loc[s, "lsm_lp_used"] / max(1, a.loc[s, "lsm_vtb"]), v2_lp_share=b.loc[s, "lsm_lp_used"] / max(1, b.loc[s, "lsm_vtb"]),
                       v2_rc_fail=int(b.loc[s, "lsm_v2_rc_fail"]),
                       identical=all(str(a.loc[s, f]) == str(b.loc[s, f]) for f in ["status", "nb_cells", "uplo", "loup", "loup_point"])))
    na, nb = int(a.term.sum()), int(b.term.sum())
    Rc, Rt = (gm(rc) if rc else np.nan), (gm(rt) if rt else np.nan)
    if na != nb: cls = "win" if nb > na else "loss"
    elif not rc: cls = "tie_unresolved"
    else: cls = "win" if Rc < 0.95 else ("loss" if Rc > 1.05 else "tie")
    PI.append(dict(block=blk, inst=inst, v1_solved=na, v2_solved=nb, R_cells=Rc, R_time=Rt, cls=cls,
                   all3_both=(len(rc) == 3), worse_all3=(len(seeds) == 3 and all(worse)),
                   v2_timeout_where_v1_solved=int(sum(1 for s in seeds if a.loc[s, "term"] and not b.loc[s, "term"])),
                   v1_timeout_where_v2_solved=int(sum(1 for s in seeds if b.loc[s, "term"] and not a.loc[s, "term"])),
                   identical_all=all(p["identical"] for p in PS if p["inst"] == inst)))
PS, PI = pd.DataFrame(PS), pd.DataFrame(PI)
PS.to_csv(os.path.join(out, "per_seed.csv"), index=False); PI.to_csv(os.path.join(out, "per_instance.csv"), index=False)

def gm_set(insts, col="R_cells"):
    P = PI[PI.inst.isin(insts) & PI.all3_both]
    return gm(P[col]), len(P)

H = list(PI[PI.block == "H"].inst); L = list(PI[PI.block == "L"].inst); D = list(PI[PI.block == "D"].inst)
say("################ F3 pilot: LSmear V2 (canonical) vs V1 (original); C1 off in both")
say(f"runs: {len(R)}; status V1: {R[R.v2==0].status.value_counts().to_dict()}; V2: {R[R.v2==1].status.value_counts().to_dict()}; "
    f"V2 reduced-cost read failures: {int(R.lsm_v2_rc_fail.fillna(0).sum())}")
cols = ["inst", "seed", "v1_status", "v2_status", "v1_cells", "v2_cells", "r_cells", "v1_time", "v2_time", "r_time", "r_time_per_cell", "v1_lp_share", "v2_lp_share", "identical"]
with pd.option_context("display.width", 250, "display.max_columns", 40):
    for blk in ["H", "L", "D"]:
        say(f"\n-- block {blk}, per seed")
        say(PS[PS.block == blk][cols].to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    say("\n-- per instance (R = geometric mean over the seeds where both terminated)")
    say(PI.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

say("\n################ PRE-REGISTERED CRITERIA (PREREG_F3.md section 7)")
gH, nH = gm_set(H); gHt, _ = gm_set(H, "R_time")
say(f"C1  GM_cells(H) = {gH:.4f} over {nH}/{len(H)} instances with 3/3 seeds terminated in both  -> {gH <= 0.90}")
per_seed = {}
for s in [1, 2, 3]:
    x = PS[(PS.block == "H") & (PS.seed == s)].r_cells.dropna()
    per_seed[s] = gm(x) if len(x) == len(H) else float("nan")
c2 = all(v <= 1.00 for v in per_seed.values()) and sum(v <= 0.95 for v in per_seed.values()) >= 2
say(f"C2  per-seed GM of r_s over H: {', '.join(f's{s}={v:.4f}' for s, v in per_seed.items())}  (all <= 1.00 and >= 2 of 3 <= 0.95) -> {c2}")
gBH, nBH = gm_set(["medium/bearing", "medium/himmel16"])
say(f"C3  GM_cells(bearing, himmel16) = {gBH:.4f} (n={nBH})  -> {gBH <= 1.00}")
wins = int((PI[PI.block == "H"].cls == "win").sum())
worseHL = PI[PI.block.isin(["H", "L"]) & PI.worse_all3].inst.tolist()
toHL = int(PI[PI.block.isin(["H", "L"])].v2_timeout_where_v1_solved.sum())
c4 = wins >= 3 and not worseHL and toHL == 0
say(f"C4  V2 wins {wins}/5 H instances (>= 3); >1.5x worse in all 3 seeds (H, L): {worseHL}; V2 TIME_OUT where V1 solved (H, L): {toHL}  -> {c4}")
say(f"C5  GM_time(H) = {gHt:.4f}  -> {gHt <= 0.95}")
gL, nL = gm_set(L)
redD = []
for inst in D:
    x = PS[(PS.inst == inst) & (PS.v1_status == "TIME_OUT") & (PS.v2_status == "TIME_OUT")]
    if len(x) == 3 and (x.v2_uplo < x.v1_uplo).all(): redD.append(inst)
c6 = (gL <= 1.05) and not redD
say(f"C6  GM_cells(L) = {gL:.4f} (n={nL}) <= 1.05; D instances with lower V2 LB at the time limit in all 3 seeds: {redD}  -> {c6}")
cont = (gH <= 0.90) and c2 and (gBH <= 1.00) and c4 and (gHt <= 0.95) and c6
close = gH >= 0.95
verdict = "CONTINUE (prepare an independent evaluation proposal, do not run it)" if cont else ("CLOSE" if close else "INCONCLUSIVE")
say(f"\n-> pre-registered verdict: {verdict}")
say("   (a high frequency of variable changes is NOT used as evidence of improvement)")

say("\n################ planned descriptive analyses")
for blk in ["H", "L"]:
    P = PS[PS.block == blk]
    say(f"{blk}: time per cell V2/V1 (GM over seeds and instances): {gm(P.r_time_per_cell.dropna()):.4f}; "
        f"sign of r_s per instance: " + "; ".join(f"{i.split('/')[1]}: " + "".join('-' if r < 1 else ('+' if r > 1 else '=') for r in P[P.inst == i].r_cells) for i in P.inst.unique()))
ctl = PS[PS.inst == "medium/ex6_2_12"]
if len(ctl):
    say(f"L control ex6_2_12: identical trees in {int(ctl.identical.sum())}/{len(ctl)} seeds; time ratio (pure overhead of reading r) "
        f"GM {gm(ctl.r_time):.4f}, per seed {', '.join(f'{v:.3f}' for v in ctl.r_time)}")
for inst in D:
    x = PS[PS.inst == inst]
    say(f"D {inst}: " + " | ".join(f"s{int(r.seed)} V1 {r.v1_status} cells {r.v1_cells} LB {r.v1_uplo:.8g} UB {r.v1_loup:.8g} gap {r.v1_gap:.4g}"
                                    f" ; V2 {r.v2_status} cells {r.v2_cells} t {r.v2_time:.2f} LB {r.v2_uplo:.8g} UB {r.v2_loup:.8g} gap {r.v2_gap:.4g}" for r in x.itertuples()))

# V-c: logged verification runs (A protocol) have the same cells as the timed V2 runs
if "verif" in args:
    V = pd.concat([load(p, "verif") for p in args["verif"].split(",")], ignore_index=True)
    m = V.merge(R[R.v2 == 1][["inst", "seed", "nb_cells", "status"]], on=["inst", "seed"], suffixes=("_verif", "_timed"))
    A = m[m.status_timed != "TIME_OUT"]
    say(f"\nV-c: terminated V2 runs, cells of the logged verification run == timed run: {int((A.nb_cells_verif == A.nb_cells_timed).sum())}/{len(A)}"
        f" (time-limited runs excluded: {len(m) - len(A)})")

# mechanism (descriptive): E1 logs of V2 verification runs vs E1 logs of the F2a runs (V1), same instance and seed
if "v2_e1" in args and "v1_e1" in args:
    def e1stats(path):
        e = pd.read_csv(path, usecols=["var", "path", "depth"])
        return e
    rows = []
    v1dirs = args["v1_e1"].split(",")
    for f in sorted(glob.glob(os.path.join(args["v2_e1"], "*.csv.gz"))):
        base = os.path.basename(f)
        ref = [os.path.join(d, base) for d in v1dirs if os.path.exists(os.path.join(d, base))]
        if not ref: continue
        inst = base.split("__")[1]
        nvar_ext = int(R[R.inst.str.endswith("/" + inst)].nvar.iloc[0]) if "nvar" in R else None
        for lab, p in [("V1", ref[0]), ("V2", f)]:
            e = e1stats(p)
            yv = nvar_ext  # index of the goal variable y in the extended box (= nvar)
            rows.append(dict(inst=inst, seed=base.split("__s")[1][:-7], variant=lab, bisections=len(e),
                             lp_path_pct=100 * (e.path == 1).mean(), no_lvar_ssr_pct=100 * (e.path == 4).mean(),
                             lp_fail_ssr_pct=100 * (e.path == 3).mean(),
                             y_chosen_pct=100 * (e["var"] == yv).mean() if yv is not None else np.nan,
                             mean_depth=e.depth.mean()))
    M = pd.DataFrame(rows)
    if len(M):
        M.to_csv(os.path.join(out, "mechanism.csv"), index=False)
        agg = M.groupby(["inst", "variant"]).mean(numeric_only=True).round(2)
        say("\n-- mechanism (descriptive; E1 logs: V1 = F2a runs, V2 = verification runs; B runs are 60 s partial searches)")
        with pd.option_context("display.width", 250):
            say(agg.to_string())

open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
