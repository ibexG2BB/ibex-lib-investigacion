# Fase 1: oráculo de componentes por subárbol

Subárboles cerrados por brazo: `affine` 97%, `completo` 97%, `completo_rep` 97%, `sin_cvx` 95%, `sin_ipopt_cvx` 95%, `xtaylor` 94%


### Tiempo de CPU (piso 0.01 s, timeout = 2x límite)

176 nodos internos en 22 instancias (más 22 raíces).

| política | regret vs oráculo por región (geo) | elige el mejor (±10%) |
|---|---|---|
| siempre `completo` (referencia) | 1.30 | 28% |
| mejor brazo fijo (`sin_ipopt_cvx`) | 1.12 | 80% |
| oráculo por instancia (mejor brazo en la raíz) | 1.17 | 64% |
| oráculo por región | 1.00 | 100% |

Regret de cada brazo fijo (geo) y cuántas veces es el mejor (±10%):

| brazo | regret | mejor en |
|---|---|---|
| `completo` | 1.30 | 28% |
| `xtaylor` | 1.83 | 31% |
| `affine` | 1.32 | 46% |
| `sin_cvx` | 1.37 | 29% |
| `sin_ipopt_cvx` | 1.12 | 80% |

### Nodos (determinista)

176 nodos internos en 22 instancias (más 22 raíces).

| política | regret vs oráculo por región (geo) | elige el mejor (±10%) |
|---|---|---|
| siempre `completo` (referencia) | 1.03 | 92% |
| mejor brazo fijo (`completo`) | 1.03 | 92% |
| oráculo por instancia (mejor brazo en la raíz) | 1.07 | 88% |
| oráculo por región | 1.00 | 100% |

Regret de cada brazo fijo (geo) y cuántas veces es el mejor (±10%):

| brazo | regret | mejor en |
|---|---|---|
| `completo` | 1.03 | 92% |
| `xtaylor` | 1.78 | 40% |
| `affine` | 1.36 | 45% |
| `sin_cvx` | 1.09 | 89% |
| `sin_ipopt_cvx` | 1.18 | 82% |

### Control de ruido de tiempo

`completo` contra su réplica exacta en 176 nodos: el 'oráculo' entre las dos gana 1.02x solo por ruido (diferencia típica entre corridas: 1.06x). Todo regret de tiempo por debajo de este nivel no es margen real.


Solo subárboles donde `completo` tarda ≥ 0.1 s (74 nodos, 20 instancias): regret de `completo` = 1.35.

Instancias con más margen (regret geo de la referencia):

| instancia | nodos | regret |
|---|---|---|
| ex8_1_3 | 4 | 8.74 |
| ex8_5_1bis | 1 | 1.74 |
| ex8_2_4 | 8 | 1.55 |
| ship-1 | 6 | 1.35 |
| ex6_1_3bis | 2 | 1.33 |
| ex6_2_9 | 3 | 1.33 |
| ex6_2_12 | 1 | 1.26 |
| ex6_1_3 | 8 | 1.24 |
