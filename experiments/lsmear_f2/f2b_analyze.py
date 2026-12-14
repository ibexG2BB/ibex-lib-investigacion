#!/usr/bin/env python3
"""
F2b analysis (pre-registered in PREREG_F2b.md): C1 (goal row kept in the LSmear LP)
versus the original LSmear, from the sequential interleaved timing runs.

usage: python3 -I f2b_analyze.py <population.tsv> <out_dir> <block>=<timing.tsv> ...
  blocks: eval, trivial, A, B (as in PREREG_F2b.md section 6)

Writes <out_dir>/{summary.txt, per_instance_<block>.csv, runs.csv}.
"""
import sys, os
import numpy as np
import pandas as pd

pop_tsv, out = sys.argv[1], sys.argv[2]
blocks = dict(a.split("=", 1) for a in sys.argv[3:])
os.makedirs(out, exist_ok=True)
lines = []
def say(s=""):
    print(s); lines.append(s)

TERMINATED_BAD = {"TIME_OUT", "CRASH"}

def load(path, block):
    rows = []
    for line in open(path):
        if not line.startswith("RESULT"): continue
        d = dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)
        d["block"] = block
        rows.append(d)
    df = pd.DataFrame(rows)
    for c in ["seed", "c1", "nb_cells", "time", "uplo", "loup", "gap", "lsm_vtb", "lsm_getdual", "lsm_goal_skips",
              "lsm_lp_used", "lsm_goal_kept_c1", "pair", "order", "load1"]:
        if c in df: df[c] = pd.to_numeric(df[c], errors="coerce")
    df["inst"] = df.file.str.replace("benchs/optim/", "", regex=False).str.replace(".bch", "", regex=False)
    df["term"] = ~df.status.isin(TERMINATED_BAD)
    return df

R = pd.concat([load(p, b) for b, p in blocks.items()], ignore_index=True)
R.to_csv(os.path.join(out, "runs.csv"), index=False)
pop = pd.read_csv(pop_tsv, sep="\t")

def gm(x):
    x = np.asarray(x, dtype=float)
    return float(np.exp(np.mean(np.log(x)))) if len(x) else float("nan")

def per_instance(df):
    out = []
    for inst, g in df.groupby("inst", sort=False):
        b = g[g.c1 == 0].set_index("seed"); c = g[g.c1 == 1].set_index("seed")
        seeds = sorted(set(b.index) & set(c.index))
        both = [s for s in seeds if b.loc[s, "term"] and c.loc[s, "term"]]
        rc = [c.loc[s, "nb_cells"] / b.loc[s, "nb_cells"] for s in both if b.loc[s, "nb_cells"] > 0]
        rt = [c.loc[s, "time"] / b.loc[s, "time"] for s in both if b.loc[s, "time"] > 0]
        nb, nc = int(b.term.sum()), int(c.term.sum())
        r_cells = gm(rc) if rc else float("nan")
        r_time = gm(rt) if rt else float("nan")
        if nb != nc: cls = "win" if nc > nb else "loss"
        elif not both: cls = "tie_unresolved"
        else: cls = "win" if r_cells < 0.95 else ("loss" if r_cells > 1.05 else "tie")
        # worse than 1.5x in all seeds (a C1 TIME_OUT where base terminated counts as worse)
        worse = []
        for s in seeds:
            if b.loc[s, "term"] and not c.loc[s, "term"]: worse.append(True)
            elif b.loc[s, "term"] and c.loc[s, "term"] and b.loc[s, "nb_cells"] > 0: worse.append(c.loc[s, "nb_cells"] / b.loc[s, "nb_cells"] > 1.5)
            else: worse.append(False)
        identical = all(all(str(b.loc[s, f]) == str(c.loc[s, f]) for f in ["status", "nb_cells", "uplo", "loup", "loup_point"]) for s in seeds)
        def lp_share(x): return float((x.lsm_lp_used / x.lsm_vtb.replace(0, np.nan)).mean())
        out.append(dict(inst=inst, seeds=len(seeds), base_solved=nb, c1_solved=nc,
                        base_cells=";".join(str(int(b.loc[s, "nb_cells"])) for s in seeds),
                        c1_cells=";".join(str(int(c.loc[s, "nb_cells"])) for s in seeds),
                        base_time=";".join(f"{b.loc[s,'time']:.3f}" for s in seeds),
                        c1_time=";".join(f"{c.loc[s,'time']:.3f}" for s in seeds),
                        base_status=";".join(b.loc[s, "status"] for s in seeds),
                        c1_status=";".join(c.loc[s, "status"] for s in seeds),
                        r_cells=r_cells, r_time=r_time, cls=cls, worse_all_seeds=bool(len(seeds) == 3 and all(worse)),
                        all_both_term=len(both) == 3, identical=identical,
                        base_goal_skips=int(b.lsm_goal_skips.sum()), c1_goal_kept=int(c.lsm_goal_kept_c1.sum()),
                        base_lp_share=lp_share(b), c1_lp_share=lp_share(c),
                        base_gap=";".join(f"{b.loc[s,'gap']:.6g}" for s in seeds), c1_gap=";".join(f"{c.loc[s,'gap']:.6g}" for s in seeds),
                        base_uplo=";".join(f"{b.loc[s,'uplo']:.10g}" for s in seeds), c1_uplo=";".join(f"{c.loc[s,'uplo']:.10g}" for s in seeds),
                        base_loup=";".join(f"{b.loc[s,'loup']:.10g}" for s in seeds), c1_loup=";".join(f"{c.loc[s,'loup']:.10g}" for s in seeds)))
    return pd.DataFrame(out)

def criteria(P, label):
    say(f"\n== {label}: {len(P)} instances")
    full = P[P.all_both_term]
    gmc, gmt = gm(full.r_cells), gm(full.r_time)
    cnt = P.cls.value_counts().to_dict()
    nontied = cnt.get("win", 0) + cnt.get("loss", 0)
    winshare = cnt.get("win", 0) / nontied if nontied else float("nan")
    worse = int(P.worse_all_seeds.sum())
    sb, sc = int(P.base_solved.sum()), int(P.c1_solved.sum())
    say(f"   GM_cells (C1/base) over {len(full)} instances with 3/3 seeds terminated in both: {gmc:.4f}")
    say(f"   GM_time  (C1/base) over the same instances: {gmt:.4f}")
    say(f"   win/tie/loss (5 % band): {cnt}; C1 wins {100*winshare:.1f} % of non-tied ({nontied})")
    say(f"   instances > 1.5x worse in all 3 seeds: {worse}")
    say(f"   terminated runs: base {sb}, C1 {sc}")
    prom = (gmc <= 0.85) and (winshare >= 0.60) and (worse == 0) and (gmt <= 0.95) and (sc >= sb)
    close = gmc >= 0.95
    verdict = "PROMISING (continue)" if prom else ("CLOSE" if close else "INCONCLUSIVE")
    say(f"   -> pre-registered verdict: {verdict}")
    say(f"      [GM_cells<=0.85: {gmc <= 0.85}; wins>=60%: {winshare >= 0.60}; no 1.5x-worse: {worse == 0};"
        f" GM_time<=0.95: {gmt <= 0.95}; solved C1>=base: {sc >= sb}; close if GM_cells>=0.95: {close}]")
    return dict(block=label, n=len(P), n_full=len(full), gm_cells=gmc, gm_time=gmt, wins=cnt.get("win", 0), ties=cnt.get("tie", 0),
                losses=cnt.get("loss", 0), tie_unresolved=cnt.get("tie_unresolved", 0), win_share=winshare, worse_all=worse,
                solved_base=sb, solved_c1=sc, verdict=verdict)

summ = []
for b in blocks:
    P = per_instance(R[R.block == b])
    P.to_csv(os.path.join(out, f"per_instance_{b}.csv"), index=False)
    if b == "eval":
        say("################ EVALUATION SET (pre-registered criteria apply only here)")
        summ.append(criteria(P, "evaluation"))
    else:
        say(f"################ block {b} (descriptive, the criteria do not apply)")
        aff = P[P.base_goal_skips > 0]; un = P[P.base_goal_skips == 0]
        say(f"   affected instances (goal row skipped in base): {list(aff.inst)}")
        say(f"   unaffected: {len(un)} instances; identical base vs C1 in all seeds (status, cells, uplo, loup, loup point): {int(un.identical.sum())}/{len(un)}"
            + ("" if b != "B" else "  (B: time-limited runs, identity not expected for TIME_OUT)"))
        if len(aff): summ.append(criteria(aff, f"{b} affected (descriptive)"))
    cols = ["inst", "base_cells", "c1_cells", "r_cells", "base_time", "c1_time", "r_time", "base_status", "c1_status", "cls",
            "base_lp_share", "c1_lp_share"]
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 40):
        say(P[cols].to_string(index=False, float_format=lambda v: f"{v:.3f}"))

# timing noise from identical trees (unaffected instances, both runs identical): descriptive, added after the design
U = []
for b in blocks:
    P = per_instance(R[R.block == b])
    for t in P[(P.base_goal_skips == 0) & P.identical].itertuples():
        U.append(t.r_time)
if U:
    U = np.array(U)
    say(f"\n[not pre-registered, descriptive] time ratio C1/base on unaffected instances with identical trees (pure timing noise + flag): "
        f"n={len(U)}, GM {gm(U):.4f}, min {U.min():.3f}, max {U.max():.3f}")

pd.DataFrame(summ).to_csv(os.path.join(out, "criteria.csv"), index=False)
open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
