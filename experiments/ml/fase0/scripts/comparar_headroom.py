#!/usr/bin/env python3
"""Fase 0: compara nuestras muestras de margen por nodo con las de
upstream/ml-branching (results/headroom/samples), y recalcula el regret.

Para cada instancia en resultados/headroom/ se emparejan las muestras por
orden (misma semilla => mismos nodos muestreados) y se compara:
  - cuántas muestras hay en cada lado,
  - si el nodo es el mismo (profundidad y variable bisectada),
  - si las etiquetas (nodos del dive por candidato, censurado o no) coinciden.
Después se calcula el regret de lsmear-guard:10 y de lsmear en ambos lados,
con la misma definición que results/headroom/analyze.py.

    python3 scripts/comparar_headroom.py [--ml /home/user/wt-ml]
"""
import argparse
import glob
import json
import math
import os

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cargar(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path) if l.strip()]


def etiquetas(s):
    return sorted((l["var"], l["nodes"], bool(l["censored"]))
                  for l in s["labels"] if l["valid"])


def regret(muestras, clave):
    """media geométrica, sobre los nodos informativos, de y(elección)/y(mejor)."""
    logs = []
    for s in muestras:
        L = [l for l in s["labels"] if l["valid"]]
        hechos = [l["nodes"] for l in L if not l["censored"]]
        if len(L) < 2 or not hechos:
            continue
        y = {l["var"]: l["nodes"] for l in L}
        v = s["node"].get(clave)
        if v in y:
            logs.append(math.log(y[v] / min(hechos)))
    return (math.exp(sum(logs) / len(logs)), len(logs)) if logs else (float("nan"), 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ml", default="/home/user/wt-ml")
    a = ap.parse_args()
    ref_dir = os.path.join(a.ml, "results", "headroom", "samples")

    print(f"{'instancia':<12} {'n nuestro':>9} {'n orig':>6} {'mismo nodo':>10} "
          f"{'mismas etiq.':>12} {'regret guard (nos/orig)':>24} {'regret lsmear (nos/orig)':>25}")
    tot = {"n": 0, "nodo": 0, "etiq": 0}
    for f in sorted(glob.glob(os.path.join(AQUI, "resultados", "headroom", "*.jsonl"))):
        inst = os.path.basename(f)[:-6]
        nos, orig = cargar(f), cargar(os.path.join(ref_dir, inst + ".jsonl"))
        k = min(len(nos), len(orig))
        nodo = sum(1 for i in range(k)
                   if nos[i]["node"].get("depth") == orig[i]["node"].get("depth")
                   and nos[i]["node"].get("bisect_var") == orig[i]["node"].get("bisect_var"))
        etiq = sum(1 for i in range(k) if etiquetas(nos[i]) == etiquetas(orig[i]))
        tot["n"] += k; tot["nodo"] += nodo; tot["etiq"] += etiq
        rg = [regret(x, "bisect_var")[0] for x in (nos, orig)]
        rl = [regret(x, "lsmear_var")[0] for x in (nos, orig)]
        print(f"{inst:<12} {len(nos):>9} {len(orig):>6} {nodo:>5}/{k:<4} {etiq:>7}/{k:<4} "
              f"{rg[0]:>11.2f} / {rg[1]:<10.2f} {rl[0]:>12.2f} / {rl[1]:<10.2f}")
    if tot["n"]:
        print(f"\nTotal emparejadas: {tot['n']}; mismo nodo {tot['nodo']} "
              f"({100*tot['nodo']/tot['n']:.0f}%); mismas etiquetas {tot['etiq']} "
              f"({100*tot['etiq']/tot['n']:.0f}%)")


if __name__ == "__main__":
    main()
