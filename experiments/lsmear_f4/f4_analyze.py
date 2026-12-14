#!/usr/bin/env python3
"""
F4-1 analysis, exactly as pre-registered in PREREG_F4.md sections 6 and 7:
V1 (original LSmear) vs V2 (F3) vs V2-N (F4), 9 instances x 3 seeds.

usage: python3 -I f4_analyze.py [out_dir]       (run from experiments/lsmear_f4; default results/f4)

Inputs:
  results/f4_timing_{H,L,D}.tsv          sequential timed runs (run_timing.sh), RESULT lines with arm=
  results/logged_{v1,v2,v2n}_{H,L,D}.tsv logged runs of F4-0 (same binary), RESULT lines
  data/{v1,v2,v2n}/{e1,dual}             E1 and dual logs of the logged runs (mechanism metrics)
  results/f40_verify.txt                 F4-0 gate
Outputs in out_dir: summary.txt, runs.csv, per_seed.csv, per_instance.csv, mechanism.csv,
  activation_depth.csv, feasible.csv, ignored_vars.csv, var_share.csv
"""
import sys, os, gzip, re
import numpy as np
import pandas as pd

OUT = sys.argv[1] if len(sys.argv) > 1 else "results/f4"
os.makedirs(OUT, exist_ok=True)
STRATA = {"H": 300, "L": 300, "D": 60}
ARMS = ["V1", "V2", "V2N"]
ARM_DIR = {"V1": "v1", "V2": "v2", "V2N": "v2n"}
BAD = {"TIME_OUT", "CRASH"}
H_NONBEARING = ["medium/ex2_1_7", "medium/ex2_1_8", "medium/ex2_1_9", "medium/himmel16"]
BEARING = "medium/bearing"
EX723 = "easy/ex7_2_3"
DEPTH_BANDS = [(0, 10), (11, 20), (21, 30), (31, 40), (41, 60), (61, 10 ** 9)]
lines = []


def say(s=""):
    print(s)
    lines.append(s)


def gm(x):
    x = [v for v in x if v == v]
    return float(np.exp(np.mean(np.log(x)))) if x else float("nan")


def parse(path, extra):
    rows = []
    for line in open(path):
        if line.startswith("RESULT"):
            d = dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)
            d.update(extra)
            rows.append(d)
    return rows


def inst_of(f):
    return f.replace("benchs/optim/", "").replace(".bch", "")


def name_of(inst, s):
    return inst.replace("/", "__") + f"__s{s}"


NUM = ["seed", "nb_cells", "time", "uplo", "loup", "gap", "nvar", "lsm_vtb", "lsm_lp_used", "lsm_v2_rc_fail",
       "lsm_v2n_act", "lsm_v2n_win", "lsm_v2n_y", "triple", "pos", "load1", "v2", "v2n"]


def frame(rows):
    df = pd.DataFrame(rows)
    for c in NUM:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["inst"] = df.file.map(inst_of)
    df["term"] = ~df.status.isin(BAD)
    df["solved"] = df.status == "SUCCESS"
    df["rel_gap"] = df.gap / df.loup.abs()
    return df


# ------------------------------------------------------------------ gate
gate = open("results/f40_verify.txt").read()
gate_ok = "ALL F4-0 TESTS PASS" in gate
say(f"F4-0 gate: {'PASS' if gate_ok else 'FAIL'} (results/f40_verify.txt)")

# ------------------------------------------------------------------ timed runs
T = frame(sum([parse(f"results/f4_timing_{st}.tsv", {"stratum": st}) for st in STRATA], []))
T["seed"] = T.seed.astype(int)
T.to_csv(os.path.join(OUT, "runs.csv"), index=False)
n_crash = int((T.status == "CRASH").sum())
say(f"timed runs: {len(T)} (expected 81), CRASH: {n_crash}, max load1 before a run: {T.load1.max():.2f}")
dup = T.groupby(["inst", "seed", "arm"]).size()
if (dup > 1).any():
    say("WARNING: repeated (instance, seed, arm) in timed runs: the LAST one is used (CRASH repetition)")
T = T.groupby(["inst", "seed", "arm"], as_index=False).last()

# ------------------------------------------------------------------ logged runs (V-c control)
L = frame(sum([parse(f"results/logged_{ARM_DIR[a]}_{st}.tsv", {"stratum": st, "arm": a})
               for a in ARMS for st in STRATA], []))
L["seed"] = L.seed.astype(int)
vc = T.merge(L[["inst", "seed", "arm", "nb_cells", "term", "status"]], on=["inst", "seed", "arm"], suffixes=("", "_log"))
vc_both = vc[vc.term & vc.term_log]
vc_bad = vc_both[vc_both.nb_cells != vc_both.nb_cells_log]
say(f"V-c control: timed vs logged cells, runs finished in both: {len(vc_both)}, different: {len(vc_bad)}")
for _, r in vc_bad.iterrows():
    say(f"   V-c DIFF {r.inst} s{r.seed} {r.arm}: timed {r.nb_cells} logged {r.nb_cells_log}")

INSTS = list(dict.fromkeys(T.inst))
STR = dict(zip(T.inst, T.stratum))


def get(inst, seed, arm):
    g = T[(T.inst == inst) & (T.seed == seed) & (T.arm == arm)]
    return g.iloc[0] if len(g) else None


# ------------------------------------------------------------------ ratios
def ratios(inst, A, B):
    rc, rt, both_all = {}, {}, True
    for s in (1, 2, 3):
        a, b = get(inst, s, A), get(inst, s, B)
        if a is None or b is None or not (a.term and b.term):
            both_all = False
            continue
        rc[s] = a.nb_cells / b.nb_cells
        rt[s] = a.time / b.time
    return dict(r_cells=rc, r_time=rt, R_cells=gm(rc.values()), R_time=gm(rt.values()), all3=both_all)


PS = []
for inst in INSTS:
    for s in (1, 2, 3):
        d = dict(stratum=STR[inst], inst=inst, seed=s)
        for a in ARMS:
            r = get(inst, s, a)
            for c in ["status", "nb_cells", "time", "uplo", "loup", "gap", "rel_gap", "lsm_v2n_act", "lsm_v2n_win",
                      "lsm_v2n_y", "lsm_v2_rc_fail"]:
                d[f"{a}_{c}"] = r[c] if r is not None else None
            d[f"{a}_time_per_cell"] = r.time / r.nb_cells if r is not None and r.nb_cells > 0 else None
        for A, B in [("V2N", "V1"), ("V2", "V1"), ("V2N", "V2")]:
            a, b = get(inst, s, A), get(inst, s, B)
            ok = a is not None and b is not None and a.term and b.term
            d[f"r_cells_{A}/{B}"] = a.nb_cells / b.nb_cells if ok else None
            d[f"r_time_{A}/{B}"] = a.time / b.time if ok else None
        PS.append(d)
PS = pd.DataFrame(PS)
PS.to_csv(os.path.join(OUT, "per_seed.csv"), index=False)

PI = []
RAT = {}
for inst in INSTS:
    d = dict(stratum=STR[inst], inst=inst)
    for a in ARMS:
        g = T[(T.inst == inst) & (T.arm == a)]
        d[f"{a}_solved"] = int(g.solved.sum())
        d[f"{a}_cells_gm"] = gm(g.nb_cells)
        d[f"{a}_time_gm"] = gm(g.time)
        d[f"{a}_uplo_mean"] = g.uplo.mean()
        d[f"{a}_loup_mean"] = g.loup.mean()
    for A, B in [("V2N", "V1"), ("V2", "V1"), ("V2N", "V2")]:
        r = ratios(inst, A, B)
        RAT[(inst, A, B)] = r
        d[f"R_cells_{A}/{B}"] = r["R_cells"]
        d[f"R_time_{A}/{B}"] = r["R_time"]
        d[f"all3_{A}/{B}"] = r["all3"]
    PI.append(d)
PI = pd.DataFrame(PI)
PI.to_csv(os.path.join(OUT, "per_instance.csv"), index=False)


def GM(S, A, B, what):
    vals = [RAT[(i, A, B)][f"R_{what}"] for i in INSTS if (S is None or STR[i] in S) and RAT[(i, A, B)]["all3"]]
    return gm(vals), len(vals)


# ------------------------------------------------------------------ mechanism (logged runs)
def read_e1(arm, inst, s):
    return pd.read_csv(f"data/{ARM_DIR[arm]}/e1/{name_of(inst, s)}.csv.gz")


def read_v2n(arm, inst, s):
    return pd.read_csv(f"data/{ARM_DIR[arm]}/dual/{name_of(inst, s)}.v2n.csv.gz")


def read_var(arm, inst, s):
    return pd.read_csv(f"data/{ARM_DIR[arm]}/dual/{name_of(inst, s)}.var.csv.gz", usecols=["dec", "j", "elig"])


MECH, DEPTH, FEAS, VSH = [], [], [], []
IGN = {}
for inst in INSTS:
    for s in (1, 2, 3):
        for a in ARMS:
            e1 = read_e1(a, inst, s)
            v2n = read_v2n(a, inst, s)
            lr = L[(L.inst == inst) & (L.seed == s) & (L.arm == a)].iloc[0]
            y = int(lr.nvar)  # goal variable index in the extended box
            nb = len(e1)
            d = dict(stratum=STR[inst], inst=inst, seed=s, arm=a, status_log=lr.status, bisections=nb,
                     lp_decisions=len(v2n))
            for p in (1, 8, 4, 3, 2):
                d[f"path{p}"] = (e1.path == p).mean() if nb else np.nan
            d["path_other"] = (~e1.path.isin([1, 8, 4, 3, 2])).mean() if nb else np.nan
            isy = e1["var"] == y
            d["y_share"] = isy.mean() if nb else np.nan
            for lo, hi in DEPTH_BANDS:
                m = (e1.depth >= lo) & (e1.depth <= hi)
                d[f"y_share_d{lo}-{hi if hi < 10 ** 9 else 'inf'}"] = isy[m].mean() if m.any() else np.nan
                d[f"n_d{lo}-{hi if hi < 10 ** 9 else 'inf'}"] = int(m.sum())
            # V2-N activations (passive in V1/V2 runs: "would activate"; active in V2-N runs)
            act = v2n.act_case.isin([1, 2])
            d["act"] = int(act.sum())
            d["act_a"] = int((v2n.act_case == 1).sum())
            d["act_b"] = int((v2n.act_case == 2).sum())
            res = v2n[v2n.lvar_fin != v2n.lvar]
            d["rescues"] = len(res)
            d["rescues_y"] = int((res.lvar_fin == y).sum())
            d["act_per_bisection"] = d["act"] / nb if nb else np.nan
            d["act_per_lp_decision"] = d["act"] / len(v2n) if len(v2n) else np.nan
            d["rescue_per_bisection"] = len(res) / nb if nb else np.nan
            d["y_share_in_rescues"] = d["rescues_y"] / len(res) if len(res) else np.nan
            d["passive_pred_rescue"] = int(((v2n.act_case > 0) & (v2n.pred >= 0)).sum())
            MECH.append(d)
            # activation depth (V2-N runs only)
            if a == "V2N" and act.any():
                dep = e1.set_index("row").depth
                ad = dep.reindex(v2n[act].bis).dropna()
                mx = e1.depth.max()
                DEPTH.append(dict(inst=inst, seed=s, n=len(ad), median=ad.median(), q1=ad.quantile(.25),
                                  q3=ad.quantile(.75), min=ad.min(), max=ad.max(), tree_max_depth=mx,
                                  median_pct_of_max=ad.median() / mx if mx else np.nan,
                                  rescue_median_depth=dep.reindex(res.bis).dropna().median() if len(res) else np.nan))
            # cells before the first feasible point
            la = pd.to_numeric(e1.L_loup_after, errors="coerce")
            ra = pd.to_numeric(e1.R_loup_after, errors="coerce")
            after = ra.where(ra.notna(), la)
            fin = np.isfinite(after.values)
            loup0 = pd.to_numeric(e1.loup, errors="coerce")
            if nb and np.isfinite(loup0.iloc[0]):
                Bf = 0
            elif fin.any():
                Bf = int(np.argmax(fin)) + 1
            else:
                Bf = None
            final = lr.loup
            Bfin = None
            if np.isfinite(final) and nb:
                close = np.abs(after.values - final) <= 1e-5 * max(1.0, abs(final))
                close = close & fin
                if np.isfinite(loup0.iloc[0]) and abs(loup0.iloc[0] - final) <= 1e-5 * max(1.0, abs(final)):
                    Bfin = 0
                elif close.any():
                    Bfin = int(np.argmax(close)) + 1
            FEAS.append(dict(stratum=STR[inst], inst=inst, seed=s, arm=a, B_f=Bf,
                             cells_before_feasible=2 * Bf + 1 if Bf is not None else None,
                             bisection_final_loup=Bfin, bisections=nb, final_loup=final))
            # variables: bisection shares and eligibility in the sampled decisions
            cnt = e1["var"].value_counts()
            var = read_var(a, inst, s)
            nd = var.dec.nunique()
            el = var.groupby("j").elig.mean()
            for j, e in el.items():
                if j == y:
                    continue
                share = cnt.get(j, 0) / nb if nb else 0.0
                IGN[(inst, s, a, j)] = dict(elig_frac=e, bis=int(cnt.get(j, 0)), share=share)
            for j, c in cnt.items():
                VSH.append(dict(inst=inst, seed=s, arm=a, var=int(j), is_y=int(j == y), bisections=int(c), share=c / nb))

MECH = pd.DataFrame(MECH)
MECH.to_csv(os.path.join(OUT, "mechanism.csv"), index=False)
DEPTH = pd.DataFrame(DEPTH)
DEPTH.to_csv(os.path.join(OUT, "activation_depth.csv"), index=False)
FEAS = pd.DataFrame(FEAS)
FEAS.to_csv(os.path.join(OUT, "feasible.csv"), index=False)
pd.DataFrame(VSH).to_csv(os.path.join(OUT, "var_share.csv"), index=False)

# ignored variables (section 6.6)
IG = []
for inst in INSTS:
    xs = sorted({k[3] for k in IGN if k[0] == inst})
    for j in xs:
        def ignored(a, s):
            v = IGN.get((inst, s, a, j))
            return v is not None and v["elig_frac"] >= 0.5 and v["bis"] == 0
        ign = {a: [ignored(a, s) for s in (1, 2, 3)] for a in ARMS}
        v1_share = [IGN.get((inst, s, "V1", j), {}).get("share", 0.0) for s in (1, 2, 3)]
        new = all(ign["V2N"]) and all(x >= 0.01 for x in v1_share)
        if any(any(v) for v in ign.values()):
            IG.append(dict(inst=inst, var=j, ign_V1=sum(ign["V1"]), ign_V2=sum(ign["V2"]), ign_V2N=sum(ign["V2N"]),
                           V1_share_min=min(v1_share), new_with_V2N=new))
IG = pd.DataFrame(IG, columns=["inst", "var", "ign_V1", "ign_V2", "ign_V2N", "V1_share_min", "new_with_V2N"])
IG.to_csv(os.path.join(OUT, "ignored_vars.csv"), index=False)

# ------------------------------------------------------------------ report: results
say("\n=== Per instance (timed runs; GM over seeds; R = GM of per-seed ratios where both finish)")
say(f"{'stratum':<3} {'instance':<20} {'solved V1/V2/V2N':<17} {'cells GM V1':>12} {'V2':>10} {'V2N':>10} "
    f"{'R_c V2N/V1':>10} {'R_t V2N/V1':>10} {'R_c V2/V1':>10} {'R_c V2N/V2':>10}")
for _, r in PI.iterrows():
    say(f"{r.stratum:<3} {r.inst:<20} {int(r.V1_solved)}/{int(r.V2_solved)}/{int(r.V2N_solved):<13} "
        f"{r.V1_cells_gm:12.0f} {r.V2_cells_gm:10.0f} {r.V2N_cells_gm:10.0f} "
        f"{r['R_cells_V2N/V1']:10.3f} {r['R_time_V2N/V1']:10.3f} {r['R_cells_V2/V1']:10.3f} {r['R_cells_V2N/V2']:10.3f}")

say("\n=== Per seed (status, cells, time, LB, UB, relative gap)")
for _, r in PS.iterrows():
    say(f"{r.stratum} {r.inst:<20} s{r.seed}  " + "  |  ".join(
        f"{a}: {r[f'{a}_status']:<8} {int(r[f'{a}_nb_cells']):>8} c {r[f'{a}_time']:8.2f} s "
        f"LB {r[f'{a}_uplo']:.10g} UB {r[f'{a}_loup']:.10g} rg {r[f'{a}_rel_gap']:.3g}" for a in ARMS))

say("\n=== Aggregates (GM over instances where both finish all 3 seeds; n = number of instances)")
for S, lab in [(["H"], "H"), (["L"], "L"), (["H", "L"], "H+L"), (None, "all 9")]:
    for A, B in [("V2N", "V1"), ("V2", "V1"), ("V2N", "V2")]:
        c, n = GM(S, A, B, "cells")
        t, _ = GM(S, A, B, "time")
        say(f"  {lab:<6} {A}/{B}: GM_cells {c:.3f}  GM_time {t:.3f}  (n={n})")

say("\n=== Mechanism (logged runs; fractions of bisections; act = V2-N second pass executed or, in V1/V2 runs, "
    "would be executed)")
cols = ["bisections", "path1", "path8", "path4", "path3", "path2", "y_share", "act", "act_a", "act_b", "rescues",
        "rescues_y"]
for inst in INSTS:
    for a in ARMS:
        g = MECH[(MECH.inst == inst) & (MECH.arm == a)]
        say(f"  {inst:<20} {a:<4} " + "  ".join(
            f"{c}=" + (",".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in g[c])) for c in cols))

say("\n=== y share by depth band (V2-N logged runs, pooled over seeds) and in rescues")
for inst in INSTS:
    for a in ARMS:
        g = MECH[(MECH.inst == inst) & (MECH.arm == a)]
        parts = []
        for lo, hi in DEPTH_BANDS:
            k = f"{lo}-{hi if hi < 10 ** 9 else 'inf'}"
            n = g[f"n_d{k}"].sum()
            ys = (g[f"y_share_d{k}"].fillna(0) * g[f"n_d{k}"]).sum()
            parts.append(f"{k}: {ys / n:.2f}" if n else f"{k}: -")
        resc = g.rescues.sum()
        say(f"  {inst:<20} {a:<4} " + "  ".join(parts) + (f"   in rescues: {g.rescues_y.sum() / resc:.3f} ({resc})" if resc else ""))

say("\n=== Depth of the V2-N activations")
for _, r in DEPTH.iterrows():
    say(f"  {r.inst:<20} s{r.seed}: n={r.n}, median {r['median']:.0f} (IQR {r.q1:.0f}-{r.q3:.0f}), "
        f"min {r['min']:.0f}, max {r['max']:.0f}; tree max depth {r.tree_max_depth}; median/max {r.median_pct_of_max:.2f}; "
        f"rescue median depth {r.rescue_median_depth}")
if DEPTH.empty:
    say("  (no activation)")

say("\n=== Cells before the first feasible point (2*B_f+1) and bisection reaching the final loup")
for inst in INSTS:
    say(f"  {inst:<20} " + "  |  ".join(
        f"{a}: " + ",".join(str(x) for x in FEAS[(FEAS.inst == inst) & (FEAS.arm == a)].cells_before_feasible.tolist())
        + " / final at " + ",".join(str(x) for x in FEAS[(FEAS.inst == inst) & (FEAS.arm == a)].bisection_final_loup.tolist())
        for a in ARMS))

say("\n=== Time per cell (timed runs, GM over seeds, ms)")
for inst in INSTS:
    say(f"  {inst:<20} " + "  ".join(
        f"{a}: {1000 * gm((T[(T.inst == inst) & (T.arm == a)].time / T[(T.inst == inst) & (T.arm == a)].nb_cells)):.4f}"
        for a in ARMS))

say("\n=== Systematically ignored original variables (eligible >= 50% of sampled decisions, 0 bisections)")
if IG.empty:
    say("  none")
for _, r in IG.iterrows():
    say(f"  {r.inst:<20} x{r['var']}: ignored in V1 {r.ign_V1}/3, V2 {r.ign_V2}/3, V2-N {r.ign_V2N}/3 seeds; "
        f"min V1 share {r.V1_share_min:.3f}; new with V2-N: {r.new_with_V2N}")

# ------------------------------------------------------------------ criteria (section 7)
say("\n=== Pre-registered criteria (PREREG_F4.md section 7)")
crit = {}
mb = MECH[(MECH.inst == BEARING) & (MECH.arm == "V2N")].sort_values("seed")
b1 = list(mb.path4)
crit["B1"] = len(b1) == 3 and all(x <= 0.15 for x in b1)
rb = RAT[(BEARING, "V2N", "V1")]
rcb = [rb["r_cells"].get(s, np.nan) for s in (1, 2, 3)]
rtb = [rb["r_time"].get(s, np.nan) for s in (1, 2, 3)]
crit["B2"] = rb["all3"] and gm(rcb) <= 1.5 and max(rcb) <= 2.0
crit["B3"] = rb["all3"] and gm(rtb) <= 1.5
say(f"  B1 bearing path-4 share with V2-N per seed: {', '.join(f'{x:.3f}' for x in b1)} (<= 0.15 all): {crit['B1']}")
say(f"  B2 bearing r_s(V2-N/V1): {', '.join(f'{x:.3f}' for x in rcb)}; GM {gm(rcb):.3f} (<= 1.5), max {max(rcb):.3f} (<= 2.0): {crit['B2']}")
say(f"  B3 bearing t_s(V2-N/V1): {', '.join(f'{x:.3f}' for x in rtb)}; GM {gm(rtb):.3f} (<= 1.5): {crit['B3']}")
if crit["B1"] and crit["B2"] and crit["B3"]:
    hyp = "CONFIRMED"
elif crit["B1"] and rb["all3"] and gm(rcb) >= 2.5:
    hyp = "REFUTED"
else:
    hyp = "NOT CONCLUSIVE"
say(f"  Bearing hypothesis (reducing the SSR fallback translates into performance): {hyp}")

gH_c, nH = GM(["H"], "V2N", "V1", "cells")
gH_t, _ = GM(["H"], "V2N", "V1", "time")
g1c = [(i, RAT[(i, 'V2N', 'V2')]['R_cells']) for i in H_NONBEARING]
crit["G1"] = gH_c <= 0.90 and gH_t <= 0.95 and all(v <= 1.05 for _, v in g1c)
say(f"  G1 GM_cells(H)(V2-N/V1) = {gH_c:.3f} (<= 0.90, n={nH}); GM_time(H) = {gH_t:.3f} (<= 0.95); "
    f"R_cells(V2-N/V2): " + ", ".join(f"{i.split('/')[1]} {v:.3f}" for i, v in g1c) + f" (<= 1.05): {crit['G1']}")

g2 = []
for i in INSTS:
    rc = RAT[(i, "V2N", "V1")]["r_cells"]
    if len(rc) == 3 and all(v > 1.5 for v in rc.values()):
        g2.append(f"{i}: r_s > 1.5 in the 3 seeds")
    for s in (1, 2, 3):
        a, b = get(i, s, "V2N"), get(i, s, "V1")
        if b.solved and a.status == "TIME_OUT":
            g2.append(f"{i} s{s}: V2-N TIME_OUT where V1 solved")
gL_c, nL = GM(["L"], "V2N", "V1", "cells")
if not gL_c <= 1.05:
    g2.append(f"GM_cells(L) = {gL_c:.3f} > 1.05")
for i in [i for i in INSTS if STR[i] == "D"]:
    worse = []
    for s in (1, 2, 3):
        a, b = get(i, s, "V2N"), get(i, s, "V1")
        both_to = a.status == "TIME_OUT" and b.status == "TIME_OUT"
        worse.append(both_to and a.uplo < b.uplo)
    if all(worse):
        g2.append(f"{i}: V2-N LB lower than V1 in the 3 seeds")
sv = {a: int(T[(T.inst == EX723) & (T.arm == a)].solved.sum()) for a in ("V1", "V2N")}
if sv["V2N"] < sv["V1"]:
    g2.append(f"ex7_2_3 solved V2-N {sv['V2N']} < V1 {sv['V1']}")
crit["G2"] = not g2
say(f"  G2 (no important new regressions): GM_cells(L) = {gL_c:.3f} (n={nL}); ex7_2_3 solved V1 {sv['V1']}, V2-N {sv['V2N']}; "
    f"violations: {g2 if g2 else 'none'}: {crit['G2']}")

gA_c, nA = GM(None, "V2N", "V1", "cells")
gA_t, _ = GM(None, "V2N", "V1", "time")
crit["G3"] = gA_c <= 0.95 and gA_t <= 1.00
say(f"  G3 instances solved by both in all seeds (n={nA}): GM_cells {gA_c:.3f} (<= 0.95), GM_time {gA_t:.3f} (<= 1.00): {crit['G3']}")

alarmY, alarmV = [], []
for i in INSTS:
    g = MECH[(MECH.inst == i) & (MECH.arm == "V2N")]
    ysh = (g.y_share * g.bisections).sum() / g.bisections.sum()
    R = RAT[(i, "V2N", "V1")]["R_cells"]
    if ysh >= 0.5 and R == R and R > 1.05:
        alarmY.append(f"{i}: y share {ysh:.2f}, R {R:.3f}")
    if not IG.empty and IG[(IG.inst == i) & IG.new_with_V2N].shape[0] and R == R and R > 1.05:
        alarmV.append(f"{i}: new ignored variable(s), R {R:.3f}")
say(f"  Alarm (Y) costly excess of y bisections: {alarmY if alarmY else 'none'}")
say(f"  Alarm (V) new ignored variable with R > 1.05: {alarmV if alarmV else 'none'}")

say("  Prediction (not a criterion): no V2-N activation outside bearing -> " + ", ".join(
    f"{i.split('/')[1]}: act {int(MECH[(MECH.inst == i) & (MECH.arm == 'V2N')].act.sum())}" for i in INSTS))

nonbear_H = [v for i, v in g1c if v == v]
close = (hyp == "REFUTED" or gH_c >= 0.95 or any(v > 1.20 for v in nonbear_H))
cont = gate_ok and crit["B1"] and crit["B2"] and crit["B3"] and crit["G1"] and crit["G2"] and crit["G3"] \
    and not alarmY and not alarmV
if not gate_ok:
    verdict = "NOT EVALUABLE (F4-0 gate failed)"
elif cont:
    verdict = "CONTINUE (prepare, without running, the F4-2 design)"
elif close:
    verdict = "CLOSE V2-N"
else:
    verdict = "INCONCLUSIVE"
say(f"\nVERDICT (section 7): {verdict}")
say("criteria: " + ", ".join(f"{k}={'yes' if v else 'no'}" for k, v in crit.items())
    + f", hypothesis={hyp}, alarms Y={len(alarmY)} V={len(alarmV)}, close-conditions={close}")

open(os.path.join(OUT, "summary.txt"), "w").write("\n".join(lines) + "\n")
