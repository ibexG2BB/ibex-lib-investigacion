#!/usr/bin/env python3
"""Genera familias de problemas escalables en Minibex (.bch).

Cada familia aísla una fuente distinta de dificultad para un B&B por intervalos,
y se genera para varios tamaños n. Cuando se conoce el óptimo global, se guarda
en instancias/optimos.csv para verificar el rigor de los resultados.

Familias:
  trid        cuadrática convexa acoplada (sin restricciones)     f* = -n(n+4)(n-1)/6
  rosenbrock  valle no convexo, un solo mínimo global             f* = 0
  styblinski  separable, 2^n mínimos locales                      f* = -39.16616570377142 n
  rastrigin   separable, ~11^n mínimos locales (muy multimodal)   f* = 0
  bola        lineal sobre bola (restricción convexa)             f* = -sqrt(n)
  esfera_eq   lineal sobre esfera (restricción de IGUALDAD)       f* = -sqrt(sum i^2)
  cadena      lineal con restricciones bilineales no convexas      f* desconocido
"""
import csv
import math
import os
import sys

TAMANOS = [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50]


def bch(nombre, n, dominio, objetivo, restricciones=()):
    lo, hi = dominio
    lines = [f"// {nombre}, n={n} (generado por generar_familias.py)", "variables"]
    lines.append(f"  x[{n}] in [{lo},{hi}];")
    lines.append("minimize")
    lines.append("  " + objetivo + ";")
    # Minibex exige el bloque "constraints" aunque esté vacío.
    lines.append("constraints")
    lines += ["  " + c + ";" for c in restricciones]
    lines.append("end")
    return "\n".join(lines) + "\n"


def x(i):  # índice 1-based -> Minibex 1-based x(i)
    return f"x({i})"


def trid(n):
    obj = " + ".join(f"({x(i)}-1)^2" for i in range(1, n + 1))
    obj += " - (" + " + ".join(f"{x(i)}*{x(i-1)}" for i in range(2, n + 1)) + ")"
    return bch("trid", n, (-n * n, n * n), obj), -n * (n + 4) * (n - 1) / 6


def rosenbrock(n):
    obj = " + ".join(f"100*({x(i+1)}-{x(i)}^2)^2 + (1-{x(i)})^2" for i in range(1, n))
    return bch("rosenbrock", n, (-5, 10), obj), 0.0


def styblinski(n):
    obj = "0.5*(" + " + ".join(f"{x(i)}^4 - 16*{x(i)}^2 + 5*{x(i)}" for i in range(1, n + 1)) + ")"
    return bch("styblinski", n, (-5, 5), obj), -39.16616570377142 * n


def rastrigin(n):
    obj = f"{10*n} + " + " + ".join(
        f"{x(i)}^2 - 10*cos(6.283185307179586*{x(i)})" for i in range(1, n + 1))
    return bch("rastrigin", n, (-5.12, 5.12), obj), 0.0


def bola(n):
    obj = "-(" + " + ".join(x(i) for i in range(1, n + 1)) + ")"
    ctr = " + ".join(f"{x(i)}^2" for i in range(1, n + 1)) + " <= 1"
    return bch("bola", n, (-2, 2), obj, [ctr]), -math.sqrt(n)


def esfera_eq(n):
    obj = " + ".join(f"{i}*{x(i)}" for i in range(1, n + 1))
    ctr = " + ".join(f"{x(i)}^2" for i in range(1, n + 1)) + " = 1"
    return bch("esfera_eq", n, (-2, 2), obj, [ctr]), -math.sqrt(sum(i * i for i in range(1, n + 1)))


def cadena(n):
    obj = " + ".join(x(i) for i in range(1, n + 1))
    ctrs = [f"{x(i)}*{x(i+1)} >= 1" for i in range(1, n)]
    return bch("cadena", n, (0.1, 10), obj, ctrs), None


FAMILIAS = {f.__name__: f for f in (trid, rosenbrock, styblinski, rastrigin, bola, esfera_eq, cadena)}


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "optimos.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["instancia", "familia", "n", "f_opt"])
        for fam, gen in FAMILIAS.items():
            for n in TAMANOS:
                texto, fopt = gen(n)
                nombre = f"{fam}_{n:02d}"
                with open(os.path.join(outdir, nombre + ".bch"), "w") as f:
                    f.write(texto)
                w.writerow([nombre, fam, n, "" if fopt is None else repr(fopt)])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "instancias")
