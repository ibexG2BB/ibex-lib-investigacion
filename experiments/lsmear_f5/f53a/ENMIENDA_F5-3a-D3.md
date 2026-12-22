# Enmienda F5-3a-D3: adjudicación de las banderas D3 del cribado (PREREG_F5-3a.md §7)

Fecha: 2026-12-22. Escrita después del cribado con V1 y **antes de cualquier corrida de V2** (no se ha ejecutado
ninguna). La adjudicación usa solo el texto de los modelos, nunca el rendimiento de V1.

## Regla (prerregistrada, sin cambios)

D3 marca una instancia cribada de MINLPLib que tiene **el mismo óptimo y el mismo nvar** que una instancia ya cribada
de GLOBALLib o de COCONUT. Se excluye **solo si la lectura de los dos modelos demuestra que son el mismo problema**.

## Banderas (`results/f53a/population.txt`, sección D3)

| Instancia de MINLPLib | Clase tras el cribado | Comparada con | ¿Hace falta adjudicar? |
|---|---|---|---|
| `mathopt3` | **R (E nueva)** | `ex14_1_5`, `ex14_1_2`, `ex14_2_3`, `ex14_2_7` (benchs/optim); `matrix2` (COCONUT) | **Sí** |
| `mathopt1`, `mathopt2`, `mathopt4` | fuera (< 50 celdas) | `ex14_1_9`, `ex4_1_5`, `ex8_1_4`, `exinfinity2`, `exinfinity3`, `rosenbrock`, `schaffer`, `test_infinity2` | No: ya están fuera por otro criterio |
| `st_e06` | fuera (0 celdas) | `ex14_1_1`, `ex14_1_3`, `ex14_1_4`, `ex14_1_8`, `ex14_2_2`, `f1` | No |
| `st_qpc-m3b`, `st_qpc-m3c`, `st_qpc-m4` | fuera (< 50 celdas) | `dixchlng`, `ex14_1_7`, `rosenbrock10`, `ship-1` | No |

En todas el óptimo compartido es **0** (o ≈ 0), un valor que comparten muchos problemas sin relación entre sí. Por eso la
bandera es débil, como ya advertía F5-3v («coincidencia débil (óptimo ≈ 0 y mismo tamaño; no se excluye)»).

## Adjudicación de `mathopt3`: **problemas distintos → se mantiene en E**

`mathopt3` (página de MINLPLib, modelo GAMS; `f53a/bch/mathopt3.bch`):
- 6 variables, **7 restricciones**: 4 de igualdad no lineales y 3 lineales de desigualdad;
- usa **seno y coseno**: `10*sqr(sin(x1 + x5 - x6))` en el objetivo, y `sin(x2)`, `sin(-x1 - x3 + x6)`,
  `x2*x6*cos(x5)` y `sin(x3*x4)` en las restricciones;
- procedencia: «GAMS Model Library model mathopt3», aplicación «Test Problem».

Ninguno de los modelos comparados contiene funciones trigonométricas:

| Modelo comparado | Comprobación | Estructura |
|---|---|---|
| `ex14_1_5` | 0 líneas con `sin(`/`cos(` | Cuatro igualdades lineales del tipo `2*x1 + x2 + x3 + x4 + x5 - 6 = 0` y un producto de cinco variables |
| `ex14_1_2` | 0 | Polinomios con coeficientes pequeños (`2.8845e-6*x2^2` …) |
| `ex14_2_3`, `ex14_2_7` | 0 | Logaritmos y cocientes de tipo UNIFAC (equilibrio de fases), `ln(...)`, `.../(229.664 + x5)` |
| `matrix2` (COCONUT) | 0 operadores `sin`/`cos` en el `.nl` (códigos o41/o46: 0 frente a 5 en `mathopt3.nl`) | 2 restricciones |

**Conclusión:** `mathopt3` no es el mismo problema que ninguno de los cinco. La coincidencia se debe solo a que el
óptimo es 0 y nvar = 6. Se mantiene en `F53_E.txt` sin cambios.

## Efecto

Ninguno sobre las listas: `F53_E.txt` (sha256 `94fffa5b…`) y `F53_H.txt` (sha256 `6618d453…`) quedan como las escribió
`f53a_select.py`.
