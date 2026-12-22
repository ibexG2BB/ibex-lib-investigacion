#!/usr/bin/env python3
"""F5-2 analysis, exactly as registered (F5-2_REGISTRO.md §6, which fixes F5-2_DISENO.md v2 §3-§5 and §10).

usage (from experiments/lsmear_f5/):  python3 -I f52/f52_analyze.py <out_dir> [config.json]
Without config.json the F5-2 files are used (results/f52/...). A config (paths relative to experiments/lsmear_f5/)
overrides any of: composition, timed, logged, data, seeds, timeout, f42 (null: no accumulated analysis),
alarm_attribution, title. The tests (f52_analyze_tests.py) use it to run the same code on F4-2 data and on
synthetic data.

Main analysis: set «principal» (F52_E). Secondary: «ampliado» (F52_E + F53_E). Both are always reported.
Outputs in out_dir: summary.txt, criteria.json, per_seed.csv, per_instance.csv, per_family.csv, hard.csv,
runs_timed.csv, mechanism.csv (if logs exist).
"""
import csv
import gzip
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
F5 = os.path.dirname(HERE)
os.chdir(F5)
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
CFG = dict(composition="results/f52/composition.csv",
           timed=["results/f52/timed_R.tsv", "results/f52/timed_D.tsv"],
           logged={"V1": ["results/f52/logged_v1.tsv"], "V2": ["results/f52/logged_v2.tsv"]},
           data={"V1": "data/f52/v1", "V2": "data/f52/v2"},
           seeds=[2, 3, 4], timeout=300,
           f42=dict(timed="../lsmear_f4/results/f42b_timed_E.tsv",
                    list="../lsmear_f4/f42_design/frozen/instances_E_final.txt", seeds=[1, 2, 3]),
           alarm_attribution="f52/alarm_attribution.json",
           title="F5-2: V2 frente a V1 (estudio de estimación y robustez)")
if len(sys.argv) > 2:
    CFG.update(json.load(open(sys.argv[2])))
SEEDS = [int(s) for s in CFG["seeds"]]
T = float(CFG["timeout"])
LN2 = math.log(2.0)
NI, SUP = math.log(1.10), 0.0
B_BOOT, RNG_SEED = 10000, 2026
ARMS = ("V1", "V2")
OUTL = []


def say(s=""):
    OUTL.append(s)


def num(d, k):
    try:
        return float(d.get(k))
    except (TypeError, ValueError):
        return float("nan")


def fmt(x, k=3):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{k}f}"


def pct(x):
    return "—" if x is None or not math.isfinite(x) else f"{(x - 1) * 100:+.1f} %"


# ------------------------------------------------------------------ Student t (no scipy; as f52_power_final.py)
def t_cdf(x, df, n=20001):
    if x <= 0:
        return 0.5
    g = np.linspace(0, x, n)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    f = c * (1 + g * g / df) ** (-(df + 1) / 2)
    h = x / (n - 1)
    return 0.5 + h / 3 * (f[0] + f[-1] + 4 * f[1:-1:2].sum() + 2 * f[2:-1:2].sum())


def t975(df):
    lo, hi = 0.0, 60.0
    for _ in range(80):
        mid = (lo + hi) / 2
        (lo, hi) = (mid, hi) if t_cdf(mid, df) < 0.975 else (lo, mid)
    return (lo + hi) / 2


assert abs(t975(2) - 4.303) < 2e-3 and abs(t975(10) - 2.228) < 2e-3 and abs(t975(13) - 2.160) < 2e-3


def binom_two_sided(k, n):
    """exact two-sided sign test p-value, P(X <= min) * 2 capped at 1."""
    if n == 0:
        return float("nan")
    m = min(k, n - k)
    p = sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n
    return min(1.0, 2 * p)


def spearman(x, y):
    """Spearman rho (average ranks) and a two-sided permutation p-value (10 000 permutations, fixed seed)."""
    x, y = pd.Series(x).rank().values, pd.Series(y).rank().values
    if len(x) < 3:
        return float("nan"), float("nan")
    r = float(np.corrcoef(x, y)[0, 1])
    rng = np.random.default_rng(RNG_SEED)
    perm = np.array([np.corrcoef(x, rng.permutation(y))[0, 1] for _ in range(10000)])
    return r, float((np.abs(perm) >= abs(r) - 1e-12).mean())


def mann_whitney_greater(a, b):
    """P(A > B) one-sided, by 10 000 random relabellings (fixed seed); returns (AUC, p)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) == 0 or len(b) == 0:
        return float("nan"), float("nan")

    def auc(u, v):
        return float(np.mean([(1.0 if p > q else 0.5 if p == q else 0.0) for p in u for q in v]))
    obs = auc(a, b)
    allv = np.concatenate([a, b])
    rng = np.random.default_rng(RNG_SEED)
    cnt = 0
    for _ in range(10000):
        p = rng.permutation(allv)
        cnt += auc(p[:len(a)], p[len(a):]) >= obs - 1e-12
    return obs, cnt / 10000


# ------------------------------------------------------------------ composition
COMP = {r["inst"]: r for r in csv.DictReader(open(CFG["composition"]))}
NAMES = sorted(COMP)
BYPATH = {r["path"]: n for n, r in COMP.items()}
SETS = {"principal": [n for n in NAMES if COMP[n]["set"] == "principal"], "ampliado": list(NAMES)}
problems = []


def parse_lines(path):
    rows = []
    if not os.path.exists(path):
        return rows
    for line in open(path):
        if line.startswith("RESULT"):
            d = dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)
            d["name"] = BYPATH.get(d["file"], os.path.basename(d["file"])[:-4])
            rows.append(d)
    return rows


ARMFLAG = {"V1": "0", "V2": "1"}


def check_line(d, arm, timeout):
    if d["status"] == "CRASH":
        return
    if d.get("v2") != ARMFLAG[arm] or d.get("v2n", "0") != "0":
        problems.append(f"{d['name']} s{d['seed']} {arm}: indicadores v2={d.get('v2')} v2n={d.get('v2n')}")
    if float(d["timeout"]) != timeout:
        problems.append(f"{d['name']} s{d['seed']} {arm}: límite {d['timeout']}")


# ------------------------------------------------------------------ timed runs
FINAL, ALLT = {}, []
for p in CFG["timed"]:
    for d in parse_lines(p):
        if d["name"] not in COMP or d.get("arm") not in ARMS:
            if d["name"] not in COMP:
                problems.append(f"línea cronometrada de una instancia fuera de E: {d['name']}")
            continue
        ALLT.append(d)
        check_line(d, d["arm"], T)
        FINAL[(d["name"], int(float(d["seed"])), d["arm"], int(d.get("rep", 1)))] = d   # retry (later line) wins
RUN, det_bad, missing = {}, [], []
for n in NAMES:
    for s in SEEDS:
        for a in ARMS:
            reps = sorted(k[3] for k in FINAL if k[:3] == (n, s, a))
            if not reps:
                missing.append(f"{n} s{s} {a}")
                RUN[(n, s, a)] = dict(status="MISSING", cells=float("nan"), time=float("nan"), uplo=float("nan"),
                                      loup=float("nan"), nreps=0, times=[], load1=float("nan"), wait=0.0)
                continue
            ds = [FINAL[(n, s, a, r)] for r in reps]
            d0 = ds[0]
            sig = {(d["status"], d.get("nb_cells"), d.get("uplo"), d.get("loup")) for d in ds}
            if len(sig) > 1 and all(d["status"] == "SUCCESS" for d in ds):
                det_bad.append(f"{n} s{s} {a}: las repeticiones difieren {sorted(sig)}")
            RUN[(n, s, a)] = dict(status=d0["status"], cells=num(d0, "nb_cells"),
                                  time=float(np.median([num(d, "time") for d in ds])),
                                  uplo=num(d0, "uplo"), loup=num(d0, "loup"), nreps=len(ds),
                                  times=[num(d, "time") for d in ds],
                                  load1=max(num(d, "load1") for d in ds),
                                  wait=max(num(d, "wait") if "wait" in d else 0.0 for d in ds),
                                  lp=num(d0, "lsm_lp_used"), vtb=num(d0, "lsm_vtb"))
retries = sum(1 for d in ALLT if d.get("retry") == "1")


def st(n, s, a):
    return RUN[(n, s, a)]["status"]


def solved(n, s, a):
    return st(n, s, a) == "SUCCESS"


# ------------------------------------------------------------------ logged runs and the cells control
LG = {}
for a in ARMS:
    for p in CFG.get("logged", {}).get(a, []):
        for d in parse_lines(p):
            if d["name"] in COMP:
                check_line(d, a, T)
                LG[(d["name"], int(float(d["seed"])), a)] = d       # CRASH retry: the later line wins
ctl_n, ctl_bad = 0, []
for k, d in LG.items():
    r = RUN.get(k)
    if r and r["status"] == "SUCCESS" and d["status"] == "SUCCESS":
        ctl_n += 1
        if r["cells"] != num(d, "nb_cells"):
            ctl_bad.append(f"{k[0]} s{k[1]} {k[2]}: cronometrada {r['cells']:.0f} / con registro {d['nb_cells']}")


# ------------------------------------------------------------------ alarm X (DISENO §4.2): every pair of runs
def alarm_x(n):
    runs = [(d, "cronometrada") for k, d in FINAL.items() if k[0] == n] + [(d, "registro") for k, d in LG.items()
                                                                            if k[0] == n]
    msg, seeds = [], set()
    feas = [(d, kind) for d, kind in runs if math.isfinite(num(d, "loup"))]
    if feas:                                          # some run found a feasible point (SUCCESS or TIME_OUT)
        for d, kind in runs:
            if d["status"] in ("INFEASIBLE", "UNBOUNDED_OBJ"):
                f0, k0 = feas[0]
                msg.append(f"{d.get('arm', '?')} s{d['seed']} ({kind}) {d['status']} donde otra corrida encontró un "
                           f"punto factible ({f0.get('arm', '?')} s{f0['seed']} {k0}, loup {num(f0, 'loup'):.12g})")
                seeds.add(int(float(d["seed"])))
    fin = [(d, kind) for d, kind in runs if math.isfinite(num(d, "uplo")) and math.isfinite(num(d, "loup"))]
    if fin:
        du, ku = max(fin, key=lambda x: num(x[0], "uplo"))
        dl, kl = min(fin, key=lambda x: num(x[0], "loup"))
        if num(du, "uplo") > num(dl, "loup"):
            msg.append(f"intervalos disjuntos: uplo {num(du, 'uplo'):.12g} ({du.get('arm')} s{du['seed']} {ku}) > "
                       f"loup {num(dl, 'loup'):.12g} ({dl.get('arm')} s{dl['seed']} {kl}); "
                       f"exceso {num(du, 'uplo') - num(dl, 'loup'):.3g}")
            seeds |= {int(float(du["seed"])), int(float(dl["seed"]))}
    return msg, seeds


XMSG, XSEEDS = {}, {}
for n in NAMES:
    XMSG[n], XSEEDS[n] = alarm_x(n)
XSET = {n for n in NAMES if XMSG[n]}
ATTR = {}
if CFG.get("alarm_attribution") and os.path.exists(CFG["alarm_attribution"]):
    ATTR = json.load(open(CFG["alarm_attribution"]))       # {inst: "V2" | "V1" | "común" | "no establecida"}
for n in XSET:
    ATTR.setdefault(n, "no establecida")


# ------------------------------------------------------------------ per-seed values in R (DISENO §3.2)
def seed_value(n, s, mode="main"):
    """-> (value or None, type, new_failure: bool). mode: main, S1, S2, S7."""
    if s in XSEEDS[n] and COMP[n]["stratum"] == "R":
        return ((LN2, "penalización (alarma X)", True) if mode in ("main", "S7") else (None, "alarma X", True))
    a1, a2 = RUN[(n, s, "V1")], RUN[(n, s, "V2")]
    s1, s2 = a1["status"], a2["status"]
    if "MISSING" in (s1, s2):
        return None, "falta", False
    if s1 == "SUCCESS" and s2 == "SUCCESS":
        return math.log(a2["cells"] / a1["cells"]), "observado", False
    if s1 == "SUCCESS":                                        # V2 does not solve: new failure
        if mode == "S1":
            return None, "fallo nuevo (excluido en S1)", True
        if s2 == "TIME_OUT" and math.isfinite(a2["cells"]):
            v = math.log(a2["cells"] / a1["cells"])
            if mode == "S2":
                return v, "cota inferior observada", True
            return (v, "cota inferior observada", True) if v > LN2 else (LN2, "penalización (piso log 2)", True)
        if mode == "S2":
            return None, f"V2 {s2}: sin cota observada", True
        return LN2, f"penalización (V2 {s2})", True
    if s1 == "CRASH":
        return None, "V1 CRASH (sin valor)", False
    if s2 == "SUCCESS":
        if s1 == "TIME_OUT" and math.isfinite(a1["cells"]):
            return (None, "solución nueva (excluida en S1)", False) if mode == "S1" else \
                (math.log(a2["cells"] / a1["cells"]), "cota superior observada", False)
        return None, f"V1 {s1}", False
    # neither solves: double censoring (§3.4)
    if mode == "S7":
        return 0.0, "censura doble como empate (S7)", False
    return None, "censura doble (regla ordinal)", False


def par2_value(n, s, observed=False):
    """C3 (PAR2) or S8 (observed bounds) log time ratio for one seed of R."""
    a1, a2 = RUN[(n, s, "V1")], RUN[(n, s, "V2")]
    if "MISSING" in (a1["status"], a2["status"]) or a1["status"] == "CRASH":
        return None                         # V1 CRASH: no value, as in the cells metric (DISENO §3.2)
    ok1, ok2 = a1["status"] == "SUCCESS", a2["status"] == "SUCCESS"
    if observed:
        t1 = a1["time"] if ok1 else T
        t2 = a2["time"] if ok2 else T
    else:
        t1 = a1["time"] if ok1 else 2 * T
        t2 = a2["time"] if ok2 else 2 * T
    if not (t1 > 0 and t2 > 0):
        return None
    return math.log(t2 / t1)


def aggregate(names, famcol, valfun):
    """instance = mean of seed values; family = mean of instance values; rho = exp(mean of families); t CI."""
    inst = {}
    for n in names:
        vals = [v for v in (valfun(n, s) for s in SEEDS) if v is not None]
        if vals:
            inst[n] = float(np.mean(vals))
    fam = {}
    for n, v in inst.items():
        fam.setdefault(COMP[n][famcol], []).append(v)
    fm = {f: float(np.mean(v)) for f, v in fam.items()}
    K_all = len({COMP[n][famcol] for n in names})
    return ci_from_families(fm, K_all, inst)


def ci_from_families(fm, K_all, inst=None):
    vals = np.array(list(fm.values()))
    K = len(vals)
    res = dict(K=K_all, K_ef=K, fam=fm, inst=inst or {})
    if K == 0:
        res.update(rho=float("nan"), L=float("nan"), U=float("nan"), sd=float("nan"))
        return res
    m = float(vals.mean())
    res["rho"] = math.exp(m)
    if K >= 2:
        sd = float(vals.std(ddof=1))
        h = t975(K - 1) * sd / math.sqrt(K)
        res.update(L=math.exp(m - h), U=math.exp(m + h), sd=sd, half=h)
    else:
        res.update(L=float("nan"), U=float("nan"), sd=float("nan"), half=float("nan"))
    return res


def boot_instances(inst, famcol):
    """S3: unit = instance, family-cluster bootstrap (10 000, seed 2026, families in alphabetical order), as F4-2."""
    groups = {}
    for n, v in inst.items():
        groups.setdefault(COMP[n][famcol], []).append(v)
    fams = sorted(groups)
    K = len(fams)
    if K == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(RNG_SEED)
    idx = rng.integers(0, K, size=(B_BOOT, K))
    sums = np.array([sum(groups[g]) for g in fams])
    cnts = np.array([len(groups[g]) for g in fams])
    vals = np.exp(sums[idx].sum(axis=1) / cnts[idx].sum(axis=1))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(math.exp(sums.sum() / cnts.sum())), float(lo), float(hi)


# ------------------------------------------------------------------ ordinal rule (DISENO §5) for D and R double censoring
def ordinal(n, s):
    if s in XSEEDS[n]:
        return "loss", "alarma X (cuenta como fallo de V2)"
    a, b = RUN[(n, s, "V2")], RUN[(n, s, "V1")]
    sa, sb = a["status"] == "SUCCESS", b["status"] == "SUCCESS"
    if "MISSING" in (a["status"], b["status"]):
        return "tie", "falta"
    if sa and not sb:
        return "win", "solo resuelve V2"
    if sb and not sa:
        return "loss", "solo resuelve V1"
    if sa and sb:
        r = a["cells"] / b["cells"]
        return ("win" if r < 0.95 else "loss" if r > 1.05 else "tie"), f"ambos resuelven, r = {r:.3f}"
    la = a["loup"] if math.isfinite(a["loup"]) else math.inf
    lb = b["loup"] if math.isfinite(b["loup"]) else math.inf
    fa, fb = math.isfinite(la), math.isfinite(lb)
    if fa and not fb:
        return "win", "solo V2 tiene factible"
    if fb and not fa:
        return "loss", "solo V1 tiene factible"
    ua = a["uplo"] if math.isfinite(a["uplo"]) else -math.inf
    ub = b["uplo"] if math.isfinite(b["uplo"]) else -math.inf
    if fa and fb:
        ga, gb = (la - ua) / max(1.0, abs(la)), (lb - ub) / max(1.0, abs(lb))
        if ga < gb - max(0.01 * gb, 1e-9):
            return "win", f"brecha {ga:.4g} < {gb:.4g}"
        if gb < ga - max(0.01 * ga, 1e-9):
            return "loss", f"brecha {ga:.4g} > {gb:.4g}"
        return "tie", f"brecha {ga:.4g} ~ {gb:.4g}"
    if not (math.isfinite(ua) and math.isfinite(ub)):
        if math.isfinite(ua) != math.isfinite(ub):
            return ("win", "LB") if math.isfinite(ua) else ("loss", "LB")
        return "tie", "sin LB"
    tol = max(1e-6 * max(1.0, abs(ub)), 1e-9)
    if ua > ub + tol:
        return "win", f"LB {ua:.10g} > {ub:.10g}"
    if ua < ub - tol:
        return "loss", f"LB {ua:.10g} < {ub:.10g}"
    return "tie", f"LB {ua:.10g} ~ {ub:.10g}"


def inst_outcome(res):
    """3 seeds: F4-2 §9 rule (win if >= 2 wins, loss if >= 2 losses). Fewer seeds (R with double censoring in only
    some seeds): majority of the compared seeds (F5-2_REGISTRO.md §6.5)."""
    w, l = res.count("win"), res.count("loss")
    if len(res) >= 3:
        return "win" if w >= 2 else "loss" if l >= 2 else "tie"
    return "win" if w > l else "loss" if l > w else "tie"


def hard_set(names):
    """C5: D instances (all seeds) and R seeds with double censoring."""
    out = {}
    for n in names:
        if COMP[n]["stratum"] == "D":
            ss = list(SEEDS)
        else:
            ss = [s for s in SEEDS if seed_value(n, s)[1].startswith("censura doble")]
        if ss:
            out[n] = ss
    return out


def c5(names):
    H = hard_set(names)
    solved1 = sum(solved(n, s, "V1") for n in names if COMP[n]["stratum"] == "D" for s in SEEDS)
    solved2 = sum(solved(n, s, "V2") for n in names if COMP[n]["stratum"] == "D" for s in SEEDS)
    outs, rows = {}, []
    for n, ss in H.items():
        res = []
        for s in ss:
            o, why = ordinal(n, s)
            res.append(o)
            rows.append(dict(inst=n, stratum=COMP[n]["stratum"], family=COMP[n]["family"], seed=s, outcome=o, why=why))
        outs[n] = inst_outcome(res)
    w = sum(o == "win" for o in outs.values())
    l = sum(o == "loss" for o in outs.values())
    fam = {}
    for n, o in outs.items():
        fam.setdefault(COMP[n]["family"], []).append({"win": 1, "loss": -1, "tie": 0}[o])
    fs = [np.sign(sum(v)) for v in fam.values()]
    fw, fl = sum(x > 0 for x in fs), sum(x < 0 for x in fs)
    ok = solved2 >= solved1 and l <= w
    return dict(ok=ok, solved1=solved1, solved2=solved2, wins=w, losses=l, ties=len(outs) - w - l,
                outcomes=outs, rows=rows, fam_w=fw, fam_l=fl, sign_p=binom_two_sided(fw, fw + fl))


# ------------------------------------------------------------------ one complete analysis of a set
def verdict_row(L, U):
    if not (math.isfinite(L) and math.isfinite(U)):
        return "SIN IC"
    if U < 1.00:
        return "SUPERIOR"
    if L < 1.00 and U < 1.10:
        return "NO INFERIOR, sin diferencia significativa"
    if L >= 1.00 and U < 1.10:
        return "NO INFERIOR, con una pérdida pequeña significativa"
    if L < 1.00 and U >= 1.10:
        return "INCONCLUSO"
    if L < 1.10:
        return "INFERIOR (pérdida significativa; no demostrado que supere el margen)"
    return "INFERIOR, más allá del margen (demostrado)"


def analyze_set(names, famcol="family"):
    R = [n for n in names if COMP[n]["stratum"] == "R"]
    main = aggregate(R, famcol, lambda n, s: seed_value(n, s, "main")[0])
    time3 = aggregate(R, famcol, lambda n, s: par2_value(n, s))
    newfail = [(n, s, seed_value(n, s)[1]) for n in R for s in SEEDS if seed_value(n, s)[2]]
    Ri = {n: math.exp(v) for n, v in main["inst"].items()}
    c4 = dict(new_failures=newfail, n_gt2=sorted(n for n, r in Ri.items() if r > 2),
              n_gt15=sorted(n for n, r in Ri.items() if r > 1.5))
    c4["ok"] = not c4["new_failures"] and not c4["n_gt2"] and len(c4["n_gt15"]) <= 1
    c5r = c5(names)
    c3ok = math.isfinite(time3["U"]) and time3["U"] < 1.10
    row = verdict_row(main["L"], main["U"])
    verdict = row
    fails = [c for c, ok in (("C3", c3ok), ("C4", c4["ok"]), ("C5", c5r["ok"])) if not ok]
    if row.startswith(("SUPERIOR", "NO INFERIOR")) and fails:
        verdict = f"NO SE ACEPTA ({row} en celdas, pero falla {', '.join(fails)})"
    elif row == "INCONCLUSO" and fails:
        verdict = f"INCONCLUSO (y falla {', '.join(fails)})"
    xs = sorted(n for n in names if n in XSET)
    s9 = None
    if xs:
        s9 = aggregate([n for n in R if n not in XSET], famcol, lambda n, s: seed_value(n, s, "main")[0])
        attrs = {ATTR[n] for n in xs}
        if "V2" in attrs:
            verdict = "NO SE ACEPTA (error de corrección de V2: alarma X atribuida a V2)"
        elif "no establecida" in attrs and not verdict.startswith(("INCONCLUSO", "INFERIOR", "NO SE ACEPTA")):
            verdict = "INCONCLUSO (alarma X sin causa establecida)"
        elif "no establecida" not in attrs and verdict_row(s9["L"], s9["U"]) != row:
            verdict = ("INCONCLUSO (la fila de la matriz cambia sin las instancias con alarma X, S9"
                       + (f"; además falla {', '.join(fails)}" if fails else "") + ")")
    return dict(R=R, main=main, time=time3, c4=c4, c5=c5r, c3ok=c3ok, row=row, verdict=verdict, alarms=xs, s9=s9)


def sensitivities(names):
    R = [n for n in names if COMP[n]["stratum"] == "R"]
    out = {}
    f = lambda mode: (lambda n, s: seed_value(n, s, mode)[0])  # noqa: E731
    out["S1 solo semillas resueltas por ambos"] = aggregate(R, "family", f("S1"))
    out["S2 sin el piso de log 2"] = aggregate(R, "family", f("S2"))
    main = aggregate(R, "family", f("main"))
    gm_i, lo, hi = boot_instances(main["inst"], "family")
    out["S3 unidad instancia, bootstrap por familias"] = dict(rho=gm_i, L=lo, U=hi, K=main["K"], K_ef=main["K_ef"],
                                                            boot=True)
    out["S4 hs unidas"] = aggregate(R, "family_s4", f("main"))
    out["S5 sin familias con contacto (ex8_5, himmel, dualc)"] = aggregate(
        [n for n in R if COMP[n]["s5_contact_family"] != "1"], "family", f("main"))
    for src in sorted({COMP[n]["source"] for n in R}):
        out[f"S6 fuente {src}"] = aggregate([n for n in R if COMP[n]["source"] == src], "family", f("main"))
    out["S7 censura doble como empate"] = aggregate(R, "family", f("S7"))
    out["S8 tiempo con cotas observadas (en vez de PAR2)"] = aggregate(R, "family", lambda n, s: par2_value(n, s, True))
    out["S9 sin instancias con alarma X"] = aggregate([n for n in R if n not in XSET], "family", f("main"))
    out["S10 sin fusionar process y hs114 (K de F5-2 v2)"] = aggregate(R, "family_nomerge", f("main"))
    out["S11 agrupada por primer token (S2 de F5-3a)"] = aggregate(R, "family_s2", f("main"))
    return out


# ------------------------------------------------------------------ run everything
RES = {k: analyze_set(v) for k, v in SETS.items() if v}
SENS = {k: sensitivities(v) for k, v in SETS.items() if v}

# per-seed table
PS = []
for n in NAMES:
    for s in SEEDS:
        a1, a2 = RUN[(n, s, "V1")], RUN[(n, s, "V2")]
        v, typ, nf = seed_value(n, s) if COMP[n]["stratum"] == "R" else (None, "estrato D (regla ordinal)", False)
        o = ordinal(n, s)
        PS.append(dict(inst=n, set=COMP[n]["set"], stratum=COMP[n]["stratum"], family=COMP[n]["family"],
                       source=COMP[n]["source"], seed=s, st_V1=a1["status"], st_V2=a2["status"],
                       cells_V1=a1["cells"], cells_V2=a2["cells"], time_V1=a1["time"], time_V2=a2["time"],
                       reps_V1=a1["nreps"], reps_V2=a2["nreps"], uplo_V1=a1["uplo"], loup_V1=a1["loup"],
                       uplo_V2=a2["uplo"], loup_V2=a2["loup"], r_s=v, r_type=typ, new_failure=int(nf),
                       par2=par2_value(n, s), ordinal=o[0], ordinal_why=o[1], alarm_x=int(s in XSEEDS[n])))
PS = pd.DataFrame(PS)
PS.to_csv(os.path.join(OUT, "per_seed.csv"), index=False)

# ------------------------------------------------------------------ time descriptives
def time_desc(names):
    rows = PS[PS.inst.isin(names)]
    both = rows[(rows.st_V1 == "SUCCESS") & (rows.st_V2 == "SUCCESS")]
    ratio_both = float(np.exp(np.mean(np.log(both.time_V2 / both.time_V1)))) if len(both) else float("nan")
    d = dict(n_both=len(both), ratio_both=ratio_both)
    for a in ARMS:
        t = rows[f"time_{a}"].where(rows[f"st_{a}"] == "SUCCESS", 2 * T)
        for st_ in ("R", "D"):
            tt = t[rows.stratum == st_]
            d[f"sgm_{a}_{st_}"] = float(np.exp(np.mean(np.log(tt + 1))) - 1) if len(tt) else float("nan")
        tt = t
        d[f"sgm_{a}_all"] = float(np.exp(np.mean(np.log(tt + 1))) - 1) if len(tt) else float("nan")
        ok = rows[(rows[f"st_{a}"] == "SUCCESS") & (rows[f"cells_{a}"] > 0)]
        d[f"tpc_{a}"] = float(np.exp(np.mean(np.log(ok[f"time_{a}"] / ok[f"cells_{a}"])))) if len(ok) else float("nan")
        d[f"censored_{a}"] = int((rows[f"st_{a}"] != "SUCCESS").sum())
        d[f"solved_{a}_R"] = int(((rows[f"st_{a}"] == "SUCCESS") & (rows.stratum == "R")).sum())
        d[f"solved_{a}_D"] = int(((rows[f"st_{a}"] == "SUCCESS") & (rows.stratum == "D")).sum())
    d["new_failures"] = int(((rows.st_V1 == "SUCCESS") & (rows.st_V2 != "SUCCESS")).sum())
    d["new_solutions"] = int(((rows.st_V2 == "SUCCESS") & (rows.st_V1 != "SUCCESS")).sum())
    return d


TD = {k: time_desc(v) for k, v in SETS.items() if v}

# ------------------------------------------------------------------ mechanism (secondary; logged runs)
MECH = []


def rd(path, **kw):
    try:
        return pd.read_csv(path, **kw)
    except (FileNotFoundError, pd.errors.EmptyDataError, EOFError, OSError):
        return None


U53 = 2.0 ** -53
for n in NAMES:
    for s in SEEDS:
        for a in ARMS:
            if (n, s, a) not in LG:
                continue
            base, nm = CFG["data"][a], f"{n}__s{s}"
            e1 = rd(f"{base}/e1/{nm}.csv.gz", usecols=["row", "var", "path"])
            dec = rd(f"{base}/dual/{nm}.dec.csv.gz", usecols=["bis", "rc_ok", "v1_win", "v2_win"])
            row = dict(inst=n, set=COMP[n]["set"], stratum=COMP[n]["stratum"], seed=s, arm=a,
                       status_log=LG[(n, s, a)]["status"])
            if e1 is not None and len(e1):
                row["bisections"] = len(e1)
                row["share_lp"] = float(e1.path.isin([1, 8]).mean())
                row["share_ssr_nolvar"] = float((e1.path == 4).mean())
                row["share_ssr"] = float(e1.path.isin([2, 3, 4]).mean())
            if dec is not None and len(dec):
                dd = dec[dec.rc_ok == 1]
                row["dec_rc_ok"] = len(dd)
                row["disagree"] = int((dd.v1_win != dd.v2_win).sum())
            # alarm L: structurally linear x (all Jacobian rows degenerate at the root) with V2 score > 1e-10
            slin = set()
            try:
                with gzip.open(f"{base}/dual/{nm}.raw.jsonl.gz", "rt") as fh:
                    raw = json.loads(fh.readline())
                g = raw["goal_var"]
                for j in range(raw["n"]):
                    if j != g and all(hi_ - lo_ <= 8 * U53 * max(abs(lo_), abs(hi_))
                                      for lo_, hi_ in ((rl[j], rh[j]) for rl, rh in zip(raw["J_lb"], raw["J_ub"]))):
                        slin.add(j)
            except (FileNotFoundError, ValueError, KeyError, EOFError, OSError):
                pass
            row["struct_lin"] = len(slin)
            if a == "V2" and slin:
                vv = rd(f"{base}/dual/{nm}.v2nvar.csv.gz", usecols=["j", "elig", "V2"])
                if vv is not None:
                    q = vv[(vv.elig == 1) & vv.j.isin(slin)]
                    row["lin_rows"] = len(q)
                    row["lin_above_1e-10"] = int((pd.to_numeric(q.V2, errors="coerce") > 1e-10).sum())
            MECH.append(row)
MECH = pd.DataFrame(MECH)
if len(MECH):
    MECH.to_csv(os.path.join(OUT, "mechanism.csv"), index=False)


def mech_tests(names, Ri):
    if not len(MECH):
        return None
    g = MECH[MECH.inst.isin(names)]
    out = {}
    v1 = g[g.arm == "V1"].groupby("inst")[["disagree", "dec_rc_ok"]].sum() if "disagree" in g else None
    if v1 is not None and len(v1):
        dis = (v1.disagree / v1.dec_rc_ok).dropna()
        common = [n for n in dis.index if n in Ri]
        out["H-m1"] = (len(common),) + spearman([dis[n] for n in common], [math.log(Ri[n]) for n in common])
    v2 = g[g.arm == "V2"].groupby("inst").share_ssr_nolvar.mean() if "share_ssr_nolvar" in g else None
    if v2 is not None and len(v2):
        hi = [v2[n] for n in v2.index if n in Ri and Ri[n] > 1.05]
        lo = [v2[n] for n in v2.index if n in Ri and Ri[n] <= 1.05]
        out["H-m2"] = (len(hi), len(lo), float(np.mean(hi)) if hi else float("nan"),
                       float(np.mean(lo)) if lo else float("nan")) + mann_whitney_greater(hi, lo)
    if "share_ssr" in g:
        sh = g.groupby(["inst", "arm"]).share_ssr.mean().unstack()
        F = []
        for n in sh.index:
            if "V1" in sh and "V2" in sh and math.isfinite(sh.loc[n, "V2"] - sh.loc[n, "V1"]):
                up = sh.loc[n, "V2"] - sh.loc[n, "V1"]
                bad = (n in Ri and Ri[n] > 1.05) or (COMP[n]["stratum"] == "D" and
                                                      RES["ampliado"]["c5"]["outcomes"].get(n) == "loss")
                if up >= 0.10 and bad:
                    F.append(f"{n} (cuota SSR {sh.loc[n, 'V1']:.2f} -> {sh.loc[n, 'V2']:.2f})")
        out["F"] = F
    if "lin_above_1e-10" in g:
        q = g[(g.arm == "V2") & (g["lin_above_1e-10"] > 0)]
        out["L"] = [f"{r.inst} s{r.seed}: {int(r['lin_above_1e-10'])} de {int(r.lin_rows)}" for _, r in q.iterrows()]
    return out


# ------------------------------------------------------------------ accumulated F4-2 E + F5-2 (secondary, DISENO §10)
ACC = {}
F42_MAP = {"principal": {"dualc1": "dualc", "alkyl": "hs114"},           # F5-2_REGISTRO.md §6.9
           "S4": {"dualc1": "dualc", "alkyl": "hs", "hs071": "hs"}}
if CFG.get("f42"):
    sys.path.insert(0, os.path.join(F5, "../lsmear_f4/f42_design"))
    import f42_lib as L42  # noqa: E402
    L42.inventory("../../benchs/optim")
    f42names = [l.strip() for l in open(CFG["f42"]["list"]) if l.strip() and not l.startswith("#")]
    f42seeds = CFG["f42"]["seeds"]
    R42 = {}
    for line in open(CFG["f42"]["timed"]):
        if not line.startswith("RESULT"):
            continue
        d = dict(kv.split("=", 1) for kv in line.rstrip("\n").split("\t")[1:] if "=" in kv)
        if d.get("rep") == "1" and d["arm"] in ARMS:
            R42[(os.path.basename(d["file"])[:-4], int(float(d["seed"])), d["arm"])] = d

    def v42(n, s):
        a1, a2 = R42.get((n, s, "V1")), R42.get((n, s, "V2"))
        if a1 is None or a2 is None:
            return None
        if a1["status"] == "SUCCESS" and a2["status"] == "SUCCESS":
            return math.log(float(a2["nb_cells"]) / float(a1["nb_cells"]))
        if a1["status"] == "SUCCESS":
            if a2["status"] == "TIME_OUT":
                return max(math.log(float(a2["nb_cells"]) / float(a1["nb_cells"])), LN2)
            return LN2
        if a2["status"] == "SUCCESS" and a1["status"] == "TIME_OUT":
            return math.log(float(a2["nb_cells"]) / float(a1["nb_cells"]))
        return None

    for rule, col in (("principal", "family"), ("S4", "family_s4")):
        for setname in ("principal", "ampliado"):
            if not SETS.get(setname):
                continue
            inst42 = {}
            for p in f42names:
                n = os.path.basename(p)[:-4]
                vals = [v for v in (v42(n, s) for s in f42seeds) if v is not None]
                if vals:
                    inst42[n] = float(np.mean(vals))
            fam42 = {}
            for n, v in inst42.items():
                fl = L42.family(n)
                fl = F42_MAP[rule].get(fl, fl)
                if rule == "S4" and fl.startswith("hs"):
                    fl = "hs"
                fam42.setdefault(fl, []).append(v)
            fm42 = {f: float(np.mean(v)) for f, v in fam42.items()}
            fm52 = RES[setname]["main"]["fam"] if rule == "principal" else \
                aggregate(RES[setname]["R"], col, lambda n, s: seed_value(n, s, "main")[0])["fam"]
            comb = {}
            for f, v in list(fm42.items()) + list(fm52.items()):
                comb.setdefault(f, []).append(v)
            shared = sorted(f for f, v in comb.items() if len(v) > 1)
            fm = {f: float(np.mean(v)) for f, v in comb.items()}
            r = ci_from_families(fm, len(fm))
            r.update(shared=shared, K42=len(fm42), K52=len(fm52), rho42=math.exp(np.mean(list(fm42.values()))))
            ACC[(rule, setname)] = r


# ------------------------------------------------------------------ report
def line_ci(r):
    return (f"ρ = {fmt(r['rho'])} ({pct(r['rho'])}), IC 95 % [{fmt(r['L'])}, {fmt(r['U'])}], "
            f"K = {r['K']}, K_ef = {r['K_ef']}")


say(f"# {CFG['title']}")
say("# Análisis registrado en F5-2_REGISTRO.md §6. Celdas: razón V2/V1; ρ < 1 favorece a V2.")
say(f"# semillas {SEEDS}; límite {T:g} s; corridas cronometradas: {len(ALLT)} líneas ({retries} reintentos por CRASH)")
say()
say("## 0. Integridad")
say(f"- faltan corridas cronometradas: {len(missing)}" + (f" ({', '.join(missing[:10])})" if missing else ""))
say(f"- repeticiones con celdas, estado o cotas distintos: {len(det_bad)}" + (f": {det_bad[:5]}" if det_bad else ""))
say(f"- control celdas cronometradas = celdas con registro (ambas SUCCESS): {ctl_n - len(ctl_bad)}/{ctl_n}"
    + (f"; distintas: {ctl_bad[:5]}" if ctl_bad else ""))
say(f"- problemas de formato o de indicadores: {len(problems)}" + (f": {problems[:5]}" if problems else ""))
loads = [RUN[k]["load1"] for k in RUN if math.isfinite(RUN[k]["load1"])]
if loads:
    say(f"- carga load1 antes de cada corrida: mediana {np.median(loads):.2f}, máximo {max(loads):.2f}; "
        f"corridas con load1 > 1,10 tras la espera: {sum(x > 1.10 for x in loads)}")
say(f"- alarmas X: {len(XSET)}" + "".join(f"\n    {n} [{ATTR[n]}]: {'; '.join(XMSG[n])}" for n in sorted(XSET)))

for setname, title in (("principal", "ANÁLISIS PRINCIPAL: conjunto F52_E"),
                       ("ampliado", "ANÁLISIS SECUNDARIO: conjunto ampliado F52_E + F53_E")):
    if setname not in RES:
        continue
    r = RES[setname]
    m = r["main"]
    say()
    say(f"## {title}")
    nR = len(r["R"])
    vals = PS[PS.inst.isin(r["R"])]
    types = vals.r_type.value_counts().to_dict()
    say(f"- estrato R: {nR} instancias, {m['K']} familias (K_ef = {m['K_ef']}); tipos de valor por semilla: {types}")
    pen = vals[vals.r_type.str.startswith("penalización")]
    say(f"- semillas con penalización: {len(pen)} (instancias {pen.inst.nunique()}, familias {pen.family.nunique()})")
    dc = vals[vals.r_type.str.startswith("censura doble")]
    frac = len(dc) / max(1, len(vals))
    say(f"- semillas de R con censura doble: {len(dc)} de {len(vals)} ({frac:.0%})"
        + ("  ATENCIÓN: > 20 %: el cribado de 60 s no anticipó la dificultad a 300 s" if frac > 0.20 else ""))
    say(f"- **celdas (C1/C2)**: {line_ci(m)}")
    say(f"- **tiempo PAR2 (C3)**: {line_ci(r['time'])} -> C3 {'se cumple' if r['c3ok'] else 'NO se cumple'}")
    c4 = r["c4"]
    say(f"- **C4 robustez**: fallos nuevos {len(c4['new_failures'])}"
        + (f" ({'; '.join(f'{n} s{s}: {t}' for n, s, t in c4['new_failures'])})" if c4["new_failures"] else "")
        + f"; R_i > 2: {c4['n_gt2'] or 'ninguna'}; R_i > 1,5: {c4['n_gt15'] or 'ninguna'} -> "
        + ("se cumple" if c4["ok"] else "NO se cumple"))
    c5r = r["c5"]
    say(f"- **C5 difíciles** (D y R con censura doble): semillas resueltas de D V1 {c5r['solved1']} / V2 "
        f"{c5r['solved2']}; instancias: victorias {c5r['wins']}, derrotas {c5r['losses']}, empates {c5r['ties']} -> "
        + ("se cumple" if c5r["ok"] else "NO se cumple")
        + f"; signos por familia {c5r['fam_w']} a favor / {c5r['fam_l']} en contra, p exacta = {fmt(c5r['sign_p'])}")
    say(f"- fila de la matriz (solo el IC de celdas): {r['row']}")
    say(f"- **lectura registrada de la matriz**: {r['verdict']}")
    say("  (K < 20: estudio de estimación y robustez. Esta lectura describe el IC; no es una demostración "
        "confirmatoria de no inferioridad ni de superioridad: F5-2_REGISTRO.md §6.8.)")
    if r["s9"] is not None:
        say(f"- S9 (sin alarmas X): {line_ci(r['s9'])}")
    td = TD[setname]
    say(f"- tiempo, descriptivo: razón observada en los {td['n_both']} pares resueltos por ambos: "
        f"GM {fmt(td['ratio_both'])}; GM desplazada (1 s, PAR2) V1/V2: R {fmt(td['sgm_V1_R'], 2)} / "
        f"{fmt(td['sgm_V2_R'], 2)} s, D {fmt(td['sgm_V1_D'], 1)} / {fmt(td['sgm_V2_D'], 1)} s; tiempo por celda "
        f"V1 {td['tpc_V1'] * 1e3:.3f} ms / V2 {td['tpc_V2'] * 1e3:.3f} ms")
    say(f"- resueltas: R V1 {td['solved_V1_R']} / V2 {td['solved_V2_R']} semillas; D V1 {td['solved_V1_D']} / V2 "
        f"{td['solved_V2_D']}; fallos nuevos {td['new_failures']}; soluciones nuevas {td['new_solutions']}; "
        f"corridas no resueltas V1 {td['censored_V1']} / V2 {td['censored_V2']}")
    say()
    say(f"### Sensibilidades ({setname})")
    for k, s in SENS[setname].items():
        extra = " (bootstrap; unidad instancia)" if s.get("boot") else ""
        say(f"- {k}: {line_ci(s)}{extra} -> {verdict_row(s['L'], s['U'])}")
    s3_, s5_ = SENS[setname]["S3 unidad instancia, bootstrap por familias"], \
        SENS[setname]["S5 sin familias con contacto (ex8_5, himmel, dualc)"]
    say(f"- C6 (descriptivo; PROPUESTA §6.7): GM con peso por instancia {fmt(s3_['rho'])} "
        f"({'≤' if s3_['rho'] <= 1 else '>'} 1); solo familias sin contacto previo con V2 {fmt(s5_['rho'])} "
        f"({'≤' if s5_['rho'] <= 1 else '>'} 1); con peso por familia (principal) {fmt(m['rho'])} "
        f"({'≤' if m['rho'] <= 1 else '>'} 1)")
    s2 = SENS[setname]["S2 sin el piso de log 2"]
    if verdict_row(s2["L"], s2["U"]) != r["row"]:
        say("  ATENCIÓN: veredicto dependiente de la penalización (S2 cambia la fila de la matriz)")
    say()
    say(f"### Por familia ({setname}, estrato R, regla principal)")
    say(f"  {'familia':12s} {'fuente':6s} {'n':>2s} {'R_fam':>7s}  instancias (R_i)")
    for f_ in sorted(m["fam"], key=lambda f_: m["fam"][f_]):
        mem = [n for n in r["R"] if COMP[n]["family"] == f_]
        srcs = "/".join(sorted({COMP[n]["source"] for n in mem}))
        insts = ", ".join(f"{n} ({fmt(math.exp(m['inst'][n]))})" for n in mem if n in m["inst"])
        say(f"  {f_:12s} {srcs:6s} {len(mem):2d} {math.exp(m['fam'][f_]):7.3f}  {insts}")
    nofam = sorted({COMP[n]["family"] for n in r["R"]} - set(m["fam"]))
    if nofam:
        say(f"  familias sin valor (no entran en K_ef): {nofam}")
    say()
    say(f"### Por fuente ({setname})")
    for src in sorted({COMP[n]["source"] for n in r["R"]}):
        s = SENS[setname][f"S6 fuente {src}"]
        say(f"- {src}: {line_ci(s)}")
    say()
    say(f"### Instancias difíciles ({setname}): D y semillas de R con censura doble")
    for n, o in sorted(c5r["outcomes"].items()):
        det = "; ".join(f"s{x['seed']} {x['outcome']} ({x['why']})" for x in c5r["rows"] if x["inst"] == n)
        say(f"  {n:16s} {COMP[n]['stratum']} {o:5s} {det}")
    mt = mech_tests(names=r["R"] + [n for n in SETS[setname] if COMP[n]["stratum"] == "D"],
                    Ri={n: math.exp(v) for n, v in m["inst"].items()})
    if mt:
        say()
        say(f"### Mecanismo ({setname}; secundario, corridas con registro)")
        if "H-m1" in mt:
            k, rho_s, p = mt["H-m1"]
            say(f"- H-m1 (Spearman desacuerdo en la misma caja vs log R_i; se espera < 0): ρ_s = {fmt(rho_s)} "
                f"(n = {k}, p bilateral por permutación = {fmt(p)})")
        if "H-m2" in mt:
            nh, nl, mh, ml, auc, p = mt["H-m2"]
            say(f"- H-m2 (cuota «sin ganador -> SSR» de V2, R_i > 1,05 frente al resto): {fmt(mh)} (n = {nh}) "
                f"frente a {fmt(ml)} (n = {nl}); AUC {fmt(auc)}, p unilateral {fmt(p)}")
        if "F" in mt:
            say(f"- alarma F: {mt['F'] or 'ninguna'}")
        if "L" in mt:
            say(f"- alarma L (x estructuralmente lineal con puntaje de V2 > 1e-10): {mt['L'][:10] or 'ninguna'}")

if ACC:
    say()
    say("## EVIDENCIA ACUMULADA F4-2 E + F5-2 (secundaria; nunca decide; DISENO §10)")
    for (rule, setname), a in ACC.items():
        say(f"- regla {rule}, F5-2 {setname}: {line_ci(a)}; familias F4-2 {a['K42']} (ρ F4-2 sola "
            f"{fmt(a['rho42'])}), F5-2 {a['K52']}, compartidas y fundidas: {a['shared']}")

# ------------------------------------------------------------------ files
fam_rows = []
for setname, r in RES.items():
    for f_, v in r["main"]["fam"].items():
        fam_rows.append(dict(set=setname, family=f_, R_fam=math.exp(v),
                             n_inst=sum(COMP[n]["family"] == f_ for n in r["R"])))
pd.DataFrame(fam_rows).to_csv(os.path.join(OUT, "per_family.csv"), index=False)
inst_rows = []
for setname, r in RES.items():
    s1i = SENS[setname]["S1 solo semillas resueltas por ambos"]["inst"]
    s2i = SENS[setname]["S2 sin el piso de log 2"]["inst"]
    for n in r["R"]:
        v = r["main"]["inst"].get(n)
        vals = PS[PS.inst == n]
        inst_rows.append(dict(set=setname, inst=n, family=COMP[n]["family"], source=COMP[n]["source"],
                              R_i=math.exp(v) if v is not None else None,
                              R_i_S1_both_solved=math.exp(s1i[n]) if n in s1i else None,
                              R_i_S2_no_floor=math.exp(s2i[n]) if n in s2i else None,
                              n_values=int(vals.r_s.notna().sum()),
                              n_penalty=int(vals.r_type.str.startswith("penalización").sum()),
                              n_double_censored=int(vals.r_type.str.startswith("censura doble").sum()),
                              n_new_failures=int(vals.new_failure.sum()), alarm_x=int(n in XSET)))
pd.DataFrame(inst_rows).to_csv(os.path.join(OUT, "per_instance.csv"), index=False)
hard_rows = [dict(set=k, **x) for k, r in RES.items() for x in r["c5"]["rows"]]
pd.DataFrame(hard_rows).to_csv(os.path.join(OUT, "hard.csv"), index=False)
rt = [dict(inst=d["name"], seed=d["seed"], arm=d["arm"], rep=d.get("rep"), retry=d.get("retry"),
           status=d["status"], cells=d.get("nb_cells"), time=d.get("time"), load1=d.get("load1"),
           wait=d.get("wait"), ts=d.get("ts")) for d in ALLT]
pd.DataFrame(rt).to_csv(os.path.join(OUT, "runs_timed.csv"), index=False)


def jsres(r):
    m = r["main"]
    return dict(rho=m["rho"], L=m["L"], U=m["U"], K=m["K"], K_ef=m["K_ef"], time_rho=r["time"]["rho"],
                time_L=r["time"]["L"], time_U=r["time"]["U"], C3=r["c3ok"], C4=r["c4"]["ok"], C5=r["c5"]["ok"],
                new_failures=len(r["c4"]["new_failures"]), Ri_gt2=r["c4"]["n_gt2"], Ri_gt15=r["c4"]["n_gt15"],
                row=r["row"], verdict=r["verdict"], alarms=r["alarms"])


crit = {k: jsres(r) for k, r in RES.items()}
crit["sensitivities"] = {k: {kk: dict(rho=v["rho"], L=v["L"], U=v["U"], K=v["K"], K_ef=v["K_ef"])
                             for kk, v in s.items()} for k, s in SENS.items()}
crit["accumulated"] = {f"{a}|{b}": dict(rho=v["rho"], L=v["L"], U=v["U"], K=v["K"], shared=v["shared"])
                       for (a, b), v in ACC.items()}
crit["integrity"] = dict(missing=len(missing), det_bad=len(det_bad), control_bad=len(ctl_bad),
                         problems=len(problems), alarms_x=sorted(XSET))
json.dump(crit, open(os.path.join(OUT, "criteria.json"), "w"), indent=1, ensure_ascii=False, default=float)
open(os.path.join(OUT, "summary.txt"), "w").write("\n".join(OUTL) + "\n")
print("\n".join(OUTL))
