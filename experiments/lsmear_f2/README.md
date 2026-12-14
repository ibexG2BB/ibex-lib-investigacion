# F2: diagnóstico D2 (F2a) y variante C1 (F2b) de LSmear

Rama `exp/lsmear-f2`, creada desde `exp/lsmear-e2` (commit `107fe04`). **Sin commits ni push** hasta la
revisión (instrucción del usuario). `variables`, `master`, `exp/lsmear-lbhist` y `exp/lsmear-e2` no se tocaron.

- Prerregistros, escritos antes de implementar y de correr: `PREREG_F2a.md`, `PREREG_F2b.md`.
  Sus SHA-256 están en `prereg_hashes.txt` (2026-12-13T23:00:35Z).
- Población F2b fijada antes de toda corrida con C1: `population.tsv`, con SHA-256 en `population_hash.txt`.
- Congelamiento del código de C1, antes de la medición: `freeze_c1.txt`.
- Scripts y tablas temporales del diagnóstico F1, conservados: `f1_diagnostic/`.
- Datos crudos (registros): `data/`, en `.gitignore`. Se exportan con `export_data.sh` (§9).

F2a y F2b son independientes. C1 y D2 **no** se combinan: el runner rechaza `--c1` junto con `--dual-log`.
D2 **no** se implementó como estrategia; F2a solo observa.

**Veredictos (aceptados por el equipo tras la revisión, 2026-12-14; no se modifican):**
- F2a, línea D2: **inconclusa** según el criterio prerregistrado (cambio de ganador de 3 % a 10 %), con el
  mecanismo confirmado. El equipo decidió estudiarla con un piloto activo aparte (F3, otra rama).
- F2b, C1: **inconclusa** según los criterios prerregistrados (GM_cells 0,909; 5 ganadas y 6 perdidas;
  GM_time 0,994). C1 queda como **opción experimental desactivada por defecto**. No hay evidencia para
  adoptarla como mejora general.

## 1. Cambios en IBEX

Todos son aditivos. Con las opciones apagadas (valor por defecto) el comportamiento es idéntico al original
(§3). `git diff 107fe04 --stat -- src lp_lib_wrapper`: 7 archivos, +140/−2, más dos archivos nuevos.

| Archivo | Cambio |
|---|---|
| `src/numeric/ibex_LPSolver.h` | Dos métodos de solo lectura: `not_proved_reduced_costs(Vector&)` (costos reducidos r de SoPlex) y `basis_status(int*,int*)` (estado de base de filas y columnas). |
| `lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp` | Implementación con `getRedCostReal`, `basisRowStatus` y `basisColStatus`. Solo leen. |
| `lp_lib_wrapper/{none,cplex}/ibex_LPLibWrapper.cpp` | Stubs (error / `false`) para que compilen los otros envoltorios. |
| `src/bisector/ibex_LSmearDualLog.h/.cpp` | **Nuevo.** Grabadora pasiva F2a. Lee el LP ya resuelto y calcula los puntajes V0–V3, los residuos y los signos. No cambia nada. |
| `src/bisector/ibex_LSmear.h/.cpp` | Puntero `dlog` (NULL por defecto), bandera `keep_goal_row` (false por defecto), contadores pasivos. La única rama nueva que cambia el LP es C1 (`ibex_LSmear.cpp:71-74`), que solo se ejecuta con `keep_goal_row = true`. |
| `src/bisector/CMakeLists.txt` | Agrega los dos archivos nuevos. |

Rama C1 en `LSmear::getdual` (`src/bisector/ibex_LSmear.cpp:69-78`):

```cpp
else if (goal_to_consider(J,i) ||sys.f_ctrs.image_dim()==1 )   // original
  mylinearsolver->add_constraint( row1, LEQ, (-ev).ub());
else if (keep_goal_row) {                                        // C1 (opción, apagada por defecto)
  mylinearsolver->add_constraint( row1, LEQ, (-ev).ub());
  nb_goal_row_kept_c1++; }
else { nb_lctrs[i]=0; nb_goal_row_skips++; }                     // original + contador
```

## 2. Compilación y binarios

- IBEX 2.8.8 Release, `LP_LIB=soplex` (SoPlex 4.0.2), GAOL.
  `cmake -S . -B <build> -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DCMAKE_INSTALL_PREFIX=<prefix>`.
- Runner `f2_run.cpp` (`Makefile`):
  - `f2_run`: solo instrumentación pasiva;
  - `f2_run_c1`: el mismo código con `-DF2_C1`, que habilita la opción `--c1`.
  - Opciones: `--seed`, `--timeout`, `--log` (registro E1), `--dual-log` (registro F2a), `--c1`.
- `DefaultOptimizerConfig`: precisión absoluta 1e-7 y relativa 1e-3; semillas 1, 2 y 3.
- `f2_toy.cpp`: ejemplos controlados (modos `split`, `audit`, `c1`).
- Los binarios se compilaron en el scratchpad de la sesión (efímero). Sus SHA-256 están en `freeze_c1.txt`.
  Para reproducir, se recompilan desde esta rama.

## 3. Pruebas de identidad (la instrumentación no altera la búsqueda)

`results/identity_summary.txt`. Se compara estado, celdas, uplo, loup, punto loup y precisiones con 17 dígitos.

| Prueba | Resultado |
|---|---|
| I1: IBEX sin modificar (`lbhist/results/base_A.tsv`) vs `f2_run`, opciones apagadas | 57/57 idénticas |
| I1b: IBEX sin modificar vs `f2_run_c1` **sin** `--c1` | 57/57 idénticas |
| I2: IBEX sin modificar vs `f2_run` con `--log` y `--dual-log` | 57/57 idénticas |
| I2-log: registros E1 de F2 vs registros de E1 (`lbhist/data/A`) | 57/57 idénticos byte a byte |
| Cribado base F2 (147 instancias, semilla 1, 30 s) vs cribado E1 | 136/136 terminadas idénticas (11 TIME_OUT omitidas) |
| I3: B, registros E1 de las corridas F2a (`--log --dual-log`) vs E1 (`lbhist/data/B`), prefijo común | 15/15 idénticos |
| I4: cribado con `--c1` (120 no afectadas, semilla 1, 30 s) vs cribado base | 109/109 terminadas idénticas (11 TIME_OUT omitidas); `lsm_goal_kept_c1` = 0 en 120/120 |
| I5: B con `--c1 --log` vs registros E1 de B, prefijo común | 15/15 idénticos; `lsm_goal_kept_c1` = 0 |
| A en la medición F2b: 17 no afectadas × 3 semillas, base vs C1 | 17/17 idénticas (§5.8) |

## 4. F2a — ¿Dependen los puntajes de LSmear del reparto de multiplicadores de SoPlex?

### 4.1 Idea

El LP de `LSmear::getdual` tiene cada cota `l_j ≤ x_j ≤ u_j` **dos veces**: como fila de cota (filas 0..n−1)
y como cota de columna. Por eso el multiplicador total de una cota activa, `μ_j`, puede quedar en la fila
(`π_row_j`), en la columna (costo reducido `r_j`) o repartido entre ambas, y todos los repartos son igual de
óptimos. LSmear lee solo `π_row_j`:

    S1_j = w_j · mag( π_row_j + Σ_i π_i J_ij )           (ibex_LSmear.cpp, w_j = diam x_j)

Con la convención de SoPlex `c = Aᵀπ + r` (verificada, §4.3), `π_row_j = c_j − r_j − Σ_i π_i a_ij` con
`a_ij = mid(J2_ij)`. Sustituyendo:

    S1_j = w_j · mag( c_j − r_j + Σ_i π_i (J_ij − a_ij) )

La parte lineal del gradiente se cancela. Lo que queda es el término de no linealidad, `c_j` (1 para y) y la
parte del multiplicador de cota que SoPlex dejó en la columna (`r_j`). Esa última es arbitraria.

Variantes calculadas en cada decisión, sin usarlas para decidir:

- **V1**: el puntaje original.
- **V0** (`t = 0`, todo μ en la columna): `w·mag(Σ π J)`.
- **V2** (`t = μ`, μ completo): `w·mag(π_row + r + Σ π J)`.
- **V3** (solo no linealidad): `w·mag(Σ π (J − a))`.

Para x se cumple `V2 = V3`; para y, `V2_y = w_y` y `V3_y = 0`.

### 4.2 Ejemplo controlado, a mano (`toys/d2_split.bch`, `results/toys/d2_split_y0_7.5.txt`)

`min x1² + x2` con `1 − x1·x2 ≤ 0`, `x1 ∈ [0,2]`, `x2 ∈ [0,3]` y caja de y `[0, 7.5]`. El punto medio es
`m = (1, 1.5, 3.75)`.

1. Linealización en m (`a = mid(J2)`):
   - fila objetivo: `2x1 + x2 − y ≤ 1`, porque `goal(m) − y_m = −1.25` y `a·m = −0.25`;
   - restricción: `−1.5x1 − x2 ≤ −2.5`.
2. LP: `min y`. Satisfacer `1.5x1 + x2 ≥ 2.5` cuesta 1 unidad de y por unidad con x2 y 2/1.5 = 4/3 con x1. Por
   eso `x1 = 0` (en su cota inferior), `x2 = 2.5` y `y = 1.5`.
3. Duales: `π_goal = −1` (columna y: 1 = −π_goal) y `π_c = −1` (x2 básica: `π_goal·1 + π_c·(−1) = 0`).
   Multiplicador total de la cota de x1: `μ1 = 0 − (2·(−1) + (−1.5)(−1)) = 0.5`.
4. SoPlex dejó μ1 en la columna (`r1 = 0.5`, `π_row = 0`).
5. Jacobiano intervalar en la caja: `J_goal,x1 = [0,4]` y `J_c,x1 = −x2 = [−3,0]`. Entonces
   `Σ π J_x1 = −[0,4] − [−3,0] = [−4,3]`.
   - V1 = V0 = 2·4 = **8**.
   - V2 = 2·mag([−4,3] + 0.5) = 2·3.5 = **7**.
   - V3 = 2·mag(−([0,4]−2) − ([−3,0]+1.5)) = 2·mag([−3.5,3.5]) = **7**.
   - x2: 3·mag(−1 + [0,2]) = 3.
   - y: `V1_y = 7.5·|(−1)(−1)| = 7.5`, `V3_y = 0`.
6. Resultado:
   - V1 (LSmear) elige **x1** (8 > 7.5);
   - V2 elige **y** (7.5 > 7);
   - V3 elige x1.

   Con **el mismo LP y los mismos duales de restricción**, tres representaciones equivalentes de las cotas
   (filas + columnas, solo filas, solo columnas) dan a x1 los puntajes 8, 7 y 8 (mismo archivo).

La ambigüedad por duplicación es una degeneración dual **de representación**: existe aunque el LP "con cada
cota una vez" tenga dual único. Es distinta de la degeneración dual genuina.

### 4.3 Resultados, grupo A (`results/f2a_A/summary.txt`)

57 corridas (19 instancias × 3 semillas, 300 s) y **259 776 decisiones LP** (LP óptimo con k ≥ 2).

Comprobaciones previas (prerregistro §6), todas superadas:

- **C-a**: el ganador de V1 recalculado coincide con la elección de LSmear en el 100 % de las decisiones, y
  el puntaje máximo coincide bit a bit con el registro E1.
- **C-b**: el residuo de estacionariedad `c = Aᵀπ + r` es ≤ 1e-6 en el 100 % (máximo 2e-14). Con la
  convención opuesta solo se cumple en el 89 %, así que rige `c = Aᵀπ + r`.
- **C-c**: 0 violaciones de signo (regla de SoPlex en minimización) y 0 de holgura complementaria.
- La muestra cruda (459 decisiones), recalculada de forma independiente en Python, coincide en el 100 %.

Criterios primarios (prerregistro §8, decisiones del grupo A juntas):

| Criterio | Resultado | Veredicto prerregistrado |
|---|---|---|
| 1. Identidad `S1 = S_id`, rel_err ≤ 1e-6 | 100 % (máx 7e-13) | **Mecanismo CONFIRMADO** (≥ 99 %) |
| 2. Cambio de ganador V2 vs V1 | 5,665 % | |
| 2. Cambio de ganador V3 vs V1 | 9,413 % (V2 o V3: 9,500 %; V0 auxiliar: 8,527 %) | **Línea D2 INCONCLUSA** (entre 3 % y 10 %) |

Secundarios planificados:

- **h. Media macro por instancia**: V2 20,1 %, V3 28,1 %, V0 21,9 %. El promedio global queda bajo porque
  dominan las instancias ex6_2_* (muchas decisiones, pocos cambios).
  - Cambios altos: ex2_1_7 (V2 69 %), ex2_1_8 (76 %), ex2_1_9 y ex2_1_9fact (56 %), bearing (25 %),
    himmel16 (20 %).
  - En ex6_1_3bis y ex6_2_* SoPlex deja μ siempre en la fila: V2 = V1 (0 % de cambio), y los cambios de V3 son
    exactamente las decisiones en que V1 elige y.
- **b. Sensibilidad al reparto**: en el 13,3 % de las decisiones el ganador de V1 no es robusto a un reparto
  arbitrario. Los ganadores de los repartos extremos (V0 y V2) difieren en el 10,0 %.
- **c. Dónde deja SoPlex μ**: 75,5 % solo en la fila, 24,5 % solo en la columna, nunca repartido. Siempre en
  la copia **no básica**: columna no básica → columna; fila de cota no básica → fila. Nunca están las dos copias
  no básicas a la vez.
- **d. Degeneración primal**: 24,7 % de las decisiones. Tasas de cambio con degeneración: V2 5,98 % y V3
  12,15 %; sin ella: 5,56 % y 8,52 %. No se resolvieron LP extra, así que la degeneración dual genuina solo
  queda acotada (§7).
- **e. Variables solo lineales** (x, sin contar y): el 3,58 % de las x elegibles.
  - Para ellas V2 = V3 = 0 y V1 = w·|r| en el 100 %: su puntaje V1 es **solo** el multiplicador dejado en la
    columna.
  - En la muestra, una x solo lineal nunca ganó con V1.
  - Nota: la cifra "V1 winner is linear-only 3,93 %" de `summary.txt` cuenta y, que también es solo lineal;
    la separación está en `results/f2a_A/extra.txt`.
- **f. Sin ganador**: V2/V3 0,288 % y V1 0,096 % (en bearing, 35,5 % con V2/V3).
- **g. Variable y**:
  - y elegida: V1 3,93 %, V2 4,96 %, V3 0 %;
  - `V1_y = w_y` en el 100 % (y nunca está en cota).
  - Cambios V1 → V2: 11 289 decisiones de una x a otra x, 2 928 de x a y, y 499 a "sin ganador" (235 desde x, 264 desde y).
  - Cambios V1 → V3: de las decisiones en que V1 elegía y, 9 949 pasan a una x y 264 quedan sin ganador.

### 4.4 Grupo B (secundario, no decide; `results/f2a_B/summary.txt`)

15 corridas (5 instancias × 3 semillas, 60 s, búsqueda parcial) y 219 692 decisiones LP. ex8_4_4bis no tiene
ninguna: LSmear siempre usa el respaldo.

- **Comprobaciones previas**:
  - C-a: 100 %;
  - C-b: `res_std` ≤ 1e-6 en el 100 %, convención opuesta solo en el 83 %;
  - C-c: 0 violaciones.
- **I3**: los registros E1 de las corridas F2a coinciden fila a fila con los de E1 en el prefijo común (15/15).
- **Identidad** `S1 = S_id`: 100 % (máx 6e-15), así que el mecanismo se confirma también en B.
- **Cambio de ganador**:

  | Medida | V2 | V3 | V0 (auxiliar) |
  |---|---|---|---|
  | Agrupado | 2,63 % | 9,05 % | 18,1 % |
  | Macro | 3,3 % | 11,5 % | |

  Cae en la misma franja inconclusa.
- **No robusto al reparto**: 22,0 %. **Degeneración primal**: 76,4 %, mucho mayor que en A.
- **μ**: 88 % en la fila y 12 % en la columna. Otra vez, siempre en la copia no básica.
- **x solo lineales**: 11,4 % de las x elegibles. V2 = V3 = 0 en el 100 % y V1 = w·|r| en el 99,98 %.
  - En la muestra, una x solo lineal **sí gana** con V1 en el 0,56 % de las decisiones.
  - Todas esas decisiones son de ex7_2_3: 128 de 4 425 muestreadas (2,9 %). Ahí LSmear elige una variable cuyo
    puntaje es **solo** la parte arbitraria `r_j`, y V2 elige otra en el 100 % de esos casos (análisis no
    planificado, `results/f2a_B/extra.txt`).
- **Muestra cruda**: Python coincide con C++ en el 97,4 % (273 decisiones). Las 7 discrepancias, en sambal y
  chem, son empates de 1–2 ulp (diferencia relativa ≤ 3e-16) entre los mejores puntajes: Python suma en otro
  orden y sin redondeo dirigido. No es un error de la instrumentación (C-a = 100 %). Muestra que en instancias
  simétricas la elección de LSmear a veces la decide el redondeo entre puntajes empatados (análisis no
  planificado, `results/f2a_B/raw_mismatch_ties.txt`).

### 4.5 Análisis no planificados (agregados después de ver datos)

- `results/f2a_A/extra.txt`, segunda parte: ubicación de μ por lado de la cota (inferior/superior) y por estado
  de base. Es lo que permite afirmar "siempre en la copia no básica".
- La separación x / y del análisis (e) refina un análisis planificado; se marca como tal en `extra.txt`.
- B: desglose por instancia de las decisiones ganadas por una x solo lineal (`results/f2a_B/extra.txt`, al
  final).
- B: diagnóstico de las 7 discrepancias de la muestra cruda (`results/f2a_B/raw_mismatch_ties.txt`).

### 4.6 Lectura

- La identidad se confirma: los puntajes de LSmear sí contienen una parte arbitraria (`r_j`).
- Quién la recibe lo decide la base de SoPlex (qué copia queda no básica), no el problema.
- El efecto sobre la variable elegida, con el criterio prerregistrado, es **inconcluso**: 5,7 % (V2) y 9,4 % (V3)
  de las decisiones agrupadas en A. B, secundario, da lo mismo: 2,6 % y 9,1 %. El efecto está concentrado en
  algunas instancias: ex2_1_*, bearing y himmel16 en A; ex7_2_3 en B.
- **Un cambio de ganador no es una mejora.** F2a no mide celdas ni tiempos con V2 o V3. Saber si un reparto
  canónico ayuda requeriría un experimento activo (fuera del alcance: D2 no se implementó).

## 5. F2b — C1: conservar la fila del objetivo en el LP de LSmear

### 5.1 Idea

`ExtendedSystem` codifica el objetivo como la restricción 0, `goal(x) − y = 0`
(`src/system/ibex_NormalizedSystem.cpp:86-99`). `LSmear::getdual` solo agrega esa fila si
`goal_to_consider(J2,0) || image_dim == 1` (`ibex_LSmear.cpp:69`).

`goal_to_consider` (`src/bisector/ibex_SmearFunction.cpp:51-60`) devuelve falso cuando el gradiente del
objetivo tiene exactamente una entrada no nula y esa entrada es el punto ±1, es decir, cuando el objetivo es
"una variable": `minimize u`, típico de las reformulaciones minimax en forma de epígrafe.

En ese caso y queda desacoplada en el LP: solo tiene sus cotas ±1e10 y ninguna fila. Entonces:

1. `min y = −1e10`;
2. todas las restricciones tienen dual 0, así que k = 0 < 2;
3. el estado pasa a Unknown;
4. LSmear usa SmearSumRelative (SSR) en **todas** las decisiones.

En F1 esto daba 0 % de decisiones con el LP en esas instancias.

C1 agrega la fila igualmente. No cambia nada más: el respaldo SSR, la elegibilidad, la regla k ≥ 2, la regla
de y y los contractores quedan igual.

### 5.2 Ejemplo minimax, a mano (`toys/c1_minimax.bch`, `results/toys/c1_minimax_root.txt`)

`min u` con `(x−1)² − u ≤ 0` y `(x+1)² − u ≤ 0`, `x ∈ [−2,2]`, `u ∈ [0,10]`, `y ∈ [0,10]`. El punto medio es
`m = (0, 5, 5)`.

1. Linealización en m:
   - `(x−1)² − u` vale −4 en m, con gradiente (−2, −1). Fila: `−2x − u ≤ (0−5) − (−4) = −1`.
   - `(x+1)² − u`: `2x − u ≤ −1`.
   - Fila objetivo `u − y`: gradiente (0, 1, −1) = ±1 en una sola variable, así que `goal_to_consider = 0`.
2. **Original** (sin la fila objetivo): `min y` sin filas que contengan y, así que `y = −1e10`.
   Todos los duales de restricción son 0, k = 0 y se usa el respaldo SSR.
3. **C1** (con `u − y ≤ 0`): `min y` con `y ≥ u ≥ 1 ± 2x`. Óptimo en `x = 0`, `u = 1`, `y = 1`. Duales:
   - columna y: `1 = −π_g`, así que `π_g = −1`;
   - u básica: `π_g − π_1 − π_2 = 0`;
   - x básica: `−2π_1 + 2π_2 = 0`;
   - por lo tanto `π_1 = π_2 = −0,5` y k = 3: se usa el LP.
4. Puntajes con el jacobiano intervalar:
   - `J_1x = 2(x−1) = [−6,2]` y `J_2x = [−2,6]`;
   - x: `4·mag(−0,5[−6,2] − 0,5[−2,6]) = 4·mag([−4,4]) = 16`;
   - u: `10·|−1 + 0,5 + 0,5| = 0`;
   - y: `10·|(−1)(−1)| = 10`.

   LSmear (C1) elige **x**.

En la corrida completa del optimizador, este juguete termina en 4 celdas con ambas variantes. La caja que llega a
la bisección ya está contraída, y con C1 el LP da k = 1 en las 2 bisecciones (`results/f2b_diag_paths.txt`):
C1 conserva la fila (2/2), pero el respaldo sigue ocurriendo. **C1 no garantiza que se use el LP.**

### 5.3 Auditoría de `goal_to_consider` (`results/toys/goal_to_consider_audit_*`)

| Objetivo | ¿Omite la fila? |
|---|---|
| `u`, `-u`, `1*u`, `0.5*(2*u)` (se simplifica a `1*u`), `u+1`, `u+0*x`, `u+1e-12*x` | sí |
| `2*u`, `u*1.0000000001`, `u+1e-9*x`, `u+x^2` | no |

Coincide con la lectura del código (umbral de 1e-10 y entrada exactamente ±1).

### 5.4 Población (fijada solo con la línea base; `population.tsv`, `make_population.py`)

- **Cribado base**: 147 instancias de `benchs/optim/{easy,medium,hard,others}`, semilla 1, 30 s, contador
  pasivo de omisiones.
- **Afectadas** (omisiones > 0): 27.
  - Todas cumplen la predicción estática (`minimize <var>;`), que encuentra 29.
  - Las 2 predichas que no resultaron afectadas: `ex7_3_6`, INFEASIBLE con 0 celdas, y `wall`, donde LSmear
    nunca se llama.
  - El prerregistro anticipaba 28 por un conteo manual; la regla vale sobre el cribado.
- **Diagnóstico** (2): `medium/ex14_2_7` y `medium/ex7_3_5bis`, ambas de A, ya usadas en E1/E2/F1.
- **Triviales** (12, < 50 celdas en la base): exbaron, ex14_1_5, ex14_1_8, ex14_1_3, ex14_1_4, ex14_1_9,
  ex14_2_2, ex14_1_1, ex7_2_2, ex8_1_8bis, ex8_1_8, ex14_2_8.
  - Difiere de la lista esperada del prerregistro (13): salen ex7_3_6 y wall, que no están afectadas, y entra
    ex7_2_2, que está afectada y tiene 32 celdas.
- **Evaluación** (13): exactamente las 13 esperadas en el prerregistro, con 52 a 830 celdas en la base.
- Ninguna instancia de B está afectada.
- No afectadas: 120.

### 5.5 Diagnóstico y congelamiento (antes de medir)

Corridas aparte, no cronometradas, con el registro E1 (`data/f2b/diag`, `results/f2b_diag_paths.txt`,
`results/f2b_diag_counters.tsv`), semilla 1:

| Instancia | Variante | Celdas | Fila objetivo | Decisiones con LP | Estado del LP en las bisecciones |
|---|---|---|---|---|---|
| ex7_3_5bis | base | 4 378 | omitida 2 189/2 189 | 0 % | Unknown (k = 0) 66,4 %, Infeasible 33,5 % |
| ex7_3_5bis | C1 | 5 396 | conservada 2 698/2 698 | **69,5 %** (k = 2–5, mediana 4) | Optimal 69,5 %, Infeasible 29,7 %, Unknown 0,9 % |
| ex14_2_7 | base | 11 934 | omitida 5 967/5 967 | 0 % | Infeasible 94,3 %, Unknown 5,7 % |
| ex14_2_7 | C1 | 10 980 | conservada 5 490/5 490 | **4,7 %** (k = 3–6, mediana 5) | Infeasible 94,6 %, Optimal 4,7 %, Unknown 0,6 % |

Lectura:

- El mecanismo funciona: con C1 la fila se conserva siempre y el LP se usa cuando su estado es Optimal.
- Hay un segundo motivo de respaldo que C1 no toca: el LP **Infeasible**. La linealización en el punto medio
  no es una relajación válida, así que puede excluir toda la caja. En ex14_2_7 ocurre en el 94 % de las
  bisecciones, por lo que C1 solo cambia el 5 % de las decisiones.
- No se encontraron errores de implementación. El código se congeló (`freeze_c1.txt`, 2026-12-13T23:29:45Z):
  SHA-256 del diff de `src/` y `lp_lib_wrapper/` frente a 107fe04 = `dec21c39…`, más los dos archivos nuevos y
  los binarios.

### 5.6 Medición secuencial (`results/f2b_timing_*.tsv`, `results/f2b_timing_log.txt`)

- Un solo binario (`f2_run_c1`), base = sin `--c1`, C1 = `--c1`, sin registros.
- Una corrida a la vez, en pares base/C1 con el orden alternado.
- Bloques en el orden prerregistrado: evaluación, triviales, A, B. Se hicieron entre 2026-12-13T23:30:04Z y
  2026-12-14T00:14:57Z, sin otros trabajos.
- 294 corridas, ninguna CRASH:
  - evaluación 78, triviales 72 y A 114: todas SUCCESS;
  - B 30: 6 SUCCESS (ex8_4_4bis) y 24 TIME_OUT.

### 5.7 Resultado prerregistrado: conjunto de evaluación (`results/f2b/summary.txt`, `criteria.csv`)

| Criterio (§7 del prerregistro) | Valor | ¿Cumple? |
|---|---|---|
| GM_cells ≤ 0,85 (13 instancias, 3/3 semillas terminadas en ambas) | **0,909** | no |
| C1 gana ≥ 60 % de las no empatadas | 5 ganadas / 6 perdidas / 2 empates: **45,5 %** | no |
| Ninguna instancia > 1,5× peor en las 3 semillas | 0 instancias | sí |
| GM_time ≤ 0,95 | **0,994** | no |
| Resueltas C1 ≥ base | 39 = 39 | sí |
| Cerrar si GM_cells ≥ 0,95 | 0,909 | no |

**Veredicto prerregistrado: INCONCLUSO.** No se cumple "prometedor" ni "cerrar".

Por instancia (celdas por semilla base → C1; razón = media geométrica; LP = fracción de decisiones de C1 que
usan el LP; la base usa el LP en el 0 % de las decisiones en todas):

| Instancia | Base | C1 | Razón celdas | Razón tiempo | LP con C1 | Clase |
|---|---|---|---|---|---|---|
| others/ex14_1_6 | 90;90;96 | 36;34;36 | 0,384 | 0,378 | 100 % | gana |
| easy/ex7_3_3 | 120;120;112 | 44;60;44 | 0,416 | 0,469 | 90 % | gana |
| easy/ex14_2_4 | 166;712;712 | 130;602;402 | 0,720 | 0,951 | 56 % | gana |
| easy/ex14_2_9 | 52;34;52 | 34;28;40 | 0,745 | 1,119 | 62 % | gana |
| easy/ex7_3_2 | 84;84;84 | 70;70;70 | 0,833 | 1,108 | 23 % | gana |
| easy/ex14_1_2 | 124;128;130 | 120;132;130 | 0,999 | 0,921 | 94 % | empate |
| easy/ex7_3_1 | 60;60;56 | 60;60;58 | 1,012 | 0,925 | 16 % | empate |
| easy/ex14_2_1 | 198;224;250 | 260;232;244 | 1,099 | 1,138 | 45 % | pierde |
| medium/ex14_2_3 | 486;476;476 | 578;528;530 | 1,137 | 1,068 | 39 % | pierde |
| easy/ex14_2_6 | 172;240;172 | 170;366;170 | 1,142 | 1,192 | 50 % | pierde |
| medium/ex7_3_4bis | 830;830;830 | 1098;1098;1026 | 1,293 | 1,503 | 63 % | pierde |
| easy/ex14_2_5 | 414;134;134 | 274;272;272 | 1,397 | 1,496 | 45 % | pierde |
| medium/ex7_3_4 | 310;296;296 | 670;382;398 | 1,554 | 1,585 | 71 % | pierde |

Estados y brechas: las 78 corridas de evaluación terminan (SUCCESS) con las precisiones pedidas, así que no hay
brechas abiertas que comparar. LB, UB y brecha por semilla están en `results/f2b/per_instance_eval.csv`.

### 5.8 Descriptivo (no decide)

- **Identidad en no afectadas (prerregistro §8)**:
  - A: las 17 instancias no afectadas × 3 semillas dan resultados **idénticos** con base y C1 (estado, celdas,
    uplo, loup, punto loup): 17/17.
  - Cribado C1 (semilla 1, 30 s) sobre las 120 no afectadas: 109/109 terminadas idénticas al cribado base, 11
    TIME_OUT omitidas. El contador `lsm_goal_kept_c1` vale 0 en las 120.
  - B (ninguna instancia afectada, I5): registros E1 de corridas con `--c1` frente a los de E1, prefijo común
    idéntico en 15/15. El contador `lsm_goal_kept_c1` vale 0. En la medición, ex8_4_4bis (que termina) es
    idéntica en las 3 semillas; las TIME_OUT difieren solo en hasta dónde llegan en 60 s.
- **A, afectadas (diagnóstico, no independientes)**:
  - ex14_2_7: 11 934;15 570;12 862 → 10 980;11 462;11 472 celdas, razón 0,845; tiempo 0,838; LP con C1 6 %.
  - ex7_3_5bis: 4 378;4 284;4 286 → 5 396 ×3, razón 1,250; tiempo 1,443; LP con C1 70 %.
- **Triviales** (12): GM_cells 1,011, GM_time 0,904 (tiempos de 0 a 60 ms); 5 ganadas, 4 empates, 3 perdidas.
  El script imprime para A y triviales una etiqueta "verdict" calculada mecánicamente con las mismas reglas.
  **No es un veredicto**: los criterios solo se aplican al conjunto de evaluación.
- **B**: 4 de 5 instancias terminan en TIME_OUT en ambas variantes. Brechas `loup − uplo` a los 60 s, por semilla
  base → C1:
  - ex6_2_10: 1,66;1,70;1,70 → 1,60;1,73;1,68;
  - chem: 26,6;27,0;26,9 → 26,2;26,6;27,1;
  - sambal: 1,20;1,08;1,10 → 1,20;1,15;1,12;
  - ex7_2_3: idénticas.

  Como B no está afectada, estas diferencias son solo de velocidad (ruido), no de C1.

### 5.9 Análisis no planificados (agregados después de ver los resultados; no cambian el veredicto)

- `results/f2b/summary.txt`, última línea: ruido de tiempo. Razón C1/base en instancias no afectadas con
  árboles idénticos (n = 18): GM 1,004, rango 0,962–1,063, es decir, ±6 % de ruido puro de medición.
- `results/f2b/unplanned_uncertainty.txt`:
  - razones por semilla en evaluación (39 pares): 16 < 0,95, 10 dentro de ±5 %, 13 > 1,05; mínimo 0,37 y
    máximo 2,16;
  - **variabilidad entre semillas de la propia base**: hasta 4,3× (ex14_2_4: 166 vs 712 celdas) y 3,1×
    (ex14_2_5);
  - bootstrap sobre las 13 instancias: GM_cells 0,909, intervalo 95 % [0,72; 1,12]; GM_time [0,78; 1,21];
  - prueba de signo: 5 contra 6, p = 1,0;
  - relación entre la fracción de LP con C1 y la razón de celdas: Spearman ρ = −0,29 (n = 13).
    - Las dos mayores mejoras tienen mucho LP (ex14_1_6 100 %, ex7_3_3 90 %).
    - La peor pérdida también tiene bastante (ex7_3_4, 71 %).

### 5.10 Lectura

- El mecanismo de C1 hace lo esperado:
  - en las afectadas, la fila del objetivo se conserva siempre y LSmear pasa de 0 % a 16–100 % de decisiones con
    el LP en evaluación (6 % en ex14_2_7, donde el LP suele ser Infeasible);
  - en las no afectadas, C1 no cambia nada.
- El efecto sobre la búsqueda es **mixto**:
  - grandes mejoras en algunas instancias (ex14_1_6, ex7_3_3: unos −60 % de celdas);
  - empeoramientos claros en otras (ex7_3_4, ex14_2_5, ex7_3_4bis: +30 a +55 %).
- La media geométrica (0,91) y su intervalo, que incluye 1, no permiten afirmar una mejora. El veredicto
  prerregistrado es **inconcluso**.
- Que el LP "se use" no implica que elija mejor. En estas instancias minimax, el respaldo SSR ya es una
  regla razonable, y no hay relación clara entre la fracción de decisiones con LP y la ganancia.

## 6. Recomendación (fundamentada en lo medido, sin afirmar mejoras)

- **D2 (F2a)**:
  - El mecanismo está **confirmado**: los puntajes de LSmear contienen la parte del multiplicador de cota que
    SoPlex deja en la columna. Esa parte es arbitraria y depende de qué copia de la cota queda no básica.
  - El efecto sobre la variable elegida quedó en la franja **inconclusa** del criterio prerregistrado: 5,7 % y
    9,4 % en A; 2,6 % y 9,1 % en B. Está concentrado en pocas instancias.
  - Con esto **no** se justifica afirmar que un reparto canónico mejore LSmear.
  - Si se quiere seguir, el paso siguiente sería un experimento activo de V2 o V3, con su propio prerregistro,
    limitado a las instancias con alta tasa de cambio, que deben declararse como selección no independiente. No
    se hizo: estaba fuera del alcance.
- **C1 (F2b)**:
  - Es una corrección de un desacople real: con objetivo de una variable, el LP de LSmear no se usa nunca.
  - Su efecto en la búsqueda es **inconcluso** según los criterios fijados de antemano: GM_cells 0,909, 5–6 en
    ganadas/perdidas, GM_time 0,994.
  - Las razones por instancia van de 0,38 a 1,55, con una variabilidad entre semillas de la propia base de hasta
    4×.
  - **No** recomendamos adoptar C1 como estrategia por defecto. Tampoco hay evidencia para descartarlo, porque
    no alcanza el umbral de cierre (0,95).
  - Lo que sí queda mostrado es que el respaldo de LSmear tiene **otro motivo dominante** en algunas
    instancias: el LP linealizado Infeasible (94 % en ex14_2_7). C1 no lo toca.
- La opción C1 queda en el código **desactivada por defecto** y con identidad comprobada. Puede conservarse
  como opción experimental o descartarse sin efecto sobre la estrategia original.

## 7. Limitaciones y posibles malas interpretaciones

F2a:
- **"Cambia el ganador" no significa "mejora".** F2a no corre V2 ni V3 como estrategia. Un ganador distinto
  puede producir árboles mayores o menores; no se midió.
- El veredicto **inconcluso** (3–10 %) viene del promedio agrupado, dominado por las ex6_2_*, que tienen muchas
  decisiones y μ siempre en la fila. La media macro (20–28 %) es secundaria y no decide. No se debe
  reinterpretar el criterio después de ver esa diferencia.
- La degeneración dual **genuina** no se midió, solo se acotó por la degeneración primal: no se resolvieron LP
  adicionales y no hay scipy. La ambigüedad por duplicación sí se midió exactamente (análisis b).
- Solo SoPlex 4.0.2. Otro solver (u otra versión) puede repartir μ de otra manera; el resultado "siempre en la
  copia no básica" describe esta base, no una propiedad del problema.
- El registro var/raw es una muestra sistemática (decisiones < 100 o múltiplos de 10, y < 5 o múltiplos de
  1000). Los análisis por variable (e, extra) usan esa muestra.
- Grupo A: 19 instancias, ya usadas en E1, E2 y F1; no es una muestra aleatoria de problemas.

F2b:
- Las instancias de evaluación son **pequeñas** (52–830 celdas en la base) y casi todas de una misma familia de
  reformulaciones minimax (ex14_*, ex7_3_*). Las razones de celdas son sensibles a pocas bisecciones. Los
  tiempos son de milisegundos a segundos, así que GM_time es ruidoso (se informa el ruido medido en instancias
  con árboles idénticos, análisis no planificado).
- Las semillas solo cambian las esquinas aleatorias de X-Taylor. En instancias pequeñas, las 3 semillas pueden
  dar el mismo árbol, de modo que las 3 repeticiones no son independientes.
- C1 solo actúa cuando el LP linealizado es factible. En instancias donde el LP es Infeasible la mayor parte del
  tiempo (ex14_2_7), C1 casi no cambia nada. Ese segundo respaldo no se estudió (fuera del alcance: no F2c/F2d).
- El conjunto de diagnóstico (ex14_2_7, ex7_3_5bis) no es independiente: se usó en E1, E2 y F1. Sus resultados
  en el bloque A son descriptivos.
- Las celdas no son el tiempo: con C1 el LP se resuelve con una fila más y se calculan los puntajes en lugar
  de SSR. El costo por nodo puede cambiar.
- Una sola máquina, una ejecución por (instancia, semilla, variante). La carga se registró en `load1`, sin
  otros trabajos en paralelo durante el bloque de medición.

## 8. Reproducción

Desde la raíz del repositorio, en la rama `exp/lsmear-f2`:

```bash
cmake -S . -B build-f2 -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DCMAKE_INSTALL_PREFIX=$PWD/prefix-f2
cmake --build build-f2 -j4 && cmake --install build-f2
make -C experiments/lsmear_f2 IBEX_F2=$PWD/prefix-f2 OUT=$PWD/bin_f2 f2_run f2_run_c1 f2_toy TOYFLAGS=-DF2_C1
```

- **Identidad** (I1, I1b, I2):
  - `run_f2.sh <runner> <lista> "<semillas>" <T> <salida.tsv> <trabajos>` (paralelo, no cronometrado;
    variables `E1DIR`, `DUALDIR`, `EXTRA`);
  - comparación con `compare_identity.py` contra `experiments/lbhist/results/base_A.tsv`;
  - I3 con `prefix_identity.py`.
- **F2a**:
  - corridas: `run_f2.sh` con `E1DIR` y `DUALDIR`;
  - análisis: `python3 -I f2a_analyze.py <A|B> results/f2a_<g>.tsv data/f2a/<g>/dual data/f2a/<g>/e1 results/f2a_<g>`
    y `f2a_extra.py`.
- **F2b**:
  - cribado: `run_f2.sh` sobre `instances_pool147.txt`;
  - población: `make_population.py`;
  - medición secuencial: `run_timing.sh bin_f2/f2_run_c1 <lista> "1 2 3" <T> <salida> <offset>`, en orden
    eval, triviales, A, B, continuando el offset de pares (ver `results/f2b_timing_log.txt`);
  - análisis: `python3 -I f2b_analyze.py population.tsv results/f2b eval=… trivial=… A=… B=…`.
- **Ejemplos**: `bin_f2/f2_toy split toys/d2_split.bch 0 7.5` (cotas de y), `bin_f2/f2_toy c1 toys/c1_minimax.bch` y
  `bin_f2/f2_toy audit toys/audit_obj_*.bch`.

## 9. Datos crudos y exportación

`data/` (registros E1, registros duales y JSONL crudos, todo comprimido con gzip) está en `.gitignore` y no se
versiona. Contenido:

| Ruta | Qué contiene |
|---|---|
| `data/f2a/A/{e1,dual}` | F2a, grupo A: 57 corridas, registro E1 + `.dec/.var/.raw` |
| `data/f2a/B/{e1,dual}` | F2a, grupo B: 15 corridas |
| `data/f2b/diag` | Diagnóstico C1: juguete, ex7_3_5bis y ex14_2_7, semilla 1, base y C1, registro E1 |
| `data/f2b/B_c1/e1` | I5: B con `--c1 --log` |

Las tablas de resultados (`results/`) sí se versionan.

- `export_data.sh [outdir]` (por defecto `export/`, también ignorado) genera:
  - `f2_data_<head>.tar`, con `data/` y `data/MANIFEST.txt` (sha256, tamaño y ruta de cada registro);
  - `f2_data_<head>.tar.sha256`;
  - mientras haya cambios sin commit, `f2_worktree_<head>.tar.gz`, con el parche de los archivos versionados
    más los archivos nuevos no ignorados.
- Las instrucciones de restauración están en la cabecera del script.
- Restauración probada el 2026-12-14, en un directorio aparte:
  - datos: sha256 del tar OK; 309/309 registros verifican contra el manifiesto y son idénticos al original;
  - código: `git archive 107fe04` + `git apply worktree.patch` + archivos nuevos reproduce byte a byte los 96
    archivos modificados o nuevos del árbol de trabajo.
