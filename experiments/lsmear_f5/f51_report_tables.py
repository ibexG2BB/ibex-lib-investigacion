"""F5-1: markdown tables of the analysis (presentation only; every number comes from analysis.json of f51_analyze.py).

Run from experiments/:
  python3 -I lsmear_f5/f51_report_tables.py <analysis.json> <plan.csv> <out.md> [exclusions.csv]
"""
import json
import math
import sys

import pandas as pd


def f(x, nd=4, sign=True):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def ci(c, nd=4):
    return "—" if not c else f"[{f(c[0], nd)}, {f(c[1], nd)}]"


def main(js, plan_csv, out, exc=None):
    d = json.load(open(js))
    plan = pd.read_csv(plan_csv)
    fam = plan.groupby("inst").family.first()
    L = []
    if d.get("stopped"):
        L.append("**El análisis se detuvo por la regla de pérdidas.** " + json.dumps(d.get("loss_rule")))
        open(out, "w").write("\n".join(L) + "\n")
        return
    P = d["P"]
    L.append("### Métricas principales (estrato X, conjunto 𝓘)\n")
    L.append("| Métrica | θ | IC95 | IC90 | p bootstrap | p cambio de signo | Holm (boot / signo) | Significativa | Categoría |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for nm in ("P-A", "P-B"):
        r = P[nm]
        L.append(f"| {nm} | {f(r['theta'])} | {ci(r['ci95'])} | {ci(r['ci90'])} | {r['p_boot']:.4f} | {r['p_flip']:.4f} | "
                 f"{'sí' if r['holm_boot'] else 'no'} / {'sí' if r['holm_flip'] else 'no'} | "
                 f"{'sí' if r['significant'] else 'no'} | {r['category']} |")
    L.append(f"\nVeredicto global: **{d['verdict']}**" + (f" ({d['verdict_note']})" if d["verdict_note"] else "")
             + f". Cajas: {P['P-A']['n_boxes']} (P-A), {P['P-B']['n_boxes']} (P-B); instancias: {P['P-A']['n_units']}.")
    L.append("\n### Robustez R1-R5 (para el signo observado de θ)\n")
    L.append("| Métrica | Signo | θ_V1 | θ_V2 | R1 | θ_fam | R2 | LOFO mín / máx | R3 | instancias con el signo / necesarias | R4 | θ sin num_flag | R5 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for nm in ("P-A", "P-B"):
        r = P[nm]
        s = "+" if r["theta"] > 0 else "−"
        rb = r["robust_pos"] if r["theta"] > 0 else r["robust_neg"]
        lo = list(rb["theta_leave_family_out"].values())
        L.append(f"| {nm} | {s} | {f(rb['theta_V1'])} | {f(rb['theta_V2'])} | {'sí' if rb['R1'] else 'no'} | "
                 f"{f(rb['theta_fam'])} | {'sí' if rb['R2'] else 'no'} | {f(min(lo))} / {f(max(lo))} | "
                 f"{'sí' if rb['R3'] else 'no'} | {rb['n_sign']} / {rb['n_need']} | {'sí' if rb['R4'] else 'no'} | "
                 f"{f(rb['theta_no_numflag'])} | {'sí' if rb['R5'] else 'no'} |")
    L.append("\n### Control A/A\n")
    L.append("| Control | θ | IC95 | p bootstrap | p cambio de signo | Ambas rechazan |")
    L.append("|---|---|---|---|---|---|")
    for nm, r in d["AA"].items():
        if r:
            L.append(f"| {nm} | {f(r['theta'])} | {ci(r['ci95'])} | {r['p_boot']:.4f} | {r['p_flip']:.4f} | "
                     f"{'sí' if r['both_reject'] else 'no'} |")
    a = d["attribution"]
    L.append("\n### Atribución (§9)\n")
    L.append(f"Calificativo: {a['qualifier']}.\n")
    L.append("| Cantidad | Estimación | IC95 | Nota |")
    L.append("|---|---|---|---|")
    m1 = a.get("M1")
    if m1:
        L.append(f"| M1 (lejana − cercana, e1) | {f(m1['theta'])} | {ci(m1['ci95'])} | se cumple si IC95 > 0: "
                 f"{'sí' if a['M1_holds'] else 'no'}; {m1['n_boxes']} cajas |")
    for k in ("M2_d16", "M2_d"):
        m = a.get(k)
        if m and "beta" in m:
            L.append(f"| {k} β(bshare) | {f(m['beta1'])} | {ci(m['ci95'])} | signo {m['sign']}; n = {m['n']}; "
                     f"sin covariables {m['excluded_no_covariates']}; β(lw, lm, ld) = "
                     f"{', '.join(f(x) for x in m['beta'][1:])} |")
    sec = d.get("secondary", {})
    L.append("\n### Secundarias del estrato X (§10)\n")
    L.append("| Métrica | θ | IC95 | p bootstrap | SESOI |")
    L.append("|---|---|---|---|---|")
    ses = {"elim": 0.05, "nlv": 0.01, "nlv16": 0.01}
    for k in ("elim", "nlv", "fmean", "d1", "d2", "d4", "d8", "nlv16", "closed16", "nopen16", "kclose", "switch"):
        r = sec.get(k)
        if r:
            L.append(f"| {k} | {f(r['theta'])} | {ci(r['ci95'])} | {r['p_boot']:.4f} | {ses.get(k, '—')} |")
    for col in ("d", "d16"):
        nm = "P-A" if col == "d" else "P-B"
        L.append(f"\n### Heterogeneidad de {nm} (θ_i con IC95 dentro de la instancia, solo segunda etapa)\n")
        fb = sec.get(f"{col}_family_bootstrap")
        t1, t2 = sec.get(f"{col}_tree_V1"), sec.get(f"{col}_tree_V2")
        wt = sec.get(f"{col}_without_top2", {})
        L.append(f"- Bootstrap por familias: θ = {f(fb['theta']) if fb else '—'}, IC95 {ci(fb['ci95']) if fb else '—'}.")
        L.append(f"- Árbol V1: θ = {f(t1['theta']) if t1 else '—'}, IC95 {ci(t1['ci95']) if t1 else '—'}; "
                 f"árbol V2: θ = {f(t2['theta']) if t2 else '—'}, IC95 {ci(t2['ci95']) if t2 else '—'}; "
                 f"D = θ_V1 − θ_V2 = {f(sec.get(f'{col}_D_V1_minus_V2'))}.")
        L.append(f"- Sin las dos instancias de mayor |θ_i| ({', '.join(wt.get('dropped', []))}): θ = {f(wt.get('theta'))}.")
        L.append(f"- Fracción de cajas con Δ_b = 0 exacto: {f(sec.get(f'{col}_frac_exact_zero'), 3, False)}.")
        bw = sec.get(f"{col}_by_width", {})
        if bw:
            L.append("- Según el ancho: " + "; ".join(f"{k}: θ = {f(v['theta'])} (n = {v['n']})" for k, v in bw.items())
                     + ".")
        L.append("\n| Instancia | Familia | θ_i | IC95 dentro de la instancia |")
        L.append("|---|---|---|---|")
        for inst, (t, lo, hi) in sec.get(f"{col}_per_instance", {}).items():
            L.append(f"| {inst} | {fam.get(inst, '?')} | {f(t)} | [{f(lo)}, {f(hi)}] |")
        het = pd.Series({k: v[0] for k, v in sec.get(f"{col}_per_instance", {}).items()})
        if len(het):
            byfam = het.groupby(fam.reindex(het.index).values).agg(["mean", "size"])
            L.append(f"\nPor familia (media simple de θ_i; instancias):\n")
            L.append("| Familia | media de θ_i | instancias |")
            L.append("|---|---|---|")
            for fm, r in byfam.sort_values("mean").iterrows():
                L.append(f"| {fm} | {f(r['mean'])} | {int(r['size'])} |")
            L.append(f"\nSignos de θ_i: {int((het > 0).sum())} positivos, {int((het < 0).sum())} negativos, "
                     f"{int((het == 0).sum())} nulos.")
    for k in ("crn_var_ratio_L1", "crn_var_ratio_L2"):
        if k in sec:
            L.append(f"\n{k} (var Δ emparejada / var A/A): {f(sec[k], 3, False)}")
    y = d.get("stratum_Y", {})
    L.append("\n### Estrato Y (secundario)\n")
    L.append(f"Pares (instancia, árbol) con ≥ 10 cajas Y con UB: {len(y.get('pairs', []))}; cajas: {y.get('n_boxes')}.")
    if "results" in y:
        L.append("\n| Métrica | θ | IC95 | IC90 | p bootstrap | p cambio de signo | Categoría |")
        L.append("|---|---|---|---|---|---|---|")
        for nm, r in y["results"].items():
            L.append(f"| {nm} | {f(r['theta'])} | {ci(r['ci95'])} | {ci(r['ci90'])} | {r['p_boot']:.4f} | "
                     f"{r['p_flip']:.4f} | {r['category']} |")
        L.append(f"\nVeredicto descriptivo del estrato Y: {y['verdict'][0]}" + (f" ({y['verdict'][1]})" if y['verdict'][1] else ""))
    n = d.get("stratum_N", {})
    L.append(f"\n### Estrato N (descriptivo)\n\nCajas {n.get('n')}, con e1 = e2 {n.get('coincide')}.\n")
    L.append("| Instancia | cajas | media Δd | media Δd16 | media Δd′ |")
    L.append("|---|---|---|---|---|")
    for i, v in n.get("per_instance", {}).items():
        L.append(f"| {i} | {v['n']} | {f(v['d'])} | {f(v['d16'])} | {f(v['dp'])} |")
    nu = d.get("no_ub", {})
    L.append(f"\n### Cajas sin UB (§11, descriptivo)\n\nCajas {nu.get('n')}; con UB y G ≤ 0 excluidas: "
             f"{nu.get('with_ub_G_le_0_excluded')}.\n")
    L.append("| Instancia | cajas | Δd′ | Δelim | Δ(−log Vrem) | Δd′16 | Δcierre |")
    L.append("|---|---|---|---|---|---|---|")
    for i, v in nu.get("per_instance", {}).items():
        L.append(f"| {i} | {v['n']} | {f(v.get('dp'))} | {f(v.get('elim'))} | {f(v.get('nlv'))} | {f(v.get('dp16'))} | "
                 f"{f(v.get('closed16'))} |")
    L.append(f"\nExclusiones: {d.get('exclusions')}; pérdidas: {d.get('loss_rule')}; parejas con −log Vrem = +∞ "
             f"(tríos con ambas hijas eliminadas, nivel 1): {d.get('n_both_eliminated_L1')}; máx |G sonda − G plan| = "
             f"{d.get('G_probe_vs_plan_maxdiff')}.")
    open(out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:5])
