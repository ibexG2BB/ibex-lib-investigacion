"""F5-1 analysis of the same-box probes (PREREG_F5-1.md sections 4 and 6-11).

Run from experiments/:
  python3 -I lsmear_f5/f51_analyze.py <outdir> <plan.csv> <resultdir> [options]

<outdir> is a directory prepared and run by f51_drive.py (runs.csv and probe/). Options:
  --exclusions FILE  CSV box_id,reason of boxes excluded by the integrity tests (f51_checks.py); never replaced
  --permute SEED     swap the labels e1/e2 of each box with probability 1/2 (numpy default_rng(SEED)): null by
                     construction. The pilot is analysed ONLY this way (PREREG section 12).
  --min-x N          (instance, tree) in the primary set I: >= N X boxes with UB and G > 0 (default 20, PREREG section 2;
                     the pilot, which has 5 per (instance, tree), is run with a smaller N only to exercise the code)
  --min-inst N       loss rule: stop if fewer than N instances remain in I (default 15)
  --B N              bootstrap replicates (default 10000)

Conventions (PREREG): Delta_BP(m) = m(e1) - m(e2), larger m = better; e1 = choice 1 (V1), e2 = choice 2 (V2, or SSR in
stratum N). Repetitions are averaged within a box and never counted as observations; boxes and repetitions of an instance
are not independent problems: the unit of the inference is the instance.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np
import pandas as pd


def read_csv(*a, **k):
    """pandas' default float parser can be off by one ulp: exact parsing (round trip of the %.17g output)"""
    k.setdefault("float_precision", "round_trip")
    return pd.read_csv(*a, **k)

SESOI = {"d": 0.03, "d16": 0.03, "elim": 0.05, "nlv": 0.01, "nlv16": 0.01}
CPS = (0, 1, 2, 4, 8, 16)
REPS1, REPS2 = 8, 4
ELIM = (1, 2)  # PRUNED_YMAX, CTC_EMPTY: the child is empty after the contraction


# =============================================================================================== loading
def load(outdir, plan_csv, permute=None):
    runs = read_csv(f"{outdir}/runs.csv")
    plan = read_csv(plan_csv)
    box, l1, l2, var = [], [], [], []
    for r in runs.itertuples(index=False):
        pre = f"{outdir}/probe/{r.name}"
        if not os.path.exists(pre + ".box.csv"):
            continue
        box.append(read_csv(pre + ".box.csv"))
        l1.append(read_csv(pre + ".l1.csv"))
        l2.append(read_csv(pre + ".l2.csv"))
        if os.path.exists(pre + ".var.csv.gz"):
            decs = set(plan[(plan.inst == r.inst) & (plan.tree == r.tree) & (plan.seed == r.seed)].dec)
            v = read_csv(pre + ".var.csv.gz", usecols=["dec", "j", "lb", "ub", "w", "x", "rc", "N_lo", "N_hi", "V2"])
            var.append(v[v.dec.isin(decs)].assign(inst=r.inst, tree=r.tree, seed=r.seed))
    box = pd.concat(box, ignore_index=True) if box else pd.DataFrame()
    l1 = pd.concat(l1, ignore_index=True) if l1 else pd.DataFrame()
    l2 = pd.concat(l2, ignore_index=True) if l2 else pd.DataFrame()
    var = pd.concat(var, ignore_index=True) if var else None
    return assemble(plan, box, l1, l2, var, permute)


def assemble(plan, box, l1, l2, var, permute=None):
    """Join the probe tables with the plan; optional random relabelling e1 <-> e2 (permutation test of the code)."""
    keep = ["box_id", "inst", "family", "tree", "seed", "stratum", "dec", "depth", "has_ub", "num_flag", "primary_X",
            "G", "L_ymax", "y_lb"]
    b = plan[keep].merge(box.drop(columns=[c for c in ("depth", "dec") if c in box.columns]), on="box_id", how="left")
    b = b.sort_values("box_id").reset_index(drop=True)
    b["flip"] = False
    if permute is not None:
        rng = np.random.default_rng(permute)
        b["flip"] = rng.random(len(b)) < 0.5
        fl = set(b.box_id[b.flip])
        for t in (l1, l2):
            m = t.box_id.isin(fl)
            t.loc[m, "choice"] = 3 - t.loc[m, "choice"]
        e1 = b.e1.copy()
        b.loc[b.flip, "e1"] = b.loc[b.flip, "e2"]
        b.loc[b.flip, "e2"] = e1[b.flip]
    # covariates of the decision (forced per-variable rows of the replay): j1 = variable of e1, j2 = of e2
    if var is not None and len(var):
        v = var.set_index(["inst", "tree", "seed", "dec", "j"])
        cov = []
        for r in b.itertuples(index=False):
            c = dict(box_id=r.box_id)
            for k, j in (("1", r.e1), ("2", r.e2)):
                if pd.isna(j) or j < 0:
                    continue
                key = (r.inst, r.tree, int(r.seed), int(r.dec), int(j))
                if key in v.index:
                    row = v.loc[key]
                    for col in ("lb", "ub", "w", "x", "rc", "N_lo", "N_hi", "V2"):
                        c[col + k] = float(row[col])
            cov.append(c)
        b = b.merge(pd.DataFrame(cov), on="box_id", how="left")
    return b, l1, l2


# =============================================================================================== metrics
def clip01(x):
    return np.clip(x, 0.0, 1.0)


def level1(b, l1):
    """Per (box, choice, rep): f_L, f_R, d, fmean, elim, nlv (-log Vrem; NaN if both children are eliminated);
    and the same with G' (width of y in P) for the boxes without UB."""
    t = l1[l1.replay == 0].merge(b[["box_id", "lb_p", "yub_p", "ymax", "logvol_p", "nmask"]], on="box_id")
    G = t.ymax - t.lb_p
    Gp = t.yub_p - t.lb_p
    el = t.status.isin(ELIM)
    t["f"] = np.where(el, 1.0, clip01((t.lb - t.lb_p) / G))
    t.loc[~(np.isfinite(G) & (G > 0)), "f"] = np.nan
    t["fp"] = np.where(el, 1.0, clip01((t.lb - t.lb_p) / Gp))
    t.loc[~(np.isfinite(Gp) & (Gp > 0)), "fp"] = np.nan
    t["el"] = el.astype(float)
    t["rv"] = np.where(el, 0.0, np.exp(t.logvol - t.logvol_p))  # volume ratio of the child (eliminated: 0)
    t.loc[t.status == -9, ["f", "fp", "el", "rv"]] = np.nan
    s = t.set_index(["box_id", "choice", "rep", "side"])[["f", "fp", "el", "rv"]].unstack("side")
    out = pd.DataFrame(index=s.index)
    out["d"] = np.minimum(s[("f", 0)], s[("f", 1)])
    out["fmean"] = (s[("f", 0)] + s[("f", 1)]) / 2
    out["dp"] = np.minimum(s[("fp", 0)], s[("fp", 1)])
    out["elim"] = np.maximum(s[("el", 0)], s[("el", 1)])
    tot = s[("rv", 0)] + s[("rv", 1)]
    nm = t.groupby(["box_id", "choice", "rep"]).nmask.first()
    with np.errstate(divide="ignore", invalid="ignore"):
        out["nlv"] = np.where(tot > 0, -np.log(tot) / nm, np.nan)
    out["f_L"] = s[("f", 0)]
    out["f_R"] = s[("f", 1)]
    return out.reset_index()


def level2(b, l2):
    t = l2[(l2.replay == 0)].merge(b[["box_id", "lb_p", "yub_p", "ymax", "logvol_p", "nmask"]], on="box_id")
    G = t.ymax - t.lb_p
    Gp = t.yub_p - t.lb_p
    out = t[["box_id", "choice", "rep", "var", "first_var_L", "first_var_R"]].copy()
    bad = t.ok != 1
    for k in CPS:
        closed = (t[f"nopen_{k}"] == 0) & (t[f"nterm_{k}"] == 0)
        dk = np.where(closed, 1.0, clip01((t[f"minlb_{k}"] - t.lb_p) / G))
        dk = np.where(np.isfinite(G) & (G > 0), dk, np.nan)
        dpk = np.where(closed, 1.0, clip01((t[f"minlb_{k}"] - t.lb_p) / Gp))
        dpk = np.where(np.isfinite(Gp) & (Gp > 0), dpk, np.nan)
        out[f"d{k}"] = np.where(bad, np.nan, dk)
        out[f"dp{k}"] = np.where(bad, np.nan, dpk)
        with np.errstate(invalid="ignore"):
            nlv = -(t[f"logvol_{k}"] - t.logvol_p) / t.nmask
        out[f"nlv{k}"] = np.where(bad | ~np.isfinite(t[f"logvol_{k}"]), np.nan, nlv)
    out["closed16"] = np.where(bad, np.nan, (t.k_close >= 0).astype(float))
    out["nopen16"] = np.where(bad, np.nan, t.nopen_16.astype(float))
    out["kclose"] = np.where(bad, np.nan, np.where(t.k_close >= 0, t.k_close, 16).astype(float))  # censored at 16
    return out


def box_deltas(b, m1, m2):
    """Delta_b = mean over repetitions of m(e1, r) - m(e2, r); plus the A/A and M1 quantities (e1 only)."""
    res = b[["box_id"]].copy().set_index("box_id")

    def paired(m, cols):
        a = m[m.choice == 1].set_index(["box_id", "rep"])[cols]
        c = m[m.choice == 2].set_index(["box_id", "rep"])[cols]
        dd = (a - c).groupby(level=0).mean()
        return dd

    if len(m1):
        res = res.join(paired(m1, ["d", "fmean", "elim", "nlv", "dp"]))
        e1 = m1[m1.choice == 1]
        piv = e1.set_index(["box_id", "rep"]).d.unstack("rep")
        if all(r in piv.columns for r in range(1, 7)):
            res = res.join((piv[[1, 2, 3]].mean(axis=1) - piv[[4, 5, 6]].mean(axis=1)).rename("AA1"))
        res = res.join(e1.groupby("box_id")[["f_L", "f_R"]].mean().rename(columns={"f_L": "e1fL", "f_R": "e1fR"}))
    if len(m2):
        cols = [f"d{k}" for k in CPS] + [f"dp{k}" for k in CPS] + [f"nlv{k}" for k in CPS] + ["closed16", "nopen16",
                                                                                             "kclose"]
        res = res.join(paired(m2, cols))
        e1 = m2[m2.choice == 1].set_index(["box_id", "rep"]).d16.unstack("rep")
        if 1 in e1.columns and 2 in e1.columns:
            res = res.join((e1[1] - e1[2]).rename("AA2"))
        # switching in the continuation: the first bisection of an initial child uses the variable of the other choice
        sw = m2.merge(b[["box_id", "e1", "e2"]], on="box_id")
        other = np.where(sw.choice == 1, sw.e2, sw.e1)
        sw["switch"] = ((sw.first_var_L == other) | (sw.first_var_R == other)).astype(float)
        res = res.join(sw.groupby("box_id").switch.mean())
    res = res.reset_index()
    return b.merge(res, on="box_id", how="left")


def m1_delta(bb):
    """M1: far child minus near child for e1 (near = the child containing x*_j1: the left one if x*_j1 <= midpoint)."""
    mid = (bb.lb1 + bb.ub1) / 2
    near_left = bb.x1 <= mid
    far_minus_near = np.where(near_left, bb.e1fR - bb.e1fL, bb.e1fL - bb.e1fR)
    return np.where(np.isfinite(bb.x1) & np.isfinite(mid), far_minus_near, np.nan)


def covariates(bb):
    mag = np.maximum(np.abs(bb.N_lo1), np.abs(bb.N_hi1))
    with np.errstate(divide="ignore", invalid="ignore"):
        bshare = np.abs(bb.rc1) / (np.abs(bb.rc1) + mag)
        lw = np.log(bb.w1 / bb.w2)
        lm = np.log(bb.V22 / bb.V21)  # +inf if V2_j1 = 0 (PREREG section 4)
    ld = np.log1p(bb.depth)
    return pd.DataFrame({"bshare": bshare, "lw": lw, "lm": lm, "ld": ld}, index=bb.index)


# =============================================================================================== aggregation
class Data:
    """Boxes of one analysis with their hierarchy unit > instance > tree > seed > box (unit = instance, or family)."""

    def __init__(self, df, unit="inst"):
        df = df.sort_values([unit, "inst", "tree", "seed", "box_id"]).reset_index(drop=True)
        self.df = df
        self.unit = unit
        self.units = sorted(df[unit].unique())
        self.U = len(self.units)
        self.inst_code = pd.factorize(df.inst, sort=True)[0]
        self.tree_code = (df.tree == "V2").to_numpy().astype(int)
        self.seed_code = df.seed.to_numpy().astype(int)
        uc = pd.factorize(df[unit], sort=True)[0]
        self.unit_code = uc
        # contiguous cells (unit, inst, tree, seed) and, for each unit, its positions with (cell start, cell size)
        key = np.stack([uc, self.inst_code, self.tree_code, self.seed_code], axis=1)
        change = np.r_[True, np.any(key[1:] != key[:-1], axis=1)]
        starts = np.flatnonzero(change)
        sizes = np.diff(np.r_[starts, len(df)])
        cell_of = np.repeat(np.arange(len(starts)), sizes)
        self.pos_start = starts[cell_of]
        self.pos_size = sizes[cell_of]
        self.unit_rows = [np.flatnonzero(uc == u) for u in range(self.U)]

    def theta(self, v, rows=None, slot=None):
        """Equal-weight hierarchical mean: seeds within (slot, inst, tree), trees within (slot, inst), instances within
        slot, slots. Without rows: the observed data (slot = unit)."""
        if rows is None:
            rows = np.arange(len(v))
            slot = self.unit_code
        x = v[rows]
        ic, tc, sc = self.inst_code[rows], self.tree_code[rows], self.seed_code[rows]
        NI = self.inst_code.max() + 1
        k3 = ((slot * NI + ic) * 2 + tc) * 8 + sc
        u3, inv3 = np.unique(k3, return_inverse=True)
        m3 = np.bincount(inv3, x) / np.bincount(inv3)
        k2 = u3 // 8
        u2, inv2 = np.unique(k2, return_inverse=True)
        m2 = np.bincount(inv2, m3) / np.bincount(inv2)
        k1 = u2 // 2
        u1, inv1 = np.unique(k1, return_inverse=True)
        m1 = np.bincount(inv1, m2) / np.bincount(inv1)
        k0 = u1 // NI
        u0, inv0 = np.unique(k0, return_inverse=True)
        m0 = np.bincount(inv0, m1) / np.bincount(inv0)
        return m0.mean()

    def per_unit(self, v):
        return np.array([self.theta(v, r, np.zeros(len(r), int)) for r in self.unit_rows])

    def draws(self, name, B, stage1=True):
        """Two-stage bootstrap (PREREG section 6.5), generator default_rng(sha256("F5-1|bootstrap|<name>")[:16]).
        Per replicate: U units with replacement (stage 1), then in every drawn copy the boxes of each (tree, seed) with
        replacement, same size (stage 2). Without stage 1: every unit once (within-unit intervals)."""
        rng = np.random.default_rng(int(hashlib.sha256(f"F5-1|bootstrap|{name}".encode()).hexdigest()[:16], 16))
        for _ in range(B):
            pick = rng.integers(0, self.U, size=self.U) if stage1 else np.arange(self.U)
            pos = np.concatenate([self.unit_rows[u] for u in pick])
            slot = np.repeat(np.arange(self.U), [len(self.unit_rows[u]) for u in pick])
            u = rng.random(len(pos))
            rows = self.pos_start[pos] + np.floor(u * self.pos_size[pos]).astype(int)
            yield rows, slot


def sign_flip_p(theta_i):
    """Exact sign-flip test over the 2^n sign vectors: #{|mean(s*theta_i)| >= |theta|} / 2^n."""
    t = np.asarray(theta_i, float)
    n = len(t)
    obs = abs(t.mean())
    idx = np.arange(2 ** n, dtype=np.int64)
    s = 1 - 2 * ((idx[:, None] >> np.arange(n)) & 1)
    stats = np.abs(s @ t) / n
    return float(np.mean(stats >= obs - 1e-12 * max(1.0, obs)))


def boot_summary(th, obs):
    B = len(th)
    p = min(1.0, 2 * min((1 + np.sum(th <= 0)) / (B + 1), (1 + np.sum(th >= 0)) / (B + 1)))
    return dict(ci95=[float(np.percentile(th, 2.5)), float(np.percentile(th, 97.5))],
                ci90=[float(np.percentile(th, 5)), float(np.percentile(th, 95))], p_boot=float(p), theta=float(obs))


def infer(df, col, name, B, unit="inst"):
    d = df[np.isfinite(df[col])]
    if len(d) == 0:
        return None
    D = Data(d, unit)
    v = d[col].to_numpy(float)
    obs = D.theta(v)
    th = np.array([D.theta(v, r, s) for r, s in D.draws(name, B)])
    out = boot_summary(th, obs)
    ti = D.per_unit(v)
    out["p_flip"] = sign_flip_p(ti) if len(ti) <= 22 else float("nan")
    out["theta_units"] = dict(zip(map(str, D.units), map(float, ti)))
    out["n_boxes"] = int(len(d))
    out["n_units"] = D.U
    return out


def holm(p1, p2, alpha=0.05):
    """Holm over two hypotheses: the smaller p is rejected if <= alpha/2; the other then if <= alpha."""
    order = sorted([(p1, 0), (p2, 1)])
    rej = [False, False]
    if order[0][0] <= alpha / 2:
        rej[order[0][1]] = True
        if order[1][0] <= alpha:
            rej[order[1][1]] = True
    return rej


# =============================================================================================== classification
def robustness(df, col, sign):
    """R1-R5 of PREREG section 7 for the sign +1 (FAVORABLE) or -1 (DESFAVORABLE)."""
    d = df[np.isfinite(df[col])]
    D = Data(d)
    v = d[col].to_numpy(float)
    ti = pd.Series(D.per_unit(v), index=D.units)
    fam = d.groupby("inst").family.first()
    r = {}
    for T in ("V1", "V2"):
        dt = d[d.tree == T]
        r[f"theta_{T}"] = float(Data(dt).theta(dt[col].to_numpy(float))) if len(dt) else float("nan")
    r["R1"] = bool(sign * r["theta_V1"] > 0 and sign * r["theta_V2"] > 0)
    tf = ti.groupby(fam.reindex(ti.index).values).mean()
    r["theta_fam"] = float(tf.mean())
    r["R2"] = bool(sign * r["theta_fam"] > 0)
    loo = {f: float(ti[fam.reindex(ti.index).values != f].mean()) for f in tf.index}
    r["theta_leave_family_out"] = loo
    r["R3"] = bool(all(sign * x > 0 for x in loo.values()))
    need = math.ceil(0.6 * len(ti))
    r["n_sign"] = int((sign * ti > 0).sum())
    r["n_need"] = need
    r["R4"] = bool(r["n_sign"] >= need)
    dn = d[~(d.num_flag > 0)]
    r["theta_no_numflag"] = float(Data(dn).theta(dn[col].to_numpy(float))) if len(dn) else float("nan")
    r["R5"] = bool(sign * r["theta_no_numflag"] > 0)
    r["all"] = all(r[k] for k in ("R1", "R2", "R3", "R4", "R5"))
    return r


def classify(res, significant, rob_pos, rob_neg, sesoi):
    lo, hi = res["ci90"]
    if -sesoi < lo and hi < sesoi:
        return "EQUIVALENTE" + (" (diferencia detectable pero trivial)" if significant else "")
    th = res["theta"]
    mag = "|theta| >= SESOI" if abs(th) >= sesoi else "|theta| < SESOI"
    if significant and th > 0 and rob_pos["all"]:
        return f"FAVORABLE ({mag})"
    if significant and th < 0 and rob_neg["all"]:
        return f"DESFAVORABLE ({mag})"
    return "INCONCLUSO (" + ("significativo no robusto" if significant else "no significativo") + ")"


def base(cat):
    return cat.split(" ")[0]


def global_verdict(pa, pb):
    """PREREG section 8: rows P-B, columns P-A."""
    A, Bc = base(pa), base(pb)
    if Bc == "FAVORABLE":
        return ("INCONCLUSO", "patrón diferido") if A == "DESFAVORABLE" else ("FAVORABLE", "")
    if Bc == "DESFAVORABLE":
        return ("INCONCLUSO", "ventaja inmediata que se invierte") if A == "FAVORABLE" else ("DESFAVORABLE", "")
    if Bc == "EQUIVALENTE":
        note = {"FAVORABLE": "ventaja inmediata que no persiste",
                "DESFAVORABLE": "desventaja inmediata que no persiste"}.get(A, "")
        return ("EQUIVALENTE", note)
    return ("INCONCLUSO", "")


# =============================================================================================== M2
def zrank(x, groups):
    out = np.zeros(len(x))
    for g in np.unique(groups):
        m = groups == g
        r = pd.Series(x[m]).rank(method="average").to_numpy()
        sd = r.std()
        out[m] = (r - r.mean()) / sd if sd > 0 else 0.0
    return out


def wls_fe(y, X, w, g):
    """Weighted least squares with fixed effects (one intercept per group g): within transformation."""
    _, gi = np.unique(g, return_inverse=True)
    sw = np.bincount(gi, w)
    ym = np.bincount(gi, w * y) / sw
    yt = y - ym[gi]
    Xt = np.empty_like(X)
    for j in range(X.shape[1]):
        Xt[:, j] = X[:, j] - (np.bincount(gi, w * X[:, j]) / sw)[gi]
    A = Xt.T @ (Xt * w[:, None])
    try:
        return np.linalg.solve(A, Xt.T @ (w * yt))
    except np.linalg.LinAlgError:
        return np.full(X.shape[1], np.nan)


def m2_weights(D, rows, slot):
    """equal weight per slot (instance copy), then tree, seed and box"""
    ic, tc, sc = D.inst_code[rows], D.tree_code[rows], D.seed_code[rows]
    k = pd.DataFrame({"s": slot, "t": tc, "e": sc})
    n_box = k.groupby(["s", "t", "e"]).s.transform("size").to_numpy()
    n_seed = k.groupby(["s", "t"]).e.transform("nunique").to_numpy()
    n_tree = k.groupby("s").t.transform("nunique").to_numpy()
    return 1.0 / (n_box * n_seed * n_tree)


def m2(df, ycol, B, name):
    d = df[np.isfinite(df[ycol])].copy()
    cv = covariates(d)
    ok = cv.notna().all(axis=1) & ~np.isnan(cv.lm)
    excl = int((~ok).sum())
    d = d[ok.values]
    cv = cv[ok.values]
    if len(d) < 10:
        return dict(excluded_no_covariates=excl, beta1=float("nan"), ci95=[float("nan")] * 2)
    D = Data(d)  # sorted copy: covariates are recomputed on it
    d = D.df
    cv = covariates(d)
    grp = (d.inst + "|" + d.tree).to_numpy()
    Z = np.column_stack([zrank(cv[c].to_numpy(float), grp) for c in ("bshare", "lw", "lm", "ld")])
    y = d[ycol].to_numpy(float)
    rows0 = np.arange(len(d))
    b0 = wls_fe(y, Z, m2_weights(D, rows0, D.unit_code), grp)
    bs = []
    for rows, slot in D.draws(name, B):
        g = np.char.add(slot.astype(str), np.char.add("|", d.tree.to_numpy()[rows].astype(str)))
        bs.append(wls_fe(y[rows], Z[rows], m2_weights(D, rows, slot), g)[0])
    bs = np.array(bs)
    ci = [float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]
    return dict(excluded_no_covariates=excl, n=int(len(d)), beta=[float(x) for x in b0], beta1=float(b0[0]), ci95=ci,
                sign="+" if ci[0] > 0 else ("-" if ci[1] < 0 else "0"))


# =============================================================================================== main pipeline
def loss_rule(b, primary_pairs, min_inst, lost_mask):
    """PREREG section 12: stop if > 10 % of the primary boxes are lost, if a whole (instance, tree) of I is lost or if
    fewer than min_inst instances of I remain."""
    prim = b[b.primary]
    lost = prim[lost_mask[prim.index]]
    frac = len(lost) / max(1, len(prim))
    left = prim[~lost_mask[prim.index]]
    pairs_left = set(zip(left.inst, left.tree))
    whole = sorted(p for p in primary_pairs if p not in pairs_left)
    n_inst = left.inst.nunique()
    stop = frac > 0.10 or bool(whole) or n_inst < min_inst
    return dict(primary_boxes=int(len(prim)), lost=int(len(lost)), frac=frac, whole_pairs_lost=whole,
                instances_left=int(n_inst), stop=bool(stop))


def run_analysis(b, l1, l2, B=10000, min_x=20, min_inst=15, exclusions=None, min_y=10, log=print, full=True):
    """full=False skips the secondary and descriptive parts (used by the synthetic tests of the decision rules)."""
    out = {}
    # ---------------------------------------------------------------- exclusions (never replaced)
    reason = pd.Series("", index=b.index, dtype=object)
    reason[b.row.isna()] = "not reached"
    reason[(reason == "") & (b.valid != 1)] = "I5 validation"
    reason[(reason == "") & ((b.fail > 0) | (b.nobis > 0))] = "I8 failure"
    if exclusions is not None and len(exclusions):
        ex = exclusions.set_index("box_id").reason
        m = (reason == "") & b.box_id.isin(ex.index)
        reason[m] = b.box_id[m].map(ex)
    b["excl"] = reason
    out["exclusions"] = reason[reason != ""].value_counts().to_dict()
    # ---------------------------------------------------------------- primary set I (fixed by the plan)
    G = b.L_ymax - b.y_lb
    b["ubG"] = (b.has_ub.astype(bool)) & np.isfinite(G) & (G > 0)
    cnt = b[(b.stratum == "X") & b.ubG].groupby(["inst", "tree"]).size()
    pairs = set(cnt[cnt >= min_x].index)
    b["primary"] = [(s == "X") and u and ((i, t) in pairs) for s, u, i, t in zip(b.stratum, b.ubG, b.inst, b.tree)]
    out["primary_pairs"] = sorted(f"{i}|{t}" for i, t in pairs)
    out["n_primary_plan"] = int(b.primary.sum())
    lr = loss_rule(b, pairs, min_inst, (b.excl != "").to_numpy())
    out["loss_rule"] = lr
    log(f"primary set: {len(pairs)} (instance, tree), {b[b.primary].inst.nunique()} instances, "
        f"{int(b.primary.sum())} boxes; lost {lr['lost']} ({lr['frac']:.1%}); whole pairs lost {lr['whole_pairs_lost']};"
        f" instances left {lr['instances_left']}")
    if lr["stop"]:
        log("LOSS RULE: STOP before analysing (PREREG section 12)")
        out["stopped"] = True
        return out
    out["stopped"] = False
    # ---------------------------------------------------------------- metrics
    ok = b[b.excl == ""]
    m1 = level1(ok, l1[l1.box_id.isin(ok.box_id)])
    mm2 = level2(ok, l2[l2.box_id.isin(ok.box_id)])
    bb = box_deltas(b, m1, mm2)
    # boxes where e1 = e2 (stratum N): Delta = 0 by definition, without probes
    for c in ("d", "d16", "fmean", "elim", "dp", "dp16"):
        if c in bb.columns:
            bb.loc[(bb.coincide == 1) & (bb.excl == ""), c] = 0.0
    out["n_both_eliminated_L1"] = int(m1.nlv.isna().sum())
    P = bb[bb.primary & (bb.excl == "")].copy()
    log(f"primary boxes analysed: {len(P)}")
    # check: G recorded by the probe = G of the plan
    gdiff = np.abs((P.ymax - P.lb_p) - (P.L_ymax - P.y_lb))
    out["G_probe_vs_plan_maxdiff"] = float(gdiff.max()) if len(P) else 0.0
    # ---------------------------------------------------------------- P-A, P-B
    res = {}
    for col, nm in (("d", "P-A"), ("d16", "P-B")):
        res[nm] = infer(P, col, nm, B)
    rb = holm(res["P-A"]["p_boot"], res["P-B"]["p_boot"])
    rf = holm(res["P-A"]["p_flip"], res["P-B"]["p_flip"])
    cats = {}
    for k, (col, nm) in enumerate((("d", "P-A"), ("d16", "P-B"))):
        sig = rb[k] and rf[k]
        rp, rn = robustness(P, col, +1), robustness(P, col, -1)
        res[nm].update(significant=sig, holm_boot=rb[k], holm_flip=rf[k], robust_pos=rp, robust_neg=rn)
        cats[nm] = classify(res[nm], sig, rp, rn, SESOI["d"])
        res[nm]["category"] = cats[nm]
        log(f"{nm}: theta={res[nm]['theta']:+.4f} CI95=[{res[nm]['ci95'][0]:+.4f},{res[nm]['ci95'][1]:+.4f}] "
            f"CI90=[{res[nm]['ci90'][0]:+.4f},{res[nm]['ci90'][1]:+.4f}] p_boot={res[nm]['p_boot']:.4f} "
            f"p_flip={res[nm]['p_flip']:.4f} -> {cats[nm]}")
    g, note = global_verdict(cats["P-A"], cats["P-B"])
    # ---------------------------------------------------------------- A/A safeguard
    aa = {}
    mis = False
    for col, nm in (("AA1", "AA-L1"), ("AA2", "AA-L2")):
        r = infer(P, col, nm, B) if col in P.columns else None
        aa[nm] = r
        if r is not None:
            rej = r["p_boot"] <= 0.05 and r["p_flip"] <= 0.05
            r["both_reject"] = rej
            mis |= rej
            log(f"{nm}: theta={r['theta']:+.4f} p_boot={r['p_boot']:.4f} p_flip={r['p_flip']:.4f} reject={rej}")
    if mis and g in ("FAVORABLE", "DESFAVORABLE"):
        g, note = "INCONCLUSO", "inferencia mal calibrada (A/A)"
    out["P"] = res
    out["AA"] = aa
    out["miscalibrated"] = mis
    out["verdict"] = g
    out["verdict_note"] = note
    log(f"GLOBAL (stratum X): {g}" + (f" ({note})" if note else ""))
    # ---------------------------------------------------------------- attribution (section 9)
    P["M1"] = m1_delta(P) if "x1" in P.columns else np.nan
    att = {"evaluated": g in ("FAVORABLE", "DESFAVORABLE")}
    r = infer(P, "M1", "M1", B)
    att["M1"] = r
    att["M1_holds"] = bool(r is not None and r["ci95"][0] > 0)
    if "x1" in P.columns:
        att["M2_d16"] = m2(P, "d16", B, "M2-d16")
        att["M2_d"] = m2(P, "d", B, "M2-d")
    else:
        att["M2_d16"] = att["M2_d"] = None
    if g == "FAVORABLE":
        att["qualifier"] = "atribuible a la presión de cota" if att["M1_holds"] and att["M2_d16"] and \
            att["M2_d16"].get("sign") == "+" else "no atribuible"
    elif g == "DESFAVORABLE":
        att["qualifier"] = "la presión de cota engaña" if att["M2_d16"] and att["M2_d16"].get("sign") == "-" \
            else "sin atribución"
    else:
        att["qualifier"] = "(descriptivo: el veredicto no es FAVORABLE ni DESFAVORABLE)"
    out["attribution"] = att
    log(f"attribution: {att['qualifier']}; M1 holds={att['M1_holds']}; "
        f"M2(d16) beta1={att['M2_d16'] and att['M2_d16'].get('beta1')}")
    if not full:
        return out
    # ---------------------------------------------------------------- secondary (section 10)
    sec = {}
    for col in ("elim", "nlv", "fmean", "d1", "d2", "d4", "d8", "nlv16", "closed16", "nopen16", "kclose", "switch"):
        if col in P.columns:
            sec[col] = infer(P, col, f"sec|{col}", B)
    for col in ("d", "d16"):
        fam = infer(P, col, f"fam|{col}", B, unit="family")
        sec[f"{col}_family_bootstrap"] = fam
        ti = pd.Series(res["P-A" if col == "d" else "P-B"]["theta_units"])
        top2 = ti.abs().sort_values(ascending=False).index[:2]
        sub = P[~P.inst.isin(top2)]
        sec[f"{col}_without_top2"] = dict(dropped=list(top2), theta=float(Data(sub).theta(sub[col].to_numpy(float)))
                                          if len(sub) else float("nan"))
        for T in ("V1", "V2"):
            sec[f"{col}_tree_{T}"] = infer(P[P.tree == T], col, f"tree|{T}|{col}", B)
        tv1, tv2 = sec[f"{col}_tree_V1"], sec[f"{col}_tree_V2"]
        sec[f"{col}_D_V1_minus_V2"] = (tv1["theta"] - tv2["theta"]) if tv1 and tv2 else float("nan")
        # heterogeneity: theta_i with within-instance interval (stage 2 only)
        het = {}
        for inst in sorted(P.inst.unique()):
            s = P[(P.inst == inst) & np.isfinite(P[col])]
            if len(s):
                D = Data(s)
                v = s[col].to_numpy(float)
                th = np.array([D.theta(v, r_, s_) for r_, s_ in D.draws(f"het|{col}|{inst}", B, stage1=False)])
                het[inst] = [float(D.theta(v)), float(np.percentile(th, 2.5)), float(np.percentile(th, 97.5))]
        sec[f"{col}_per_instance"] = het
        sec[f"{col}_frac_exact_zero"] = float((P[col] == 0).mean())
        wsplit = {}
        if "w1" in P.columns:
            for lab, m in (("w_j1>w_j2", P.w1 > P.w2), ("w_j1<=w_j2", P.w1 <= P.w2)):
                s = P[m & np.isfinite(P[col])]
                wsplit[lab] = dict(n=int(len(s)), theta=float(Data(s).theta(s[col].to_numpy(float))) if len(s) else
                                   float("nan"))
        sec[f"{col}_by_width"] = wsplit
    # CRN efficiency: variance of the paired Delta vs the variance of the A/A difference (same number of reps)
    if "AA1" in P.columns:
        sec["crn_var_ratio_L1"] = float(np.nanvar(P.d) / np.nanvar(P.AA1)) if np.nanvar(P.AA1) > 0 else float("nan")
    if "AA2" in P.columns:
        sec["crn_var_ratio_L2"] = float(np.nanvar(P.d16) / np.nanvar(P.AA2)) if np.nanvar(P.AA2) > 0 else float("nan")
    out["secondary"] = sec
    # ---------------------------------------------------------------- stratum Y (same pipeline, secondary)
    Y = bb[(bb.stratum == "Y") & bb.ubG & (bb.excl == "")]
    cy = Y.groupby(["inst", "tree"]).size()
    py = set(cy[cy >= min_y].index)
    Y = Y[[(i, t) in py for i, t in zip(Y.inst, Y.tree)]]
    ys = {"pairs": sorted(f"{i}|{t}" for i, t in py), "n_boxes": int(len(Y))}
    if len(Y) and Y.inst.nunique() >= 1:
        ry = {nm: infer(Y, col, f"Y|{nm}", B) for col, nm in (("d", "P-A"), ("d16", "P-B"))}
        rbY = holm(ry["P-A"]["p_boot"], ry["P-B"]["p_boot"])
        rfY = holm(ry["P-A"]["p_flip"], ry["P-B"]["p_flip"])
        cy_ = {}
        for k, (col, nm) in enumerate((("d", "P-A"), ("d16", "P-B"))):
            sig = rbY[k] and rfY[k]
            cy_[nm] = classify(ry[nm], sig, robustness(Y, col, +1), robustness(Y, col, -1), SESOI["d"])
            ry[nm]["category"] = cy_[nm]
        ys.update(results=ry, verdict=global_verdict(cy_["P-A"], cy_["P-B"]))
    out["stratum_Y"] = ys
    # ---------------------------------------------------------------- stratum N (descriptive)
    N = bb[(bb.stratum == "N") & (bb.excl == "")]
    out["stratum_N"] = dict(
        n=int(len(N)), coincide=int((N.coincide == 1).sum()),
        per_instance={i: dict(n=int(len(s)), d=float(np.nanmean(s.d)) if s.d.notna().any() else None,
                              d16=float(np.nanmean(s.d16)) if s.d16.notna().any() else None,
                              dp=float(np.nanmean(s.dp)) if s.dp.notna().any() else None)
                      for i, s in N.groupby("inst")})
    # ---------------------------------------------------------------- boxes without UB (section 11, descriptive)
    NU = bb[(~bb.has_ub.astype(bool)) & (bb.excl == "")]
    G0 = bb[bb.has_ub.astype(bool) & ~bb.ubG]
    nu = {"n": int(len(NU)), "with_ub_G_le_0_excluded": int(len(G0)), "per_instance": {}}
    for i, s in NU.groupby("inst"):
        e = {"n": int(len(s))}
        for c in ("dp", "elim", "nlv", "dp16", "closed16"):
            if c in s.columns and s[c].notna().any():
                e[c] = float(np.nanmean(s[c]))
        nu["per_instance"][i] = e
    out["no_ub"] = nu
    return out


def main():
    a = sys.argv[1:]
    outdir, plan_csv, resdir = a[:3]

    def opt(k, d, f=str):
        return f(a[a.index(k) + 1]) if k in a else d

    permute = opt("--permute", None, int)
    B = opt("--B", 10000, int)
    min_x = opt("--min-x", 20, int)
    min_inst = opt("--min-inst", 15, int)
    exc = opt("--exclusions", None)
    os.makedirs(resdir, exist_ok=True)
    lines = []

    def log(s):
        lines.append(s)
        print(s, flush=True)

    b, l1, l2 = load(outdir, plan_csv, permute)
    log(f"# F5-1 analysis of {outdir} (plan {os.path.basename(plan_csv)})"
        + (f" -- LABELS PERMUTED (seed {permute}): null by construction" if permute is not None else ""))
    exclusions = read_csv(exc) if exc else None
    out = run_analysis(b, l1, l2, B=B, min_x=min_x, min_inst=min_inst, exclusions=exclusions, log=log)
    out["permuted"] = permute
    with open(f"{resdir}/analysis.json", "w") as fh:
        json.dump(out, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    with open(f"{resdir}/analysis.txt", "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
