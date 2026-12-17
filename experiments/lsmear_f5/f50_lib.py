"""F5-0 (diagnostic, existing data only): common helpers.

Read-only access to the logs of earlier phases. Nothing here runs IBEX.

Sources (all produced by earlier, already published phases):
  DEV  lsmear_f4/data/{v1,v2,v2n}        F4-1: 9 development instances x 3 seeds, three arms
  F42  lsmear_f4/data/f42/{v1,v2,v2n}    F4-2: 24 E + 8 D2 instances x 3 seeds, three arms
  F2A  lsmear_f2/data/f2a/{A,B}          F2a: V1 only (passive V0..V3), instances not already in DEV

`bearing` is excluded from every new analysis (recommendation of the course instructor); its historical
results stay where they are and are not modified.
"""
import glob
import gzip
import json
import os

import numpy as np
import pandas as pd

EXP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EXCLUDED = {"bearing"}
ARMS = {"V1": "v1", "V2": "v2", "V2N": "v2n"}
SEEDS = (1, 2, 3)

DEV_SET = {"ex7_2_3": "D", "ex8_5_1bis": "L", "sambal": "D", "ex2_1_7": "H", "ex2_1_8": "H",
           "ex2_1_9": "H", "ex6_2_12": "L", "himmel16": "H"}  # F4-1 strata, bearing removed


def parse(path):
    """benchs category, instance name and seed from a log file name cat__name__sK.<ext>"""
    b = os.path.basename(path)
    cat, name, rest = b.split("__")
    return cat, name, int(rest[1:].split(".")[0])


def runs():
    """One dict per logged run: source, stratum, inst, cat, arm, seed, dual prefix, e1 path."""
    out = []
    f42_strata = {}
    fz = f"{EXP}/lsmear_f4/f42_design/frozen"
    for lst, st in (("instances_E_final.txt", "E"), ("instances_D2.txt", "D2")):
        for line in open(f"{fz}/{lst}"):
            line = line.strip()
            if line and not line.startswith("#"):
                f42_strata[os.path.basename(line).replace(".bch", "")] = st
    for src, base in (("DEV", f"{EXP}/lsmear_f4/data"), ("F42", f"{EXP}/lsmear_f4/data/f42")):
        for A, a in ARMS.items():
            for p in sorted(glob.glob(f"{base}/{a}/dual/*.dec.csv.gz")):
                cat, name, s = parse(p)
                if name in EXCLUDED:
                    continue
                st = DEV_SET.get(name) if src == "DEV" else f42_strata.get(name)
                pre = p[:-len(".dec.csv.gz")]
                out.append(dict(source=src, stratum=st, inst=name, cat=cat, arm=A, seed=s, dual=pre,
                                e1=f"{base}/{a}/e1/{os.path.basename(pre)}.csv.gz"))
    for grp in ("A", "B"):
        base = f"{EXP}/lsmear_f2/data/f2a/{grp}"
        for p in sorted(glob.glob(f"{base}/dual/*.dec.csv.gz")):
            cat, name, s = parse(p)
            if name in EXCLUDED or name in DEV_SET:
                continue
            pre = p[:-len(".dec.csv.gz")]
            out.append(dict(source="F2A", stratum=f"F2a-{grp}", inst=name, cat=cat, arm="V1", seed=s, dual=pre,
                            e1=f"{base}/e1/{os.path.basename(pre)}.csv.gz"))
    return out


def goal_var(prefix):
    """Index of y, from the first full-LP record; None if the run made no LP decision (empty log)."""
    with gzip.open(prefix + ".raw.jsonl.gz", "rt") as fh:
        line = fh.readline().strip()
    return int(json.loads(line)["goal_var"]) if line else None


def dec_table(run):
    """Decision table (.dec) joined with the E1 row of the same bisection (depth, path, chosen var)."""
    d = pd.read_csv(run["dual"] + ".dec.csv.gz")
    e = pd.read_csv(run["e1"])
    d = d.merge(e[["row", "depth", "path", "var"]], left_on="bis", right_on="row", how="left")
    return d, e


def transition(d, g):
    """Same-box category of the V1 -> V2 change (both computed on the box of this decision)."""
    v1, v2 = d.v1_win.values, d.v2_win.values
    isx1 = (v1 >= 0) & (v1 != g)
    isx2 = (v2 >= 0) & (v2 != g)
    cat = np.full(len(d), "other", dtype=object)
    cat[v1 == v2] = "agree"
    cat[isx1 & isx2 & (v1 != v2)] = "x->x'"
    cat[isx1 & (v2 == g)] = "x->y"
    cat[isx1 & (v2 == -1)] = "x->none"
    cat[(v1 == g) & (v2 == -1)] = "y->none"
    cat[(v1 == g) & isx2] = "y->x"
    cat[(v1 == -1) & (v2 != -1)] = "none->any"
    return cat


DEPTH_BANDS = [0, 10, 20, 30, 40, 60, 10 ** 9]
DEPTH_LABELS = ["0-9", "10-19", "20-29", "30-39", "40-59", "60+"]


def band(depth):
    return pd.cut(depth, DEPTH_BANDS, right=False, labels=DEPTH_LABELS)


def child_rewards(e):
    """E2-style one-step rewards of each bisection (E1 rows): gap G = ymax - y_lb(parent);
    f = 1 if the child was eliminated (status 1, 2, 3), else min(1, max(0, (lb_ctc - y_lb)/G))."""
    G = e.L_ymax - e.y_lb
    ok = np.isfinite(G) & (G > 0)
    out = pd.DataFrame(index=e.index)
    for s in ("L", "R"):
        st = e[f"{s}_status"]
        gain = ((e[f"{s}_lb_ctc"] - e.y_lb) / G).clip(lower=0, upper=1)
        f = np.where(st.isin([1, 2, 3]), 1.0, gain)
        out[f"f{s}"] = np.where(ok, f, np.nan)
        out[f"closed{s}"] = np.where(ok, st.isin([1, 2, 3]).astype(float), np.nan)
    out["fmean"] = (out.fL + out.fR) / 2
    out["dmin"] = np.minimum(out.fL, out.fR)
    out["nclosed"] = out.closedL + out.closedR
    out["ok"] = ok
    return out


def gm(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x) & (x > 0)]
    return float(np.exp(np.mean(np.log(x)))) if len(x) else np.nan
