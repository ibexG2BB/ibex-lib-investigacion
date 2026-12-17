#!/usr/bin/env python3
"""F5-1 sampling plan (PREREG_F5-1.md §3): reads ONLY existing logs, runs nothing, looks at no probe result.

Population: decisions of the logged V1 and V2 trees of F4-1 (DEV) and F4-2 (F42), bearing excluded, with an
optimal LP and reduced costs read (rc_ok), path 1 (LSmear decides) or 4 (SSR because the arm has no winner),
and V1 != V2 on the same box (.dec: v1_win != v2_win).

Frame (exclusions, all decided from the logs before any probe):
  * duplicate boxes: two logged runs of the same instance (V1/V2 trees, seeds) are identical up to their first
    differing E1 row; cells created before that row (id < L_id of that row) are the same box in both runs. Runs are
    ordered (V1,s1) < (V1,s2) < (V1,s3) < (V2,s1) < (V2,s2) < (V2,s3); a box is kept only in the first run that has it.
    This covers the shared prefix of the V1 and V2 trees (first disagreement box) and seeds that give the same tree.
  * transitions other than x->x', x->y, x->none, y->none (should be none; counted).
Strata: X = x->x' (quota 40 per instance and tree), Y = x->y (20), N = x->none or y->none (20); census if fewer.
Quotas are split over the seeds by equal water-filling; simple random sampling without replacement inside
(instance, tree, seed, stratum), numpy default_rng seeded with sha256("F5-1|main|inst|tree|seed|stratum").
Technical pilot: ex2_1_6 (E), harker (D2), launch (E; stratum N, no UB), seed 1, both trees, 5 boxes per stratum,
taken from the frame boxes NOT in the main sample (rows in the first half of the run if it has >= 1000 E1 rows).

usage (from experiments/): python3 -I lsmear_f5/f51_plan.py lsmear_f5/results/f51_plan
"""
import hashlib
import importlib.util
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from f50_lib import EXP, EXCLUDED, runs, goal_var, transition  # noqa: E402

spec = importlib.util.spec_from_file_location("f42_lib", f"{EXP}/lsmear_f4/f42_design/f42_lib.py")
f42 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f42)
f42.inventory(os.path.normpath(f"{EXP}/../benchs/optim"))

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

QUOTA = {"X": 40, "Y": 20, "N": 20}
STRATUM_OF = {"x->x'": "X", "x->y": "Y", "x->none": "N", "y->none": "N"}
PILOT_INST = ("ex2_1_6", "harker", "launch")
PILOT_SEED, PILOT_PER_STRATUM = 1, 5
PILOT_HALF_MIN_ROWS = 1000
DET1_FRAC, DET2_FRAC = 0.10, 0.05      # determinism re-runs (level 1 rep 0; level 2 one rollout)
MIN_X_UB = 20                          # primary set: >= 20 sampled X boxes with finite UB and G > 0 in that tree
STATE_COLS = ["node", "depth", "var", "path", "var_diam", "max_diam_x", "y_lb", "y_ub", "loup", "uplo",
              "L_id", "L_status", "L_ymax", "L_lb_ctc", "L_lb", "L_loup_before", "L_loup_after",
              "R_id", "R_status", "R_ymax", "R_lb_ctc", "R_lb", "R_loup_before", "R_loup_after"]
RUN_ORDER = [("V1", 1), ("V1", 2), ("V1", 3), ("V2", 1), ("V2", 2), ("V2", 3)]


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rng_for(*key):
    s = "F5-1|" + "|".join(str(k) for k in key)
    return np.random.default_rng(int(hashlib.sha256(s.encode()).hexdigest()[:16], 16))


def first_diff(a, b):
    """First E1 row where the search state of two runs differs (score columns ignored); len of the shorter run if
    one is a prefix of the other."""
    n = min(len(a), len(b))
    A, B = a[STATE_COLS].values[:n], b[STATE_COLS].values[:n]
    neq = ~((A == B) | (pd.isna(A) & pd.isna(B)))
    rows = np.nonzero(neq.any(axis=1))[0]
    return int(rows[0]) if len(rows) else n


def waterfill(caps, q):
    """Split quota q over cells with capacities caps (list), equal shares, round-robin in the given order."""
    alloc = [0] * len(caps)
    while q > 0 and any(alloc[i] < caps[i] for i in range(len(caps))):
        for i in range(len(caps)):
            if q > 0 and alloc[i] < caps[i]:
                alloc[i] += 1
                q -= 1
    return alloc


# ------------------------------------------------------------------ 1. load runs
R = {}
manifest = []
for r in runs():
    if r["source"] not in ("DEV", "F42") or r["arm"] not in ("V1", "V2") or r["inst"] in EXCLUDED:
        continue
    R[(r["inst"], r["arm"], r["seed"])] = r
    for p in (r["e1"], r["dual"] + ".dec.csv.gz", r["dual"] + ".v2n.csv.gz", r["dual"] + ".raw.jsonl.gz"):
        manifest.append(dict(file=os.path.relpath(p, EXP), sha256=sha_file(p)))
pd.DataFrame(manifest).to_csv(f"{OUT}/inputs_manifest.csv", index=False)

frames, prefix_rows, runinfo = [], [], []
for inst in sorted({k[0] for k in R}):
    keys = [(inst, a, s) for a, s in RUN_ORDER if (inst, a, s) in R]
    E1 = {k: pd.read_csv(R[k]["e1"]) for k in keys}
    # shared prefixes between runs of this instance
    thr = {}
    for i, ka in enumerate(keys):
        for kb in keys[i + 1:]:
            fd = first_diff(E1[ka], E1[kb])
            eb = E1[kb]
            t = int(eb.L_id.iloc[fd]) if fd < len(eb) else np.iinfo(np.int64).max
            thr[(ka, kb)] = t
            prefix_rows.append(dict(inst=inst, run_a=f"{ka[1]}s{ka[2]}", run_b=f"{kb[1]}s{kb[2]}", first_diff_row=fd,
                                    rows_a=len(E1[ka]), rows_b=len(eb), id_threshold=t if fd < len(eb) else -1,
                                    b_is_prefix=fd >= len(eb)))
    for k in keys:
        r = R[k]
        g = goal_var(r["dual"])
        e = E1[k]
        runinfo.append(dict(inst=inst, tree=k[1], seed=k[2], source=r["source"], f4_stratum=r["stratum"],
                            e1_rows=len(e), goal=g if g is not None else -1))
        if g is None:
            continue
        d = pd.read_csv(r["dual"] + ".dec.csv.gz", usecols=["dec", "bis", "rc_ok", "v1_win", "v2_win", "v1_s1", "v1_s2",
                                                            "v2_s1", "v2_s2"])
        v = pd.read_csv(r["dual"] + ".v2n.csv.gz", usecols=["dec", "R", "rho_max"])
        m = d.merge(v, on="dec", how="left").merge(
            e[["row", "node", "depth", "path", "var", "y_lb", "loup", "L_ymax", "L_id"]], left_on="bis", right_on="row")
        m = m[m.path.isin([1, 4]) & (m.rc_ok == 1)].copy()
        m["trans"] = transition(m, g)
        m = m[m.trans != "agree"].copy()
        if not len(m):
            continue
        dup = np.zeros(len(m), bool)
        for ka in keys:
            if ka == k:
                break
            dup |= m.node.values < thr[(ka, k)]
        m["dup"] = dup
        m["inst"], m["tree"], m["seed"], m["goal"] = inst, k[1], k[2], g
        m["source"], m["f4_stratum"] = r["source"], r["stratum"]
        m["rel_pos"] = m.bis / len(e)
        frames.append(m)

P = pd.concat(frames, ignore_index=True)
P["stratum"] = P.trans.map(STRATUM_OF).fillna("other")
P["family"] = P.inst.map(f42.family)
P["has_ub"] = np.isfinite(P.L_ymax)
P["G"] = np.where(P.has_ub, P.L_ymax - P.y_lb, np.nan)
P["ub_ok"] = P.has_ub & (P.G > 0)
P["num_flag"] = (P.rho_max > P.R + 2).astype(int)        # stationarity residual above the (R+2) u S ESTIMATE
P["num_flag_nan"] = P.rho_max.isna().astype(int)
# chosen variable of the logged tree must be the arm's winner (path 1) / SSR (path 4)
P["chosen_ok"] = np.where(P.path == 1, np.where(P.tree == "V1", P["var"] == P.v1_win, P["var"] == P.v2_win), True)
P["v1_margin"] = P.v1_s2 / P.v1_s1                       # second best / best (V1), on the box
P["v2_margin"] = P.v2_s2 / P.v2_s1
P["n_coincide"] = ((P.stratum == "N") & (P.tree == "V2") & (P["var"] == P.v1_win)).astype(int)
P["box_id"] = P.inst + "|" + P.tree + "|s" + P.seed.astype(str) + "|r" + P.bis.astype(str)

F = P[(~P.dup) & (P.stratum != "other")].copy()          # sampling frame

# ------------------------------------------------------------------ 2. main sample
picked = []
for (inst, tree), q in F.groupby(["inst", "tree"]):
    for st, quota in QUOTA.items():
        qs = q[q.stratum == st]
        seeds = sorted(qs.seed.unique())
        caps = [int((qs.seed == s).sum()) for s in seeds]
        alloc = waterfill(caps, quota)
        for s, k in zip(seeds, alloc):
            if k == 0:
                continue
            cell = qs[qs.seed == s].sort_values("bis")
            idx = rng_for("main", inst, tree, s, st).choice(len(cell), size=k, replace=False)
            picked.append(cell.iloc[np.sort(idx)])
S = pd.concat(picked, ignore_index=True)
S["sample"] = "main"

# controls: determinism re-runs, exact counts per (instance, tree): ceil(frac * n)
S["det1"], S["det2"] = 0, 0
for (inst, tree), q in S.groupby(["inst", "tree"]):
    for col, fr in (("det1", DET1_FRAC), ("det2", DET2_FRAC)):
        k = int(np.ceil(fr * len(q)))
        idx = rng_for(col, inst, tree).choice(len(q), size=k, replace=False)
        S.loc[q.index[np.sort(idx)], col] = 1

# nested sampled boxes (a sampled box that descends from another sampled box of the same run)
S["nested"] = 0
for (inst, tree, seed), q in S.groupby(["inst", "tree", "seed"]):
    e = pd.read_csv(R[(inst, tree, seed)]["e1"], usecols=["node", "L_id", "R_id"])
    parent = dict(zip(e.L_id, e.node))
    parent.update(zip(e.R_id, e.node))
    sampled = set(q.node)
    for i, nd in zip(q.index, q.node):
        p = parent.get(nd)
        while p is not None:
            if p in sampled:
                S.loc[i, "nested"] = 1
                break
            p = parent.get(p)

# primary set (stratum X): >= MIN_X_UB sampled X boxes with finite UB and G > 0 in that tree
cnt = S[(S.stratum == "X") & S.ub_ok].groupby(["inst", "tree"]).size()
prim = {k for k, v in cnt.items() if v >= MIN_X_UB}
S["primary_X"] = [int((i, t) in prim and st == "X" and u) for i, t, st, u in zip(S.inst, S.tree, S.stratum, S.ub_ok)]

# ------------------------------------------------------------------ 3. technical pilot (disjoint from the main sample)
pil = []
rest = F[~F.box_id.isin(S.box_id)]
for inst in PILOT_INST:
    for tree in ("V1", "V2"):
        q = rest[(rest.inst == inst) & (rest.tree == tree) & (rest.seed == PILOT_SEED)]
        n_rows = next(x["e1_rows"] for x in runinfo if x["inst"] == inst and x["tree"] == tree and x["seed"] == PILOT_SEED)
        if n_rows >= PILOT_HALF_MIN_ROWS:          # long runs: first half only, to bound the replay
            q = q[q.bis < n_rows / 2]
        for st in QUOTA:
            c = q[q.stratum == st].sort_values("bis")
            k = min(PILOT_PER_STRATUM, len(c))
            if k:
                idx = rng_for("pilot", inst, tree, PILOT_SEED, st).choice(len(c), size=k, replace=False)
                pil.append(c.iloc[np.sort(idx)])
T = pd.concat(pil, ignore_index=True)
T["sample"], T["det1"], T["det2"], T["nested"], T["primary_X"] = "pilot", 1, 1, 0, 0
assert not set(T.box_id) & set(S.box_id)

COLS = ["box_id", "sample", "inst", "family", "source", "f4_stratum", "tree", "seed", "dec", "bis", "node", "depth",
        "rel_pos", "path", "trans", "stratum", "goal", "v1_win", "v2_win", "var", "y_lb", "loup", "L_ymax", "has_ub",
        "G", "ub_ok", "R", "rho_max", "num_flag", "v1_margin", "v2_margin", "primary_X", "det1", "det2", "nested"]
S = S.sort_values(["inst", "tree", "seed", "bis"])
T = T.sort_values(["inst", "tree", "seed", "bis"])
S[COLS].to_csv(f"{OUT}/plan_main.csv", index=False, float_format="%.17g")
T[COLS].to_csv(f"{OUT}/plan_pilot.csv", index=False, float_format="%.17g")
pd.DataFrame(prefix_rows).to_csv(f"{OUT}/shared_prefix.csv", index=False)

# ------------------------------------------------------------------ 4. per (instance, tree) table and stop rows
I = []
for (inst, tree), q in P.groupby(["inst", "tree"]):
    f = F[(F.inst == inst) & (F.tree == tree)]
    s = S[(S.inst == inst) & (S.tree == tree)]
    row = dict(inst=inst, tree=tree, family=f42.family(inst), source=q.source.iloc[0], f4_stratum=q.f4_stratum.iloc[0],
               pop=len(q), dup_excl=int(q.dup.sum()), other_excl=int((q.stratum == "other").sum()))
    for st in QUOTA:
        row[f"frame_{st}"] = int((f.stratum == st).sum())
        row[f"n_{st}"] = int((s.stratum == st).sum())
    row["n_X_ub"] = int(((s.stratum == "X") & s.ub_ok).sum())
    row["n_noUB"] = int((~s.has_ub).sum())
    row["n_G_le0"] = int((s.has_ub & ~s.ub_ok).sum())
    row["n_numflag"] = int(s.num_flag.sum())
    row["primary_X"] = int((inst, tree) in prim)
    I.append(row)
I = pd.DataFrame(I)
I.to_csv(f"{OUT}/plan_instances.csv", index=False)

# per-run stop row (last plan row, main + pilot) and replay estimate: cells ~ 2 x E1 rows (checked on F4-2 E runs)
P2 = pd.read_csv(f"{EXP}/lsmear_f4/results/f42b/per_seed.csv")
P1 = pd.read_csv(f"{EXP}/lsmear_f4/results/f4/per_seed.csv")
P1["inst"] = P1.inst.str.replace(r".*/", "", regex=True)
msc = {}
for _, z in P2.iterrows():
    msc[(z.inst, "V1", z.seed)], msc[(z.inst, "V2", z.seed)] = z.V1_time_per_cell_ms, z.V2_time_per_cell_ms
for _, z in P1.iterrows():
    msc[(z.inst, "V1", z.seed)], msc[(z.inst, "V2", z.seed)] = 1000 * z.V1_time_per_cell, 1000 * z.V2_time_per_cell
ALL = pd.concat([S, T])


def stops(X):
    Z = X.groupby(["inst", "tree", "seed"]).agg(stop_row=("bis", "max"), boxes=("bis", "size")).reset_index()
    Z["e1_rows"] = [next(x["e1_rows"] for x in runinfo if (x["inst"], x["tree"], x["seed"]) == k)
                    for k in zip(Z.inst, Z.tree, Z.seed)]
    Z["ms_cell"] = [msc.get(k, np.nan) for k in zip(Z.inst, Z.tree, Z.seed)]
    Z["replay_s"] = 1.5 * 2 * (Z.stop_row + 1) * Z.ms_cell / 1000
    return Z


RS = stops(S)                      # main runs: stop after the last main-plan row
RS.to_csv(f"{OUT}/run_stops.csv", index=False)
RP = stops(T)                      # pilot runs (separate executions)
RP.to_csv(f"{OUT}/pilot_stops.csv", index=False)

# budget from the frozen plan (same cost model as f51_design_counts.py)
R1, R2, K, FORK_MS = 8, 4, 16, 1.0
ALL = ALL.reset_index(drop=True)
ALL["ms_cell"] = [msc.get(k, np.nan) for k in zip(ALL.inst, ALL.tree, ALL.seed)]
lvl1 = (ALL.ms_cell + FORK_MS) * (2 * 2 * R1 + ALL.det1 * 2 * 2) / 1000
lvl2 = ALL.ms_cell * (2 * R2 + ALL.det2 * 2) * K * 3 / 1000

# ------------------------------------------------------------------ 5. representativeness (report only)
def smd(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    s = np.sqrt((a.var() + b.var()) / 2)
    return (a.mean() - b.mean()) / s if s > 0 else 0.0


L = ["F5-1 plan de muestreo (solo registros existentes; ninguna sonda ejecutada)", "",
     f"población V1≠V2 (caminos 1 y 4, rc_ok): {len(P)} cajas; árbol V1 {int((P.tree == 'V1').sum())}, árbol V2 {int((P.tree == 'V2').sum())}",
     f"  excluidas por duplicadas (prefijo común entre corridas): {int(P.dup.sum())} "
     f"(árbol V1 {int((P.dup & (P.tree == 'V1')).sum())}, árbol V2 {int((P.dup & (P.tree == 'V2')).sum())})",
     f"  transiciones fuera de X/Y/N: {int((P.stratum == 'other').sum())} "
     f"({', '.join(f'{a.inst} {a.tree} s{a.seed} fila {a.bis}: {a.trans}' for a in P[P.stratum == 'other'].itertuples())})",
     f"  elección registrada ≠ ganador del brazo (camino 1): {int((~P.chosen_ok.astype(bool)).sum())}",
     f"marco: {len(F)} cajas; X {int((F.stratum == 'X').sum())}, Y {int((F.stratum == 'Y').sum())}, N {int((F.stratum == 'N').sum())}",
     f"  marcadas numéricamente (ρ_max > (R+2)·u·S, estimación): {int(F.num_flag.sum())} ({F.num_flag.mean():.2%}); "
     f"sin ρ: {int(F.num_flag_nan.sum())}",
     f"  N en árbol V2 con SSR = elección de V1 (Δ ≡ 0): {int(F.n_coincide.sum())} de {int(((F.stratum == 'N') & (F.tree == 'V2')).sum())}",
     "",
     f"muestra principal: {len(S)} cajas; X {int((S.stratum == 'X').sum())}, Y {int((S.stratum == 'Y').sum())}, "
     f"N {int((S.stratum == 'N').sum())}; árbol V1 {int((S.tree == 'V1').sum())}, árbol V2 {int((S.tree == 'V2').sum())}",
     f"  con UB finita y G>0: {int(S.ub_ok.sum())}; sin UB: {int((~S.has_ub).sum())}; con UB y G≤0: {int((S.has_ub & ~S.ub_ok).sum())}",
     f"  marcadas numéricamente: {int(S.num_flag.sum())}; anidadas: {int(S.nested.sum())}; "
     f"reejecución nivel 1: {int(S.det1.sum())}; nivel 2: {int(S.det2.sum())}",
     f"  conjunto principal X (≥ {MIN_X_UB} cajas X con UB y G>0): árbol V1 {sorted(i for i, t in prim if t == 'V1')}",
     f"                                                         árbol V2 {sorted(i for i, t in prim if t == 'V2')}",
     f"  instancias del conjunto principal: {len({i for i, _ in prim})}; familias: "
     f"{len({f42.family(i) for i, _ in prim})} ({', '.join(sorted({f42.family(i) for i, _ in prim}))})",
     f"  cajas del análisis principal (X, UB, conjunto principal): {int(S.primary_X.sum())}",
     f"piloto técnico: {len(T)} cajas ({', '.join(f'{i} {t}: {n}' for (i, t), n in T.groupby(['inst', 'tree']).size().items())})",
     "",
     "Representatividad (diferencia de medias estandarizada muestra − marco, por árbol y estrato; solo informe):"]
for tree in ("V1", "V2"):
    for st in QUOTA:
        f = F[(F.tree == tree) & (F.stratum == st)]
        s = S[(S.tree == tree) & (S.stratum == st)]
        if not len(s):
            continue
        # frame reweighted to the sample's instance mix, so the SMD measures selection inside instances
        w = s.groupby("inst").size() / f.groupby("inst").size()
        fw = f.assign(w=f.inst.map(w).fillna(0))
        parts = []
        for col in ("depth", "rel_pos", "v1_margin", "v2_margin", "ub_ok", "num_flag"):
            a = s[col].astype(float)
            b = fw[col].astype(float)
            ok = np.isfinite(b) & (fw.w > 0)
            bm = np.average(b[ok], weights=fw.w[ok])
            bv = np.average((b[ok] - bm) ** 2, weights=fw.w[ok])
            sd = np.sqrt((a.var() + bv) / 2)
            parts.append(f"{col} {(a.mean() - bm) / sd if sd > 0 else 0:+.2f}")
        L.append(f"  árbol {tree} estrato {st} (n={len(s)}): " + ", ".join(parts))
L += ["",
      "Presupuesto con el plan congelado (CPU, mismo modelo de costo que f51_design_counts.py):",
      f"  muestra principal: reproducción hasta la fila de parada {RS.replay_s.sum() / 3600:.2f} h ({len(RS)} corridas); "
      f"nivel 1 {lvl1[ALL['sample'] == 'main'].sum() / 3600:.2f} h; nivel 2 {lvl2[ALL['sample'] == 'main'].sum() / 3600:.2f} h; "
      f"total {(RS.replay_s.sum() + lvl1[ALL['sample'] == 'main'].sum() + lvl2[ALL['sample'] == 'main'].sum()) / 3600:.2f} h",
      f"  piloto: reproducción {RP.replay_s.sum() / 3600:.2f} h ({len(RP)} corridas); niveles 1 y 2 "
      f"{(lvl1[ALL['sample'] == 'pilot'].sum() + lvl2[ALL['sample'] == 'pilot'].sum()) / 3600:.2f} h",
      "  reproducción más cara (h): " + ", ".join(f"{i} {v / 3600:.2f}" for i, v in
                                               RS.groupby("inst").replay_s.sum().sort_values(ascending=False).head(6).items())]
open(f"{OUT}/plan_summary.txt", "w").write("\n".join(L) + "\n")
print("\n".join(L))

# ------------------------------------------------------------------ 6. instances touched by F5-1 and reserve for F5-2
def names(p):
    out = set()
    for line in open(p):
        line = line.strip()
        if line and not line.startswith("#"):
            out.add(os.path.basename(line.split()[0]).replace(".bch", ""))
    return out


bench = {}
for dd in f42.DIRS:
    for fn in sorted(os.listdir(f"{EXP}/../benchs/optim/{dd}")):
        if fn.endswith(".bch"):
            bench.setdefault(fn[:-4], dd)
v2_contact = set()                                       # instances with any V2 / V2-N run (F3, F4-1, F4-2)
for fn in sorted(os.listdir(f"{EXP}/lsmear_f3")):
    if fn.startswith("instances_") and fn.endswith(".txt"):
        v2_contact |= names(f"{EXP}/lsmear_f3/{fn}")
for fn in ("instances_E_final.txt", "instances_D2.txt"):
    v2_contact |= names(f"{EXP}/lsmear_f4/f42_design/frozen/{fn}")
v2_contact |= {k[0] for k in R} | EXCLUDED
pool147 = names(f"{EXP}/lsmear_f2/instances_pool147.txt")
f42pool = names(f"{EXP}/lsmear_f4/f42_design/instances_F42a_pool.txt")
touched = sorted(set(ALL.inst))
open(f"{OUT}/instances_F5-1.txt", "w").write(
    "# instances whose logs F5-1 samples (main sample and pilot); F5-1 runs no other instance\n" + "\n".join(touched) + "\n")
res = [dict(inst=n, dir=bench[n], v1_screen_F2b=int(n in pool147), v1_screen_F42a=int(n in f42pool))
       for n in sorted(set(bench) - v2_contact)]
pd.DataFrame(res).to_csv(f"{OUT}/reserve_F5-2.csv", index=False)
RV = pd.DataFrame(res)
L2 = [f"instancias muestreadas por F5-1: {len(touched)}; reserva para F5-2 (sin ninguna corrida de V2 ni V2-N): {len(RV)} "
      f"(con cribado previo solo de V1: F2b {int(RV.v1_screen_F2b.sum())}, F4-2a {int(RV.v1_screen_F42a.sum())}; "
      f"sin ningún contacto: {int(((RV.v1_screen_F2b == 0) & (RV.v1_screen_F42a == 0)).sum())})"]
open(f"{OUT}/plan_summary.txt", "a").write("\n".join(L2) + "\n")
print("\n".join(L2))

# ------------------------------------------------------------------ 7. hashes
H = [f"{sha_file(os.path.abspath(__file__))}  lsmear_f5/f51_plan.py",
     f"{sha_file(os.path.join(HERE, 'f50_lib.py'))}  lsmear_f5/f50_lib.py",
     f"{sha_file(f'{EXP}/lsmear_f4/f42_design/f42_lib.py')}  lsmear_f4/f42_design/f42_lib.py"]
for fn in ("inputs_manifest.csv", "plan_main.csv", "plan_pilot.csv", "plan_instances.csv", "run_stops.csv", "pilot_stops.csv",
           "shared_prefix.csv", "plan_summary.txt", "instances_F5-1.txt", "reserve_F5-2.csv"):
    H.append(f"{sha_file(f'{OUT}/{fn}')}  {fn}")
open(f"{OUT}/plan_hashes.txt", "w").write("\n".join(H) + "\n")
