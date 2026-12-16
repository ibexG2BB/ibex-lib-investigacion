#!/usr/bin/env python3
"""P1c: margen por nodo de la bisección, redes embebidas contra COCONUT.

Misma definición que upstream/ml-branching results/headroom/analyze.py: en
cada nodo muestreado todos los candidatos corrieron un dive con el mismo
presupuesto (500 nodos, sin poda); el mejor es el de menos nodos entre los
que terminaron. Regret de una regla = y(su elección) / y(mejor); si su dive no
terminó cuenta el presupuesto (cota inferior). Nodos sin ningún dive
terminado no informan y se cuentan aparte. Media geométrica por instancia y
luego entre instancias.

Conjuntos (mismo binario, mismos parámetros):
  redes:   resultados/headroom/*.jsonl (este directorio)
  coconut: ../fase0/resultados/headroom/*.jsonl (12 instancias de la fase 0,
           elegidas con margen alto en el estudio original: sesgo hacia arriba)

    python3 scripts/analizar_headroom.py > resultados/resumen_headroom.md
"""
import glob
import math
import json
import os

import pandas as pd

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONJ = {"redes": os.path.join(AQUI, "resultados", "headroom"),
        "coconut (fase 0)": os.path.join(AQUI, "..", "fase0", "resultados", "headroom")}


def nodos_de(path):
    filas, vacios = [], 0
    for l in open(path):
        if not l.strip():
            continue
        s = json.loads(l)
        L = [x for x in s["labels"] if x["valid"]]
        hechos = [x["nodes"] for x in L if not x["censored"]]
        if len(L) < 2:
            continue
        if not hechos:
            vacios += 1
            continue
        best = min(hechos)
        y = {x["var"]: x["nodes"] for x in L}
        n = s["node"]
        r = {"ncand": len(L), "peor": max(y.values()) / best, "depth": n.get("depth")}
        for regla, clave in [("guard", "bisect_var"), ("lsmear", "lsmear_var")]:
            v = n.get(clave)
            if v in y:
                r[regla] = y[v] / best
        filas.append(r)
    return filas, vacios


def geo(x):
    x = [v for v in x if v == v]
    return math.exp(sum(math.log(v) for v in x) / len(x)) if x else float("nan")


def main():
    L = ["# P1c: margen por nodo de la bisección\n"]
    resumen = []
    for nombre, d in CONJ.items():
        por_inst = []
        for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
            filas, vacios = nodos_de(f)
            inst = os.path.basename(f)[:-6]
            if not filas:
                por_inst.append({"instancia": inst, "nodos inf.": 0, "sin informar": vacios})
                continue
            df = pd.DataFrame(filas)
            for c in ["guard", "lsmear"]:          # la elección puede no estar entre los candidatos
                if c not in df:
                    df[c] = float("nan")
            por_inst.append({"instancia": inst, "nodos inf.": len(df), "sin informar": vacios,
                             "candidatos (mediana)": df.ncand.median(),
                             "regret guard": round(geo(df.guard), 2),
                             "regret lsmear": round(geo(df.lsmear), 2),
                             "lsmear elige el mejor": f"{100 * (df.lsmear.dropna() <= 1.0001).mean():.0f}%",
                             "peor/mejor (mediana)": round(df.peor.median(), 2)})
        t = pd.DataFrame(por_inst)
        L.append(f"## {nombre}\n")
        L.append(t.to_markdown(index=False) + "\n")
        ok = t[t["nodos inf."] > 0]
        resumen.append({"conjunto": nombre, "instancias informativas": len(ok),
                        "nodos informativos": int(ok["nodos inf."].sum()),
                        "regret guard (geo entre inst.)": round(geo(ok["regret guard"]), 2),
                        "regret lsmear (geo entre inst.)": round(geo(ok["regret lsmear"]), 2)})
    L.insert(1, pd.DataFrame(resumen).to_markdown(index=False) + "\n\n"
             "Referencia del estudio original de `ml-branching` (45 instancias COCONUT): "
             "regret guard 1.58, lsmear 1.54.\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
