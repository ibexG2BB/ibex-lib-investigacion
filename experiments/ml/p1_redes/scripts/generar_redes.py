#!/usr/bin/env python3
"""P1: familias de problemas con redes neuronales embebidas (Sec. 10.7 del paper).

Se entrena un MLP con tanh (scikit-learn, lbfgs) como sustituto de una función
conocida sobre x in [-1,1]^d y se escribe en Minibex con una función por capa
(cada neurona aparece una vez en el DAG: espacio reducido, sin variables
auxiliares). Dos tipos de problema:

  min:  minimizar NN(x) sobre la caja.
  ctr:  minimizar sum(x) s.t. NN(x) <= q, con q el cuantil 20% de la salida
        de la red sobre los datos de entrenamiento (la red como restricción).

Funciones aprendidas (entrada escalada desde x in [-1,1]^d, salida estandarizada):
  styb: Styblinski-Tang en [-5,5]^d (no convexa, multimodal)
  trid: Trid en [-d^2, d^2]^d (convexa)

Ejes de tamaño (uno a la vez desde L=2, w=8, d=2):
  profundidad L in {1,2,3,4}; ancho w in {4,8,16,32}; dimensión d in {2,3,4,6,8}.

Escribe instancias/<fun>_<tipo>_d<d>_L<L>_w<w>.bch e instancias/redes.csv
(R^2 de ajuste, tamaño del DAG lo calcula correr.py con --features).

    python3 scripts/generar_redes.py [--semilla 1]
"""
import argparse
import csv
import os

import numpy as np
from sklearn.neural_network import MLPRegressor

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(AQUI, "instancias")


def styb(z, d):
    x = 5.0 * z
    return 0.5 * np.sum(x**4 - 16 * x**2 + 5 * x, axis=1)


def trid(z, d):
    x = d * d * z
    return np.sum((x - 1) ** 2, axis=1) - np.sum(x[:, 1:] * x[:, :-1], axis=1)


FUNS = {"styb": styb, "trid": trid}


def num(v):
    return f"{v:.10g}"


def lineal(W, b, j, nombre):
    """sum_i W[i,j]*nombre(i+1) + b[j], como texto Minibex."""
    t = [f"{num(W[i, j])}*{nombre}({i + 1})" for i in range(W.shape[0])]
    return " + ".join(t).replace("+ -", "- ") + f" + {num(b[j])}".replace("+ -", "- ")


def a_minibex(red, d, tipo, q):
    W, B = red.coefs_, red.intercepts_
    L = len(W) - 1                       # capas ocultas
    lineas = []
    entrada, n_in = "x", d
    for k in range(L):
        n_out = W[k].shape[1]
        cuerpo = " ;\n    ".join(f"tanh({lineal(W[k], B[k], j, 'h')})" for j in range(n_out))
        lineas.append(f"function C{k + 1}(h[{n_in}])\n  return ({cuerpo});\nend")
        n_in = n_out
    salida = lineal(W[L], B[L], 0, "h")
    lineas.append(f"function NN(h[{n_in}])\n  return {salida};\nend")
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


def configs():
    base = (2, 2, 8)                     # d, L, w
    vistos = []
    for L in [1, 2, 3, 4]:
        vistos.append((base[0], L, base[2]))
    for w in [4, 8, 16, 32]:
        vistos.append((base[0], base[1], w))
    for d in [2, 3, 4, 6, 8]:
        vistos.append((d, base[1], base[2]))
    return sorted(set(vistos))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--semilla", type=int, default=1)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    filas = []
    for fun, f in FUNS.items():
        for d, L, w in configs():
            rng = np.random.default_rng(a.semilla + 1000 * d + 100 * L + w)
            n = 2000 * d
            X = rng.uniform(-1, 1, size=(n, d))
            y = f(X, d)
            mu, sd = y.mean(), y.std()
            ys = (y - mu) / sd
            red = MLPRegressor(hidden_layer_sizes=(w,) * L, activation="tanh", solver="lbfgs",
                               max_iter=3000, random_state=a.semilla, tol=1e-7)
            red.fit(X[: int(0.8 * n)], ys[: int(0.8 * n)])
            r2 = red.score(X[int(0.8 * n):], ys[int(0.8 * n):])
            q = float(np.quantile(red.predict(X), 0.2))
            for tipo in ["min", "ctr"]:
                nombre = f"{fun}_{tipo}_d{d}_L{L}_w{w}"
                with open(os.path.join(OUT, nombre + ".bch"), "w") as fh:
                    fh.write(a_minibex(red, d, tipo, q))
                filas.append({"instancia": nombre, "fun": fun, "tipo": tipo, "d": d, "L": L, "w": w,
                              "neuronas": L * w, "pesos": sum(c.size for c in red.coefs_),
                              "r2_test": round(r2, 4), "q": q})
            print(f"{fun} d={d} L={L} w={w}: R2 test {r2:.3f}", flush=True)
    with open(os.path.join(OUT, "redes.csv"), "w", newline="") as fh:
        w_ = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w_.writeheader(); w_.writerows(filas)


if __name__ == "__main__":
    main()
