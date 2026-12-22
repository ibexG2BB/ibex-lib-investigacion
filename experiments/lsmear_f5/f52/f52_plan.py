#!/usr/bin/env python3
"""F5-2: frozen run plan (pairs V1/V2, controlled order), written from results/f52/composition.csv only.

usage (from experiments/lsmear_f5/):  python3 -I f52/f52_plan.py results/f52

Plan (F5-2_REGISTRO.md §4):
  * two timed phases, one after the other: R (22 instances) and then D (18 instances); seeds 2, 3, 4;
  * inside a phase, instances in the order of sha256("F5-2|orden|" + name) (column order_key): the principal and the
    additional sets are mixed, so that neither set runs systematically earlier or later in the session;
  * the three seeds of an instance run one after the other; one PAIR per instance and seed;
  * pair index k counts from 0 over R and continues over D; order inside the pair: k even -> V1 then V2,
    k odd -> V2 then V1 (alternated, as the triples of F4-2);
  * short instances (R and V1 < 1 s in the screen): the pair is repeated up to 5 times (median time; cells must be
    identical in every repetition); the repetition stops after a repetition with a run > 10 s or a CRASH;
  * logged phase (separate, after both timed phases): every instance x seed x arm once, 4 processes.
Outputs: plan_timed_R.tsv, plan_timed_D.tsv, plan_logged.tsv
"""
import csv
import os
import sys

OUT = sys.argv[1]
comp = list(csv.DictReader(open(os.path.join(OUT, "composition.csv"))))
SEEDS = (2, 3, 4)
k = 0
for st in ("R", "D"):
    rows = sorted([r for r in comp if r["stratum"] == st], key=lambda r: r["order_key"])
    with open(os.path.join(OUT, f"plan_timed_{st}.tsv"), "w") as fh:
        fh.write("pair\tinst\tpath\tseed\torder\tmaxrep\tset\n")
        for r in rows:
            for s in SEEDS:
                order = "V1,V2" if k % 2 == 0 else "V2,V1"
                maxrep = 5 if r["short"] == "1" else 1
                fh.write(f"{k}\t{r['inst']}\t{r['path']}\t{s}\t{order}\t{maxrep}\t{r['set']}\n")
                k += 1
with open(os.path.join(OUT, "plan_logged.tsv"), "w") as fh:
    fh.write("job\tinst\tpath\tseed\tarm\n")
    j = 0
    for arm in ("V1", "V2"):
        for r in sorted(comp, key=lambda r: (r["stratum"] != "D", r["order_key"])):  # long D runs first
            for s in SEEDS:
                fh.write(f"{j}\t{r['inst']}\t{r['path']}\t{s}\t{arm}\n")
                j += 1
print(f"pares cronometrados: {k} (R {sum(1 for r in comp if r['stratum'] == 'R') * 3}, "
      f"D {sum(1 for r in comp if r['stratum'] == 'D') * 3}); corridas con registro: {j}")
