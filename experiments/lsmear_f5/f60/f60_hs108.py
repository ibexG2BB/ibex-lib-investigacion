"""F6-0 (descriptive, after F5-2): why V2 is worse than V1 on hs108 (alarm F of F5-2: SSR share 0.04 -> 0.18).

Read-only. Reads the F5-2 logged runs of hs108 (seeds 2, 3, 4; V1 and V2), the F5-2 RESULT lines, and, for the
comparison of mechanisms, the existing logs of bearing (F4-1) and launch (F4-2). Runs nothing, changes nothing.
Usage (from experiments/lsmear_f5):  python3 -I f60/f60_hs108.py   -> results/f60/hs108/
All cuts below (1e-12 "sub-precision", 1e-5 "small box") are descriptive; 1e-5 is where V2's x-scores, measured
here as about 0.6-0.8 w^2, reach the absolute threshold 1e-10 of LSmear; the dive analysis is repeated at 1e-4 and 1e-6.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f60_lib as L  # noqa: E402

OUT = "results/f60/hs108"
os.makedirs(OUT, exist_ok=True)
ARMS = ("v1", "v2")
SEEDS = (2, 3, 4)
GOOD_LOUP = -0.865          # a loup below this prunes the boxes around the local solutions met in the dives
SUBNORMAL = 2.2250738585072014e-308
THR = 1e-10                 # absolute score threshold of LSmear (ibex_LSmear.cpp, F4 source, line 195)


def ymax(loup, rel=1e-3, abs_=1e-7):
    """Optimizer::compute_ymax (src/optim/ibex_Optimizer.cpp:96-108), default precisions."""
    y = loup / (1 + rel) if loup > 0 else loup / (1 - rel)
    return loup - abs_ if loup - abs_ < y else y


def load():
    runs = {}
    for a in ARMS:
        for s in SEEDS:
            e = L.e1(a, "hs108", s)
            d = L.dual(a, "hs108", s, "dec")
            v = L.dual(a, "hs108", s, "v2n")
            m = d.merge(v[["dec", "act_case", "n_x_above", "max_x_ratio", "y_ratio", "n2_win", "n2_k"]], on="dec")
            m = m.merge(e[["row", "path", "depth", "var", "var_diam", "max_diam_x", "y_lb", "y_ub", "nb_cand"]],
                        left_on="bis", right_on="row")
            e["dive"] = L.dives(e)
            runs[(a, s)] = dict(e=e, m=m)
    return runs


def t1_runs(runs, timed):
    rows = []
    for (a, s), R in runs.items():
        e = R["e"]
        n = len(e)
        ssr = e.path.isin(L.SSR_PATHS)
        t = timed[(timed.arm == a.upper()) & (timed.seed == str(s))].iloc[0]
        yf = ymax(float(t.loup))
        i_good = L.first_row(e.loup < GOOD_LOUP)
        st = pd.concat([e.L_status, e.R_status]).value_counts()
        rows.append(dict(
            arm=a.upper(), seed=s, bisections=n, cells_logged=2 * n, cells_timed=int(t.nb_cells),
            identical_tree=(2 * n == int(t.nb_cells)), status_timed=t.status, time_timed=float(t.time),
            loup=float(t.loup), share_path1=(e.path == 1).mean(), share_path3=(e.path == 3).mean(),
            share_path4=(e.path == 4).mean(), share_ssr=ssr.mean(), rows_lp=int((~ssr).sum()), rows_ssr=int(ssr.sum()),
            rows_ssr_forced=int((ssr & (e.nb_cand == 1)).sum()),
            rows_subprec=int((e.max_diam_x < L.SUBPREC).sum()),
            rows_var_subnormal=int((e.var_diam < SUBNORMAL).sum()), max_depth=int(e.depth.max()),
            median_depth_lp=float(e[~ssr].depth.median()), median_depth_ssr=float(e[ssr].depth.median()),
            p90_depth_ssr=float(e[ssr].depth.quantile(0.9)), median_max_diam_x_ssr=float(e[ssr].max_diam_x.median()),
            children_ctc_empty=int(st.get(2, 0)), children_epsbox=int(st.get(4, 0)),
            rows_dominated_final=int((e.y_lb > yf).sum()), rows_ssr_dominated_final=int((ssr & (e.y_lb > yf)).sum()),
            row_first_loup_below_m0865=i_good,
            ssr_rows_before=int(ssr[:i_good].sum()) if i_good is not None else None,
            lp_rows_before=int((~ssr[:i_good]).sum()) if i_good is not None else None))
    return pd.DataFrame(rows)


def t2_excess(runs):
    rows = []
    for s in SEEDS:
        a, b = runs[("v1", s)]["e"], runs[("v2", s)]["e"]
        for lab, f in (("all", lambda e: np.ones(len(e), bool)), ("LP (path 1)", lambda e: e.path == 1),
                       ("SSR (paths 2-4)", lambda e: e.path.isin(L.SSR_PATHS))):
            rows.append(dict(seed=s, group=lab, v1=int(f(a).sum()), v2=int(f(b).sum()),
                             v2_minus_v1=int(f(b).sum() - f(a).sum())))
        for bl in L.BAND_LABELS:
            na, nb = int((L.band(a.max_diam_x) == bl).sum()), int((L.band(b.max_diam_x) == bl).sum())
            rows.append(dict(seed=s, group=f"max_diam_x {bl}", v1=na, v2=nb, v2_minus_v1=nb - na))
    return pd.DataFrame(rows)


def t3_bands(runs):
    rows = []
    for (a, s), R in runs.items():
        e, m = R["e"], R["m"]
        e = e.assign(b=L.band(e.max_diam_x))
        m = m.assign(b=L.band(m.max_diam_x))
        for bl in L.BAND_LABELS:
            eb, mb = e[e.b == bl], m[m.b == bl]
            if not len(eb):
                continue
            rows.append(dict(
                arm=a.upper(), seed=s, max_diam_x=bl, bisections=len(eb), share_lp=(eb.path == 1).mean(),
                share_path3=(eb.path == 3).mean(), share_path4=(eb.path == 4).mean(), decisions_lp_optimal=len(mb),
                v2_act1_none_above=(mb.act_case == 1).mean() if len(mb) else np.nan,
                v2_act2_only_y=(mb.act_case == 2).mean() if len(mb) else np.nan,
                share_some_x_above_noise=(mb.n_x_above > 0).mean() if len(mb) else np.nan,
                median_max_x_ratio=mb.max_x_ratio.median() if len(mb) else np.nan,
                share_one_bisectable=(mb.n_elig == 1).mean() if len(mb) else np.nan,
                share_v1_would_choose=(mb.v1_win != -1).mean() if len(mb) else np.nan,
                share_v2_would_choose=(mb.v2_win != -1).mean() if len(mb) else np.nan))
    return pd.DataFrame(rows)


def t4_scaling(runs):
    """How the scores of the x variables scale with their width w (sampled .var rows, pooled seeds)."""
    rows, curves = [], {}
    for a in ARMS:
        v = pd.concat([L.dual(a, "hs108", s, "var") for s in SEEDS])
        x = v[(v.j < 9) & (v.elig == 1) & (v.w > 0)]
        for col in ("V1", "V2"):
            z = x[x[col] > 0]
            lw, ls = np.log10(z.w.to_numpy()), np.log10(z[col].to_numpy())
            for lo, hi in ((-3, 1), (-8, -3), (-14, -8)):
                k = (lw >= lo) & (lw < hi)
                if k.sum() < 20:
                    continue
                rows.append(dict(arm_run=a.upper(), score=col, w_from=f"1e{lo}", w_to=f"1e{hi}", n=int(k.sum()),
                                 loglog_slope=np.polyfit(lw[k], ls[k], 1)[0],
                                 median_log10_score_over_w2=np.median(ls[k] - 2 * lw[k]),
                                 p90_log10_score_over_w=np.percentile(ls[k] - lw[k], 90),
                                 share_score_below_1e10=float((z[col].to_numpy()[k] <= THR).mean())))
            bins = np.arange(-16, 1.5, 1.0)
            idx = np.digitize(lw, bins)
            cx, med, p90 = [], [], []
            for i in range(1, len(bins)):
                k = idx == i
                if k.sum() >= 15:
                    cx.append(bins[i - 1] + 0.5)
                    med.append(np.median(ls[k]))
                    p90.append(np.percentile(ls[k], 90))
            curves[(a, col)] = (np.array(cx), np.array(med), np.array(p90))
        rows.append(dict(arm_run=a.upper(), score="share x with rc!=0", n=len(x), loglog_slope=np.nan,
                         median_log10_score_over_w2=np.nan, p90_log10_score_over_w=np.nan,
                         share_score_below_1e10=float((x.rc != 0).mean())))
    return pd.DataFrame(rows), curves


def t5_dives(runs):
    rows = []
    for (a, s), R in runs.items():
        e = R["e"]
        g = e.groupby("dive")
        mind = g.max_diam_x.min()
        last = g.tail(1).set_index("dive")
        for cut in (1e-4, 1e-5, 1e-6):
            ds = mind[mind < cut].index
            small = e[(e.max_diam_x < cut) & e.dive.isin(ds)]
            ends = (last.loc[ds, "L_status"].astype(int).astype(str) + "/" +
                    last.loc[ds, "R_status"].astype(int).astype(str)).value_counts()
            per = small.groupby("dive").size()
            rows.append(dict(arm=a.upper(), seed=s, cut=cut, dives=len(mind), dives_reaching_cut=len(ds),
                             of_which_reach_subprec=int((mind[ds] < L.SUBPREC).sum()),
                             p_subprec_given_cut=(mind[ds] < L.SUBPREC).mean() if len(ds) else np.nan,
                             rows_below_cut=len(small), lp_rows_below_cut=int((small.path == 1).sum()),
                             ssr_rows_below_cut=int(small.path.isin(L.SSR_PATHS).sum()),
                             median_rows_below_cut_per_dive=per.median() if len(per) else np.nan,
                             dives_end_ctc_empty_2_2=int(ends.get("2/2", 0)), dives_end_epsbox_4_4=int(ends.get("4/4", 0)),
                             dives_end_other=int(ends.sum() - ends.get("2/2", 0) - ends.get("4/4", 0)),
                             loup_found_inside_these_dives=int(((e.L_loup_after < e.L_loup_before) |
                                                                (e.R_loup_after < e.R_loup_before))[e.dive.isin(ds)].sum())))
    return pd.DataFrame(rows)


def t6_chains(runs):
    rows = []
    for (a, s), R in runs.items():
        c = L.subprec_chains(R["e"])
        if not len(c):
            rows.append(dict(arm=a.upper(), seed=s, chains=0))
            continue
        rows.append(dict(arm=a.upper(), seed=s, chains=len(c), rows_in_chains=int(c.length.sum()),
                         median_length=c.length.median(), max_length=int(c.length.max()),
                         chains_ge_100=int((c.length >= 100).sum()), share_path4=float(np.average(c.share_path4, weights=c.length)),
                         share_path3=float(np.average(c.share_path3, weights=c.length)),
                         chains_reaching_subnormal_width=int((c.min_var_diam < SUBNORMAL).sum()),
                         chains_end_epsbox=int((c.end_status == "4/4").sum()),
                         median_depth_start=c.depth0.median()))
    return pd.DataFrame(rows)


def t7_samebox(runs):
    """Same box: at each decision where the run fell back to SSR with an optimal LP (path 4), what V1 (passive
    selection in the same box, .dec v1_win), V2-N (passive, .v2n n2_win) and SSR (the variable bisected) choose."""
    rows = []
    for (a, s), R in runs.items():
        m = R["m"]
        p4 = m[m.path == 4]
        for lab, q in (("all path-4 decisions", p4), ("path 4, >=2 bisectable variables", p4[p4.n_elig >= 2]),
                       ("path 4, max_diam_x >= 1e-12", p4[p4.max_diam_x >= L.SUBPREC])):
            v1c = q[q.v1_win != -1]
            n2c = q[q.n2_win != -1]
            both = q[(q.v1_win != -1) & (q.n2_win != -1)]
            rows.append(dict(arm=a.upper(), seed=s, subset=lab, decisions=len(q), v1_would_choose=len(v1c),
                             ssr_equals_v1=int((v1c["var"] == v1c.v1_win).sum()), v2n_would_choose=len(n2c),
                             ssr_equals_v2n=int((n2c["var"] == n2c.n2_win).sum()), v1_and_v2n=len(both),
                             v1_equals_v2n=int((both.v1_win == both.n2_win).sum()),
                             ssr_picks_goal=int((q["var"] == 9).sum())))
    return pd.DataFrame(rows)


def t10_goal_rule(runs):
    """Role of the rule `if (k==1 && lvar==goal_var) lvar=-1` (ibex_LSmear.cpp, F4 source, line 203): in the
    path-4 boxes of V2 (>= 2 bisectable variables), what V1, V2-N and SSR choose (y = variable 9 = goal)."""
    rows = []
    for (a, s), R in runs.items():
        m = R["m"]
        q = m[(m.path == 4) & (m.n_elig >= 2)]
        e = R["e"]
        own = e[(e.max_diam_x < 1e-5) & (e.path == 1)]
        r = dict(arm=a.upper(), seed=s, path4_decisions=len(q), act1_none_above=int((q.act_case == 1).sum()),
                 act2_only_y=int((q.act_case == 2).sum()), v1_chooses=int((q.v1_win != -1).sum()),
                 v1_chooses_y=int((q.v1_win == 9).sum()),
                 v1_chooses_y_with_act2=int(((q.v1_win == 9) & (q.act_case == 2)).sum()),
                 v1_k_when_y_median=q[q.v1_win == 9].v1_k.median() if (q.v1_win == 9).any() else np.nan,
                 v2n_chooses=int((q.n2_win != -1).sum()), v2n_chooses_y=int((q.n2_win == 9).sum()),
                 ssr_chooses_y=int((q["var"] == 9).sum()),
                 own_lp_decisions_below_1e5=len(own), own_lp_below_1e5_choose_y=int((own["var"] == 9).sum()))
        rows.append(r)
    return pd.DataFrame(rows)


def t8_loup(runs):
    rows = []
    for (a, s), R in runs.items():
        e = R["e"]
        ssr = e.path.isin(L.SSR_PATHS).to_numpy()
        sub = (e.max_diam_x < L.SUBPREC).to_numpy()
        for th in (-0.80, -0.86, GOOD_LOUP, -0.8655, -0.8659):
            i = L.first_row(e.loup < th)
            k = i if i is not None else len(e)
            rows.append(dict(arm=a.upper(), seed=s, loup_below=f"{th:g}", first_row=i, ssr_rows_before=int(ssr[:k].sum()),
                             lp_rows_before=int((~ssr[:k]).sum()), subprec_rows_before=int(sub[:k].sum())))
    return pd.DataFrame(rows)


def t9_compare():
    """Same indicators on hs108 (F5-2), bearing (F4-1 logs) and launch (F4-2 logs). Complete logged runs."""
    specs = [("hs108", L.D52, SEEDS, None)]
    specs += [("bearing", "../lsmear_f4/data", (1, 2, 3), "medium__bearing__s{}"),
              ("launch", "../lsmear_f4/data/f42", (1, 2, 3), "medium__launch__s{}")]
    rows = []
    for inst, base, seeds, pat in specs:
        prev = {}
        for a in ARMS:
            for s in seeds:
                nm = pat.format(s) if pat else None
                e = L.e1(a, inst, s, base=base, name=nm)
                d = L.dual(a, inst, s, "dec", base=base, name=nm)
                v = L.dual(a, inst, s, "v2n", base=base, name=nm)
                m = d.merge(v[["dec", "act_case", "max_x_ratio"]], on="dec").merge(
                    e[["row", "path", "max_diam_x"]], left_on="bis", right_on="row")
                gv = int(d.n.iloc[0]) - 1
                vv = L.dual(a, inst, s, "var", base=base, name=nm)
                x = vv[(vv.j != gv) & (vv.elig == 1) & (vv.w > 0) & (vv.V2 > 0)]
                lw = np.log10(x.w.to_numpy())
                k = (lw > -12) & (lw < -3)
                p4 = m[m.path == 4]
                sig = tuple(e[["node", "var"]].itertuples(index=False, name=None))
                same = [t for t, sg in prev.items() if sg == sig]
                prev[(a, s)] = sig
                rows.append(dict(
                    instance=inst, arm=a.upper(), seed=s, identical_to=(f"{same[0][0].upper()} s{same[0][1]}" if same else ""),
                    bisections=len(e), share_ssr=e.path.isin(L.SSR_PATHS).mean(), share_path3=(e.path == 3).mean(),
                    share_path4=(e.path == 4).mean(), path4_decisions=len(p4),
                    path4_act1_none_above=(p4.act_case == 1).mean() if len(p4) else np.nan,
                    path4_act2_only_y=(p4.act_case == 2).mean() if len(p4) else np.nan,
                    path4_box_ge_1e3=(p4.max_diam_x >= 1e-3).mean() if len(p4) else np.nan,
                    path4_box_1e6_1e3=((p4.max_diam_x >= 1e-6) & (p4.max_diam_x < 1e-3)).mean() if len(p4) else np.nan,
                    path4_box_lt_1e6=(p4.max_diam_x < 1e-6).mean() if len(p4) else np.nan,
                    path4_median_max_x_ratio=p4.max_x_ratio.median() if len(p4) else np.nan,
                    path4_v1_would_choose=(p4.v1_win != -1).mean() if len(p4) else np.nan,
                    rows_subprec=int((e.max_diam_x < L.SUBPREC).sum()),
                    v2_x_score_loglog_slope=np.polyfit(lw[k], np.log10(x.V2.to_numpy()[k]), 1)[0] if k.sum() > 20 else np.nan))
    return pd.DataFrame(rows)


def figures(runs, curves):
    dash = {2: "", 3: "7,4", 4: "2,3"}
    # F1: share of bisections decided by the LP, by box width (decades of max_diam_x)
    ser = []
    for (a, s), R in runs.items():
        e = R["e"]
        lw = np.floor(np.log10(np.maximum(e.max_diam_x.to_numpy(), 1e-300)))
        lw = np.clip(lw, -17, 0)
        df = pd.DataFrame(dict(b=lw, lp=(e.path == 1).to_numpy()))
        g = df.groupby("b").agg(n=("lp", "size"), lp=("lp", "mean"))
        g = g[g.n >= 10]
        ser.append(dict(label=f"{a.upper()} s{s}", x=g.index + 0.5, y=100 * g.lp, color=L.COL[a.upper()], dash=dash[s]))
    L.svg_lines(f"{OUT}/f1_lp_share_by_width.svg", ser,
                "hs108: bisecciones decididas por el LP según el ancho de la caja",
                "ancho máximo de la caja (max_diam_x, década)", "% decidido por LSmear-LP",
                note="Décadas con >= 10 bisecciones. Bajo ~1e-5 V2 nunca decide por LP (todo SSR); V1 sí en parte.",
                xlab=L.pow10, ylab=lambda t: f"{t:g} %", ylim=(-3, 103), legend="list")
    # F2: x-variable scores against their width (log-log, medians per decade; V1 also its 90th percentile)
    ser = []
    cx, med, p90 = curves[("v2", "V2")]
    ser.append(dict(label="V2: mediana", x=cx, y=med, color=L.COL["V2"]))
    cx, med, p90 = curves[("v1", "V1")]
    ser.append(dict(label="V1: mediana", x=cx, y=med, color=L.COL["V1"]))
    ser.append(dict(label="V1: percentil 90", x=cx, y=p90, color=L.COL["V1"], dash="7,4"))
    L.svg_lines(f"{OUT}/f2_x_scores_vs_width.svg", ser,
                "hs108: puntaje de las variables x frente a su ancho w",
                "ancho de la variable w (escala log)", "puntaje (escala log)",
                note="Muestras .var de las corridas de cada brazo (3 semillas). V2 ~ 0,7 w^2; V1 conserva términos ~ w.",
                xlab=L.pow10, ylab=L.pow10, hlines=((np.log10(THR), "umbral absoluto 1e-10"),))
    # F3: cumulative SSR bisections along the search, with the row where the loup first drops below -0.865
    ser, marks = [], []
    for (a, s), R in runs.items():
        e = R["e"]
        c = np.cumsum(e.path.isin(L.SSR_PATHS).to_numpy())
        ser.append(dict(label=f"{a.upper()} s{s}", x=np.arange(len(e)), y=c, color=L.COL[a.upper()], dash=dash[s]))
        i = L.first_row(e.loup < GOOD_LOUP)
        if i is not None:
            marks.append((i, c[i], L.COL[a.upper()]))
    L.svg_lines(f"{OUT}/f3_cumulative_ssr.svg", ser, "hs108: bisecciones SSR acumuladas a lo largo de la búsqueda",
                "bisección (orden de ejecución)", "bisecciones SSR acumuladas",
                note="Punto: primera bisección con loup < -0,865. Casi todo el SSR ocurre antes de ese punto.",
                marks=marks, legend="list")


def main():
    timed = L.results(["results/f52/timed_D.tsv"])
    timed = timed[timed.file.str.contains("hs108")]
    runs = load()
    tabs = {"t1_runs": t1_runs(runs, timed), "t2_excess": t2_excess(runs), "t3_bands": t3_bands(runs)}
    tabs["t4_scaling"], curves = t4_scaling(runs)
    tabs["t5_dives"] = t5_dives(runs)
    tabs["t6_chains"] = t6_chains(runs)
    tabs["t7_samebox"] = t7_samebox(runs)
    tabs["t8_loup"] = t8_loup(runs)
    tabs["t9_compare"] = t9_compare()
    tabs["t10_goal_rule"] = t10_goal_rule(runs)
    figures(runs, curves)
    with open(f"{OUT}/summary.md", "w") as f:
        f.write("# F6-0 hs108: tables (generated by f60/f60_hs108.py; descriptive, after F5-2)\n\n")
        for k, t in tabs.items():
            t.to_csv(f"{OUT}/{k}.csv", index=False)
            f.write(f"## {k}\n\n{L.md_table(t)}\n\n")
    L.write_manifest(OUT)
    print(open(f"{OUT}/summary.md").read())


if __name__ == "__main__":
    main()
