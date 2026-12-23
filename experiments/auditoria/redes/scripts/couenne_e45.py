#!/usr/bin/env python3
"""Análisis de E4 (semillas y permutaciones) y E5 (feas_tolerance 1e-6) de couenne_detalle.jsonl."""
import collections, json, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "resultados", "couenne_detalle.jsonl")
R = [json.loads(l) for l in open(SAL)]
ref = {}
for f in ("corridas.jsonl", "corridas_escala.jsonl"):
    for l in open(os.path.join(AQUI, "resultados", f)):
        r = json.loads(l)
        if r["solver"] == "ibex":
            ref[r["instancia"]] = r


def juicio(r):
    ub, lb = ref[r["inst"]].get("obj"), ref[r["inst"]].get("dual")
    v = r["veredicto"]
    if v == "infactible":
        return "FALSO_INF"
    if v == "optimo":
        if r.get("obj_en_x") is not None and r["obj_en_x"] - ub > 1e-4:
            return "FALSO_OPT"
        if r.get("viol") is not None and r["viol"] > 1e-6 and lb - r["obj_en_x"] > 1e-6:
            return "OPT_INFACTIBLE"
        return "ok"
    return v


print("== E4: semillas (s1–s3) y permutaciones (p1–p3)")
E4 = [r for r in R if (r["semilla"] or r["perm"]) and r["variante"] == "defecto"]
for conj in ("instancias", "instancias_escala"):
    G = collections.defaultdict(list)
    for r in E4:
        if r["dir"] == conj:
            G[(r["inst"], r["form"])].append(r)
    cambia, cnt = [], collections.Counter()
    for k, rs in sorted(G.items()):
        js = [juicio(r) for r in rs]; cnt.update(js)
        vs = {r["veredicto"] for r in rs}
        objs = [r["obj_en_x"] for r in rs if r["veredicto"] == "optimo" and r.get("obj_en_x") is not None]
        sp = max(objs) - min(objs) if objs else 0
        if len(set(js)) > 1 or sp > 1e-4:
            cambia.append(f"{k[0]} {k[1]}: " + ", ".join(f"{'s' + str(r['semilla']) if r['semilla'] else 'p' + str(r['perm'])}={juicio(r)}"
                                                       f"({r.get('obj_en_x') if r.get('obj_en_x') is None else round(r['obj_en_x'], 4)})" for r in rs))
    print(f"{conj}: {len(G)} pares instancia×forma, {sum(len(v) for v in G.values())} corridas; juicios: {dict(cnt)}")
    print(f"  pares cuyo juicio u óptimo cambia entre semillas/permutaciones: {len(cambia)}")
    for c in cambia:
        print("   ", c)

print("\n== E5: feas_tolerance 1e-6 en todo ctr")
E5 = [r for r in R if r["variante"] == "feastol_1e-6" and r["tlim"] in (30, 60)]
for conj in ("instancias", "instancias_escala"):
    for form in ("red", "full"):
        G = [r for r in E5 if r["dir"] == conj and r["form"] == form]
        c = collections.Counter(juicio(r) for r in G)
        viol = [r["viol"] for r in G if r["veredicto"] == "optimo" and r.get("viol") is not None]
        print(f"{conj:18s} {form:4s} n={len(G):3d} {dict(c)}  viol máx / 1e-6 = {max(viol, default=np.nan) / 1e-6:.1f}")
        for r in G:
            if juicio(r) in ("FALSO_INF", "FALSO_OPT", "caida", "falla"):
                print(f"     {juicio(r)} {r['inst']} obj_en_x={r.get('obj_en_x')} ub={ref[r['inst']]['obj']:.5f}")
