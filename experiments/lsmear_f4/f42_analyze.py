#!/usr/bin/env python3
"""
F4-2 stage-2 analysis, exactly as pre-registered in PREREG_F4-2.md sections 6-9 and 8bis (amendment 1).
Main comparison V2-N / V1 (criteria P1-P6, alarms Y V N X, verdict); secondary V2-N / V2 (section 9) and V2 / V1;
descriptive D-1, D-2, D-3 (section 8bis.1), which never change the verdict.

usage (from experiments/):  python3 -I lsmear_f4/f42_analyze.py <manifest.json> <out_dir>

Manifest (JSON, paths relative to experiments/):
  strata        {"E": [instance list files], "D2": [instance list files]}
  e_design      list file of E-design (the other E instances are E-addition), or null
  labels_table  frozen_F42a.tsv (column contacto_V1_previo), or null
  timeout       {"E": seconds, "D2": seconds}            (checked against every RESULT line)
  timed         [timed RESULT files: run_timing_f42.sh (rep, retry) or run_timing.sh of F4-1]
  logged        {"V1": [...], "V2": [...], "V2N": [...]}  RESULT files of the logged runs
  data          {"V1": dir, "V2": dir, "V2N": dir}        with e1/ and dual/ (logs of the logged runs)
  sens_family   family excluded in D-3 ("ex7_2")
  new_override  null; or a list of families treated as "new" (ONLY for the test on F4-1 data, all known there)
Outputs in out_dir: summary.txt, criteria.json, runs_timed.csv, per_seed.csv, per_instance.csv, per_family.csv,
  d2_seed.csv, mechanism.csv, numerics.csv, ignored_vars.csv, var_share.csv, activation_depth.csv, feasible.csv
"""
import sys, os, json, gzip, math
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "f42_design"))
import f42_lib as L

M = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
ARMS = ["V1", "V2", "V2N"]
PAIRS = [("V2N", "V1"), ("V2", "V1"), ("V2N", "V2")]
SEEDS3 = (1, 2, 3)
U = 2.0 ** -53
B_BOOT, RNG_SEED = 10000, 2026
DEPTH_BANDS = [(0, 10), (11, 20), (21, 30), (31, 40), (41, 60), (61, 10 ** 9)]
NOT_TERM = {"TIME_OUT", "CRASH", "MISSING"}
lines = []


def say(s=""):
    print(s)
    lines.append(s)


def gm(xs):
    xs = [x for x in xs if x == x]
    return float(np.exp(np.mean(np.log(xs)))) if xs else float("nan")


def f(x, k=3):
    return "—" if x is None or (isinstance(x, float) and x != x) else f"{x:.{k}f}"


def num(d, k):
    try:
        return float(d.get(k))
    except (TypeError, ValueError):
        return float("nan")


# ------------------------------------------------------------------ instances and labels
L.inventory("../benchs/optim")
DEV, DEV_GROUPS, DEV_FAMS = L.development()
STRAT, PATH, NAMES = {}, {}, []
for st, files in M["strata"].items():
    for fn in files:
        for p in [l.strip() for l in open(fn) if l.strip() and not l.startswith("#")]:
            n = p.split("/")[-1][:-4]
            assert n not in STRAT, f"{n} twice"
            STRAT[n], PATH[n] = st, p
            NAMES.append(n)
EDES = set(L.read_list(M["e_design"])) if M.get("e_design") else set()
SUB = {n: ("D2" if STRAT[n] == "D2" else ("E-diseño" if n in EDES else "E-adición")) for n in NAMES}
FAM = {n: L.family(n) for n in NAMES}
NEWF = set(M["new_override"]) if M.get("new_override") else None
NEW = {n: (FAM[n] in NEWF) if NEWF is not None else (FAM[n] not in DEV_FAMS) for n in NAMES}
CONTACT = {n: "n/a" for n in NAMES}
if M.get("labels_table"):
    tab = pd.read_csv(M["labels_table"], sep="\t", dtype=str)
    for _, r in tab.iterrows():
        if r.instancia in CONTACT:
            CONTACT[r.instancia] = r.contacto_V1_previo
E_NAMES = [n for n in NAMES if STRAT[n] == "E"]
D2_NAMES = [n for n in NAMES if STRAT[n] == "D2"]
LOGNAME = {n: PATH[n].replace("benchs/optim/", "").replace(".bch", "").replace("/", "__") for n in NAMES}


def parse_lines(path):
    rows = []
    for line in open(path):
        if line.startswith("RESULT"):
            d = dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)
            d["name"] = d["file"].split("/")[-1][:-4]
            rows.append(d)
    return rows


ARMFLAGS = {"V1": ("0", "0"), "V2": ("1", "0"), "V2N": ("1", "1")}
problems = []


def check_line(d, arm):
    if d["status"] == "CRASH":
        return
    if (d.get("v2"), d.get("v2n")) != ARMFLAGS[arm]:
        problems.append(f"{d['name']} s{d['seed']} {arm}: flags v2={d.get('v2')} v2n={d.get('v2n')}")
    if float(d["timeout"]) != float(M["timeout"][STRAT[d["name"]]]):
        problems.append(f"{d['name']} s{d['seed']} {arm}: timeout {d['timeout']}")


# ------------------------------------------------------------------ timed runs
FINAL = {}          # (name, seed, arm, rep) -> last line (CRASH retry: the retry)
all_timed = []
for p in M["timed"]:
    for d in parse_lines(p):
        if d["name"] not in STRAT:
            problems.append(f"timed line of an instance outside the lists: {d['name']}")
            continue
        all_timed.append(d)
        check_line(d, d["arm"])
        FINAL[(d["name"], int(float(d["seed"])), d["arm"], int(d.get("rep", 1)))] = d
RUN, det_bad, missing = {}, [], []
for n in NAMES:
    for s in SEEDS3:
        for a in ARMS:
            reps = sorted(k[3] for k in FINAL if k[:3] == (n, s, a))
            if not reps:
                missing.append(f"{n} s{s} {a}")
                RUN[(n, s, a)] = dict(status="MISSING", cells=float("nan"), time=float("nan"), uplo=float("nan"),
                                      loup=float("nan"), nreps=0)
                continue
            ds = [FINAL[(n, s, a, r)] for r in reps]
            d0 = ds[0]
            sig = {(d["status"], d.get("nb_cells"), d.get("uplo"), d.get("loup")) for d in ds}
            if len(sig) > 1:
                det_bad.append(f"{n} s{s} {a}: repetitions differ {sorted(sig)}")
            RUN[(n, s, a)] = dict(status=d0["status"], cells=num(d0, "nb_cells"),
                                  time=float(np.median([num(d, "time") for d in ds])),
                                  uplo=num(d0, "uplo"), loup=num(d0, "loup"), nreps=len(ds),
                                  times=[num(d, "time") for d in ds], load1=max(num(d, "load1") for d in ds),
                                  act=num(d0, "lsm_v2n_act"), lp=num(d0, "lsm_lp_used"), vtb=num(d0, "lsm_vtb"))
retries = sum(1 for d in all_timed if d.get("retry") == "1")


def solved(n, s, a):
    return RUN[(n, s, a)]["status"] == "SUCCESS"


# ------------------------------------------------------------------ logged runs
LG = {}
for a in ARMS:
    for p in M["logged"][a]:
        for d in parse_lines(p):
            if d["name"] in STRAT:
                check_line(d, a)
                LG[(d["name"], int(float(d["seed"])), a)] = d
vc_n, vc_bad = 0, []
for k, d in LG.items():
    r = RUN.get(k)
    if r and r["status"] not in NOT_TERM and d["status"] not in NOT_TERM:
        vc_n += 1
        if r["cells"] != num(d, "nb_cells"):
            vc_bad.append(f"{k[0]} s{k[1]} {k[2]}: timed {r['cells']:.0f} logged {d['nb_cells']}")
log_missing = [f"{n} s{s} {a}" for n in NAMES for s in SEEDS3 for a in ARMS if (n, s, a) not in LG]


# ------------------------------------------------------------------ alarm X (6.9): all runs of the instance
def alarm_x(n):
    runs = [d for k, d in FINAL.items() if k[0] == n] + [d for k, d in LG.items() if k[0] == n]
    st = [d["status"] for d in runs]
    msg = []
    if "SUCCESS" in st and any(s in ("INFEASIBLE", "UNBOUNDED_OBJ") for s in st):
        msg.append("INFEASIBLE/UNBOUNDED_OBJ donde otra corrida resolvió: "
                   + ", ".join(sorted({f"{d['arm'] if 'arm' in d else '?'} s{d['seed']} {d['status']}" for d in runs
                                       if d['status'] in ('INFEASIBLE', 'UNBOUNDED_OBJ')})))
    sol = [d for d in runs if d["status"] == "SUCCESS"]
    if sol:
        mu, ml = max(num(d, "uplo") for d in sol), min(num(d, "loup") for d in sol)
        if mu > ml:
            msg.append(f"intervalos [uplo, loup] disjuntos: max uplo {mu:.12g} > min loup {ml:.12g}")
    return msg


XMSG = {n: alarm_x(n) for n in NAMES}
XSET = {n for n in NAMES if XMSG[n]}


# ------------------------------------------------------------------ ratios (6.2, 6.3)
def seed_ratio(n, s, A, B):
    if solved(n, s, A) and solved(n, s, B):
        a, b = RUN[(n, s, A)], RUN[(n, s, B)]
        return a["cells"] / b["cells"], (a["time"] / b["time"] if b["time"] > 0 else float("nan"))
    return None


def R_inst(n, A, B, seeds):
    rs = {s: seed_ratio(n, s, A, B) for s in seeds}
    rs = {s: v for s, v in rs.items() if v is not None}
    if not rs:
        return None
    return dict(R=gm([v[0] for v in rs.values()]), T=gm([v[1] for v in rs.values()]), n=len(rs),
                all=len(rs) == len(seeds), seeds=sorted(rs))


def boot(groups, weight="instance"):
    """6.5: family-cluster bootstrap of exp(mean ln R). groups: {family: [ln R_i]}. Families in alphabetical
    order; idx = rng.integers(0, K, size=(B, K)) with a fresh default_rng(2026). weight 'family' = D-1."""
    fams = sorted(groups)
    K = len(fams)
    if K == 0:
        return float("nan"), float("nan"), 0
    rng = np.random.default_rng(RNG_SEED)
    idx = rng.integers(0, K, size=(B_BOOT, K))
    if weight == "instance":
        sums = np.array([sum(groups[g]) for g in fams])
        cnts = np.array([len(groups[g]) for g in fams])
        vals = np.exp(sums[idx].sum(axis=1) / cnts[idx].sum(axis=1))
    else:
        means = np.array([np.mean(groups[g]) for g in fams])
        vals = np.exp(means[idx].mean(axis=1))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi), K


def by_family(lnR):
    g = {}
    for n, v in lnR.items():
        g.setdefault(FAM[n], []).append(v)
    return g


def gm_ln(vals):
    vals = list(vals)
    return float(np.exp(np.mean(vals))) if vals else float("nan")


# ------------------------------------------------------------------ D2 comparison per seed (6.8)
def compare68(n, s, A="V2N", B="V1"):
    a, b = RUN[(n, s, A)], RUN[(n, s, B)]
    sa, sb = a["status"] == "SUCCESS", b["status"] == "SUCCESS"
    if sa and not sb:
        return "win", "solo resuelve " + A
    if sb and not sa:
        return "loss", "solo resuelve " + B
    if sa and sb:
        r = a["cells"] / b["cells"]
        return ("win" if r < 0.95 else "loss" if r > 1.05 else "tie"), f"ambos resuelven, r={r:.3f}"
    la = a["loup"] if a["loup"] == a["loup"] else math.inf
    lb = b["loup"] if b["loup"] == b["loup"] else math.inf
    fa, fb = math.isfinite(la), math.isfinite(lb)
    if fa and not fb:
        return "win", "solo " + A + " tiene factible"
    if fb and not fa:
        return "loss", "solo " + B + " tiene factible"
    ua = a["uplo"] if a["uplo"] == a["uplo"] else -math.inf
    ub = b["uplo"] if b["uplo"] == b["uplo"] else -math.inf
    if fa and fb:
        ga, gb = (la - ua) / max(1.0, abs(la)), (lb - ub) / max(1.0, abs(lb))
        if ga < gb - max(0.01 * gb, 1e-9):
            return "win", f"g {ga:.4g} < {gb:.4g}"
        if gb < ga - max(0.01 * ga, 1e-9):
            return "loss", f"g {ga:.4g} > {gb:.4g}"
        return "tie", f"g {ga:.4g} ~ {gb:.4g}"
    if not (math.isfinite(ua) and math.isfinite(ub)):
        if math.isfinite(ua) != math.isfinite(ub):
            return ("win", "uplo") if math.isfinite(ua) else ("loss", "uplo")
        return "tie", "sin uplo"
    tol = max(1e-6 * max(1.0, abs(ub)), 1e-9)
    if ua > ub + tol:
        return "win", f"uplo {ua:.10g} > {ub:.10g}"
    if ua < ub - tol:
        return "loss", f"uplo {ua:.10g} < {ub:.10g}"
    return "tie", f"uplo {ua:.10g} ~ {ub:.10g}"


def inst_outcome(res):
    w, l = res.count("win"), res.count("loss")
    return "win" if w >= 2 else "loss" if l >= 2 else "tie"


# ------------------------------------------------------------------ mechanism (logged runs)
def rd(path, **kw):
    try:
        return pd.read_csv(path, **kw)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return None


MECH, DEPTH, FEAS, VSH, NUMR = [], [], [], [], []
IGN = {}
rho_all, rho_lin = [], []
mech_missing = []
for n in NAMES:
    for s in SEEDS3:
        for a in ARMS:
            if (n, s, a) not in LG:
                continue
            base = f"{M['data'][a]}"
            nm = f"{LOGNAME[n]}__s{s}"
            e1 = rd(f"{base}/e1/{nm}.csv.gz", usecols=["row", "depth", "var", "path", "loup", "L_loup_after",
                                                         "R_loup_after"])
            v2n = rd(f"{base}/dual/{nm}.v2n.csv.gz")
            if e1 is None or v2n is None:
                mech_missing.append(f"{n} s{s} {a}")
                continue
            lr = LG[(n, s, a)]
            y = int(float(lr["nvar"]))
            nb = len(e1)
            d = dict(stratum=SUB[n], inst=n, family=FAM[n], seed=s, arm=a, status_log=lr["status"], bisections=nb,
                     lp_decisions=len(v2n))
            for p in (1, 8, 4, 3, 2):
                d[f"path{p}"] = (e1.path == p).mean() if nb else np.nan
            d["path_other"] = (~e1.path.isin([1, 8, 4, 3, 2])).mean() if nb else np.nan
            isy = e1["var"] == y
            d["y_bis"] = int(isy.sum())
            d["y_share"] = isy.mean() if nb else np.nan
            for lo, hi in DEPTH_BANDS:
                m = (e1.depth >= lo) & (e1.depth <= hi)
                k = f"{lo}-{hi if hi < 10 ** 9 else 'inf'}"
                d[f"y_share_d{k}"] = isy[m].mean() if m.any() else np.nan
                d[f"n_d{k}"] = int(m.sum())
            act = v2n.act_case.isin([1, 2])
            d["act"], d["act_a"], d["act_b"] = int(act.sum()), int((v2n.act_case == 1).sum()), int((v2n.act_case == 2).sum())
            res = v2n[v2n.lvar_fin != v2n.lvar]
            d["rescues"], d["rescues_y"] = len(res), int((res.lvar_fin == y).sum())
            d["act_per_bisection"] = d["act"] / nb if nb else np.nan
            d["act_per_lp_decision"] = d["act"] / len(v2n) if len(v2n) else np.nan
            d["counter_act"] = num(lr, "lsm_v2n_act")
            MECH.append(d)
            if a == "V2N" and act.any() and nb:
                dep = e1.set_index("row").depth
                ad = dep.reindex(v2n[act].bis).dropna()
                mx = e1.depth.max()
                DEPTH.append(dict(inst=n, seed=s, n=len(ad), median=ad.median(), q1=ad.quantile(.25),
                                  q3=ad.quantile(.75), min=ad.min(), max=ad.max(), tree_max_depth=mx,
                                  median_pct_of_max=ad.median() / mx if mx else np.nan))
            # cells before the first feasible point (F4 section 6, item 5)
            la = pd.to_numeric(e1.L_loup_after, errors="coerce")
            ra = pd.to_numeric(e1.R_loup_after, errors="coerce")
            after = ra.where(ra.notna(), la)
            fin = np.isfinite(after.values)
            loup0 = pd.to_numeric(e1.loup, errors="coerce")
            Bf = None
            if nb and np.isfinite(loup0.iloc[0]):
                Bf = 0
            elif fin.any():
                Bf = int(np.argmax(fin)) + 1
            FEAS.append(dict(stratum=SUB[n], inst=n, seed=s, arm=a, B_f=Bf,
                             cells_before_feasible=2 * Bf + 1 if Bf is not None else None, bisections=nb))
            # variables: eligibility in the sampled decisions (.var) and bisection counts (F4 section 6.6)
            cnt = e1["var"].value_counts()
            var = rd(f"{base}/dual/{nm}.var.csv.gz", usecols=["dec", "j", "elig"])
            if var is not None and len(var):
                el = var.groupby("j").elig.mean()
                for j, e in el.items():
                    if j == y:
                        continue
                    IGN[(n, s, a, int(j))] = dict(elig_frac=e, bis=int(cnt.get(j, 0)),
                                                  share=cnt.get(j, 0) / nb if nb else 0.0)
            for j, c in cnt.items():
                VSH.append(dict(inst=n, seed=s, arm=a, var=int(j), is_y=int(j == y), bisections=int(c), share=c / nb))
            # numerical model (alarm N; as test C1 of F4-0)
            slin = set()
            try:
                with gzip.open(f"{base}/dual/{nm}.raw.jsonl.gz", "rt") as fh:
                    raw = json.loads(fh.readline())
                g = raw["goal_var"]
                for j in range(raw["n"]):
                    if j != g and all(hi_ - lo_ <= 8 * U * max(abs(lo_), abs(hi_))
                                      for lo_, hi_ in ((rl[j], rh[j]) for rl, rh in zip(raw["J_lb"], raw["J_ub"]))):
                        slin.add(j)
            except (FileNotFoundError, ValueError, KeyError):
                mech_missing.append(f"{n} s{s} {a} (raw)")
            Rp2 = pd.to_numeric(v2n.R, errors="coerce") + 2
            rm = pd.to_numeric(v2n.rho_max, errors="coerce") / Rp2
            rl_ = pd.to_numeric(v2n.rho_linr_max, errors="coerce") / Rp2
            rho_all.append(rm.dropna().values.astype(np.float32))
            rho_lin.append(rl_.dropna().values.astype(np.float32))
            nr = dict(inst=n, seed=s, arm=a, decisions=len(v2n), x_linr=int(v2n.n_x_linr.sum()),
                      x_linr_above=int(v2n.n_x_linr_above.sum()),
                      max_linr_ratio=float(pd.to_numeric(v2n.max_linr_ratio, errors="coerce").max()),
                      rho_over=int((rm > 1).sum()), rho_n=int(rm.notna().sum()), struct_lin=len(slin),
                      struct_rows=0, struct_above=0, max_struct_ratio=np.nan, rescues=0, rescues_linear=0)
            if a == "V2N" and len(res):
                nr["rescues"] = len(res)
                nr["rescues_linear"] = int(((res.n2_win_linr == 1) | res.lvar_fin.isin(slin)).sum())
            if slin:
                vv = rd(f"{base}/dual/{nm}.v2nvar.csv.gz", usecols=["j", "elig", "V2", "eps", "ratio"])
                if vv is not None:
                    q = vv[(vv.elig == 1) & vv.j.isin(slin)]
                    nr["struct_rows"] = len(q)
                    nr["struct_above"] = int((pd.to_numeric(q.V2, errors="coerce")
                                              > pd.to_numeric(q.eps, errors="coerce")).sum())
                    nr["max_struct_ratio"] = float(pd.to_numeric(q.ratio, errors="coerce").max()) if len(q) else np.nan
            NUMR.append(nr)
MECH = pd.DataFrame(MECH)
NUMR = pd.DataFrame(NUMR)
rho_all = np.concatenate(rho_all) if rho_all else np.array([])
rho_lin = np.concatenate(rho_lin) if rho_lin else np.array([])


def yshare(n, seeds):
    g = MECH[(MECH.inst == n) & (MECH.arm == "V2N") & MECH.seed.isin(seeds)] if len(MECH) else MECH
    return float(g.y_bis.sum() / g.bisections.sum()) if len(g) and g.bisections.sum() else float("nan")


def ignored(n, s, a, j):
    v = IGN.get((n, s, a, j))
    return v is not None and v["elig_frac"] >= 0.5 and v["bis"] == 0


def new_ignored(n, seeds):
    xs = sorted({k[3] for k in IGN if k[0] == n})
    return [j for j in xs if all(ignored(n, s, "V2N", j) for s in seeds)
            and all(IGN.get((n, s, "V1", j), {}).get("share", 0.0) >= 0.01 for s in seeds)]


N_MSG = []
if len(NUMR):
    if NUMR.x_linr_above.sum():
        N_MSG.append(f"x con lin_r=1 sobre ε: {int(NUMR.x_linr_above.sum())}")
    if NUMR.struct_above.sum():
        N_MSG.append(f"x estructuralmente lineal sobre ε: {int(NUMR.struct_above.sum())}")
    if NUMR.rescues_linear.sum():
        N_MSG.append(f"rescates que eligen una x lineal: {int(NUMR.rescues_linear.sum())}")


# ------------------------------------------------------------------ criteria (section 7) for a set of seeds
def evaluate(seeds):
    r = dict(seeds=list(seeds))
    S = [n for n in NAMES if n not in XSET and all(solved(n, s, "V1") and solved(n, s, "V2N") for s in seeds)]
    Rm = {n: R_inst(n, "V2N", "V1", seeds) for n in NAMES if n not in XSET}
    lnR = {n: math.log(Rm[n]["R"]) for n in S}
    lnT = {n: math.log(Rm[n]["T"]) for n in S if Rm[n]["T"] == Rm[n]["T"]}
    GMc, GMt = gm_ln(lnR.values()), gm_ln(lnT.values())
    lo, hi, K = boot(by_family(lnR))
    r.update(S=S, nS=len(S), GM_cells=GMc, CI=[lo, hi], K=K, GM_time=GMt)
    r["P1"] = bool(S) and K >= 5 and GMc <= 0.95 and hi < 1.0
    r["P2"] = bool(lnT) and GMt <= 1.00
    nf = []
    for n in E_NAMES:
        if n in XSET:
            continue
        for s in seeds:
            if solved(n, s, "V1") and not solved(n, s, "V2N"):
                a, b = RUN[(n, s, "V2N")], RUN[(n, s, "V1")]
                nf.append(dict(inst=n, seed=s, status=a["status"], lower_bound=a["cells"] / b["cells"]))
    wins_E = [(n, s) for n in E_NAMES if n not in XSET for s in seeds if solved(n, s, "V2N") and not solved(n, s, "V1")]
    Rd = {n: v for n, v in Rm.items() if v is not None}
    b_ = sorted(n for n, v in Rd.items() if v["R"] > 2.0)
    c_ = sorted(n for n, v in Rd.items() if 1.5 < v["R"] <= 2.0)
    r.update(new_failures=nf, E_wins_V2N=wins_E, P3b=b_, P3c=c_, R_single=sorted(n for n, v in Rd.items() if v["n"] == 1))
    r["P3"] = not nf and not b_ and len(c_) <= 1
    fg = {fam: gm_ln(v) for fam, v in by_family(lnR).items()}
    won = sorted(k for k, v in fg.items() if v < 0.95)
    lost = sorted(k for k, v in fg.items() if v > 1.05)
    r.update(fam_GM=fg, fam_won=won, fam_lost=lost)
    r["P4"] = len(won) > len(lost)
    Sn = [n for n in S if NEW[n]]
    r.update(S_new=Sn, GM_new=gm_ln(lnR[n] for n in Sn))
    r["P5"] = len(Sn) >= 4 and r["GM_new"] <= 1.00
    D2n = [n for n in D2_NAMES if n not in XSET]
    sv = {a: sum(solved(n, s, a) for n in D2n for s in seeds) for a in ("V1", "V2N")}
    per = {n: [compare68(n, s) for s in seeds] for n in D2n}
    oc = {n: inst_outcome([x[0] for x in v]) for n, v in per.items()}
    nw, nl = sum(v == "win" for v in oc.values()), sum(v == "loss" for v in oc.values())
    r.update(D2_solved=sv, D2_seed=per, D2_inst=oc, D2_wins=nw, D2_losses=nl)
    r["P6a"], r["P6b"] = sv["V2N"] >= sv["V1"], nw >= nl
    r["P6"] = r["P6a"] and r["P6b"]
    Y = [f"{n}: fracción de y {yshare(n, seeds):.2f}, R_i {Rd[n]['R']:.3f}" for n in Rd
         if yshare(n, seeds) >= 0.5 and Rd[n]["R"] > 1.05]
    V = [f"{n}: variable(s) ignorada(s) nueva(s) {new_ignored(n, seeds)}, R_i {Rd[n]['R']:.3f}" for n in Rd
         if new_ignored(n, seeds) and Rd[n]["R"] > 1.05]
    r.update(alarm_Y=Y, alarm_V=V, alarm_N=N_MSG, alarm_X={n: XMSG[n] for n in XSET})
    alarms = bool(Y or V or N_MSG or XSET)
    allP = all(r[k] for k in ("P1", "P2", "P3", "P4", "P5", "P6"))
    noap = (bool(S) and GMc >= 1.00) or not r["P3"] or (sv["V2N"] < sv["V1"] and nl > nw) or bool(XSET)
    if allP and not alarms and len(S) >= 8:
        v = "APOYADO" if len(D2_NAMES) >= 3 else "APOYADO SOLO EN INSTANCIAS FÁCILES"
    elif noap:
        v = "NO APOYADO"
    else:
        v = "INCONCLUSO"
    r["verdict"] = v
    r["R_i"] = {n: v_ for n, v_ in Rd.items()}
    return r


MAIN = evaluate(SEEDS3)
SENS = evaluate((2, 3))

# ------------------------------------------------------------------ section 9: V2-N vs V2
A_SET = sorted(MECH[(MECH.arm == "V2N") & (MECH.act > 0)].inst.unique().tolist()) if len(MECH) else []
R92 = {n: R_inst(n, "V2N", "V2", SEEDS3) for n in A_SET}
R92 = {n: v for n, v in R92.items() if v is not None}
if not A_SET:
    sec9 = "A vacía: en estas instancias V2-N ≡ V2; F4-2 evalúa en la práctica a V2"
elif len(A_SET) < 3:
    sec9 = f"no evaluable (|A| = {len(A_SET)} < 3)"
else:
    g9 = gm([v["R"] for v in R92.values()])
    if g9 <= 0.95 and all(v["R"] <= 1.20 for v in R92.values()):
        sec9 = f"favorable (GM {g9:.3f})"
    elif g9 >= 1.05:
        sec9 = f"desfavorable (GM {g9:.3f})"
    else:
        sec9 = f"neutro (GM {g9:.3f})"

# ------------------------------------------------------------------ descriptive 8bis.1 (never change the verdict)
S = MAIN["S"]
lnR = {n: math.log(MAIN["R_i"][n]["R"]) for n in S}
fams_S = by_family(lnR)
d1 = gm_ln(np.mean(v) for v in fams_S.values()) if fams_S else float("nan")
d1_lo, d1_hi, _ = boot(fams_S, weight="family")
Snew = {n: v for n, v in lnR.items() if NEW[n]}
d2_lo, d2_hi, d2_K = boot(by_family(Snew))
SF = M.get("sens_family", "ex7_2")
Swo = {n: v for n, v in lnR.items() if FAM[n] != SF}
d3_lo, d3_hi, d3_K = boot(by_family(Swo))
tot = sum(lnR.values())
lofo = {fam: gm_ln(v for n, v in lnR.items() if FAM[n] != fam) for fam in fams_S}
DESC = dict(
    D1=dict(GM_family_weighted=d1, CI=[d1_lo, d1_hi], K=len(fams_S)),
    D2=dict(GM_new=gm_ln(Snew.values()), CI=[d2_lo, d2_hi], K_new=d2_K, n=len(Snew), reliable_CI=d2_K >= 5),
    D3=dict(family=SF, n_family_in_S=sum(FAM[n] == SF for n in S), GM_without=gm_ln(Swo.values()),
            CI=[d3_lo, d3_hi], K=d3_K, ratio_to_main=gm_ln(Swo.values()) / MAIN["GM_cells"] if S else float("nan"),
            share_sum_lnR=(sum(v for n, v in lnR.items() if FAM[n] == SF) / tot) if tot else float("nan"),
            leave_one_family_out=lofo))

# ------------------------------------------------------------------ tables
PS, PI = [], []
for n in NAMES:
    for s in SEEDS3:
        d = dict(stratum=SUB[n], inst=n, family=FAM[n], new_family=NEW[n], seed=s)
        for a in ARMS:
            r = RUN[(n, s, a)]
            g = (r["loup"] - r["uplo"]) / max(1.0, abs(r["loup"])) if r["loup"] == r["loup"] and math.isfinite(r["loup"]) else np.nan
            d.update({f"{a}_status": r["status"], f"{a}_cells": r["cells"], f"{a}_time": r["time"],
                      f"{a}_nreps": r["nreps"], f"{a}_uplo": r["uplo"], f"{a}_loup": r["loup"], f"{a}_g": g,
                      f"{a}_v2n_act": r.get("act"), f"{a}_time_per_cell_ms": 1000 * r["time"] / r["cells"]
                      if r["cells"] == r["cells"] and r["cells"] > 0 else np.nan})
        for A, B in PAIRS:
            v = seed_ratio(n, s, A, B)
            d[f"r_cells_{A}/{B}"], d[f"r_time_{A}/{B}"] = (v if v else (np.nan, np.nan))
        if STRAT[n] == "D2":
            d["D2_V2N_vs_V1"], d["D2_reason"] = compare68(n, s)
        PS.append(d)
    d = dict(stratum=SUB[n], inst=n, family=FAM[n], new_family=NEW[n], contact_V1=CONTACT[n], in_S=n in S,
             alarm_X="; ".join(XMSG[n]))
    for a in ARMS:
        d[f"{a}_solved"] = sum(solved(n, s, a) for s in SEEDS3)
        cs = [RUN[(n, s, a)]["cells"] for s in SEEDS3 if solved(n, s, a)]
        d[f"{a}_distinct_trees"] = f"{len(set(cs))}/{len(cs)}"
    for A, B in PAIRS:
        v = R_inst(n, A, B, SEEDS3)
        d[f"R_cells_{A}/{B}"] = v["R"] if v else np.nan
        d[f"R_time_{A}/{B}"] = v["T"] if v else np.nan
        d[f"nseeds_{A}/{B}"] = v["n"] if v else 0
    d["y_share_V2N"] = yshare(n, SEEDS3)
    PI.append(d)
PS, PI = pd.DataFrame(PS), pd.DataFrame(PI)
PS.to_csv(os.path.join(OUT, "per_seed.csv"), index=False)
PI.to_csv(os.path.join(OUT, "per_instance.csv"), index=False)
pd.DataFrame([dict(name=k[0], seed_=k[1], arm_=k[2], rep_=k[3],
                   **{c: v for c, v in d.items() if c not in ("name", "seed", "arm", "rep")})
              for k, d in FINAL.items()]).to_csv(os.path.join(OUT, "runs_timed.csv"), index=False)
FAMT = []
for fam in sorted({FAM[n] for n in NAMES}):
    ins = [n for n in NAMES if FAM[n] == fam]
    FAMT.append(dict(family=fam, new=NEW[ins[0]], instances=" ".join(ins), in_S=sum(n in S for n in ins),
                     GM_R_V2N_V1=MAIN["fam_GM"].get(fam, np.nan)))
pd.DataFrame(FAMT).to_csv(os.path.join(OUT, "per_family.csv"), index=False)
pd.DataFrame([dict(inst=n, seed=s, result=x[0], reason=x[1]) for n, v in MAIN["D2_seed"].items()
              for s, x in zip(SEEDS3, v)]).to_csv(os.path.join(OUT, "d2_seed.csv"), index=False)
MECH.to_csv(os.path.join(OUT, "mechanism.csv"), index=False)
NUMR.to_csv(os.path.join(OUT, "numerics.csv"), index=False)
pd.DataFrame(DEPTH).to_csv(os.path.join(OUT, "activation_depth.csv"), index=False)
pd.DataFrame(FEAS).to_csv(os.path.join(OUT, "feasible.csv"), index=False)
pd.DataFrame(VSH).to_csv(os.path.join(OUT, "var_share.csv"), index=False)
IG = []
for n in NAMES:
    for j in sorted({k[3] for k in IGN if k[0] == n}):
        ign = {a: sum(ignored(n, s, a, j) for s in SEEDS3) for a in ARMS}
        if any(ign.values()):
            IG.append(dict(inst=n, var=j, ign_V1=ign["V1"], ign_V2=ign["V2"], ign_V2N=ign["V2N"],
                           V1_share_min=min(IGN.get((n, s, "V1", j), {}).get("share", 0.0) for s in SEEDS3),
                           new_with_V2N=j in new_ignored(n, SEEDS3)))
pd.DataFrame(IG, columns=["inst", "var", "ign_V1", "ign_V2", "ign_V2N", "V1_share_min", "new_with_V2N"]).to_csv(
    os.path.join(OUT, "ignored_vars.csv"), index=False)

# ------------------------------------------------------------------ report
say("F4-2 etapa 2: análisis prerregistrado (PREREG_F4-2.md §6-§9 y §8bis). Comparación principal V2-N/V1.")
say(f"instancias: {len(NAMES)} (E {len(E_NAMES)}, D2 {len(D2_NAMES)}); familias: {len(set(FAM.values()))}")
say("\n=== Controles")
say(f"  corridas cronometradas (líneas finales): {len(FINAL)}; faltantes (instancia, semilla, brazo): {len(missing)}"
    + (f" -> {missing[:10]}" if missing else ""))
say(f"  repeticiones de CRASH: {retries}; CRASH finales: "
    f"{sum(1 for r in RUN.values() if r['status'] == 'CRASH')}; load1 máximo antes de una corrida: "
    f"{max((r.get('load1', float('nan')) for r in RUN.values() if r['nreps']), default=float('nan')):.2f}")
say(f"  determinismo de las repeticiones (estado, celdas, uplo, loup iguales): "
    f"{'OK' if not det_bad else 'FALLA: ' + '; '.join(det_bad)}")
say(f"  banderas y límite de tiempo de cada línea: {'OK' if not problems else 'FALLA: ' + '; '.join(problems[:10])}")
say(f"  V-c (celdas cronometradas = con registro, corridas que terminan en ambas): {vc_n} comparadas, "
    f"{len(vc_bad)} distintas" + (f": {vc_bad}" if vc_bad else ""))
say(f"  corridas con registro faltantes: {len(log_missing)}; registros ilegibles: {len(mech_missing)}"
    + (f" -> {mech_missing[:5]}" if mech_missing else ""))
if len(MECH):
    v2 = MECH[MECH.arm == "V2N"]
    bad = v2[v2.act != v2.counter_act]
    say(f"  activaciones del registro dual = contador lsm_v2n_act (V2-N): {'OK' if bad.empty else 'FALLA ' + str(len(bad))}")

say("\n=== Por instancia (corridas cronometradas). R = GM de r_s sobre las semillas en que ambos resuelven (6.3)")
say(f"{'estrato':<10} {'instancia':<12} {'familia':<9} {'tipo':<9} {'resueltas V1/V2/V2N':<20} "
    f"{'R V2N/V1':>9} {'n':>2} {'T V2N/V1':>9} {'R V2/V1':>8} {'R V2N/V2':>9} {'en S':>5}")
for _, r in PI.iterrows():
    say(f"{r.stratum:<10} {r.inst:<12} {r.family:<9} {'nueva' if r.new_family else 'conocida':<9} "
        f"{r.V1_solved}/{r.V2_solved}/{r.V2N_solved:<16} {f(r['R_cells_V2N/V1']):>9} {r['nseeds_V2N/V1']:>2} "
        f"{f(r['R_time_V2N/V1']):>9} {f(r['R_cells_V2/V1']):>8} {f(r['R_cells_V2N/V2']):>9} {'sí' if r.in_S else 'no':>5}")

say("\n=== Por instancia y semilla (estado, celdas, tiempo [mediana de repeticiones], LB, UB, brecha g)")
for _, r in PS.iterrows():
    say(f"{r.stratum:<10} {r.inst:<12} s{r.seed} " + " | ".join(
        f"{a}: {r[f'{a}_status']:<9} {r[f'{a}_cells']:>9.0f} c {r[f'{a}_time']:8.3f} s"
        f"{'(x' + str(int(r[f'{a}_nreps'])) + ')' if r[f'{a}_nreps'] > 1 else ''} "
        f"LB {r[f'{a}_uplo']:.8g} UB {r[f'{a}_loup']:.8g} g {r[f'{a}_g']:.3g}" for a in ARMS)
        + (f"  [D2: {r.D2_V2N_vs_V1}, {r.D2_reason}]" if STRAT[r.inst] == "D2" else ""))


def report_crit(r, title):
    say(f"\n=== {title} (semillas {r['seeds']})")
    say(f"  S ({r['nS']}): {', '.join(r['S'])}")
    say(f"  P1 GM_cells(S) = {f(r['GM_cells'])}, IC 95 % [{f(r['CI'][0])}, {f(r['CI'][1])}], K = {r['K']} familias "
        f"(umbral: GM ≤ 0,95, extremo superior < 1,00, K ≥ 5): {'CUMPLE' if r['P1'] else 'NO CUMPLE'}")
    say(f"  P2 GM_time(S) = {f(r['GM_time'])} (≤ 1,00): {'CUMPLE' if r['P2'] else 'NO CUMPLE'}")
    say(f"  P3 (a) fallos nuevos en E: {len(r['new_failures'])} "
        + (str([(x['inst'], x['seed'], x['status'], f'cota ≥ {x["lower_bound"]:.3f}') for x in r['new_failures']])
           if r['new_failures'] else "")
        + f"; (b) R_i > 2,0: {r['P3b']}; (c) 1,5 < R_i ≤ 2,0: {r['P3c']}: {'CUMPLE' if r['P3'] else 'NO CUMPLE'}")
    say(f"     R_i con una sola semilla (marcadas): {r['R_single']}; victorias de V2-N en E (V1 no resuelve): "
        f"{r['E_wins_V2N']}")
    say(f"  P4 familias ganadas (GM < 0,95): {r['fam_won']}; perdidas (GM > 1,05): {r['fam_lost']}: "
        f"{'CUMPLE' if r['P4'] else 'NO CUMPLE'}")
    say(f"  P5 familias nuevas: GM {f(r['GM_new'])} sobre {len(r['S_new'])} instancias (≤ 1,00 con ≥ 4): "
        f"{'CUMPLE' if r['P5'] else 'NO CUMPLE'}")
    say(f"  P6 D2: semillas resueltas V1 {r['D2_solved']['V1']}, V2-N {r['D2_solved']['V2N']} "
        f"({'CUMPLE' if r['P6a'] else 'NO CUMPLE'}); por instancia victorias {r['D2_wins']}, derrotas {r['D2_losses']} "
        f"({'CUMPLE' if r['P6b'] else 'NO CUMPLE'}): {'CUMPLE' if r['P6'] else 'NO CUMPLE'}")
    for n, v in r["D2_inst"].items():
        say(f"     {n:<12} {v:<5} " + "; ".join(f"s{s}: {x[0]} ({x[1]})" for s, x in zip(r['seeds'], r['D2_seed'][n])))
    say(f"  Alarma Y: {r['alarm_Y'] or 'ninguna'}")
    say(f"  Alarma V: {r['alarm_V'] or 'ninguna'}")
    say(f"  Alarma N: {r['alarm_N'] or 'ninguna'}")
    say(f"  Alarma X: {r['alarm_X'] or 'ninguna'}")
    say(f"  VEREDICTO: {r['verdict']}")


report_crit(MAIN, "Criterios P1-P6, alarmas y veredicto oficial (§7)")

say("\n=== Separaciones (§8; GM de R_i V2-N/V1 sobre S)")
for lab, pred in [("E-diseño", lambda n: SUB[n] == "E-diseño"), ("E-adición", lambda n: SUB[n] == "E-adición"),
                  ("D2", lambda n: SUB[n] == "D2"), ("familias conocidas", lambda n: not NEW[n]),
                  ("familias nuevas", lambda n: NEW[n]), ("con contacto previo V1", lambda n: CONTACT[n] == "sí"),
                  ("sin contacto previo V1", lambda n: CONTACT[n] == "no")]:
    v = [lnR[n] for n in S if pred(n)]
    say(f"  {lab:<24} GM {f(gm_ln(v))} (n={len(v)})")
say("  por familia: " + ", ".join(f"{k} {f(v)}" for k, v in sorted(MAIN["fam_GM"].items())))
for A, B in [("V2", "V1"), ("V2N", "V2")]:
    SP = [n for n in NAMES if n not in XSET and all(solved(n, s, A) and solved(n, s, B) for s in SEEDS3)]
    say(f"  {A}/{B}: GM_cells {f(gm([R_inst(n, A, B, SEEDS3)['R'] for n in SP]))}, "
        f"GM_time {f(gm([R_inst(n, A, B, SEEDS3)['T'] for n in SP]))} sobre {len(SP)} instancias resueltas por ambos")

say("\n=== Análisis descriptivos (§8bis.1; NO modifican el veredicto oficial)")
say(f"  D-1 GM con igual peso por familia: {f(DESC['D1']['GM_family_weighted'])}, IC 95 % "
    f"[{f(DESC['D1']['CI'][0])}, {f(DESC['D1']['CI'][1])}], K = {DESC['D1']['K']}")
say(f"  D-2 P1 solo familias nuevas: GM {f(DESC['D2']['GM_new'])} (n={DESC['D2']['n']}), IC 95 % "
    f"[{f(DESC['D2']['CI'][0])}, {f(DESC['D2']['CI'][1])}], K = {DESC['D2']['K_new']}"
    + ("" if DESC['D2']['reliable_CI'] else " (K < 5: IC poco fiable)"))
say(f"  D-3 sin la familia {SF} ({DESC['D3']['n_family_in_S']} instancias en S): GM {f(DESC['D3']['GM_without'])}, "
    f"IC 95 % [{f(DESC['D3']['CI'][0])}, {f(DESC['D3']['CI'][1])}], K = {DESC['D3']['K']}; "
    f"cociente con la principal {f(DESC['D3']['ratio_to_main'])}; fracción de Σ ln R_i que aporta {SF}: "
    f"{f(DESC['D3']['share_sum_lnR'])}")
rank = sorted(lofo.items(), key=lambda kv: -abs(math.log(kv[1] / MAIN['GM_cells'])) if S else 0)
say("      dejar una familia fuera (GM sin esa familia), de mayor a menor efecto: "
    + ", ".join(f"{k} {f(v)}" for k, v in rank))

report_crit(SENS, "Sensibilidad: solo semillas 2 y 3 (§8)")
flips = [k for k in ("P1", "P2", "P3", "P4", "P5", "P6") if MAIN[k] != SENS[k]]
say(f"  umbrales que cambian de lado respecto de las 3 semillas: {flips or 'ninguno'}; veredicto con semillas 2-3: "
    f"{SENS['verdict']} (descriptivo)")

say(f"\n=== V2-N frente a V2 (§9, secundario): A = {A_SET}")
for n, v in R92.items():
    say(f"  {n:<12} R_i(V2-N/V2) {v['R']:.3f} (n={v['n']})")
say(f"  resultado: {sec9}")

say("\n=== Mecanismo (corridas con registro; fracciones de bisecciones; act = segunda pasada de V2-N, en V1/V2 pasiva)")
cols = ["bisections", "path1", "path8", "path4", "path3", "path2", "y_share", "act", "act_a", "act_b", "rescues",
        "rescues_y"]
for n in NAMES:
    for a in ARMS:
        g = MECH[(MECH.inst == n) & (MECH.arm == a)] if len(MECH) else MECH
        if len(g):
            say(f"  {n:<12} {a:<4} " + "  ".join(f"{c}=" + ",".join(f"{v:.3f}" if isinstance(v, float) else str(v)
                                                                       for v in g[c]) for c in cols))
say("\n=== Fracción de bisecciones de y por franja de profundidad (V2-N, sumando semillas)")
for n in NAMES:
    g = MECH[(MECH.inst == n) & (MECH.arm == "V2N")] if len(MECH) else MECH
    if len(g):
        parts = []
        for lo, hi in DEPTH_BANDS:
            k = f"{lo}-{hi if hi < 10 ** 9 else 'inf'}"
            m = g[f"n_d{k}"].sum()
            parts.append(f"{k}: {(g[f'y_share_d{k}'].fillna(0) * g[f'n_d{k}']).sum() / m:.2f}" if m else f"{k}: -")
        say(f"  {n:<12} global {yshare(n, SEEDS3):.3f}  " + "  ".join(parts))
say("\n=== Profundidad de las activaciones de V2-N")
for d in DEPTH:
    say(f"  {d['inst']:<12} s{d['seed']}: n={d['n']}, mediana {d['median']:.0f} (IQR {d['q1']:.0f}-{d['q3']:.0f}), "
        f"mín {d['min']:.0f}, máx {d['max']:.0f}; profundidad máxima del árbol {d['tree_max_depth']}")
if not DEPTH:
    say("  (ninguna activación)")
say("\n=== Variables originales ignoradas (elegibles en ≥ 50 % de las decisiones muestreadas, 0 bisecciones)")
for x in IG:
    say(f"  {x['inst']:<12} x{x['var']}: ignorada V1 {x['ign_V1']}/3, V2 {x['ign_V2']}/3, V2-N {x['ign_V2N']}/3; "
        f"participación mínima en V1 {x['V1_share_min']:.3f}; nueva con V2-N: {x['new_with_V2N']}")
if not IG:
    say("  ninguna")
say("\n=== Modelo de error numérico (como C1 de F4-0, todas las corridas con registro)")
if len(NUMR):
    say(f"  decisiones {int(NUMR.decisions.sum())}; pares (decisión, x) con lin_r=1: {int(NUMR.x_linr.sum())}, sobre ε: "
        f"{int(NUMR.x_linr_above.sum())}; máximo V2/ε de esas x: {NUMR.max_linr_ratio.max():.4g}")
    say(f"  filas muestreadas de x estructuralmente lineales: {int(NUMR.struct_rows.sum())}, sobre ε: "
        f"{int(NUMR.struct_above.sum())}; máximo V2/ε: {NUMR.max_struct_ratio.max():.4g}")
    say(f"  rescates de V2-N: {int(NUMR.rescues.sum())}; que eligen una x lineal: {int(NUMR.rescues_linear.sum())}")
    if len(rho_all):
        say(f"  ρ/(u·S)/(R+2), máximo por decisión: mediana {np.median(rho_all):.3g}, p99 {np.quantile(rho_all, .99):.3g}, "
            f"máximo {rho_all.max():.3g}; decisiones con ρ > (R+2)·u·S: {int((rho_all > 1).sum())} de {len(rho_all)} "
            f"({100 * (rho_all > 1).mean():.3f} %). El término R+2 es una ESTIMACIÓN, no una cota demostrada; "
            f"solo 2(m+4)·u·w·S está demostrado.")
say(f"\nVEREDICTO OFICIAL F4-2 (§7): {MAIN['verdict']}")
say("criterios: " + ", ".join(f"{k}={'sí' if MAIN[k] else 'no'}" for k in ("P1", "P2", "P3", "P4", "P5", "P6"))
    + f"; alarmas Y={len(MAIN['alarm_Y'])} V={len(MAIN['alarm_V'])} N={len(MAIN['alarm_N'])} X={len(MAIN['alarm_X'])}; "
    f"|S|={MAIN['nS']}, |D2|={len(D2_NAMES)}")
complete = not missing and not problems
if not complete:
    say("ATENCIÓN: datos incompletos o con problemas; el veredicto no es válido hasta resolverlo.")


def js(o):
    if isinstance(o, dict):
        return {str(k): js(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [js(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if o != o else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


json.dump(js(dict(main=MAIN, sensitivity_seeds_2_3=SENS, descriptive=DESC, section9=dict(A=A_SET, result=sec9),
                  complete=complete, missing=missing, problems=problems, determinism=det_bad, vc_bad=vc_bad)),
          open(os.path.join(OUT, "criteria.json"), "w"), indent=1, ensure_ascii=False)
open(os.path.join(OUT, "summary.txt"), "w").write("\n".join(lines) + "\n")
