"""F6-0 (descriptive, after F5-2): why V2 finds no feasible point and a lower LB than V1 on pricing050.

Read-only. Reads the F5-2 logged runs of pricing050 (seeds 2, 3, 4; V1 and V2), the F5-2 RESULT lines (timed and
logged) and the model file f53a/bch/pricing050.bch (only to evaluate, in floating point, the constraints at the
point that V1 returned). Runs nothing, changes nothing.
Usage (from experiments/lsmear_f5):  python3 -I f60/f60_pricing050.py   -> results/f60/pricing050/
Important: the logged runs (4 in parallel, slower) stop at 4 408-5 305 bisections, the timed runs (sequential) at
7 427-7 815; V1 found its feasible point only in the part that was not logged.
"""
import math
import os
import re
import struct
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f60_lib as L  # noqa: E402

OUT = "results/f60/pricing050"
os.makedirs(OUT, exist_ok=True)
ARMS = ("v1", "v2")
SEEDS = (2, 3, 4)
GOAL = 50                  # index of y in the extended system (50 variables x, then y)
BCH = "f53a/bch/pricing050.bch"


def parse_point(s):
    return np.array([float(t.strip("[]").split(",")[0]) for t in s.strip(";").split(";")])


def bch_eval(name, x):
    """Floating-point evaluation of a function of the .bch (minibex) file. Not rigorous: a sanity check only."""
    L._use(BCH)
    src = open(BCH).read()
    body = re.search(r"function " + name + r"\(x\[50\]\)\n(.*?)\nend", src, re.S).group(1)
    body = re.sub(r"#([0-9a-f]{16})", lambda m: repr(struct.unpack(">d", bytes.fromhex(m.group(1)))[0]), body)
    body = re.sub(r"x\((\d+)\)", lambda m: f"x[{int(m.group(1)) - 1}]", body).replace("^", "**")
    env = {"x": list(x), "exp": math.exp}
    for line in (t.strip() for t in body.split("\n") if t.strip()):
        if line.startswith("return"):
            return eval(line[6:].strip().rstrip(";").replace(";", ","), {"__builtins__": {}}, env)
        k, v = line.rstrip(";").split("=", 1)
        env[k.strip()] = eval(v, {"__builtins__": {}}, env)


def load():
    runs = {}
    for a in ARMS:
        for s in SEEDS:
            runs[(a, s)] = dict(e=L.e1(a, "pricing050", s), d=L.dual(a, "pricing050", s, "dec"),
                                v=L.dual(a, "pricing050", s, "var"))
    return runs


def t1_runs(runs, timed, logged):
    rows = []
    for (a, s), R in runs.items():
        e = R["e"]
        t = timed[(timed.arm == a.upper()) & (timed.seed == str(s))].iloc[0]
        g = logged[(logged.v2 == ("1" if a == "v2" else "0")) & (logged.seed == str(s))].iloc[0]
        ref = runs[(a, 2)]["e"]
        n = min(len(ref), len(e))
        cols = ["node", "var", "depth", "y_lb", "uplo"]
        same = bool((ref[cols].iloc[:n].to_numpy() == e[cols].iloc[:n].to_numpy()).all())
        rows.append(dict(arm=a.upper(), seed=s, logged_bisections=len(e), logged_time=float(g.time),
                         logged_status=g.status, logged_uplo=float(e.uplo.iloc[-1]), logged_loup=float(e.loup.iloc[-1]),
                         timed_cells=int(t.nb_cells), timed_bisections=int(t.nb_cells) // 2, timed_status=t.status,
                         timed_time=float(t.time), timed_uplo=float(t.uplo), timed_loup=float(t.loup),
                         same_tree_as_seed2_on_common_prefix=same))
    return pd.DataFrame(rows)


def t2_lb(runs):
    rows = []
    for (a, s), R in runs.items():
        e = R["e"]
        r = dict(arm=a.upper(), seed=s)
        for k in (100, 250, 500, 1000, 2000, 3000, 4000, 4400):
            r[f"uplo_at_{k}"] = float(e.uplo.iloc[k - 1]) if len(e) >= k else np.nan
        for th in (25, 50, 70, 100, 120, 130):
            r[f"first_row_uplo_ge_{th}"] = L.first_row(e.uplo >= th)
        rows.append(r)
    return pd.DataFrame(rows)


def t3_divergence(runs):
    rows = []
    for s in SEEDS:
        a, b = runs[("v1", s)]["e"], runs[("v2", s)]["e"]
        n = min(len(a), len(b))
        same = (a.node.to_numpy()[:n] == b.node.to_numpy()[:n]) & (a["var"].to_numpy()[:n] == b["var"].to_numpy()[:n])
        i = int(np.argmin(same))
        ra, rb = a.iloc[i], b.iloc[i]
        top = lambda r: " ".join(f"x{int(r[f'v{k}']) + 1}:{r[f's{k}']:.1f}" for k in range(1, 6) if r[f"v{k}"] >= 0)
        rows.append(dict(seed=s, first_divergent_bisection=i, node=int(ra.node), depth=int(ra.depth),
                         same_box=bool(ra.node == rb.node and ra.y_lb == rb.y_lb and ra.max_diam_x == rb.max_diam_x),
                         y_lb=float(ra.y_lb), max_diam_x=float(ra.max_diam_x), v1_var=f"x{int(ra['var']) + 1}",
                         v2_var=f"x{int(rb['var']) + 1}", v1_top5=top(ra), v2_top5=top(rb)))
    return pd.DataFrame(rows)


def ranks(R):
    """Sampled decisions (.var): rank of the other arm's winner under each score."""
    d, v = R["d"], R["v"]
    out = []
    for dec, g in v[v.elig == 1].groupby("dec"):
        r = d[d.dec == dec].iloc[0]
        if r.v1_win < 0 or r.v2_win < 0:
            continue
        g = g.set_index("j")
        r1 = int((g.V1 > g.V1[r.v2_win]).sum()) + 1   # rank of V2's choice in V1's order
        r2 = int((g.V2 > g.V2[r.v1_win]).sum()) + 1   # rank of V1's choice in V2's order
        out.append(dict(dec=dec, agree=r.v1_win == r.v2_win, rank_v2win_under_v1=r1, rank_v1win_under_v2=r2,
                        v1_ratio=g.V1[r.v2_win] / g.V1[r.v1_win], v2_ratio=g.V2[r.v1_win] / g.V2[r.v2_win]))
    return pd.DataFrame(out)


def t4_samebox(runs):
    rows = []
    for a in ARMS:
        R = runs[(a, 2)]
        d = R["d"].merge(R["e"][["row", "depth"]], left_on="bis", right_on="row")
        d["dis"] = d.v1_win != d.v2_win
        rk = ranks(R)
        dis = rk[~rk.agree]
        rows.append(dict(tree=f"árbol de {a.upper()} (s2)", depth="todas", decisions=len(d), disagree=d.dis.mean(),
                         sampled_disagreements=len(dis),
                         median_rank_v2win_under_v1=dis.rank_v2win_under_v1.median(),
                         median_rank_v1win_under_v2=dis.rank_v1win_under_v2.median(),
                         median_v1score_ratio=dis.v1_ratio.median(), median_v2score_ratio=dis.v2_ratio.median()))
        for lo, hi in ((0, 10), (10, 20), (20, 30), (30, 99)):
            q = d[(d.depth >= lo) & (d.depth < hi)]
            if len(q):
                rows.append(dict(tree=f"árbol de {a.upper()} (s2)", depth=(f"{lo}-{hi - 1}" if hi < 99 else f"{lo}+"), decisions=len(q),
                                 disagree=q.dis.mean()))
    return pd.DataFrame(rows)


def t5_composition(runs):
    rows = []
    for a in ARMS:
        R = runs[(a, 2)]
        d, v = R["d"], R["v"].copy()
        v["absN"] = np.maximum(v.N_lo.abs(), v.N_hi.abs())
        for who, col in (("ganadora V1", "v1_win"), ("ganadora V2", "v2_win")):
            w = d[["dec", "v1_win", "v2_win"]].merge(v, left_on=["dec", col], right_on=["dec", "j"])
            w = w[w.j != GOAL]
            for lab, q in (("desacuerdo", w[w.v1_win != w.v2_win]), ("acuerdo", w[w.v1_win == w.v2_win])):
                if not len(q):
                    continue
                rows.append(dict(tree=f"árbol de {a.upper()} (s2)", variable=who, subset=lab, n=len(q),
                                 x_at_lower=(q.x == q.lb).mean(), x_at_upper=(q.x == q.ub).mean(),
                                 rc_nonzero=(q.rc != 0).mean(), median_w=q.w.median(),
                                 median_w_abs_r=(q.w * q.rc.abs()).median(), median_w_abs_N=(q.w * q.absN).median(),
                                 median_V1=q.V1.median(), median_V2=q.V2.median()))
    return pd.DataFrame(rows)


def t6_paths(runs):
    rows = []
    for (a, s), R in runs.items():
        e = R["e"]
        st = pd.concat([e.L_status, e.R_status])
        called = int((~st.isin([1, 2])).sum())       # update_loup runs for every child that survives contraction
        found = int(((e.L_loup_after < e.L_loup_before) | (e.R_loup_after < e.R_loup_before)).sum())
        rows.append(dict(arm=a.upper(), seed=s, bisections=len(e), share_path1_lp=(e.path == 1).mean(),
                         share_ssr=e.path.isin(L.SSR_PATHS).mean(), lp_optimal=(e.lp_status == 0).mean(),
                         median_candidates=e.nb_cand.median(), median_lp_multipliers=e.lp_nb_mult.median(),
                         children_alive=int((st == 0).sum()), children_ctc_empty=int((st == 2).sum()),
                         children_pruned_ymax=int((st == 1).sum()), loupfinder_calls=called,
                         loup_improvements=found, median_depth=e.depth.median(), max_depth=int(e.depth.max())))
    return pd.DataFrame(rows)


def t7_point(runs, timed):
    p = parse_point(timed[timed.arm == "V1"].loup_point.iloc[0])
    f = bch_eval("_f_0", p)
    g = bch_eval("_f_6", p)
    rows = [dict(item="f(p) en coma flotante", value=f), dict(item="loup de V1 (RESULT)", value=float(timed[timed.arm == "V1"].loup.iloc[0]))]
    rows += [dict(item=f"g{i + 1}(p) (factible si <= 0)", value=v) for i, v in enumerate(g)]
    rows.append(dict(item="coordenadas de p en {0, 5, 10}", value=int(np.isin(p, (0.0, 5.0, 10.0)).sum())))
    for a in ARMS:
        R = runs[(a, 2)]
        v, d, e = R["v"], R["d"], R["e"]
        x = v[v.j < GOAL].copy()
        x["inside"] = (x.lb <= p[x.j.to_numpy()]) & (p[x.j.to_numpy()] <= x.ub)
        g_in = x.groupby("dec").inside.all()
        dec_in = g_in[g_in].index
        bis = d.set_index("dec").loc[dec_in, "bis"]
        dep = e.set_index("row").loc[bis.to_numpy(), "depth"]
        late = g_in[g_in.index >= g_in.index.max() * 0.75]
        rows += [dict(item=f"{a.upper()}: decisiones muestreadas (.var)", value=int(g_in.size)),
                 dict(item=f"{a.upper()}: cajas muestreadas que contienen p", value=int(g_in.sum())),
                 dict(item=f"{a.upper()}: idem, último cuarto del registro", value=f"{int(late.sum())} de {late.size}"),
                 dict(item=f"{a.upper()}: última bisección muestreada que contiene p", value=int(bis.max())),
                 dict(item=f"{a.upper()}: profundidad máxima de una caja muestreada que contiene p", value=int(dep.max()))]
    return pd.DataFrame(rows), p


def t8_local(runs):
    rows = []
    n = min(len(runs[(a, 2)]["e"]) for a in ARMS)
    for a in ARMS:
        e = runs[(a, 2)]["e"].iloc[:n]
        lb = lambda st, val: np.where(st == 0, val, np.inf)
        gain = np.minimum(lb(e.L_status, e.L_lb), lb(e.R_status, e.R_lb)) - e.y_lb.to_numpy()
        fin = np.isfinite(gain)
        rows.append(dict(arm=a.upper(), first_bisections=n, share_gain_pos=float((gain > 1e-9).mean()),
                         mean_gain_when_finite=float(gain[fin].mean()), median_gain_pos=float(np.median(gain[fin & (gain > 1e-9)])),
                         share_some_child_empty=float(((e.L_status != 0) | (e.R_status != 0)).mean()),
                         share_both_children_empty=float(((e.L_status != 0) & (e.R_status != 0)).mean()),
                         distinct_vars=int(e["var"].nunique()),
                         top5_vars=" ".join(f"x{v + 1}:{c}" for v, c in e["var"].value_counts().head(5).items())))
    return pd.DataFrame(rows)


def figures(runs):
    ser = []
    for a in ARMS:
        e = runs[(a, 2)]["e"]
        ser.append(dict(label=f"{a.upper()} (LB = uplo)", x=np.arange(len(e)), y=e.uplo.to_numpy(), color=L.COL[a.upper()]))
    L.svg_lines(f"{OUT}/f1_uplo.svg", ser, "pricing050: cota inferior (uplo) a lo largo de la búsqueda registrada",
                "bisección (orden de ejecución)", "uplo",
                note="Semilla 2 (las semillas 3 y 4 dan el mismo árbol). Sin loup en ninguna corrida registrada.")
    t = t4_samebox(runs)
    t = t[t.depth != "todas"]
    cats = list(t.depth.unique())
    groups = [dict(label=f"cajas del árbol de {a.upper()}", color=L.COL[a.upper()],
                   values=[float(t[(t.tree.str.contains(a.upper())) & (t.depth == c)].disagree.iloc[0])
                           if len(t[(t.tree.str.contains(a.upper())) & (t.depth == c)]) else 0.0 for c in cats])
              for a in ARMS]
    L.svg_bars(f"{OUT}/f2_disagreement_by_depth.svg", [f"prof. {c}" for c in cats], groups,
               "pricing050: desacuerdo V1/V2 en la misma caja, por profundidad",
               "% de decisiones con distinta variable", ymax=1.0,
               note="Selección pasiva de ambas reglas en cada caja (.dec), semilla 2.")


def main():
    timed = L.results(["results/f52/timed_D.tsv"])
    timed = timed[timed.file.str.contains("pricing050")]
    logged = L.results(["results/f52/logged_v1.tsv", "results/f52/logged_v2.tsv"])
    logged = logged[logged.file.str.contains("pricing050")]
    runs = load()
    tabs = {"t1_runs": t1_runs(runs, timed, logged), "t2_lb": t2_lb(runs), "t3_divergence": t3_divergence(runs),
            "t4_samebox": t4_samebox(runs), "t5_composition": t5_composition(runs), "t6_paths": t6_paths(runs)}
    tabs["t7_point"], p = t7_point(runs, timed)
    tabs["t8_local"] = t8_local(runs)
    figures(runs)
    with open(f"{OUT}/summary.md", "w") as f:
        f.write("# F6-0 pricing050: tables (generated by f60/f60_pricing050.py; descriptive, after F5-2)\n\n")
        for k, t in tabs.items():
            t.to_csv(f"{OUT}/{k}.csv", index=False)
            f.write(f"## {k}\n\n{L.md_table(t)}\n\n")
        f.write("## V1 loup point p (timed runs; identical in the 3 seeds)\n\n" + " ".join(f"{v:.6g}" for v in p) + "\n")
    L.write_manifest(OUT)
    print(open(f"{OUT}/summary.md").read())


if __name__ == "__main__":
    main()
