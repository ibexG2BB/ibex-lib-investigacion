#!/usr/bin/env python3
"""Piloto de amplificación (auditoría 10.2 x redes embebidas 10.7).

Genera redes tanh y las guarda como .npz (pesos) y .bch (Minibex, espacio
reducido: una función por capa, cada neurona aparece una vez en el DAG).

Familias:
  rand: d=2, w=4, L in {1,2,3,4}, ganancia s in {0.5,1,2,4}, semillas {1,2}.
        W_k ~ N(0,1)*s/sqrt(fan_in), b ~ N(0,0.5^2); capa de salida N(0,1)/sqrt(w).
  styb, trid: MLP entrenado (como P1): d=2, w=8, L in {1,2,3,4}, semilla 1.
Tipos de problema (x in [-1,1]^d):
  min: minimizar NN(x).
  ctr: minimizar x1+x2 s.t. NN(x) <= q, q = cuantil 20% de NN sobre la caja.

    python3 scripts/generar.py            # piloto (instancias/)
    python3 scripts/generar.py --escala   # escala (instancias_escala/): d in {4,6}, w in {8,16},
                                          # L in {2,3}; rand s in {1,4} y styb/trid entrenadas
"""
import csv, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(AQUI, "instancias_escala" if "--escala" in sys.argv else "instancias")
sys.path.insert(0, os.path.join(AQUI, "..", "..", "ml", "p1_redes", "scripts"))
from generar_redes import styb, trid  # noqa: E402


def num(v):
    return f"{v:.17g}"


def lineal(W, b, j, nombre):
    t = [f"{num(W[i, j])}*{nombre}({i + 1})" for i in range(W.shape[0])]
    return " + ".join(t).replace("+ -", "- ") + f" + {num(b[j])}".replace("+ -", "- ")


def a_minibex(Ws, Bs, tipo, q):
    L = len(Ws) - 1
    d = Ws[0].shape[0]
    lineas, n_in = [], d
    for k in range(L):
        n_out = Ws[k].shape[1]
        cuerpo = " ;\n    ".join(f"tanh({lineal(Ws[k], Bs[k], j, 'h')})" for j in range(n_out))
        lineas.append(f"function C{k + 1}(h[{n_in}])\n  return ({cuerpo});\nend")
        n_in = n_out
    lineas.append(f"function NN(h[{n_in}])\n  return {lineal(Ws[L], Bs[L], 0, 'h')};\nend")
    comp = "x"
    for k in range(L):
        comp = f"C{k + 1}({comp})"
    red_x = f"NN({comp})"
    lineas.append(f"variables\n  x[{d}] in [-1,1];")
    if tipo == "min":
        lineas.append(f"minimize\n  {red_x};\nconstraints\nend")
    else:
        obj = " + ".join(f"x({i + 1})" for i in range(d))
        lineas.append(f"minimize\n  {obj};\nconstraints\n  {red_x} <= {num(q)};\nend")
    return "\n".join(lineas) + "\n"


def adelante(Ws, Bs, X):
    h = X
    for W, b in zip(Ws[:-1], Bs[:-1]):
        h = np.tanh(h @ W + b)
    return h @ Ws[-1] + Bs[-1]


def guardar(nombre, Ws, Bs, meta, filas):
    X = np.random.default_rng(0).uniform(-1, 1, size=(20000, Ws[0].shape[0]))
    q = float(np.quantile(adelante(Ws, Bs, X)[:, 0], 0.2))
    for tipo in ["min", "ctr"]:
        n = f"{nombre}_{tipo}"
        with open(os.path.join(OUT, n + ".bch"), "w") as fh:
            fh.write(a_minibex(Ws, Bs, tipo, q))
        np.savez(os.path.join(OUT, n + ".npz"), tipo=tipo, q=q, L=len(Ws) - 1,
                 **{f"W{k}": W for k, W in enumerate(Ws)}, **{f"b{k}": b for k, b in enumerate(Bs)})
        # producto de normas inf (filas = salidas): cota de amplificación
        amp = sum(np.prod([np.abs(W.T).sum(1).max() for W in Ws[k + 1:]]) for k in range(len(Ws) - 1))
        filas.append(dict(instancia=n, tipo=tipo, q=q, amp_cota=amp, **meta))


def entrenar(f, d, L, w):
    from sklearn.neural_network import MLPRegressor
    rng = np.random.default_rng(1 + 1000 * d + 100 * L + w)
    n = 2000 * d
    X = rng.uniform(-1, 1, size=(n, d)); y = f(X, d); ys = (y - y.mean()) / y.std()
    red = MLPRegressor(hidden_layer_sizes=(w,) * L, activation="tanh", solver="lbfgs",
                       max_iter=3000, random_state=1, tol=1e-7).fit(X, ys)
    return list(red.coefs_), list(red.intercepts_)


def aleatoria(d, L, w, s, sem):
    rng = np.random.default_rng(1000 * sem + 100 * d + 10 * L + int(4 * s) + w)
    Ws, Bs, n_in = [], [], d
    for k in range(L):
        Ws.append(rng.normal(size=(n_in, w)) * s / np.sqrt(n_in)); Bs.append(rng.normal(size=w) * 0.5)
        n_in = w
    Ws.append(rng.normal(size=(w, 1)) / np.sqrt(w)); Bs.append(rng.normal(size=1) * 0.5)
    return Ws, Bs


def escala():
    os.makedirs(OUT, exist_ok=True)
    filas = []
    for d in [4, 6]:
        for w in [8, 16]:
            for L in [2, 3]:
                for s in [1, 4]:
                    Ws, Bs = aleatoria(d, L, w, s, 1)
                    guardar(f"rand_d{d}_w{w}_L{L}_s{s:g}", Ws, Bs, dict(fam="rand", d=d, L=L, w=w, s=s, sem=1), filas)
                for fn, f in [("styb", styb), ("trid", trid)]:
                    Ws, Bs = entrenar(f, d, L, w)
                    guardar(f"{fn}_d{d}_w{w}_L{L}", Ws, Bs, dict(fam=fn, d=d, L=L, w=w, s=np.nan, sem=1), filas)
    with open(os.path.join(OUT, "redes.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(filas[0])); wr.writeheader(); wr.writerows(filas)
    print(len(filas), "instancias")


def main():
    if "--escala" in sys.argv:
        return escala()
    os.makedirs(OUT, exist_ok=True)
    filas = []
    d, w = 2, 4
    for L in [1, 2, 3, 4]:
        for s in [0.5, 1, 2, 4]:
            for sem in [1, 2]:
                rng = np.random.default_rng(1000 * sem + 10 * L + int(4 * s))
                Ws, Bs, n_in = [], [], d
                for k in range(L):
                    Ws.append(rng.normal(size=(n_in, w)) * s / np.sqrt(n_in)); Bs.append(rng.normal(size=w) * 0.5)
                    n_in = w
                Ws.append(rng.normal(size=(w, 1)) / np.sqrt(w)); Bs.append(rng.normal(size=1) * 0.5)
                guardar(f"rand_L{L}_s{s:g}_r{sem}", Ws, Bs, dict(fam="rand", L=L, w=w, s=s, sem=sem), filas)
    from sklearn.neural_network import MLPRegressor
    for fn, f in [("styb", styb), ("trid", trid)]:
        for L in [1, 2, 3, 4]:
            w = 8
            rng = np.random.default_rng(1 + 1000 * d + 100 * L + w)
            n = 2000 * d
            X = rng.uniform(-1, 1, size=(n, d)); y = f(X, d); ys = (y - y.mean()) / y.std()
            red = MLPRegressor(hidden_layer_sizes=(w,) * L, activation="tanh", solver="lbfgs",
                               max_iter=3000, random_state=1, tol=1e-7).fit(X, ys)
            guardar(f"{fn}_L{L}", list(red.coefs_), list(red.intercepts_),
                    dict(fam=fn, L=L, w=w, s=np.nan, sem=1), filas)
    with open(os.path.join(OUT, "redes.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(filas[0])); wr.writeheader(); wr.writerows(filas)
    print(len(filas), "instancias")


if __name__ == "__main__":
    main()
