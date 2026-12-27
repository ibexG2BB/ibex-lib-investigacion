#!/usr/bin/env python3
"""P2: bisección por strong branching (SB) en la búsqueda completa.

Brazos corridos a la vez (experiments/componentes/scripts/brazos.sh, 60 s):
  completo_r3      LSmear-lffix (referencia)
  completo_sb      --oracle --oracle-score sb: en cada nodo contrae los dos hijos
                   de cada candidato y bisecta en el que poda más hijos (luego
                   menor volumen total)
  completo_sbcons  ídem con --sb-ratio 0.1: se aparta de LSmear solo si SB poda
                   más hijos, o los mismos con <= 10% del volumen abierto
Pregunta: ¿SB reduce nodos? ¿y tiempo? Si reduce nodos pero no tiempo, el costo
de SB es el problema y aproximarlo barato es un objetivo de aprendizaje.
Métrica de tiempo como fase1/scripts/confirmar_affine.py.

    python3 scripts/analizar.py > resultados/resumen.md
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fase1", "scripts"))
from confirmar_affine import cargar, comparar, gm_ci

def main():
    ref = cargar("completo_r3")
    L = ["# P2: strong branching en la búsqueda completa (275 instancias, 60 s)\n"]
    for b in ["completo_sb", "completo_sbcons"]:
        a = cargar(b)
        filas = []
        for sub, f in [("todas", None), ("suites", lambda i: i.get_level_values(0) != "familias"),
                       ("familias", lambda i: i.get_level_values(0) == "familias")] + \
                      [(g, (lambda i, g=g: i.get_level_values(0) == g)) for g in ["easy", "medium", "hard", "unsolved"]]:
            filas.append({"conjunto": sub, **comparar(a, ref, f)})
        L.append(f"## `{b}` / `completo_r3`\n")
        L.append(pd.DataFrame(filas).to_markdown(index=False) + "\n")
        # nodos vs tiempo, instancia por instancia (ambas resueltas, alguna > 1 s)
        idx = a.index.intersection(ref.index)
        A, R = a.loc[idx], ref.loc[idx]
        both = A.ok & R.ok & (np.maximum(A.cpu, R.cpu) > 1)
        rn = np.maximum(A.nodos[both], 1) / np.maximum(R.nodos[both], 1)
        rt = np.maximum(A.cpu[both], .01) / np.maximum(R.cpu[both], .01)
        tpn = rt / rn
        gn, gt = gm_ci(rn), gm_ci(rt)
        L.append(f"Instancias resueltas por ambos con alguna corrida > 1 s (n={int(both.sum())}): "
                 f"nodos {gn[0]:.2f} [{gn[1]:.2f}, {gn[2]:.2f}], tiempo {gt[0]:.2f} [{gt[1]:.2f}, {gt[2]:.2f}], "
                 f"tiempo por nodo {float(np.exp(np.log(tpn).mean())):.2f}. "
                 f"Menos nodos en {int((rn < 0.9).sum())}, más en {int((rn > 1.1).sum())}; "
                 f"menos tiempo en {int((rt < 0.9).sum())}, más en {int((rt > 1.1).sum())}.\n")
        t = pd.DataFrame({"nodos": rn.round(2), "tiempo": rt.round(2)}).sort_values("nodos")
        L.append("Extremos (razón SB / referencia):\n")
        L.append(pd.concat([t.head(6), t.tail(6)]).reset_index().to_markdown(index=False) + "\n")
    print("\n".join(L))

if __name__ == "__main__":
    main()
