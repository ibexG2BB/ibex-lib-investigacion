#!/usr/bin/env python3
"""F5-2: integrity watch while the phases run (f52/IDENTIDAD_F5-2.md §5, condition 5). Read-only: it never touches
a result file and computes no comparison between arms (no ratio, no verdict).

usage (from experiments/lsmear_f5/): python3 -I f52/f52_watch.py [results/f52]
Prints one line per discrepancy, sorted; nothing if there is none:
  ALERTA-X     INFEASIBLE / UNBOUNDED_OBJ where another run of the same instance has a feasible point (finite loup)
  ALERTA-X     two runs of the same instance with finite, disjoint [uplo, loup]
  ALERTA-REP   repetitions of the same pair and arm with different status, cells or bounds (SUCCESS runs)
  ALERTA-CTRL  timed and logged runs, both SUCCESS, with different cells
  ALERTA-FLAG  wrong v2 / v2n flag or time limit
  AVISO-CRASH  a run that is CRASH after its retry (a result in the protocol; reported, not an alarm)
"""
import math
import os
import sys

R = sys.argv[1] if len(sys.argv) > 1 else "results/f52"


def parse(path):
    out = []
    if not os.path.exists(path):
        return out
    for l in open(path):
        if l.startswith("RESULT") and l.endswith("\n"):
            out.append(dict(kv.split("=", 1) for kv in l.rstrip("\n").split("\t")[1:] if "=" in kv))
    return out


def num(d, k):
    try:
        return float(d.get(k))
    except (TypeError, ValueError):
        return float("nan")


timed = [(d, "cronometrada") for f in ("timed_R.tsv", "timed_D.tsv") for d in parse(os.path.join(R, f))]
logged = [(d, "registro") for f in ("logged_v1.tsv", "logged_v2.tsv") for d in parse(os.path.join(R, f))]
alerts = set()
by_inst = {}
for d, kind in timed + logged:
    by_inst.setdefault(d["file"], []).append((d, kind))
    if d["status"] != "CRASH":
        want = "1" if d.get("arm") == "V2" else "0"
        if d.get("v2") != want or d.get("v2n") != "0" or d.get("timeout") != "300":
            alerts.add(f"ALERTA-FLAG {os.path.basename(d['file'])} s{d['seed']} {d.get('arm')} ({kind}): "
                       f"v2={d.get('v2')} v2n={d.get('v2n')} timeout={d.get('timeout')}")
for f, runs in by_inst.items():
    n = os.path.basename(f)[:-4]
    feas = [(d, k) for d, k in runs if math.isfinite(num(d, "loup"))]
    if feas:
        for d, k in runs:
            if d["status"] in ("INFEASIBLE", "UNBOUNDED_OBJ"):
                alerts.add(f"ALERTA-X {n} s{d['seed']} {d.get('arm')} ({k}) {d['status']} con punto factible en otra "
                           f"corrida")
    fin = [(d, k) for d, k in runs if math.isfinite(num(d, "uplo")) and math.isfinite(num(d, "loup"))]
    if fin:
        du = max(fin, key=lambda x: num(x[0], "uplo"))
        dl = min(fin, key=lambda x: num(x[0], "loup"))
        if num(du[0], "uplo") > num(dl[0], "loup"):
            alerts.add(f"ALERTA-X {n} intervalos disjuntos: uplo {num(du[0], 'uplo'):.12g} ({du[0].get('arm')} "
                       f"s{du[0]['seed']} {du[1]}) > loup {num(dl[0], 'loup'):.12g} ({dl[0].get('arm')} "
                       f"s{dl[0]['seed']} {dl[1]})")
reps = {}
final = {}
for d, _ in timed:
    key = (os.path.basename(d["file"])[:-4], d["seed"], d.get("arm"))
    final[(key, d.get("rep"))] = d                 # retry (later line) wins
for (key, rep), d in final.items():
    reps.setdefault(key, []).append(d)
for key, ds in reps.items():
    if all(d["status"] == "SUCCESS" for d in ds):
        sig = {(d.get("nb_cells"), d.get("uplo"), d.get("loup")) for d in ds}
        if len(sig) > 1:
            alerts.add(f"ALERTA-REP {key[0]} s{key[1]} {key[2]}: {len(sig)} resultados distintos en {len(ds)} repeticiones")
    elif len({d["status"] for d in ds}) > 1:
        alerts.add(f"ALERTA-REP {key[0]} s{key[1]} {key[2]}: estados {sorted({d['status'] for d in ds})}")
    if ds[0]["status"] == "CRASH":
        alerts.add(f"AVISO-CRASH {key[0]} s{key[1]} {key[2]} (cronometrada, tras el reintento)")
tfirst = {k: ds[0] for k, ds in reps.items()}
lg = {}
for d, _ in logged:
    lg[(os.path.basename(d["file"])[:-4], d["seed"], d.get("arm"))] = d
for k, d in lg.items():
    t = tfirst.get(k)
    if t and t["status"] == "SUCCESS" and d["status"] == "SUCCESS" and t.get("nb_cells") != d.get("nb_cells"):
        alerts.add(f"ALERTA-CTRL {k[0]} s{k[1]} {k[2]}: cronometrada {t.get('nb_cells')} / con registro {d.get('nb_cells')}")
for a in sorted(alerts):
    print(a)
