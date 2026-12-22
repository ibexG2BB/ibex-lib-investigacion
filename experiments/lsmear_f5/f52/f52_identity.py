#!/usr/bin/env python3
"""F5-2 identity checks (F5-2_REGISTRO.md §5), before any timed run.

I1  The frozen binary reproduces F4-2 E exactly: for each of the 24 instances x seeds 1-3 x arms V1, V2, the status,
    the number of cells and the bounds [uplo, loup] equal those of lsmear_f4/results/f42b_timed_E.tsv (repetition 1,
    final run). Solved runs are deterministic given the seed, so any difference means that the binary, the
    instance files or the machine behave differently from F4-2.
I2  The screen is reproduced: V1, seed 1, 60 s on the 40 instances of E. R: SUCCESS with the same number of cells as
    in the screen (composition.csv). D: TIME_OUT (the cells at the limit depend on the speed and are not compared).
I3  Arm flags: every V1 line has v2=0, every V2 line v2=1, and v2n=0 everywhere.
I4  No instance of the reserves (F52_H, F53_H) appears in any run file of F5-2.

usage (from experiments/lsmear_f5/): python3 -I f52/f52_identity.py results/f52
Prints the report; the last line is «IDENTIDAD: PASA» or «IDENTIDAD: FALLA».
"""
import csv
import glob
import os
import sys

R = sys.argv[1]
F5 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def parse(path):
    out = []
    for l in open(path):
        if l.startswith("RESULT"):
            out.append(dict(kv.split("=", 1) for kv in l.rstrip("\n").split("\t")[1:] if "=" in kv))
    return out


fails, lines = [], []
say = lines.append
say("# F5-2: comprobaciones de identidad antes de las corridas cronometradas (F5-2_REGISTRO.md §5)")

# I1 -------------------------------------------------------------------------------------------------
ref = {}
for d in parse(os.path.join(F5, "../lsmear_f4/results/f42b_timed_E.tsv")):
    if d.get("rep") == "1" and d["arm"] in ("V1", "V2"):
        ref[(d["file"], int(float(d["seed"])), d["arm"])] = d          # the last line (retry) wins
new = {}
for a in ("V1", "V2"):
    for d in parse(os.path.join(R, f"identity_I1_{a.lower()}.tsv")):
        new[(d["file"], int(float(d["seed"])), d["arm"])] = d
n_eq = 0
for k, d0 in sorted(ref.items()):
    d1 = new.get(k)
    if d1 is None:
        fails.append(f"I1 falta {k}")
        continue
    same = all(d0.get(f) == d1.get(f) for f in ("status", "nb_cells", "uplo", "loup"))
    if same:
        n_eq += 1
    else:
        fails.append(f"I1 {k}: F4-2 {d0['status']} {d0.get('nb_cells')} [{d0.get('uplo')}, {d0.get('loup')}] / "
                     f"ahora {d1['status']} {d1.get('nb_cells')} [{d1.get('uplo')}, {d1.get('loup')}]")
say(f"I1 (F4-2 E, 24 instancias x semillas 1-3 x V1, V2; 300 s): {n_eq}/{len(ref)} corridas idénticas "
    "(estado, celdas, uplo y loup)")

# I2 -------------------------------------------------------------------------------------------------
comp = {r["path"]: r for r in csv.DictReader(open(os.path.join(R, "composition.csv")))}
got = {d["file"]: d for d in parse(os.path.join(R, "identity_I2.tsv"))}
okR = okD = 0
for p, r in comp.items():
    d = got.get(p)
    if d is None:
        fails.append(f"I2 falta {r['inst']}")
        continue
    if r["stratum"] == "R":
        if d["status"] == "SUCCESS" and d["nb_cells"] == r["screen_cells"]:
            okR += 1
        else:
            fails.append(f"I2 {r['inst']} (R): cribado SUCCESS {r['screen_cells']} celdas / ahora {d['status']} "
                         f"{d.get('nb_cells')}")
    else:
        if d["status"] == "TIME_OUT":
            okD += 1
        else:
            fails.append(f"I2 {r['inst']} (D): cribado TIME_OUT / ahora {d['status']} {d.get('nb_cells')}")
nR = sum(r["stratum"] == "R" for r in comp.values())
say(f"I2 (cribado: V1, semilla 1, 60 s): R {okR}/{nR} con SUCCESS y las mismas celdas; D {okD}/{len(comp) - nR} "
    "con TIME_OUT")

# I3 -------------------------------------------------------------------------------------------------
bad = []
for path in glob.glob(os.path.join(R, "identity_*.tsv")):
    for d in parse(path):
        if d["status"] == "CRASH":
            continue
        want = "1" if d["arm"] == "V2" else "0"
        if d.get("v2") != want or d.get("v2n") != "0":
            bad.append(f"{os.path.basename(path)} {d['file']} s{d['seed']} {d['arm']}: v2={d.get('v2')} v2n={d.get('v2n')}")
fails += [f"I3 {b}" for b in bad]
say(f"I3 (indicadores de brazo v2/v2n): {'correctos' if not bad else f'{len(bad)} incorrectos'}")

# I4 -------------------------------------------------------------------------------------------------
H = set()
for rel in ("f52a/lists/F52_H.txt", "f53a/lists/F53_H.txt"):
    H |= {l.strip() for l in open(os.path.join(F5, rel)) if l.strip() and not l.startswith("#")}
used = set()
for path in glob.glob(os.path.join(R, "*.tsv")):
    if os.path.basename(path).startswith(("plan_", "composition")):
        continue
    used |= {d["file"] for d in parse(path)}
used |= set(comp)
touched = sorted(H & used)
fails += [f"I4 instancia de H usada: {t}" for t in touched]
say(f"I4 (reservas intactas): {'ninguna instancia de F52_H ni F53_H en los archivos de F5-2' if not touched else touched}")

for f in fails:
    say("  FALLO: " + f)
say("IDENTIDAD: " + ("PASA" if not fails else "FALLA"))
print("\n".join(lines))
