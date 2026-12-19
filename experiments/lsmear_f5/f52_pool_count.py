"""F5-2 (propuesta de diseño): recuento del pool de evaluación que queda en la reserva de F5-1.

Run from experiments/:
  python3 -I lsmear_f5/f52_pool_count.py lsmear_f5/results/f52_design

Solo lee:
- la lista de archivos de benchs/optim;
- la reserva de F5-1 (lsmear_f5/results/f51_plan/reserve_F5-2.csv);
- cribados existentes hechos SOLO con V1: F2b (semilla 1, 30 s) y F4-2a (semilla 1, 60 s).

Las instancias de la reserva no tienen ninguna corrida de V2 ni de V2-N. No ejecuta IBEX.

Aplica las definiciones de F4-2 (f42_lib): grupo de reformulación, familia, representante por grupo (nombre sin sufijo
y luego sha256).

Regla de elegibilidad de F4-2: LP de LSmear en ≥ 50 % de las decisiones y
- SUCCESS con ≥ 50 celdas (estrato resuelto), o
- TIME_OUT (estrato difícil).

También informa la variante "LP ≥ 20 %". Se añadió después de ver la distribución del LP en V1, no en V2, y está
marcada como tal.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lsmear_f4", "f42_design"))
import f42_lib as L  # noqa: E402


def classify(r, lp_min):
    if r.status == "":
        return "sin cribado"
    if r.lp < lp_min:
        return "LP bajo"
    if r.status == "SUCCESS":
        return "resuelta" if r.cells >= 50 else "trivial"
    if r.status == "TIME_OUT":
        return "dificil"
    return "otro"


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    files = L.inventory("../benchs/optim")
    reserve = set(pd.read_csv("lsmear_f5/results/f51_plan/reserve_F5-2.csv").inst)
    contact = set(files) - reserve          # todo lo que tuvo una corrida de V2 o V2-N, más bearing (excluida)
    cgroups = {L.group(n) for n in contact}
    cfams = {L.family(n) for n in contact}
    _, _, dev_fams = L.development()
    s2 = L.parse("lsmear_f2/results/screen_base_f2_s1_t30.tsv")
    s4 = L.parse("lsmear_f4/results/f42a_pool_s1_t60.tsv")
    rows = []
    for n in sorted(reserve):
        scr = s4.get(n) or s2.get(n)
        rows.append(dict(inst=n, dir=files[n][0], group=L.group(n), family=L.family(n),
                         group_contact=L.group(n) in cgroups, fam_contact=L.family(n) in cfams,
                         fam_dev=L.family(n) in dev_fams,
                         screen="F4-2a 60 s" if n in s4 else ("F2b 30 s" if n in s2 else ""),
                         status=scr["status"] if scr else "", cells=int(scr["nb_cells"]) if scr else -1,
                         time=float(scr["time"]) if scr else -1.0, lp=L.lp_frac(scr) if scr else -1.0,
                         nvar=int(scr["nvar"]) if scr else -1, nctr=int(scr["nctr"]) if scr else -1,
                         suf=L.suffixed(n), sha=L.sha(n)))
    D = pd.DataFrame(rows)
    lines = ["# F5-2: recuento del pool en la reserva de F5-1 (solo información de V1; ninguna corrida de V2)",
             f"reserva: {len(D)} instancias",
             f"en grupos de reformulación de instancias ya corridas con V2/V2-N (se excluyen): "
             f"{int(D.group_contact.sum())}: {', '.join(sorted(D[D.group_contact].inst))}"]
    E = D[~D.group_contact].sort_values(["group", "suf", "sha"])
    lines.append(f"restantes: {len(E)} instancias, {E.group.nunique()} grupos, {E.family.nunique()} familias")
    for lp_min, tag in ((0.5, "regla de F4-2 (LP >= 50 %)"), (0.2, "variante LP >= 20 % (decidida tras ver V1)")):
        C = E.assign(cls=E.apply(classify, axis=1, lp_min=lp_min))
        lines.append(f"\n## {tag}")
        lines.append("clases (instancias): " + ", ".join(f"{k} {v}" for k, v in C.cls.value_counts().items()))
        for c in ("resuelta", "dificil"):
            reps = C[C.cls == c].groupby("group").head(1)
            lines.append(f"\n{c}: {len(reps)} grupos, {reps.family.nunique()} familias "
                         f"(familias nuevas, sin ningún contacto con V2: "
                         f"{reps[~reps.fam_contact].family.nunique()})")
            lines.append(reps[["inst", "family", "fam_dev", "fam_contact", "screen", "cells", "time", "lp", "nvar",
                               "nctr"]].to_string(index=False))
    open(os.path.join(out, "pool_count.txt"), "w").write("\n".join(lines) + "\n")
    D.to_csv(os.path.join(out, "pool_reserve_v1info.csv"), index=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
