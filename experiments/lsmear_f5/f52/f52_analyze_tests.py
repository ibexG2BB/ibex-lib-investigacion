#!/usr/bin/env python3
"""Tests of f52_analyze.py, run BEFORE any F5-2 run (F5-2_REGISTRO.md §7).

A. Regression on real data: F4-2 E (24 instances, seeds 1-3, V2 vs V1; every run solved). The instance ratios must
   equal those of lsmear_f4/results/f42b/per_instance.csv (R_cells_V2/V1, computed by f42_analyze.py), and rho must
   equal an independent recomputation with equal weight per family (the F4-2 families).
B. Synthetic data that exercise every rule of the registration: observed values, the floor log 2, observed bounds,
   CRASH of each arm, double censoring (ordinal rule, the 20 % flag, S7), alarm X of both kinds with attribution
   «común» and «no establecida», C4, C5, repetitions (median time) and the CRASH retry. Every number is checked
   against a value computed here by hand.
C. Synthetic data where V2 is uniformly better: the matrix gives SUPERIOR; the same data with one loss in D gives
   NO SE ACEPTA (C5).

usage (from experiments/lsmear_f5/): python3 -I f52/f52_analyze_tests.py   -> results/f52/tests/
"""
import csv
import json
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd

F5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(F5)
TD = "results/f52/tests"
os.makedirs(TD, exist_ok=True)
AN = os.path.join(F5, "f52", "f52_analyze.py")
LN2 = math.log(2)
FIELDS = ["inst", "set", "stratum", "source", "path", "family", "family_nomerge", "family_s4", "family_s2",
          "s5_contact_family"]
ok_all = []


def check(cond, msg):
    ok_all.append(bool(cond))
    print(("ok    " if cond else "FALLO ") + msg)


def run(tag, cfg):
    json.dump(cfg, open(f"{TD}/{tag}_config.json", "w"), indent=1)
    out = f"{TD}/{tag}_out"
    p = subprocess.run([sys.executable, "-I", AN, out, f"{TD}/{tag}_config.json"], capture_output=True, text=True)
    if p.returncode:
        print(p.stdout[-3000:], p.stderr[-3000:])
        raise SystemExit(f"el analizador falla en la prueba {tag}")
    return out, json.load(open(f"{out}/criteria.json")), open(f"{out}/summary.txt").read()


def t975(df):
    sys.path.insert(0, os.path.join(F5, "f52"))
    from math import lgamma, pi, sqrt

    def cdf(x):
        g = np.linspace(0, x, 20001)
        c = math.exp(lgamma((df + 1) / 2) - lgamma(df / 2)) / sqrt(df * pi)
        f = c * (1 + g * g / df) ** (-(df + 1) / 2)
        h = x / 20000
        return 0.5 + h / 3 * (f[0] + f[-1] + 4 * f[1:-1:2].sum() + 2 * f[2:-1:2].sum())
    lo, hi = 0.0, 60.0
    for _ in range(80):
        mid = (lo + hi) / 2
        (lo, hi) = (mid, hi) if cdf(mid) < 0.975 else (lo, mid)
    return (lo + hi) / 2


def ci(fam_logs):
    v = np.array(fam_logs)
    m, k = v.mean(), len(v)
    h = t975(k - 1) * v.std(ddof=1) / math.sqrt(k)
    return math.exp(m), math.exp(m - h), math.exp(m + h)


def close(a, b, tol=1e-9):
    return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b))


# =========================================================================================== A. F4-2 E
print("## A. Regresión sobre F4-2 E (V2 frente a V1, semillas 1-3)")
f42 = "../lsmear_f4/results/f42b_timed_E.tsv"
pi42 = pd.read_csv("../lsmear_f4/results/f42b/per_instance.csv")
pi42 = pi42[pi42.stratum.str.startswith("E-")].set_index("inst")     # E-diseño 16 + E-adición 8
paths = {}
for l in open(f42):
    if l.startswith("RESULT"):
        p = dict(kv.split("=", 1) for kv in l.rstrip("\n").split("\t")[1:] if "=" in kv)["file"]
        paths[os.path.basename(p)[:-4]] = p
with open(f"{TD}/A_composition.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, FIELDS)
    w.writeheader()
    for n, r in pi42.iterrows():
        w.writerow(dict(inst=n, set="principal", stratum="R", source="F42", path=paths[n], family=r.family,
                        family_nomerge=r.family, family_s4="hs" if r.family.startswith("hs") else r.family,
                        family_s2=r.family, s5_contact_family="0"))
outA, critA, sumA = run("A", dict(composition=f"{TD}/A_composition.csv", timed=[f42], logged={}, data={},
                                  seeds=[1, 2, 3], timeout=300, f42=None, alarm_attribution=None,
                                  title="Prueba A: F4-2 E, V2 frente a V1"))
piA = pd.read_csv(f"{outA}/per_instance.csv")
piA = piA[piA.set == "principal"].set_index("inst")
d = max(abs(piA.R_i[n] - pi42["R_cells_V2/V1"][n]) for n in pi42.index)
check(len(piA) == 24 and d < 1e-12, f"A1 las 24 razones por instancia coinciden con f42_analyze.py (máx. dif. {d:.1e})")
fam = pi42.groupby("family")["R_cells_V2/V1"].apply(lambda s: np.log(s).mean())
rho, L, U = ci(fam.values)
cA = critA["principal"]
check(close(cA["rho"], rho) and close(cA["L"], L) and close(cA["U"], U) and cA["K"] == 16,
      f"A2 ρ con igual peso por familia {cA['rho']:.4f} [{cA['L']:.4f}, {cA['U']:.4f}], K {cA['K']} "
      f"= recálculo independiente {rho:.4f} [{L:.4f}, {U:.4f}]")
check(cA["new_failures"] == 0 and critA["integrity"]["missing"] == 0 and critA["integrity"]["det_bad"] == 0,
      "A3 sin fallos nuevos, sin corridas que falten y repeticiones deterministas (como en F4-2)")
gm_inst = math.exp(np.log(pi42["R_cells_V2/V1"]).mean())
check(abs(gm_inst - 0.966) < 5e-4, f"A4 la GM por instancia V2/V1 de F4-2 es {gm_inst:.4f} (el informe de F4-2 dice 0,966)")
s3 = critA["sensitivities"]["principal"]["S3 unidad instancia, bootstrap por familias"]
check(close(s3["rho"], gm_inst), f"A5 S3 (unidad instancia) reproduce esa GM: {s3['rho']:.4f}")

# =========================================================================================== B. synthetic
print("## B. Datos sintéticos con todas las reglas")
SEEDS = [2, 3, 4]
COMP = [  # inst, set, stratum, source, family, contact
    ("a1", "principal", "R", "U1", "FA", "0"), ("a2", "principal", "R", "U1", "FA", "0"),
    ("b1", "principal", "R", "U2", "FB", "0"), ("c1", "principal", "R", "U2", "FC", "0"),
    ("d1", "principal", "R", "U1", "FD", "1"), ("g1", "principal", "D", "U1", "FG", "0"),
    ("e1", "adicional", "R", "U3", "FE", "0"), ("e2", "adicional", "R", "U3", "FE", "0"),
    ("h1", "adicional", "R", "U3", "FH", "0"),
    ("g2", "adicional", "D", "U3", "FG2", "0")]
with open(f"{TD}/B_composition.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, FIELDS)
    w.writeheader()
    for n, st_, stra, src, fa, c in COMP:
        w.writerow(dict(inst=n, set=st_, stratum=stra, source=src, path=f"synthetic/{n}.bch", family=fa,
                        family_nomerge=fa, family_s4="HS" if fa in ("FA", "FD") else fa, family_s2=fa,
                        s5_contact_family=c))
L_ = []


def res(n, s, arm, status, cells, time=None, uplo=0.0, loup=1.0, rep=1, retry=0):
    if time is None:
        time = 300.0 if status == "TIME_OUT" else cells * 0.01
    if status == "CRASH":
        L_.append(f"RESULT\tfile=synthetic/{n}.bch\tseed={s}\tstatus=CRASH\tarm={arm}\trep={rep}\tretry={retry}"
                  f"\tload1=0.20\twait=0")
        return
    L_.append(f"RESULT\tfile=synthetic/{n}.bch\tseed={s}\ttimeout=300\tv2={1 if arm == 'V2' else 0}\tv2n=0"
              f"\tstatus={status}\tnb_cells={cells}\ttime={time}\tuplo={uplo}\tloup={loup}\tarm={arm}\trep={rep}"
              f"\tretry={retry}\tload1=0.20\twait=0")


for s in SEEDS:
    res("a1", s, "V1", "SUCCESS", 100)
    res("a1", s, "V2", "SUCCESS", 80)
    res("a2", s, "V1", "SUCCESS", 200)
    res("a2", s, "V2", "SUCCESS", 220)
for rep, t in ((2, 1.3), (3, 0.7)):                        # a1 s2 V1: 3 repetitions, median time 1.0
    res("a1", 2, "V1", "SUCCESS", 100, time=t, rep=rep)
res("b1", 2, "V1", "SUCCESS", 100)
res("b1", 2, "V2", "TIME_OUT", 150)                         # bound 1.5 < 2 -> floor log 2
res("b1", 3, "V1", "SUCCESS", 100)
res("b1", 3, "V2", "TIME_OUT", 300)                         # observed bound log 3
res("b1", 4, "V1", "SUCCESS", 100)
res("b1", 4, "V2", "CRASH", 0, retry=0)                     # CRASH, retried, CRASH again -> log 2
res("b1", 4, "V2", "CRASH", 0, retry=1)
res("c1", 2, "V1", "TIME_OUT", 500)
res("c1", 2, "V2", "SUCCESS", 250, time=100.0)              # upper bound log 0.5
res("c1", 3, "V1", "TIME_OUT", 900, uplo=0.0, loup=0.10)    # double censoring: V2 gap 0.05 < 0.10 -> win
res("c1", 3, "V2", "TIME_OUT", 950, uplo=0.0, loup=0.05)
res("c1", 4, "V1", "CRASH", 0)
res("c1", 4, "V1", "CRASH", 0, retry=1)
res("c1", 4, "V2", "SUCCESS", 120)                          # V1 CRASH -> no value
res("d1", 2, "V1", "SUCCESS", 100)
res("d1", 2, "V2", "INFEASIBLE", 40, time=0.5, uplo=float("inf"), loup=float("inf"))  # alarm X
for s in (3, 4):
    res("d1", s, "V1", "SUCCESS", 100)
    res("d1", s, "V2", "SUCCESS", 100)
res("g1", 2, "V1", "TIME_OUT", 5000, uplo=0.0, loup=1.0)
res("g1", 2, "V2", "SUCCESS", 4000, time=200.0)            # win
res("g1", 3, "V1", "TIME_OUT", 5000, uplo=0.0, loup=1.0)
res("g1", 3, "V2", "TIME_OUT", 5000, uplo=0.0, loup=1.005)  # gaps 1.0 vs 1.005: within 1 % -> tie
res("g1", 4, "V1", "SUCCESS", 4000, time=250.0)
res("g1", 4, "V2", "TIME_OUT", 6000, uplo=0.0, loup=1.0)    # loss
# e1: R, every seed double censored
res("e1", 2, "V1", "TIME_OUT", 900, uplo=0.0, loup=0.2)
res("e1", 2, "V2", "TIME_OUT", 900, uplo=0.0, loup=0.1)     # win (gap)
res("e1", 3, "V1", "TIME_OUT", 900, uplo=0.0, loup=0.2)
res("e1", 3, "V2", "TIME_OUT", 900, uplo=0.0, loup=float("inf"))   # loss (V1 feasible, V2 not)
res("e1", 4, "V1", "TIME_OUT", 900, uplo=-1.0, loup=float("inf"))
res("e1", 4, "V2", "TIME_OUT", 900, uplo=-0.5, loup=float("inf"))  # win (LB)
for s in SEEDS:                                             # e2: R, double censored, equal gaps -> ties
    res("e2", s, "V1", "TIME_OUT", 900, uplo=0.0, loup=0.3)
    res("e2", s, "V2", "TIME_OUT", 900, uplo=0.0, loup=0.3)
# h1: disjoint finite intervals (V2 s2 loup 5 < V1 s2 uplo 6) -> alarm X on seed 2, attribution not established
res("h1", 2, "V1", "SUCCESS", 100, uplo=6.0, loup=6.1)
res("h1", 2, "V2", "SUCCESS", 100, uplo=4.9, loup=5.0)
for s in (3, 4):
    res("h1", s, "V1", "SUCCESS", 100, uplo=5.95, loup=6.1)
    res("h1", s, "V2", "SUCCESS", 100, uplo=5.95, loup=6.1)
for s in SEEDS:                                             # g2: D, V2 gap always larger -> loss
    res("g2", s, "V1", "TIME_OUT", 900, uplo=0.0, loup=0.10)
    res("g2", s, "V2", "TIME_OUT", 900, uplo=0.0, loup=0.20)
open(f"{TD}/B_timed.tsv", "w").write("\n".join(L_) + "\n")
json.dump({"d1": "común"}, open(f"{TD}/B_attribution.json", "w"))
outB, critB, sumB = run("B", dict(composition=f"{TD}/B_composition.csv", timed=[f"{TD}/B_timed.tsv"], logged={},
                                  data={}, seeds=SEEDS, timeout=300, f42=None,
                                  alarm_attribution=f"{TD}/B_attribution.json", title="Prueba B: sintética"))
ps = pd.read_csv(f"{outB}/per_seed.csv").set_index(["inst", "seed"])


def rs(n, s):
    v = ps.loc[(n, s), "r_s"]
    return None if pd.isna(v) else float(v)


check(close(rs("a1", 2), math.log(0.8)) and ps.loc[("a1", 2), "r_type"] == "observado", "B1 observado log(80/100)")
check(close(ps.loc[("a1", 2), "time_V1"], 1.0) and ps.loc[("a1", 2), "reps_V1"] == 3,
      "B2 3 repeticiones: tiempo mediano 1,0 s")
check(close(rs("b1", 2), LN2) and ps.loc[("b1", 2), "r_type"].startswith("penalización (piso"),
      "B3 fallo nuevo con cota 1,5 < 2: piso log 2, etiquetado como penalización")
check(close(rs("b1", 3), math.log(3)) and ps.loc[("b1", 3), "r_type"] == "cota inferior observada",
      "B4 fallo nuevo con cota 3 > 2: cota inferior observada log 3")
check(close(rs("b1", 4), LN2) and "CRASH" in ps.loc[("b1", 4), "r_type"], "B5 CRASH de V2 (tras reintento): log 2")
check(close(rs("c1", 2), math.log(0.5)) and ps.loc[("c1", 2), "r_type"] == "cota superior observada",
      "B6 V1 no resuelve y V2 sí: cota superior observada log(250/500)")
check(rs("c1", 3) is None and ps.loc[("c1", 3), "ordinal"] == "win", "B7 censura doble: sin valor; regla ordinal (brecha) victoria")
check(rs("c1", 4) is None and "V1 CRASH" in ps.loc[("c1", 4), "r_type"], "B8 CRASH de V1: sin valor, no es fallo de V2")
check(close(rs("d1", 2), LN2) and ps.loc[("d1", 2), "alarm_x"] == 1 and ps.loc[("d1", 2), "new_failure"] == 1,
      "B9 alarma X (INFEASIBLE frente a factible): fallo de V2, log 2")
check(ps.loc[("h1", 2), "alarm_x"] == 1 and close(rs("h1", 2), LN2) and ps.loc[("h1", 3), "alarm_x"] == 0,
      "B10 alarma X (intervalos disjuntos): solo la semilla 2 de h1, log 2")
check([ps.loc[("e1", s), "ordinal"] for s in SEEDS] == ["win", "loss", "win"],
      "B11 regla ordinal: brecha, factible frente a no factible, LB")
check([ps.loc[("g1", s), "ordinal"] for s in SEEDS] == ["win", "tie", "loss"],
      "B12 regla ordinal en D: resuelve, brecha dentro del 1 % (empate), no resuelve")
# principal by hand
FA = (math.log(0.8) + math.log(1.1)) / 2
FB = (LN2 + math.log(3) + LN2) / 3
FC = math.log(0.5)
FD = LN2 / 3
rho, L, U = ci([FA, FB, FC, FD])
cB = critB["principal"]
check(close(cB["rho"], rho) and close(cB["L"], L) and close(cB["U"], U) and cB["K"] == 4 and cB["K_ef"] == 4,
      f"B13 ρ principal {cB['rho']:.5f} [{cB['L']:.4f}, {cB['U']:.4f}] = a mano {rho:.5f} [{L:.4f}, {U:.4f}]")
check(cB["new_failures"] == 4 and cB["Ri_gt2"] == ["b1"] and not cB["C4"],
      "B14 C4: 4 fallos nuevos (b1 x3, d1 alarma), R_b1 = 12^(1/3) > 2 -> no se cumple")
check(cB["C5"], "B15 C5 principal: g1 empate, c1 (censura doble) victoria; resueltas D V1 1 = V2 1 -> se cumple")
check(cB["row"] == "INCONCLUSO" and cB["verdict"] == "INCONCLUSO (y falla C3, C4)",
      f"B16 veredicto principal: {cB['verdict']}")
# time PAR2 by hand (principal)
tl = lambda t1, t2: math.log(t2 / t1)  # noqa: E731
TA = (np.mean([tl(1.0, 0.8)] * 3) + np.mean([tl(2.0, 2.2)] * 3)) / 2
TB = np.mean([tl(1.0, 600), tl(1.0, 600), tl(1.0, 600)])   # CRASH counts as not solved: PAR2 600 s
TC = np.mean([tl(600, 100.0), 0.0])                       # s3 both not solved: 600/600; s4 V1 CRASH: no value
TD_ = np.mean([tl(1.0, 600), 0.0, 0.0])
rt, Lt, Ut = ci([TA, TB, TC, TD_])
check(close(cB["time_rho"], rt) and close(cB["time_U"], Ut), f"B17 C3 PAR2 {cB['time_rho']:.4f} (U {cB['time_U']:.3f}) "
      f"= a mano {rt:.4f} (U {Ut:.3f})")
sB = critB["sensitivities"]["principal"]
S1 = [FA, 0.0]                                              # S1: FA and FD (seeds 3, 4: 0); FB, FC without value
check(close(sB["S1 solo semillas resueltas por ambos"]["rho"], math.exp(np.mean(S1)))
      and sB["S1 solo semillas resueltas por ambos"]["K_ef"] == 2, "B18 S1: solo FA y FD (d1 semillas 3-4) con valor")
S2 = [FA, (math.log(1.5) + math.log(3)) / 2, FC, 0.0]       # no floor; CRASH and alarm without value
check(close(sB["S2 sin el piso de log 2"]["rho"], math.exp(np.mean(S2))), "B19 S2: cotas observadas, sin piso")
S7 = [FA, FB, (FC + 0.0) / 2, FD]
check(close(sB["S7 censura doble como empate"]["rho"], math.exp(np.mean(S7))), "B20 S7: censura doble = 0")
check(close(sB["S4 hs unidas"]["rho"], math.exp(np.mean([(math.log(0.8) + math.log(1.1) + FD) / 3, FB, FC]))),
      "B21 S4: FA y FD unidas (media de sus instancias)")
check(close(sB["S5 sin familias con contacto (ex8_5, himmel, dualc)"]["rho"], math.exp(np.mean([FA, FB, FC]))),
      "B22 S5: sin la familia con contacto (FD)")
check(close(sB["S9 sin instancias con alarma X"]["rho"], math.exp(np.mean([FA, FB, FC]))), "B23 S9: sin d1")
check(close(sB["S6 fuente U2"]["rho"], math.exp(np.mean([FB, FC]))), "B24 S6: fuente U2 = FB, FC")
# ampliado
cA2 = critB["ampliado"]
rho2 = math.exp(np.mean([FA, FB, FC, FD, LN2 / 3]))
check(close(cA2["rho"], rho2) and cA2["K"] == 6 and cA2["K_ef"] == 5,
      "B25 ampliado: FE (e1, e2) sin valor (K 6, K_ef 5), FH con la penalización de la alarma")
check(cA2["verdict"].startswith("INCONCLUSO") and "h1" in cA2["alarms"], f"B26 ampliado: {cA2['verdict']}")
check("ATENCIÓN: > 20 %" in sumB.split("ANÁLISIS SECUNDARIO")[1] and "ATENCIÓN: > 20 %" not in
      sumB.split("ANÁLISIS SECUNDARIO")[0], "B27 bandera de censura doble: ampliado 7/24 > 20 %, principal 1/15 no")
hard = pd.read_csv(f"{outB}/hard.csv")
oc = hard[hard.set == "ampliado"].groupby("inst").outcome.apply(list).to_dict()
check(cA2["C5"] and oc["e1"] == ["win", "loss", "win"] and oc["g2"] == ["loss"] * 3 and oc["e2"] == ["tie"] * 3,
      "B28 C5 ampliado: victorias c1, e1; derrota g2; empates g1, e2 -> se cumple")
check("d1 [común]" in sumB and "h1 [no establecida]" in sumB, "B29 atribuciones de las alarmas en el informe")

# accumulated F4-2 E + F5-2 (secondary): same synthetic data, with the F4-2 part switched on
_, critB2, _ = run("B2", dict(composition=f"{TD}/B_composition.csv", timed=[f"{TD}/B_timed.tsv"], logged={},
                              data={}, seeds=SEEDS, timeout=300, f42=dict(timed=f42,
                              list="../lsmear_f4/f42_design/frozen/instances_E_final.txt", seeds=[1, 2, 3]),
                              alarm_attribution=f"{TD}/B_attribution.json", title="Prueba B2: acumulada"))
acc = critB2["accumulated"]["principal|principal"]
r_acc, L_acc, U_acc = ci(list(fam.values) + [FA, FB, FC, FD])
check(close(acc["rho"], r_acc) and close(acc["U"], U_acc) and acc["K"] == 20 and acc["shared"] == [],
      f"B30 acumulada: 16 familias de F4-2 + 4 sintéticas, ρ {acc['rho']:.4f} = a mano {r_acc:.4f}")

# fusion of shared families: FA renamed dualc (F4-2 dualc1) and FB renamed hs114 (F4-2 alkyl, the same process)
cb = pd.read_csv(f"{TD}/B_composition.csv", dtype=str)
for col in ("family", "family_nomerge", "family_s2"):
    cb[col] = cb[col].replace({"FA": "dualc", "FB": "hs114"})
cb.to_csv(f"{TD}/B3_composition.csv", index=False)
_, critB3, _ = run("B3", dict(composition=f"{TD}/B3_composition.csv", timed=[f"{TD}/B_timed.tsv"], logged={},
                              data={}, seeds=SEEDS, timeout=300, f42=dict(timed=f42,
                              list="../lsmear_f4/f42_design/frozen/instances_E_final.txt", seeds=[1, 2, 3]),
                              alarm_attribution=f"{TD}/B_attribution.json", title="Prueba B3: fusión"))
acc = critB3["accumulated"]["principal|principal"]
f42v = dict(fam)
fused = [v for k, v in f42v.items() if k not in ("dualc1", "alkyl")] + [(f42v["dualc1"] + FA) / 2,
                                                                       (f42v["alkyl"] + FB) / 2, FC, FD]
r_acc = ci(fused)[0]
check(close(acc["rho"], r_acc) and acc["K"] == 18 and acc["shared"] == ["dualc", "hs114"],
      f"B31 acumulada con familias compartidas (dualc1 ~ dualc, alkyl ~ hs114) fundidas por promedio: K 18, "
      f"ρ {acc['rho']:.4f} = a mano {r_acc:.4f}")

# =========================================================================================== C. matrix
print("## C. Matriz de veredictos")
rng = np.random.default_rng(1)
COMPC = [(f"r{i}", "principal", "R", "U1", f"F{i}", "0") for i in range(8)] + [("dd", "principal", "D", "U1", "FD", "0")]
with open(f"{TD}/C_composition.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, FIELDS)
    w.writeheader()
    for n, st_, stra, src, fa, c in COMPC:
        w.writerow(dict(inst=n, set=st_, stratum=stra, source=src, path=f"synthetic/{n}.bch", family=fa,
                        family_nomerge=fa, family_s4=fa, family_s2=fa, s5_contact_family=c))
for tag, d_loss in (("C1", False), ("C2", True)):
    L_ = []
    for i in range(8):
        for s in SEEDS:
            c2 = int(round(1000 * math.exp(math.log(0.85) + rng.normal(0, 0.02))))
            res(f"r{i}", s, "V1", "SUCCESS", 1000)
            res(f"r{i}", s, "V2", "SUCCESS", c2)
    for s in SEEDS:
        res("dd", s, "V1", "TIME_OUT", 900, uplo=0.0, loup=0.10)
        res("dd", s, "V2", "TIME_OUT", 900, uplo=0.0, loup=0.20 if d_loss else 0.05)
    open(f"{TD}/{tag}_timed.tsv", "w").write("\n".join(L_) + "\n")
    _, cr, _ = run(tag, dict(composition=f"{TD}/C_composition.csv", timed=[f"{TD}/{tag}_timed.tsv"], logged={},
                             data={}, seeds=SEEDS, timeout=300, f42=None, alarm_attribution=None, title=tag))
    v = cr["principal"]["verdict"]
    if tag == "C1":
        check(v == "SUPERIOR" and cr["principal"]["U"] < 1.0, f"C1 V2 un 15 % mejor en todo: {v}")
    else:
        check(v.startswith("NO SE ACEPTA") and "C5" in v, f"C2 lo mismo con una derrota en D: {v}")

print()
print("TODAS LAS PRUEBAS PASAN" if all(ok_all) else f"FALLAN {ok_all.count(False)} PRUEBAS")
sys.exit(0 if all(ok_all) else 1)
