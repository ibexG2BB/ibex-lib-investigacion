# F2a — Prerregistro: diagnóstico pasivo de D2 (reparto de multiplicadores en el LP de LSmear)

Rama `exp/lsmear-f2` (desde `exp/lsmear-e2`, commit 107fe04). Documento escrito **antes** de implementar la
instrumentación y antes de cualquier corrida de F2. Su SHA-256 queda en `prereg_hashes.txt`.
Los análisis que se agreguen después se marcarán como **no planificados** en un documento aparte.

F2a es **solo observación**: no cambia ninguna decisión del optimizador. D2 **no** se implementa como estrategia.

## 1. Pregunta

¿Dependen los puntajes actuales de LSmear de cómo SoPlex reparte el multiplicador de cada cota entre sus dos
copias (fila de cota y cota de columna)? Si dependen, ¿con qué frecuencia cambia la variable elegida si se
usa un reparto canónico?

## 2. Notación (código real, `src/bisector/ibex_LSmear.cpp`, `lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp`)

LP de `LSmear::getdual` (modo `LSMEAR_MG`): variables `(x_0..x_{n-2}, y)`, `y` = `goal_var` = n−1.
- Cada cota `l_j ≤ x_j ≤ u_j` está **dos veces**: como cota de columna (`changeBoundsReal`) y como fila
  `l_j ≤ x_j ≤ u_j` (filas 0..n−1, `changeRangeReal`). `y` tiene cotas [−1e10, 1e10].
- Filas de restricciones: linealización en el punto medio, coeficientes `a_ij = mid(J2_ij)` (J2 = jacobiano en
  la caja punto-medio ±1e-8). La fila del objetivo se omite si `goal_to_consider(J2,0)` es falso (ver F2b).
- Costo: `c_y = 1`, `c_x = 0`.

Solución óptima que lee SoPlex: `π_row_j` (dual de la fila de cota j), `π_r` (dual de cada fila de restricción;
LSmear suma las dos filas de una igualdad y llama `π_i` al dual agregado de la restricción i), `r_j` (costo reducido
de la columna j; **LSmear no lo lee hoy**).

Puntaje original (`ibex_LSmear.cpp:148-158`), con `J` = jacobiano intervalar en la caja y `w_j = diam(x_j)`:

    S1_j = w_j · mag( π_row_j + Σ_i π_i J_ij )         (0 si j no es elegible)

## 3. Identidad (derivada antes de ver datos)

Convención esperada de SoPlex en minimización (a verificar, §6): estacionariedad `c = Aᵀπ + r`, es decir,
`c_j = π_row_j + Σ_i π_i a_ij + r_j`. Sustituyendo `π_row_j`:

    S1_j = w_j · mag( c_j − r_j + Σ_i π_i (J_ij − a_ij) )  =: S_id_j

Es decir, el gradiente lineal completo se cancela y el puntaje original solo contiene (a) el término de no
linealidad `Σ π_i (J_ij − a_ij)`, (b) `c_j` (1 para y, 0 para x) y (c) **la parte del multiplicador de cota que
SoPlex dejó en la copia de columna**, `r_j`.

Ambigüedad por duplicación: si x_j está en una cota con multiplicador total `μ_j = π_row_j + r_j ≠ 0`, cualquier
reparto `π_row_j = t`, `r_j = μ_j − t` con `t` entre 0 y μ_j (mismo signo) es igualmente óptimo y factible en el dual.
Cambiar t solo altera S1_j. Es una degeneración dual **de representación**, distinta de la degeneración dual
"genuina" (varios duales óptimos aun contando cada cota una sola vez).

## 4. Variantes de puntaje (todas calculadas en la misma decisión, sin usarlas para decidir)

| Variante | Fórmula (× w_j, mag del intervalo) | Interpretación |
|---|---|---|
| V1 (original) | `π_row_j + Σ π_i J_ij` | lo que LSmear usa hoy (reparto elegido por SoPlex) |
| V0 (auxiliar) | `Σ π_i J_ij` | todo el multiplicador de cota en la columna (t = 0) |
| V2 (canónica) | `π_row_j + r_j + Σ π_i J_ij` | multiplicador de cota completo (t = μ_j) |
| V3 (canónica) | `Σ π_i (J_ij − a_ij)` | solo no linealidad ponderada |

Consecuencias algebraicas (derivadas antes de ver datos; se comprobarán numéricamente):
- Para x (c_j = 0): V2_j = V3_j (por estacionariedad). Para y: V2_y = w_y; V3_y = 0.
- V1_j está entre los extremos V0_j (t = 0) y V2_j (t = μ_j) del reparto.
- Variable "solo lineal" (J_ij es un punto igual a a_ij en toda restricción con π_i ≠ 0): V2 = V3 = 0,
  V1 = w_j|r_j|, V0 = w_j|μ_j|.

## 5. Elegibilidad y regla de selección (idéntica a LSmear, aplicada a cada variante)

- Elegible: `!too_small(box,j) && (mag(x_j) < 1 || diam/mag ≥ prec(j))`; las no elegibles valen 0.
- Candidata: puntaje > 1e-10 y, si j = y, mínimo del LP > `y.lb`.
- Ganadora: primer índice con el mayor puntaje (comparación estricta `>`, como el código).
- Si hay una sola candidata y es y → sin ganadora (−1), como `ibex_LSmear.cpp:170`.
- "Sin ganadora" (−1) cuenta como un resultado distinto en las comparaciones.

## 6. Comprobaciones previas a la interpretación

Si alguna falla, se informa y **no** se interpreta el resultado afectado.

- **C-a (reimplementación):** el ganador de V1 recalculado es igual a la variable que LSmear eligió (o −1) en el
  100 % de las decisiones LP, y S1 recalculado es igual bit a bit al puntaje de LSmear.
- **C-b (estacionariedad y convención):** residuo
  `res = max_j |c_j − (Aᵀπ)_j − r_j| / max(1, max_j Σ|términos|)`. Se espera `res ≤ 1e-6` en ≥ 99 % de las
  decisiones con la convención `c = Aᵀπ + r`. También se informa el residuo con la convención opuesta
  (`r = Aᵀπ − c`), para mostrar cuál rige.
- **C-c (signos):** reglas de SoPlex 4.0.2 en minimización (`soplex.cpp:3250-3354`):
  - un dual o costo reducido < 0 solo es admisible si el estado es `ON_UPPER` o `FIXED`;
  - uno > 0, solo si el estado es `ON_LOWER` o `FIXED`.

  Se cuentan las violaciones mayores que 1e-9 y los multiplicadores no nulos en filas o columnas básicas
  (holgura complementaria).

## 7. Población de decisiones y corridas

- **Decisión LP**: llamada a `LSmear::var_to_bisect` cuyo LP terminó `Optimal` con k ≥ 2, es decir, en la que
  LSmear calculó puntajes (caminos 1 y 4 de E1).
- **Grupo A**: 19 instancias, semillas 1, 2 y 3, límite de 300 s (protocolo E1).
- **Grupo B**: 5 instancias, semillas 1, 2 y 3, límite de 60 s; búsqueda parcial.
- **Compilación y configuración**: las de E1/E2 (IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL,
  `DefaultOptimizerConfig`, precisión absoluta 1e-7 y relativa 1e-3).
- El registro dual se activa junto con el registro E1. No son mediciones de tiempo, así que pueden correr en
  paralelo: en A el árbol es determinista; en B solo cambia hasta dónde se llega en 60 s.

## 8. Criterios primarios (los de F1, sin cambios)

Medida primaria: todas las decisiones LP del grupo A juntas (pooled).

1. **Mecanismo confirmado** si, por decisión, `rel_err = max_{j∈E} |S1_j − S_id_j| / max_{j∈E} S1_j ≤ 1e-6`
   en ≥ 99 % de las decisiones LP. Las decisiones con `max S1 = 0` se excluyen y se informa cuántas son.
2. **Línea D2**:
   - se **abre** si el ganador cambia respecto de V1 en ≥ 10 % de las decisiones LP con al menos una variante
     canónica (V2 o V3);
   - se **cierra** si cambia en < 3 % con ambas;
   - entre 3 % y 10 % es **inconclusa**.

   Un cambio de ganador es una señal para investigar, **no** una demostración de mejora.
3. Secundarias, que no deciden: media macro por instancia (A), y el grupo B (pooled y macro).

## 9. Análisis secundarios planificados (descriptivos)

- a. Cambios de ganador V0 frente a V1.
- b. **Sensibilidad al reparto**: fracción de decisiones LP en que el ganador de V1 no es robusto al reparto
  arbitrario. Para cada variable, el rango de S1 sobre t se obtiene en forma cerrada (máximo en un extremo;
  mínimo de `max(|t+lo|,|t+hi|)` acotado al intervalo de t). El ganador es robusto si su mínimo supera el máximo
  de toda otra candidata. También se informa la fracción en que difieren los ganadores de V0 y V2.
- c. Dónde deja SoPlex μ: solo en la fila, solo en la columna, o repartido; relación con el estado de base.
- d. **Degeneración**:
  - degeneración primal de la base: variables básicas en cota y filas básicas activas;
  - restricciones activas distintas (cada cota una vez) frente a n.

  La ambigüedad por duplicación se mide exactamente con (b). La degeneración dual genuina solo se acota: su
  condición necesaria es la degeneración primal. No se resuelven LP adicionales (no hay scipy en la máquina).
  Se cruza la sensibilidad al reparto con la degeneración.
- e. **Variables solo lineales** (definición local de §4): frecuencia, cuántas veces ganan con V1 y composición
  de su puntaje (= w|r|).
- f. **Puntajes nulos**: fracción de decisiones sin ganador con V2 o V3; casos en que V2 solo tiene y.
- g. **Variable y**: fracción de ganadores y con V1 y V2; comprobación de V1_y = w_y cuando y no está en cota.
- h. Tabla por instancia: tasas de cambio y en qué instancias ocurren.
- i. **Muestra cruda**: en una muestra sistemática de decisiones se guarda el LP completo (filas, lados, π, r,
  estados de base, primal) y el jacobiano intervalar completo. Python recalcula independientemente puntajes,
  residuos y ganadores.
- j. **Ejemplo controlado** (antes de las corridas): un LP de juguete con dos repartos equivalentes y los
  puntajes resultantes, calculado a mano y con SoPlex.

## 10. Pruebas de identidad (la instrumentación no altera la búsqueda)

- I1: compilación F2 con todas las opciones desactivadas frente a IBEX sin modificar (`experiments/lbhist/results/base_A.tsv`).
  Se exigen 57/57 corridas idénticas en estado, celdas, uplo, loup, punto loup y precisiones (17 dígitos).
- I2: compilación F2 con registro E1 y registro dual activados.
  - Mismo criterio que I1: 57/57 corridas idénticas.
  - Además, los registros E1 deben ser idénticos byte a byte a los de E1 (`experiments/lbhist/data/A`).
- I3 (B, con límite de tiempo): el registro E1 de la corrida F2a y el de E1 deben coincidir fila a fila
  hasta el largo del más corto (prefijo).

## 11. Fuera de alcance

- D2 como estrategia activa.
- Combinar con C1: el registro dual se rechaza si `--c1` está activo.
- F2c y F2d, y cualquier variante adaptativa.
