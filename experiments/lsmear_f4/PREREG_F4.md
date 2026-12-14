# Prerregistro F4: V2-N (V2 con re-selección por umbral de error numérico). F4-0 y F4-1

- Rama `exp/lsmear-f4`, creada desde `exp/lsmear-f3` (`147d626`).
- Escrito **antes** de implementar V2-N y antes de cualquier corrida de F4. Su SHA-256 queda en
  `prereg_hashes.txt`.
- Lo que se decida después de ver datos irá marcado como "no prerregistrado".

**Origen de la propuesta:** V2-N surgió del análisis posterior, no prerregistrado, de los registros de F3
(`../lsmear_f3/post_guard/`). Por eso:
- las nueve instancias de F3 son conjunto de **desarrollo y diagnóstico**;
- F4-1 no es una evaluación independiente;
- F4-2 (evaluación independiente) **no** está autorizada ni se ejecuta aquí.

## 1. Brazos

| Brazo | Configuración (mismo binario) |
|---|---|
| V1 | LSmear original (por defecto) |
| V2 | F3: `set_canonical_v2(true)` |
| V2-N | `set_canonical_v2(true)` + `set_v2_noise_floor(true)` (nuevo, falso por defecto, solo actúa con V2 activo) |

En los tres brazos:
- C1 queda apagado;
- no se combina con ninguna otra variante;
- no cambian los contractores, el buffer, la regla de división (punto medio, `ratio`), los criterios de parada ni
  el LP.

## 2. Definición exacta de V2-N

### 2.1 Primera pasada: V2 sin modificaciones

Es el código de F3 (`ibex_LSmear.cpp:150-195`):
- puntaje `V2_j = w_j · mag(π_row_j + r_j + Σ_i d_i J_ij)` para cada variable elegible (`:171`);
- candidatas: `V2_j > 1e-10` y, para y, `LP min > y.lb`;
- argmax, con la regla `k==1 && lvar==y → −1`.

### 2.2 Activación

La segunda pasada se ejecuta **solo si** se cumplen todas estas condiciones:
1. V2 y V2-N están activas;
2. la caja está acotada;
3. el LP es `Optimal`, con k ≥ 2 multiplicadores no nulos y costos reducidos leídos;
4. la primera pasada da `lvar = −1`, es decir:
   - (a) `k = 0`: ninguna candidata;
   - (b) `k = 1` y la única candidata es y.

En cualquier otra situación V2-N **es V2**, y por construcción toma la misma decisión.

### 2.3 Segunda pasada

Usa las mismas variables elegibles, los mismos puntajes `V2_j` (no se recalculan) y el mismo LP. No se resuelve
otro LP, solo se lee la solución dual ya almacenada.

- **Candidata**: j elegible con `V2_j > ε_j`. Si j = y, también se exige `LP min > y.lb`, como hoy.
- **Elección**: argmax de `V2_j` entre las candidatas, con la misma regla `k==1 && y → −1`.
- Si el resultado sigue siendo −1, se usa el respaldo habitual `SmearSumRelative`.

### 2.4 Umbral numérico

    ε_j = (2m + R + 10) · u · w_j · S_j
    S_j = |c_j| + |π_row_j| + |r_j| + Σ_{r ∈ filas de restricción del LP} |π_r| · mag(J_{i(r), j})

Notación:

| Símbolo | Significado |
|---|---|
| `u` | 2⁻⁵³, unidad de redondeo de binary64 |
| `m` | `sys.f_ctrs.image_dim()`: restricciones del sistema extendido, objetivo incluido |
| `R` | filas del LP (`nb_rows()`), filas de cota incluidas |
| `w_j` | `box[j].diam()` |
| `c_j` | costo del LP (±1 para y, 0 para las x) |
| `π_row_j`, `π_r` | duales de SoPlex por fila. Una igualdad aporta sus dos filas por separado: `|π_r1| + |π_r2|`, no `|π_r1 + π_r2|` |
| `r_j` | costo reducido de SoPlex |
| `J` | jacobiano intervalar sobre la caja, el mismo que usa el puntaje |
| `i(r)` | restricción que generó la fila r |

El umbral se calcula solo en la segunda pasada. Los productos y sumas de ε son flotantes ordinarios; su error
relativo es O(m·u) y queda absorbido por el "+10" de la constante (§2.5).

### 2.5 Supuestos, fuentes de error y qué está demostrado

El V2 calculado difiere de su "parte no lineal" `N_j = w_j · mag(Σ_i d_i (J_ij − a_ij))` por dos fuentes:

**(E1) Redondeo de nuestro cálculo intervalar del puntaje. Cota DEMOSTRADA**, bajo estos supuestos:
- A1: binary64 IEEE-754;
- A2: aritmética intervalar con redondeo dirigido hacia afuera (GAOL), con error ≤ 1 ulp ≤ 2u relativo por
  extremo;
- A3: sin desbordamiento ni subdesbordamiento.

El puntaje es una suma recursiva de m+2 términos intervalares: `[π_row_j] + r_j`, luego m productos `d_i·J_ij` y
la multiplicación por `w_j`. Con el análisis estándar de suma recursiva (Higham, *Accuracy and Stability of
Numerical Algorithms*, cap. 4, con 2u en lugar de u por el redondeo dirigido):

    mag(V2 calculado) − w_j·mag(T_j) ≤ 2(m+4)·u·w_j·S_j + O(m²u²)

donde `T_j = π_row_j + r_j + Σ_i d_i J_ij` es el valor exacto con los mismos datos de entrada. El intervalo
calculado contiene a `T_j`, así que el error va en un solo sentido: el redondeo solo puede **agrandar** el
puntaje. La cota usa `|d_i| ≤ |π_r1| + |π_r2|` y `|d_i·t| ≤ |d_i|·mag(J_ij)` para todo `t ∈ J_ij`, término a término.

**(E2) Inconsistencia de los datos de SoPlex. NO hay cota demostrada.** El residuo de estacionariedad es
`ρ_j = c_j − π_row_j − r_j − Σ_i d_i a_ij`, donde `a_ij` es el coeficiente del LP. Con los datos que devuelve
SoPlex, `T_j = c_j − ρ_j + Σ_i d_i (J_ij − a_ij)`; para una x (c_j = 0), `T_j = −ρ_j + Σ_i d_i (J_ij − a_ij)`. ρ_j
sería cero en aritmética exacta, pero no lo es en la práctica por tres causas:
- SoPlex no recalcula `r = c − Aᵀπ`: devuelve sus vectores internos actualizados durante el simplex, reescalados
  y, si hubo presolución, reconstruidos (`spxsolve.cpp:1951-2007`, `solvereal.cpp:524-567`);
- `d_i = fl(π_r1 + π_r2)` en las igualdades;
- la tolerancia del LP (1e-9) no acota ρ_j.

**Modelo (estimación, no demostración):** si r se recalculara como `fl(c − Aᵀπ)` con suma recursiva sobre ≤ R
filas, entonces `|ρ_j| ≤ (R+2)·u·S_j`. De ahí sale el término `R+2` de la constante:

    2(m+4) + (R+2) = 2m + R + 10

Este término se **valida empíricamente** con la prueba C1 (§4): una x estructuralmente lineal tiene `N_j = 0`, así
que su V2 calculado es exactamente su error total, y debe quedar ≤ ε_j. También se registra `ρ_j/(u·S_j)` por
decisión.

**Evidencia previa** (posterior a los datos de F3, `post_guard/`, con otra constante, `m+3+R`, y |d_i|):
- en 428 decisiones, las x lineales quedaron ≤ 0,038·ε;
- las x no lineales en decisiones de respaldo quedaron ≥ 4,9·10⁴·ε.

La constante de F4 no se eligió con esos datos. Sale de (E1) y del modelo de (E2), y se fija aquí **antes** de
implementar. Respecto del borrador hay tres cambios:
- 2u por el redondeo dirigido;
- `|π_r|` por fila en las igualdades;
- el término `|c_j|`.

Los tres se justifican por rigor, no por datos. **No se cambiará después de ver resultados.**

**Lo que ε NO pretende:** no decide si la no linealidad es "importante". Solo distingue un puntaje que no puede
explicarse por redondeo de uno que sí. Tampoco resuelve el desajuste de escala entre y (O(w)) y x (O(w²)).

### 2.6 Instrumentación pasiva (no cambia decisiones)

- **Contadores en LSmear**: activaciones de la segunda pasada, rescates (con ganador) y rescates que eligen y.
- **Registro E1**: camino nuevo `PATH_LSMEAR_LP_V2N = 8` para las decisiones rescatadas. En la segunda pasada se
  reinician los puntajes registrados y se anotan los candidatos de esa pasada. Con V2-N apagada el registro no
  cambia.
- **Registro dual (pasivo)**: archivos nuevos `<prefijo>.v2n.csv` (una fila por decisión) y `<prefijo>.v2nvar.csv`
  (mismas decisiones muestreadas que `.var.csv`). Contienen el cálculo pasivo independiente de ε_j, la selección
  de la segunda pasada, banderas de linealidad, `ρ_j/(u·S_j)` y conteos de x lineales por encima de ε.
  - Se escriben en **todas** las corridas con `--dual-log`, en cualquier brazo, porque el cálculo es pasivo.
  - Los archivos existentes (`.dec/.var/.raw`) no cambian.
- **Linealidad en la decisión** (`lin_r`): para toda fila del LP con `π_r ≠ 0`, se cumple
  `diam(J_{i(r)j}) ≤ 8u·mag(J_{i(r)j})` y `|mid(J_{i(r)j}) − A_rj| ≤ 8u·mag(J_{i(r)j})`.
- **Linealidad estructural** (en el análisis): todas las entradas de la columna j del jacobiano sobre la caja de
  la primera decisión tienen ancho ≤ 8u·mag.
- Las tolerancias de 8u solo clasifican para la prueba C1. **No** son parámetros de V2-N.

## 3. Runner y scripts

- **`f4_run.cpp`**: copia de `f3_run.cpp` con la opción `--v2n` (implica `--v2`). La línea RESULT añade `v2n`,
  `lsm_v2n_act`, `lsm_v2n_win` y `lsm_v2n_y`.
- **`run_f4.sh`**: corridas en paralelo, sin cronometrar.
- **`run_timing.sh`**: tríos (V1, V2, V2-N) por (instancia, semilla), uno a la vez, con el orden rotado
  cíclicamente: trío k con el orden k mod 3 de (V1,V2,V2N), (V2,V2N,V1), (V2N,V1,V2). Cada brazo ocupa 9 veces cada
  posición.
- **`f4_toy.cpp`**: ejemplos pequeños que se pueden calcular a mano (§4, T).

## 4. F4-0: verificaciones (antes de medir; todas deben pasar)

| Prueba | Qué se compara | Criterio |
|---|---|---|
| **I1** | `f4_run` sin opciones frente a la base A (`lbhist/results/base_A.tsv`, 19×3 = 57) | 57/57 idénticas (estado, celdas, loup, uplo) |
| **I1b** | V1 con `--log --dual-log` en las 9 instancias × 3 frente a los registros de F2a | E1, `.dec`, `.var` y `.raw` idénticos byte a byte (A); en D, prefijo idéntico hasta el corte por tiempo |
| **I2** | V2 con registros frente a la verificación de F3 (`lsmear_f3/data/verif`) | ídem: idénticos (A), prefijo (D) |
| **I3** | V2-N con registros frente a I2 (V2) | registros idénticos hasta la primera activación (camino 8); en las corridas sin activación, idénticos completos (D: prefijo) |
| **I4** | V2-N activo frente al cálculo pasivo V2-N, en las mismas decisiones | 100 % de las decisiones: la variable elegida activa = la pasiva (rescate o V2). En la primera activación de cada corrida, la caja es la de la corrida V2 (por I3) y la elección activa = la predicción pasiva registrada en la corrida V2 en esa misma decisión |
| **C1** | Ceros estructurales, en todas las decisiones de las 81 corridas con registro | (a) ninguna x con `lin_r` = 1 tiene `V2 > ε` (conteo por decisión en `.v2n.csv`); (b) ninguna x estructuralmente lineal tiene `V2 > ε` en las filas muestreadas; (c) ningún rescate elige una x lineal. Se reportan el máximo de `V2/ε` en las x lineales y la distribución de `ρ/(u·S)` frente a `R+2` |
| **C2** | `lsm_v2_rc_fail` | 0 |
| **T** | Toys | El resultado del programa coincide con el cálculo a mano: (T1) V2 cae a SSR y V2-N rescata con y; (T2) con y no admisible, V2-N elige la x no lineal y nunca la lineal; (T3) caja grande: V2 tiene ganador y V2-N no se activa |

Si alguna falla, F4-1 no se mide. Un error de implementación puede corregirse solo si la corrección no cambia la
definición de §2. Después se repiten todas las verificaciones y se documenta.

Tras F4-0 se congelan el sha del diff de `src` y el sha del binario (`freeze_v2n.txt`).

## 5. F4-1: diseño

- **Instancias**: las 9 de F3, con los mismos estratos y límites.
  - H: ex2_1_7, ex2_1_8, ex2_1_9, bearing, himmel16 (300 s);
  - L: ex8_5_1bis, ex6_2_12 (300 s);
  - D: ex7_2_3, sambal (60 s).
- **Protocolo común**:
  - IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL;
  - `DefaultOptimizerConfig`, precisión absoluta 1e-7 y relativa 1e-3;
  - semillas 1, 2 y 3;
  - un solo binario;
  - corridas cronometradas **secuenciales**, una a la vez, sin otros trabajos.
- **Corridas**: 3 brazos × 9 × 3 = **81 cronometradas** (sin registros), más las corridas de verificación con
  registros de F4-0 (I1b, I2, I3), que dan las métricas de mecanismo.
  - Las celdas de las corridas cronometradas que terminan deben coincidir con las de las corridas con registro
    (control V-c, como en F3).
- **Presupuesto máximo (fijo; no se amplía)**:
  - cota de peor caso: 3 × (7·3·300 + 2·3·60) = 19 980 s, unas 5,6 h;
  - estimación: unos 20 min;
  - no hay corridas adicionales;
  - una corrida CRASH se repite una sola vez; si vuelve a fallar, cuenta como no resuelta.
- **TIME_OUT**:
  - cuenta como no resuelta;
  - `r_s` solo se calcula si ambas corridas terminan;
  - un TIME_OUT nuevo frente a V1 cuenta como pérdida;
  - en D, si ambas agotan el tiempo, se comparan LB (`uplo`), UB (`loup`), brecha y celdas al límite.

## 6. Métricas

- **Por corrida cronometrada**:
  - estado, celdas y tiempo de CPU;
  - LB, UB, brecha y brecha relativa;
  - número de resueltas;
  - contadores de V2-N.
- **Razones**:
  - `r_s(A/B) = celdas_A/celdas_B` y `t_s(A/B)`, para semillas donde ambas terminan;
  - `R` = media geométrica (GM) sobre las semillas;
  - `GM_cells(S)` y `GM_time(S)` = GM de R sobre las instancias del conjunto S en que ambas terminan las 3
    semillas;
  - ganar `< 0,95`, perder `> 1,05`.
- **Mecanismo**, de las corridas con registro de V1, V2 y V2-N:
  1. **Activación de V2-N**: activaciones y rescates por bisección y por decisión con LP; desglose (a)/(b) de
     §2.2; rescates que eligen y.
  2. **Respaldo SSR**: fracción de bisecciones por camino:
     - 1 = LP;
     - 8 = rescate de V2-N;
     - 4 = SSR sin lvar;
     - 3 = LP no óptimo;
     - 2 = caja no acotada.
  3. **Bisección de y**: fracción global y por franjas de profundidad (0–10, 11–20, 21–30, 31–40, 41–60, >60);
     fracción entre los rescates.
  4. **Profundidad de las activaciones**: mediana, cuartiles, mínimo, máximo y percentil dentro de la profundidad
     máxima del árbol.
  5. **Celdas antes del primer punto factible**:
     - `B_f` = índice (base 1) de la primera bisección tras la cual el loup es finito, o 0 si ya lo era al bisecar
       la raíz;
     - celdas = 2·B_f + 1;
     - también, la bisección en que el loup alcanza su valor final (±1e-5 relativo).
  6. **Variables originales ignoradas sistemáticamente**: x_j es elegible en ≥ 50 % de las decisiones muestreadas
     (`.var`) y tiene 0 bisecciones en la corrida. Es **nueva** con V2-N si:
     - es ignorada en las 3 semillas con V2-N;
     - V1 la bisecta en ≥ 1 % de sus bisecciones en las 3 semillas.

     Se informa también el reparto de bisecciones por variable.
  7. Tiempo por celda.

## 7. Criterios (fijados antes de observar resultados)

**Puerta F4-0**: todas las pruebas de §4. Si falla alguna, el veredicto es **NO EVALUABLE** y F4-1 no se mide.

**Diagnóstico de bearing (hipótesis del equipo)**:
- **B1, mecanismo**: con V2-N, la fracción de bisecciones de bearing por camino 4 (SSR sin lvar) es ≤ 15 % en las
  3 semillas. Referencia: V2 ≈ 62 %, V1 ≈ 9 %.
- **B2, celdas**: `GM_s r_s(V2-N/V1)` ≤ 1,5 y `max_s r_s(V2-N/V1)` ≤ 2,0. El 1,5 es el umbral de C4 de F3.
- **B3, tiempo**: `GM_s t_s(V2-N/V1)` ≤ 1,5.
- **Hipótesis de bearing**:
  - **confirmada** si se cumplen B1, B2 y B3: reducir el respaldo SSR se traduce en rendimiento;
  - **refutada** si se cumple B1 y `GM_s r_s(V2-N/V1)` ≥ 2,5: la estrategia cambia, pero el rendimiento no
    mejora lo suficiente;
  - **no concluyente** en otro caso.

**Globales**:
- **G1, conserva las ventajas de V2 en H**:
  - `GM_cells(H)(V2-N/V1)` ≤ 0,90 (C1 de F3);
  - `GM_time(H)(V2-N/V1)` ≤ 0,95 (C5 de F3);
  - en ex2_1_7, ex2_1_8, ex2_1_9 y himmel16, `R(V2-N/V2)` ≤ 1,05.
- **G2, sin regresiones nuevas importantes**, en las 9 instancias:
  - ninguna tiene `r_s(V2-N/V1)` > 1,5 en las 3 semillas;
  - ningún TIME_OUT de V2-N donde V1 terminó;
  - `GM_cells(L)(V2-N/V1)` ≤ 1,05;
  - en D, ninguna instancia con LB de V2-N menor que la de V1 en las 3 semillas (cuando ambas agotan el
    tiempo);
  - en ex7_2_3, V2-N resuelve en tantas semillas como V1, o más.
- **G3, conjunto**: sobre las instancias que ambas resuelven en las 3 semillas, `GM_cells(V2-N/V1)` ≤ 0,95 y
  `GM_time(V2-N/V1)` ≤ 1,00.
- **Alarmas** (deben estar vacías para CONTINUAR):
  - **(Y) exceso costoso de bisecciones de y**: una instancia con fracción de y con V2-N ≥ 50 % de las bisecciones
    y `R(V2-N/V1)` > 1,05;
  - **(V) variable ignorada nueva** (§6.6) en una instancia con `R(V2-N/V1)` > 1,05.
- **Predicción, no criterio** (de los registros de F3): V2-N no se activa en las 8 instancias distintas de bearing,
  así que sus celdas son iguales a las de V2. Si falla, se informa y se explica.

**Veredicto**:
- **CONTINUAR**, es decir, preparar (sin ejecutar) el diseño de F4-2: pasa la puerta y se cumplen B1, B2, B3, G1,
  G2 y G3, sin alarmas.
- **CERRAR V2-N**, si ocurre cualquiera de estas condiciones:
  - la hipótesis de bearing queda refutada;
  - `GM_cells(H)(V2-N/V1)` ≥ 0,95, o sea, V2-N pierde las ventajas de V2;
  - alguna instancia de H distinta de bearing tiene `R(V2-N/V2)` > 1,20.
- **INCONCLUSO**, en cualquier otro caso. Decide el equipo, sin ajustes.

Una alta frecuencia de cambios de variable o de bisección de y **no** es evidencia de mejora. Mejorar solo bearing
no basta para CONTINUAR.

## 8. Después de F4-1

- **Si el veredicto es CONTINUAR**: se prepara, sin ejecutar, un diseño de F4-2:
  - instancias no evaluadas con V2, más un estrato de problemas difíciles;
  - selección solo con información de la línea base (V1), congelada antes de correr V2 o V2-N sobre ellas;
  - las 9 instancias de F3 no se usan como evidencia.
- **Si el veredicto es otro**: se explica por qué y qué faltaría.

## 9. Fuera de alcance

- F4-2;
- F2c y F2d;
- V2-Guard, V2-Guard canónico, V3 y C1;
- cualquier otra variante;
- cambiar ε o cualquier otra constante después de ver datos;
- cambiar los resultados o los criterios de F3.
