#!/usr/bin/env python3
"""F5-2 (definitive design, composition B): frozen composition of the evaluation set and consistency checks.

Reads only frozen, already published files (populations of F5-2a and F5-3a, the lists F52_E/F52_H/F53_E/F53_H) and
writes the composition table that every later script uses. Nothing here runs IBEX and nothing depends on V2.

usage (from experiments/lsmear_f5/):  python3 -I f52/f52_compose.py results/f52

Outputs:
  results/f52/composition.csv   one row per instance of E (F52_E + F53_E): set, stratum, family labels, source, ...
  results/f52/composition.txt   the consistency checks (counts, caps, reserve, hashes) and the family tables
Every check is an assert: if one fails, nothing is written.
"""
import csv
import hashlib
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
F5 = os.path.dirname(HERE)
ROOT = os.path.normpath(os.path.join(F5, "..", ".."))
sys.path.insert(0, os.path.join(F5, "f53a"))
import f53a_lib as M  # noqa: E402  (coarse() and JOINT_E_MERGE, both frozen in the F5-3a pre-registration)

OUT = sys.argv[1]
LISTS = {  # frozen list -> sha256 (F52: PREREG_F5-2a.md; F53: INFORME_F5-3a.md)
    "f52a/lists/F52_E.txt": "afed1fada6a1fa23eb7e36e15785cb1b5ea9aee3ced5eacc372f90f53e15ae15",
    "f52a/lists/F52_H.txt": "3ac93264aa8c687f923718eb38bf145aa56cba6797761594b74400eb3cf4fa8e",
    "f53a/lists/F53_E.txt": "94fffa5b5027461c07e2dee3c12e3d42aca4803ec24a302174da52bb9c33f190",
    "f53a/lists/F53_H.txt": "6618d453ab9fcbc2731dbdeab058b90444bf047862ba813fa2345b7339a56904",
}
POP52 = os.path.join(F5, "results/f52a/population.csv")
POP53 = os.path.join(F5, "results/f53a/population.csv")
SRC_NAME = {"U1": "GLOBALLib (benchs/optim)", "U2": "COCONUT", "U3": "MINLPLib"}
CONTACT_FAMILIES_R = ("ex8_5", "himmel", "dualc")  # DISENO §2 and S5: families of E-R with contact
out = []


def say(s=""):
    out.append(s)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def read_list(rel):
    return [l.strip() for l in open(os.path.join(F5, rel)) if l.strip() and not l.startswith("#")]


# ---------------------------------------------------------------- frozen lists
for rel, h in LISTS.items():
    assert sha(os.path.join(F5, rel)) == h, f"{rel} changed"
say("# F5-2, diseño definitivo (composición B): composición congelada y comprobaciones de consistencia")
say("# Solo lee archivos congelados y publicados; no ejecuta IBEX ni usa ningún dato de V2.")
say()
say("## 1. Listas congeladas (sha256 comprobados)")
for rel, h in LISTS.items():
    say(f"  {h}  {rel}  ({len(read_list(rel))} instancias)")

p52 = list(csv.DictReader(open(POP52)))
p53 = list(csv.DictReader(open(POP53)))
by52 = {r["inst"]: r for r in p52}
by53 = {r["inst"]: r for r in p53}

# ---------------------------------------------------------------- F5-2a counts (DISENO §2)
say()
say("## 2. F5-2a (COCONUT + GLOBALLib): elegibles, topes y reserva")
el52 = [r for r in p52 if r["cls"] in ("R", "D")]
dist52 = Counter((r["cls"], r["decision"]) for r in el52)
say(f"  elegibles R/D en population.csv: {len(el52)}; (clase, decisión): {dict(sorted(dist52.items()))}")
E52 = [r for r in p52 if r["decision"] == "E"]
H52 = [r for r in p52 if r["decision"] == "H"]
assert [r["path"] for r in E52] and sorted(r["path"] for r in E52) == sorted(read_list("f52a/lists/F52_E.txt"))
assert sorted(r["path"] for r in H52) == sorted(read_list("f52a/lists/F52_H.txt"))
cE52, cH52 = Counter(r["cls"] for r in E52), Counter(r["cls"] for r in H52)
assert (cE52["R"], cE52["D"], cH52["R"], cH52["D"]) == (17, 17, 6, 5), (cE52, cH52)
say(f"  E: {len(E52)} (R {cE52['R']}, D {cE52['D']}); H: {len(H52)} (R {cH52['R']}, D {cH52['D']}) "
    "= DISENO §2 (17/17 y 6/5)")

# ---------------------------------------------------------------- F5-3a counts: 12 eligible, 11 distributed
say()
say("## 3. F5-3a (MINLPLib): 12 elegibles frente a 11 distribuidas")
el53 = [r for r in p53 if r["cls"] in ("R", "D")]
c_el = Counter(r["cls"] for r in el53)
assert len(el53) == 12 and (c_el["R"], c_el["D"]) == (10, 2), c_el
E53 = [r for r in p53 if r["decision"] == "E"]
H53 = [r for r in p53 if r["decision"] == "H"]
capped = [r for r in el53 if r["decision"] not in ("E", "H")]
assert sorted(r["path"] for r in E53) == sorted(read_list("f53a/lists/F53_E.txt"))
assert sorted(r["path"] for r in H53) == sorted(read_list("f53a/lists/F53_H.txt"))
assert len(capped) == 1 and capped[0]["inst"] == "st_qpk3" and "ya tiene 3" in capped[0]["reason"]
assert len(E53) + len(H53) == 11 and len(E53) + len(H53) + len(capped) == len(el53)
cE53, cH53 = Counter(r["cls"] for r in E53), Counter(r["cls"] for r in H53)
assert (cE53["R"], cE53["D"], cH53["R"], cH53["D"]) == (5, 1, 4, 1)
say(f"  elegibles en el cribado: 12 (R {c_el['R']}, D {c_el['D']})")
say(f"  fuera por el tope de 3 por familia: 1 ({capped[0]['inst']}, R, familia {capped[0]['family']}: "
    f"«{capped[0]['reason']}»)")
say(f"  distribuidas: 11 = E {len(E53)} (R {cE53['R']}, D {cE53['D']}) + H {len(H53)} (R {cH53['R']}, D {cH53['D']})")
# caps: <= 3 per family, <= 2 in D, over the instances that remain (E + H) of F5-3a
fam_n, fam_d = Counter(), Counter()
for r in E53 + H53:
    fam_n[r["family"]] += 1
    fam_d[r["family"]] += r["cls"] == "D"
assert max(fam_n.values()) <= 3 and max(fam_d.values()) <= 2
say(f"  topes: máximo por familia {max(fam_n.values())} (≤ 3; st_iqp tiene 3 tras el tope), máximo en D "
    f"{max(fam_d.values())} (≤ 2)")
# reserve: per stratum (family has R), floor(k/3 + 0.5) families to H, order sha256("F5-3|holdout|" + family)
fams_el = defaultdict(set)
for r in el53:
    fams_el[r["family"]].add(r["cls"])
strata = defaultdict(list)
for fam, cl in fams_el.items():
    strata["R" in cl].append(fam)
for has_r, fams in sorted(strata.items()):
    k = len(fams)
    nh = int(k / 3 + 0.5)
    order = sorted(fams, key=lambda f: M.holdout_key(f))
    to_h = set(order[:nh])
    got_h = {r["family"] for r in H53 if (("R" in fams_el[r["family"]]) == has_r)}
    assert to_h == got_h, (has_r, to_h, got_h)
    say(f"  reserva, estrato «la familia tiene R» = {has_r}: k = {k} -> H = floor(k/3 + 0,5) = {nh}: "
        f"{', '.join(sorted(to_h))} (reproducido con sha256(«F5-3|holdout|» + familia))")
# no family of F53_E in H and vice versa
assert not ({r["family"] for r in E53} & {r["family"] for r in H53})
say(f"  familias de E nueva: {sorted({r['family'] for r in E53})}; de H nueva: {sorted({r['family'] for r in H53})}; "
    "disjuntas con la regla principal")

# ---------------------------------------------------------------- composition table
def lab52(r):
    """principal family with the F5-3a merges (process ~ hs114; hs101 ~ hs102 ~ hs103), as f53a_power.lab52."""
    tgt = by52[M.JOINT_E_MERGE[r["inst"]][0]] if r["inst"] in M.JOINT_E_MERGE else r
    return tgt


import subprocess  # noqa: E402

F53_BCH = {}  # content sha256 of the F5-3a conversions, as published in f53a/results_hashes_f53a.txt
sec = None
for l in open(os.path.join(F5, "f53a/results_hashes_f53a.txt")):
    if l.startswith("## "):
        sec = "bch" if "conversiones .bch" in l else None
    elif sec == "bch" and len(l.split()) == 2:
        F53_BCH[l.split()[1]] = l.split()[0]


def git_clean(path):
    """the file is tracked and identical to HEAD; files under benchs/ also identical to master (6d13d4ba9)."""
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch", path], capture_output=True).returncode == 0
    same = subprocess.run(["git", "-C", ROOT, "diff", "--quiet", "HEAD", "--", path]).returncode == 0
    if path.startswith("benchs/"):
        same = same and subprocess.run(["git", "-C", ROOT, "diff", "--quiet", "6d13d4ba96dc1377bbf474ec9889001c1dd748c0",
                                        "HEAD", "--", path]).returncode == 0
    return tracked and same


rows = []
for setname, pop in (("principal", E52), ("adicional", E53)):
    for r in pop:
        p = os.path.join(ROOT, r["path"])
        h = sha(p)
        # population.csv's "sha" column is an ordering key (sha256 of the file NAME), not the content hash
        assert git_clean(r["path"]), f"{r['path']} is not tracked or differs from HEAD/master"
        if setname == "adicional":
            assert F53_BCH[os.path.basename(r["path"])] == h, f"{r['path']}: content sha differs from F5-3a"
        if setname == "principal":
            tgt = lab52(r)
            fam, fam_nomerge, fam_s4 = tgt["family"], r["family"], tgt["family_hs"]
            fam_s2 = M.coarse(tgt["family_hs"])
            contact = r["contact"].strip()
        else:
            fam, fam_nomerge, fam_s4, fam_s2 = r["family"], r["family"], r["family_s1"], r["family_s2"]
            contact = ""
        rows.append(dict(inst=r["inst"], set=setname, stratum=r["cls"], source=r["source"], path=r["path"],
                         sha256=h, family=fam, family_nomerge=fam_nomerge, family_s4=fam_s4, family_s2=fam_s2,
                         contact=contact, s5_contact_family=int(fam in CONTACT_FAMILIES_R),
                         screen_status=r["status"], screen_cells=r["cells"], screen_time=r["time"],
                         screen_lp=r["lp"], short=int(r["cls"] == "R" and float(r["time"]) < 1.0),
                         nvar=r["nvar"], nctr=r["nctr"],
                         order_key=hashlib.sha256(("F5-2|orden|" + r["inst"]).encode()).hexdigest()))
# new labels must not collide with F5-2 labels (else they would merge, f53a_power rule): check it
l52 = {x["family"] for x in rows if x["set"] == "principal"}
l53 = {x["family"] for x in rows if x["set"] == "adicional"}
assert not (l52 & l53), l52 & l53
names = [x["inst"] for x in rows]
assert len(names) == len(set(names)) == 40
# H instances are not in E (paths)
hpaths = set(read_list("f52a/lists/F52_H.txt")) | set(read_list("f53a/lists/F53_H.txt"))
assert not (hpaths & {x["path"] for x in rows})

# ---------------------------------------------------------------- family tables
say()
say("## 4. Familias de E (regla principal de F5-3a: process ~ hs114 y hs101 ~ hs102 en una familia cada una)")


def kfam(sel, col, stratum="R"):
    return sorted({x[col] for x in sel if x["stratum"] == stratum})


P = [x for x in rows if x["set"] == "principal"]
A = rows
for title, sel in (("principal (F52_E)", P), ("ampliado (F52_E + F53_E)", A)):
    say(f"  {title}: {len(sel)} instancias (R {sum(x['stratum'] == 'R' for x in sel)}, "
        f"D {sum(x['stratum'] == 'D' for x in sel)})")
    for col, lab in (("family", "principal"), ("family_nomerge", "sin fusión (F5-2 v2)"),
                     ("family_s4", "S4 hs unidas"), ("family_s2", "S2 agrupada")):
        fr, fd = kfam(sel, col, "R"), kfam(sel, col, "D")
        say(f"    {lab:22s} K(R) = {len(fr):2d}   familias D = {len(fd):2d}")
K_P = len(kfam(P, "family"))
assert K_P == 14 and len(kfam(P, "family_nomerge")) == 15 and len(kfam(A, "family")) == 18
say()
say("  R, regla principal, conjunto principal (K = 14):")
for fam in kfam(P, "family"):
    mem = [x["inst"] for x in P if x["stratum"] == "R" and x["family"] == fam]
    say(f"    {fam:10s} {', '.join(mem)}")
say("  R, familias nuevas del conjunto ampliado:")
for fam in kfam([x for x in A if x["set"] == "adicional"], "family"):
    mem = [x["inst"] for x in A if x["set"] == "adicional" and x["stratum"] == "R" and x["family"] == fam]
    say(f"    {fam:10s} {', '.join(mem)}")
say("  D, regla principal (conjunto ampliado; pricing es la única D nueva):")
for fam in kfam(A, "family", "D"):
    mem = [x["inst"] for x in A if x["stratum"] == "D" and x["family"] == fam]
    say(f"    {fam:10s} {', '.join(mem)}")
say()
say("  Relaciones declaradas (no cambian ninguna instancia):")
for n, (t, why) in M.JOINT_E_MERGE.items():
    where = "E" if n in names else ("H" if any(n in p for p in hpaths) else "?")
    say(f"    {n} ({where}) ~ {t}: {why}")
say("    hs103 está en H (F52_H) y es de la familia de hs101/hs102 (E-D): H no es disjunta de E por familia en ese caso.")
say("    Con S4 (hs unidas) y S2, hs62 (F53_H) comparte «hs» con E; con S2, st_iqp (F53_H) comparte «st» con st_e16 (E).")

say()
say("## 5. Archivos de las instancias de E")
say("  40 archivos .bch: seguidos por git e idénticos a HEAD; los de benchs/optim, además, idénticos a master")
say("  (6d13d4ba9); los de F5-3a, con el sha256 publicado en f53a/results_hashes_f53a.txt. El sha256 del contenido")
say("  de cada uno queda en composition.csv (columna sha256) y lo comprueban los scripts de corrida.")
say()
say("## 6. Corridas cortas (V1 < 1 s en el cribado; R): pares repetidos hasta 5 veces")
say("  " + ", ".join(sorted(x["inst"] for x in rows if x["short"])))

os.makedirs(OUT, exist_ok=True)
cols = list(rows[0].keys())
rows.sort(key=lambda x: (x["set"] != "principal", x["stratum"], x["inst"]))
with open(os.path.join(OUT, "composition.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
open(os.path.join(OUT, "composition.txt"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
