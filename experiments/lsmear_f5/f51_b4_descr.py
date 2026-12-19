"""F5-1, exploratory descriptive analysis E-B4 (F5-1_DECISIONES_PASO2.md section 3).

Run from experiments/:
  python3 -I lsmear_f5/f51_b4_descr.py <outdir> <plan.csv> <resultdir> [--exclusions FILE] [--permute SEED]

B4 leaves out of the Delta of -log Vrem the (box, repetition) pairs where a choice removes all the volume (both children
eliminated at level 1; subtree closed within the 16 bisections at level 2). This script reports those pairs separately:
only e1 removes it, only e2 removes it, both, neither. Descriptive only: no test, no interval, no verdict; the frozen
analyzer f51_analyze.py is imported and not modified, and its results are not changed.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f51_analyze as A  # noqa: E402

CATS = ("solo_e1", "solo_e2", "ambas", "ninguna")


def exclusions_like_analyzer(b, exclusions):
    """same exclusion reasons and primary set as f51_analyze.run_analysis (PREREG sections 2 and 12)"""
    reason = pd.Series("", index=b.index, dtype=object)
    reason[b.row.isna()] = "not reached"
    reason[(reason == "") & (b.valid != 1)] = "I5 validation"
    reason[(reason == "") & ((b.fail > 0) | (b.nobis > 0))] = "I8 failure"
    if exclusions is not None and len(exclusions):
        ex = exclusions.set_index("box_id").reason
        m = (reason == "") & b.box_id.isin(ex.index)
        reason[m] = b.box_id[m].map(ex)
    b["excl"] = reason
    G = b.L_ymax - b.y_lb
    b["ubG"] = b.has_ub.astype(bool) & np.isfinite(G) & (G > 0)
    cnt = b[(b.stratum == "X") & b.ubG].groupby(["inst", "tree"]).size()
    pairs = set(cnt[cnt >= 20].index)
    b["primary"] = [(s == "X") and u and ((i, t) in pairs) for s, u, i, t in zip(b.stratum, b.ubG, b.inst, b.tree)]
    return b


def pairs_level1(l1):
    t = l1[l1.replay == 0]
    t = t[t.status != -9]
    g = t.groupby(["box_id", "choice", "rep"])
    full = g.status.apply(lambda s: bool(len(s) == 2 and s.isin(A.ELIM).all()))
    return full.unstack("choice")


def pairs_level2(l2):
    t = l2[(l2.replay == 0) & (l2.ok == 1)]
    full = (t.set_index(["box_id", "choice", "rep"]).k_close >= 0)
    return full.unstack("choice")


def categorize(p):
    p = p.dropna()
    a, c = p[1].astype(bool), p[2].astype(bool)
    cat = np.select([a & ~c, ~a & c, a & c], ["solo_e1", "solo_e2", "ambas"], "ninguna")
    return pd.DataFrame({"cat": cat}, index=p.index).reset_index()


def describe(cp, bset, label):
    """cp: (box_id, rep, cat) of the boxes in bset"""
    cp = cp[cp.box_id.isin(bset.box_id)]
    out = {"conjunto": label, "cajas": int(bset.box_id.nunique()), "parejas": int(len(cp))}
    if not len(cp):
        return out
    out["conteo"] = {k: int((cp.cat == k).sum()) for k in CATS}
    out["proporcion"] = {k: float((cp.cat == k).mean()) for k in CATS}
    out["cajas_con_al_menos_una"] = {k: int(cp[cp.cat == k].box_id.nunique()) for k in CATS}
    # per box: share of its pairs in each category, then the hierarchy of theta (equal weight per instance)
    share = pd.crosstab(cp.box_id, cp.cat, normalize="index").reindex(columns=CATS, fill_value=0.0)
    bb = bset.set_index("box_id").loc[share.index].reset_index()
    D = A.Data(bb.assign(**{k: share[k].to_numpy() for k in CATS}))
    out["proporcion_igual_peso_por_instancia"] = {k: float(D.theta(D.df[k].to_numpy(float))) for k in CATS}
    by_tree = {}
    for T in ("V1", "V2"):
        s = cp.merge(bset[["box_id", "tree"]], on="box_id")
        s = s[s.tree == T]
        if len(s):
            by_tree[T] = dict(parejas=int(len(s)), **{k: float((s.cat == k).mean()) for k in CATS})
    out["por_arbol"] = by_tree
    per = cp.merge(bset[["box_id", "inst"]], on="box_id").groupby("inst").cat.value_counts().unstack(fill_value=0)
    per = per.reindex(columns=CATS, fill_value=0)
    out["por_instancia"] = {i: {k: int(r[k]) for k in CATS} for i, r in per.iterrows()}
    out["instancias_solo_e1_mayor"] = int((per.solo_e1 > per.solo_e2).sum())
    out["instancias_solo_e1_menor"] = int((per.solo_e1 < per.solo_e2).sum())
    out["instancias_solo_e1_igual"] = int((per.solo_e1 == per.solo_e2).sum())
    return out


def fmt(o):
    lines = [f"  [{o['conjunto']}] cajas {o['cajas']}, parejas (caja, repetición) {o['parejas']}"]
    if "conteo" not in o:
        return lines
    lines.append("    conteo: " + ", ".join(f"{k} {o['conteo'][k]}" for k in CATS))
    lines.append("    proporción de parejas: " + ", ".join(f"{k} {o['proporcion'][k]:.4f}" for k in CATS))
    lines.append("    proporción con igual peso por instancia: "
                 + ", ".join(f"{k} {o['proporcion_igual_peso_por_instancia'][k]:.4f}" for k in CATS))
    lines.append("    cajas con al menos una pareja: "
                 + ", ".join(f"{k} {o['cajas_con_al_menos_una'][k]}" for k in CATS))
    for T, v in o["por_arbol"].items():
        lines.append(f"    árbol {T} ({v['parejas']} parejas): " + ", ".join(f"{k} {v[k]:.4f}" for k in CATS))
    lines.append(f"    instancias con solo_e1 > solo_e2: {o['instancias_solo_e1_mayor']}, <: "
                 f"{o['instancias_solo_e1_menor']}, =: {o['instancias_solo_e1_igual']}")
    for i, v in o["por_instancia"].items():
        lines.append(f"      {i}: " + ", ".join(f"{k} {v[k]}" for k in CATS))
    return lines


def main():
    a = sys.argv[1:]
    outdir, plan_csv, resdir = a[:3]
    exc = a[a.index("--exclusions") + 1] if "--exclusions" in a else None
    permute = int(a[a.index("--permute") + 1]) if "--permute" in a else None
    os.makedirs(resdir, exist_ok=True)
    b, l1, l2 = A.load(outdir, plan_csv, permute)
    b = exclusions_like_analyzer(b, A.read_csv(exc) if exc else None)
    ok = b[(b.excl == "") & (b.coincide != 1)]  # e1 = e2: no probe, outside this analysis
    sets = [("X principal (estrato X, conjunto I, UB y G > 0)", ok[ok.primary]),
            ("Y con UB y G > 0", ok[(ok.stratum == "Y") & ok.ubG]),
            ("N", ok[ok.stratum == "N"]),
            ("sin UB", ok[~ok.has_ub.astype(bool)])]
    res = {"permuted": permute, "excluidas": b.excl[b.excl != ""].value_counts().to_dict(),
           "coinciden_e1_e2_sin_sonda": int(((b.excl == "") & (b.coincide == 1)).sum())}
    lines = ["# F5-1, análisis descriptivo E-B4 (EXPLORATORIO; no cambia métricas ni veredicto)"
             + (f" -- ETIQUETAS PERMUTADAS (semilla {permute})" if permute is not None else ""),
             f"excluidas: {res['excluidas']}; cajas con e1 = e2 (sin sondear, fuera de este análisis): "
             f"{res['coinciden_e1_e2_sin_sonda']}"]
    for lvl, pairs, title in (("nivel1", pairs_level1(l1), "Nivel 1 (repeticiones 0-7): ambas hijas eliminadas"),
                              ("nivel2", pairs_level2(l2), "Nivel 2 (repeticiones 0-3): subárbol cerrado en <= 16")):
        cp = categorize(pairs)
        lines.append(f"\n## {title}")
        res[lvl] = []
        for label, s in sets:
            o = describe(cp, s, label)
            res[lvl].append(o)
            lines += fmt(o)
    with open(f"{resdir}/b4_descr.json", "w") as fh:
        json.dump(res, fh, indent=1)
    with open(f"{resdir}/b4_descr.txt", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
