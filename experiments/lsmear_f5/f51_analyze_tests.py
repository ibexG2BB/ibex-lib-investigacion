"""Synthetic tests of f51_analyze.py (F5-1, step 1). No IBEX run, no real data: every table is generated here with a
known effect, and the decision rules of PREREG_F5-1.md (sections 6-12) must give the expected category.

Run from experiments/:  python3 -I lsmear_f5/f51_analyze_tests.py [B]
"""
import math
import sys
import os

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f51_analyze as A  # noqa: E402

B = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
CPS = A.CPS
FAILS = []


def check(name, cond, info=""):
    print(f"  [{'ok' if cond else 'FAIL'}] {name}" + (f"  ({info})" if info else ""))
    if not cond:
        FAILS.append(name)


def make(seed=0, n_inst=18, n_fam=14, per_cell=14, eff=None, eff16=None, sd_box=0.05, sd_rep=0.02,
         tree_eff=None, m1=0.0, slope16=0.0, aa_shift=0.0, numflag_eff=None, extra_noub=0, extra_y=0, extra_n=0):
    """One synthetic F5-1 data set. eff[i], eff16[i]: true Delta of d and d16 in instance i (same in both trees unless
    tree_eff[(i, T)] is given). m1: far-minus-near gap of e1 (x*_j1 in the left half). slope16: dependence of the
    Delta of d16 on bshare. aa_shift: e1 reps 1-3 shifted (miscalibration). numflag_eff: (fraction, Delta) of boxes
    with num_flag whose Delta is replaced."""
    rng = np.random.default_rng(seed)
    insts = [f"i{k:02d}" for k in range(n_inst)]
    fam = {i: f"f{min(k, n_fam - 1):02d}" for k, i in enumerate(insts)}  # the last instances share a family
    eff = eff if eff is not None else np.zeros(n_inst)
    eff16 = eff16 if eff16 is not None else eff
    plan, box, l1, l2, var = [], [], [], [], []
    bid = 0
    for k, i in enumerate(insts):
        for T in ("V1", "V2"):
            for s in (1, 2, 3):
                strata = ["X"] * per_cell + ["Y"] * extra_y + ["N"] * extra_n + ["Xnoub"] * extra_noub
                for st in strata:
                    bid += 1
                    name = f"{i}|{T}|s{s}|r{bid}"
                    has_ub = st != "Xnoub"
                    stratum = "X" if st == "Xnoub" else st
                    nf = 0
                    e_d, e_16 = eff[k], eff16[k]
                    if tree_eff is not None and (i, T) in tree_eff:
                        e_d, e_16 = tree_eff[(i, T)]
                    bshare = rng.random()
                    if numflag_eff is not None and rng.random() < numflag_eff[0]:
                        nf = 1
                        e_d = e_16 = numflag_eff[1]
                    e_16 = e_16 + slope16 * (bshare - 0.5)
                    bn = rng.normal(0, sd_box)
                    bn16 = rng.normal(0, sd_box)
                    ymax = 1.0 if has_ub else np.inf
                    plan.append(dict(box_id=name, inst=i, family=fam[i], tree=T, seed=s, stratum=stratum, dec=bid,
                                     depth=int(rng.integers(1, 40)), has_ub=has_ub, num_flag=nf, primary_X=0,
                                     G=1.0 if has_ub else np.nan, L_ymax=ymax, y_lb=0.0))
                    e1v, e2v = 1, 2
                    box.append(dict(box_id=name, row=bid, node=bid, valid=1, reason="", path=1, chosen=e1v, e1=e1v,
                                    e2=e2v, ssr=-1, ssr_bisectable=-1, coincide=0, lb_p=0.0, yub_p=2.0, ymax=ymax,
                                    loup=ymax, nmask=5, logvol_p=0.0, nobis=0, n_l1=32, n_l2=8, fail=0, cpu_box_s=0.0))
                    for c in (1, 2):
                        for r in range(8):
                            v = 0.4 + bn + rng.normal(0, sd_rep) + (e_d if c == 1 else 0.0)
                            if c == 1 and 1 <= r <= 3:
                                v += aa_shift
                            # e1: far (right, since x*_j1 is in the left half) minus near (left) = m1, while
                            # d = min(f_L, f_R) keeps the value v (so the effect on d stays e_d)
                            g = m1 if c == 1 else 0.0
                            for side, lb in ((0, v + max(0.0, -g)), (1, v + max(0.0, g))):
                                lb = min(max(lb, 0.001), 0.999)
                                l1.append((name, c, c, r, 0, side, 0, lb, 2.0, math.log(0.5) - lb / 5, 1.0, -1))
                        for r in range(4):
                            v16 = 0.5 + bn16 + rng.normal(0, sd_rep) + (e_16 if c == 1 else 0.0)
                            v16 = min(max(v16, 0.001), 0.999)
                            row = [name, c, c, r, 0, 1]
                            for kk in CPS:
                                row += [v16 * kk / 16, 3, 0, kk, -0.1 * kk - v16]
                            row += [-1, 16, 0, 3 - c, 3 - c, 0, 0.0, 0, 0.0, 1.0]
                            l2.append(row)
                    var.append(dict(dec=bid, j=1, lb=0.0, ub=1.0, w=1.0, x=0.2, rc=bshare, N_lo=-(1 - bshare),
                                    N_hi=1 - bshare, V2=1.0 + rng.random(), inst=i, tree=T, seed=s))
                    var.append(dict(dec=bid, j=2, lb=0.0, ub=1.0, w=0.5 + rng.random(), x=0.5, rc=0.0, N_lo=-1, N_hi=1,
                                    V2=1.0 + rng.random(), inst=i, tree=T, seed=s))
    l1 = pd.DataFrame(l1, columns=["box_id", "choice", "var", "rep", "replay", "side", "status", "lb", "yub", "logvol",
                                   "cpu_us", "split_match"])
    cols = ["box_id", "choice", "var", "rep", "replay", "ok"]
    for kk in CPS:
        cols += [f"minlb_{kk}", f"nopen_{kk}", f"nterm_{kk}", f"nbis_{kk}", f"logvol_{kk}"]
    cols += ["k_close", "nbis_total", "n_nobis", "first_var_L", "first_var_R", "init_status_L", "init_lb_L",
             "init_status_R", "init_lb_R", "cpu_us"]
    l2 = pd.DataFrame(l2, columns=cols)
    return pd.DataFrame(plan), pd.DataFrame(box), l1, l2, pd.DataFrame(var)


def analyse(data, permute=None, full=False, exclusions=None, min_inst=15, mutate=None):
    plan, box, l1, l2, var = (x.copy() for x in data)
    if mutate:
        mutate(plan, box, l1, l2)
    b, l1, l2 = A.assemble(plan, box, l1, l2, var, permute)
    return A.run_analysis(b, l1, l2, B=B, min_x=20, min_inst=min_inst, exclusions=exclusions, log=lambda s: None,
                          full=full)


def cats(out):
    return A.base(out["P"]["P-A"]["category"]), A.base(out["P"]["P-B"]["category"]), out["verdict"]


def main():
    n = 18
    print("1. unit tests")
    check("sign-flip p, theta_i = (1,1,1): 2/8", abs(A.sign_flip_p([1, 1, 1]) - 0.25) < 1e-12)
    check("sign-flip p, theta_i = (1,-1): 1", abs(A.sign_flip_p([1, -1]) - 1.0) < 1e-12)
    check("Holm (0.01, 0.04): both rejected", A.holm(0.01, 0.04) == [True, True])
    check("Holm (0.03, 0.04): none rejected", A.holm(0.03, 0.04) == [False, False])
    check("Holm (0.02, 0.06): only the first", A.holm(0.02, 0.06) == [True, False])
    table = {("FAVORABLE", "FAVORABLE"): "FAVORABLE", ("EQUIVALENTE", "FAVORABLE"): "FAVORABLE",
             ("INCONCLUSO", "FAVORABLE"): "FAVORABLE", ("DESFAVORABLE", "FAVORABLE"): "INCONCLUSO",
             ("FAVORABLE", "DESFAVORABLE"): "INCONCLUSO", ("EQUIVALENTE", "DESFAVORABLE"): "DESFAVORABLE",
             ("INCONCLUSO", "DESFAVORABLE"): "DESFAVORABLE", ("DESFAVORABLE", "DESFAVORABLE"): "DESFAVORABLE",
             ("FAVORABLE", "EQUIVALENTE"): "EQUIVALENTE", ("EQUIVALENTE", "EQUIVALENTE"): "EQUIVALENTE",
             ("INCONCLUSO", "EQUIVALENTE"): "EQUIVALENTE", ("DESFAVORABLE", "EQUIVALENTE"): "EQUIVALENTE",
             ("FAVORABLE", "INCONCLUSO"): "INCONCLUSO", ("EQUIVALENTE", "INCONCLUSO"): "INCONCLUSO",
             ("INCONCLUSO", "INCONCLUSO"): "INCONCLUSO", ("DESFAVORABLE", "INCONCLUSO"): "INCONCLUSO"}
    okt = all(A.global_verdict(pa, pb)[0] == v for (pa, pb), v in table.items())
    check("global table (16 cells, PREREG section 8)", okt)
    check("notes: patrón diferido / ventaja inmediata que se invierte",
          A.global_verdict("DESFAVORABLE", "FAVORABLE")[1] == "patrón diferido"
          and A.global_verdict("FAVORABLE", "DESFAVORABLE")[1] == "ventaja inmediata que se invierte")

    print("2. FAVORABLE with the mechanism (M1 and M2(+)) -> 'atribuible'")
    d = make(1, eff=np.full(n, 0.06), m1=0.1, slope16=0.2)
    o = analyse(d, full=True)
    check("P-A, P-B, global = FAVORABLE", cats(o) == ("FAVORABLE", "FAVORABLE", "FAVORABLE"), str(cats(o)))
    check("qualifier 'atribuible a la presión de cota'", o["attribution"]["qualifier"].startswith("atribuible"),
          o["attribution"]["qualifier"])
    check("magnitude |theta| >= SESOI", "|theta| >= SESOI" in o["P"]["P-A"]["category"])
    check("secondary and descriptive parts run", "secondary" in o and "no_ub" in o)

    print("3. FAVORABLE without mechanism -> 'no atribuible'")
    o = analyse(make(2, eff=np.full(n, 0.06), m1=-0.1, slope16=0.0))
    check("global FAVORABLE", o["verdict"] == "FAVORABLE")
    check("qualifier 'no atribuible'", o["attribution"]["qualifier"] == "no atribuible",
          o["attribution"]["qualifier"])

    print("4. DESFAVORABLE, M2(-) -> 'la presión de cota engaña'")
    o = analyse(make(3, eff=np.full(n, -0.06), slope16=-0.3))
    check("P-A, P-B, global = DESFAVORABLE", cats(o) == ("DESFAVORABLE", "DESFAVORABLE", "DESFAVORABLE"), str(cats(o)))
    check("qualifier 'la presión de cota engaña'", o["attribution"]["qualifier"] == "la presión de cota engaña",
          o["attribution"]["qualifier"])

    print("4b. DESFAVORABLE with M2(+) -> 'sin atribución'")
    o = analyse(make(15, eff=np.full(n, -0.06), slope16=0.3))
    check("global DESFAVORABLE, qualifier 'sin atribución'", o["verdict"] == "DESFAVORABLE"
          and o["attribution"]["qualifier"] == "sin atribución", f"{o['verdict']} {o['attribution']['qualifier']}")

    print("4c. EQUIVALENTE and significant -> 'diferencia detectable pero trivial'")
    o = analyse(make(16, eff=np.full(n, 0.01), sd_box=0.005, sd_rep=0.002))
    check("P-A EQUIVALENTE (diferencia detectable pero trivial)",
          o["P"]["P-A"]["category"] == "EQUIVALENTE (diferencia detectable pero trivial)", o["P"]["P-A"]["category"])

    print("5. EQUIVALENTE (true Delta = 0, small noise)")
    o = analyse(make(4, eff=np.zeros(n), sd_box=0.01, sd_rep=0.005))
    check("global EQUIVALENTE", cats(o) == ("EQUIVALENTE", "EQUIVALENTE", "EQUIVALENTE"), str(cats(o)))

    print("6. INCONCLUSO, not significant (heterogeneous instances, mean 0)")
    het = np.random.default_rng(5).normal(0, 0.12, n)
    het -= het.mean()
    o = analyse(make(5, eff=het))
    check("global INCONCLUSO (no significativo)", o["verdict"] == "INCONCLUSO"
          and "no significativo" in o["P"]["P-A"]["category"], o["P"]["P-A"]["category"])

    print("7. R1 fails: positive in V1 trees, negative in V2 trees")
    te = {}
    for k in range(n):
        te[(f"i{k:02d}", "V1")] = (0.12, 0.12)
        te[(f"i{k:02d}", "V2")] = (-0.02, -0.02)
    o = analyse(make(6, tree_eff=te, sd_box=0.02))
    r = o["P"]["P-A"]
    check("P-A significant, R1 False, INCONCLUSO (significativo no robusto)",
          r["significant"] and not r["robust_pos"]["R1"] and "significativo no robusto" in r["category"],
          f"{r['category']}, R1={r['robust_pos']['R1']}")

    print("8. R4 fails: 8 instances +0.3, 10 instances -0.01")
    e = np.r_[np.full(8, 0.3), np.full(10, -0.01)]
    o = analyse(make(7, eff=e, sd_box=0.02))
    r = o["P"]["P-A"]
    check("R4 False (8 < 11), not FAVORABLE", not r["robust_pos"]["R4"] and A.base(r["category"]) != "FAVORABLE",
          f"{r['category']}, n_sign={r['robust_pos']['n_sign']}")

    print("9. R3 fails while R4 holds (one family drives the sign)")
    e = np.r_[np.full(2, 0.2), np.full(9, 0.001), np.full(7, -0.05)]
    data = make(8, eff=e, sd_box=0.0, sd_rep=0.0, n_fam=17)
    plan = data[0]
    plan.loc[plan.inst.isin(["i00", "i01"]), "family"] = "fBIG"
    o = analyse(data)
    r = o["P"]["P-A"]["robust_pos"]
    check("R3 False, R4 True", (not r["R3"]) and r["R4"], f"R3={r['R3']} R4={r['R4']}")

    print("10. R5 fails: the sign comes only from boxes with num_flag")
    o = analyse(make(9, eff=np.full(n, -0.01), numflag_eff=(0.2, 0.3), sd_box=0.01))
    r = o["P"]["P-A"]
    check("theta > 0 but R5 False, not FAVORABLE", r["theta"] > 0 and not r["robust_pos"]["R5"]
          and A.base(r["category"]) != "FAVORABLE", f"theta={r['theta']:.3f} R5={r['robust_pos']['R5']}")

    print("11. A/A safeguard: e1 reps 1-3 shifted -> miscalibrated, FAVORABLE becomes INCONCLUSO")
    o = analyse(make(10, eff=np.full(n, 0.06), aa_shift=0.05, sd_box=0.02))
    check("A/A rejects and global INCONCLUSO", o["miscalibrated"] and o["verdict"] == "INCONCLUSO",
          f"{o['verdict']} ({o['verdict_note']})")

    print("12. deferred pattern: P-A DESFAVORABLE, P-B FAVORABLE -> INCONCLUSO")
    o = analyse(make(11, eff=np.full(n, -0.06), eff16=np.full(n, 0.06)))
    check("INCONCLUSO 'patrón diferido'", o["verdict"] == "INCONCLUSO" and o["verdict_note"] == "patrón diferido",
          f"{cats(o)} {o['verdict_note']}")

    print("13. loss rules (PREREG section 12) and exclusions")
    base_data = make(12, eff=np.full(n, 0.06))

    def lose_frac(f):
        def m(plan, box, l1, l2):
            rng = np.random.default_rng(0)
            idx = rng.choice(len(box), int(f * len(box)), replace=False)
            box.loc[idx, "fail"] = 1
        return m

    o = analyse(base_data, mutate=lose_frac(0.11))
    check("11 % of the primary boxes lost -> STOP", o["stopped"] and o["loss_rule"]["frac"] > 0.10)
    o = analyse(base_data, mutate=lose_frac(0.05))
    check("5 % lost -> no stop, lost boxes not replaced",
          (not o["stopped"]) and o["loss_rule"]["lost"] == int(0.05 * 18 * 2 * 3 * 14)
          and o["P"]["P-A"]["n_boxes"] == o["loss_rule"]["primary_boxes"] - o["loss_rule"]["lost"],
          f"lost={o['loss_rule']['lost']} n={o['P']['P-A']['n_boxes']}")

    def lose_pair(plan, box, l1, l2):
        box.loc[box.box_id.str.startswith("i03|V2|"), "valid"] = 0

    o = analyse(base_data, mutate=lose_pair)
    check("a whole (instance, tree) of I lost -> STOP", o["stopped"] and o["loss_rule"]["whole_pairs_lost"] ==
          [("i03", "V2")], str(o["loss_rule"]["whole_pairs_lost"]))

    def lose_inst(plan, box, l1, l2):
        for i in ("i00", "i01", "i02", "i03"):
            box.loc[box.box_id.str.startswith(i + "|"), "fail"] = 1

    o = analyse(base_data, mutate=lose_inst, min_inst=15)
    check("fewer than 15 instances left -> STOP", o["stopped"] and o["loss_rule"]["instances_left"] == 14)
    exc = pd.DataFrame({"box_id": [b for b in base_data[1].box_id[:5]], "reason": "I1 run excluded"})
    o = analyse(base_data, exclusions=exc)
    check("exclusion list applied (reason counted)", o["exclusions"].get("I1 run excluded") == 5, str(o["exclusions"]))

    print("14. boxes without UB and with G <= 0 stay out of the primary analysis")
    d14 = make(13, eff=np.full(n, 0.06), extra_noub=2)

    def g0(plan, box, l1, l2):
        m = plan.index[:3]
        plan.loc[m, "L_ymax"] = -1.0  # UB with G <= 0
    o = analyse(d14, mutate=g0, full=True)
    nprim = 18 * 2 * 3 * 14 - 3
    check("primary boxes = X with UB and G > 0", o["n_primary_plan"] == nprim, f"{o['n_primary_plan']} vs {nprim}")
    check("no-UB descriptive part computed (d' with G' = width of y)", o["no_ub"]["n"] == 18 * 2 * 3 * 2
          and all("dp" in v for v in o["no_ub"]["per_instance"].values()))
    check("UB with G <= 0 counted", o["no_ub"]["with_ub_G_le_0_excluded"] == 3)

    print("15. permuted labels: null by construction")
    o = analyse(make(14, eff=np.full(n, 0.06)), permute=20261217)
    check("FAVORABLE data, permuted -> not FAVORABLE/DESFAVORABLE", o["verdict"] not in ("FAVORABLE", "DESFAVORABLE"),
          f"{cats(o)} theta={o['P']['P-A']['theta']:+.4f}")

    print(f"\n{len(FAILS)} failures" + (f": {FAILS}" if FAILS else ""))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
