#!/usr/bin/env python3
"""Analiza el barrido de precisión (pendiente de log nodos vs log 1/eps) y los volcados por nodo
(dónde están las cajas procesadas respecto del óptimo y cuánta búsqueda ocurre tras el último loup)."""
import os, sys, numpy as np, pandas as pd
D = os.path.join(os.path.dirname(__file__), '..', 'resultados')
b = pd.read_csv(os.path.join(D, 'barrido_eps.csv'))
s = b[b.eps != 'def'].copy(); s['eps'] = s.eps.astype(float)
filas = []
for i, g in s.groupby('instancia'):
    ok = g[(g.estado == 'complete') & (g.nodos > 0)]
    pend = np.polyfit(np.log10(1 / ok.eps), np.log10(ok.nodos), 1)[0] if len(ok) >= 3 else np.nan
    # pendiente en el tramo fino (eps <= 1e-4), donde el cluster debería dominar
    f = ok[ok.eps <= 1e-4]
    pf = np.polyfit(np.log10(1 / f.eps), np.log10(f.nodos), 1)[0] if len(f) >= 3 else np.nan
    nod = {f'n_{e:g}': g.set_index('eps').nodos.get(e) for e in sorted(g.eps, reverse=True)}
    filas.append(dict(instancia=i, grupo=g.grupo.iloc[0], nvar=g.nvar.iloc[0], resueltos=len(ok),
                      pendiente=round(pend, 2), pendiente_fina=round(pf, 2), **nod))
t = pd.DataFrame(filas)

def volcado(i):
    p = os.path.join(D, 'nodos', i + '.txt')
    if not os.path.exists(p): return {}
    N, L = [], []
    for k, l in enumerate(open(p)):
        x = l.split()
        if x[0] == 'N': N.append([float(v) for v in x[1:]])
        else: L.append((len(N), float(x[1]), np.array(x[2:], float)))
    if not N or not L: return {}
    N = np.array(N); n = (N.shape[1] - 4) // 2
    mid, rad = N[:, 4:4 + n], N[:, 4 + n:]
    k_last, fstar, xs = L[-1]
    escala = np.where(np.isfinite(2 * rad).all(0), (2 * rad).max(0), 1.0); escala[escala == 0] = 1
    dist = (np.maximum(0, np.abs(mid - xs) - rad) / escala).max(1)       # distancia inf. escalada caja–x*
    ancho = (2 * rad / escala).max(1)
    lb = N[:, 1]; gap = (fstar - lb) / max(1.0, abs(fstar))
    return dict(nodos_volcado=len(N), tras_ultimo_loup=round(1 - k_last / len(N), 3),
                cerca_1e2=round((dist <= 1e-2).mean(), 3), cerca_1e3=round((dist <= 1e-3).mean(), 3),
                contiene_x=round((dist == 0).mean(), 3),
                ancho_mediano=float(np.median(ancho)),
                gap_mediano=float(np.median(gap[np.isfinite(gap)])) if np.isfinite(gap).any() else np.nan)
v = pd.DataFrame([dict(instancia=i, **volcado(i)) for i in t.instancia])
t = t.merge(v, on='instancia', how='left')
t['pend/(n/2)'] = (t.pendiente_fina / (t.nvar / 2)).round(2)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
print(t.sort_values(['grupo', 'instancia']).to_string(index=False))
t.to_csv(os.path.join(D, 'resumen.csv'), index=False)
