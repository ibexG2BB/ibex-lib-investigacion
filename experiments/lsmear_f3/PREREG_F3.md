# F3 — Prerregistro: LSmear canónico (V2), piloto activo de diagnóstico

Rama `exp/lsmear-f3`, creada desde `exp/lsmear-f2` (commit `857f855`). Documento escrito **antes** de
implementar V2 y antes de cualquier corrida de F3. Su SHA-256 queda en `prereg_hashes.txt`.

- Los análisis que se agreguen después se marcarán como **no planificados**.
- V2 **no** se combina con C1 (C1 queda desactivado en ambas variantes) ni con ninguna otra variante.
- Sin F2c ni F2d.
- No se ajusta ningún parámetro con los resultados.

## 1. Notación (código real)

LP de `LSmear::getdual` (`src/bisector/ibex_LSmear.cpp:24-120`), variables `(x_1..x_{n-1}, y)`, `y` = `goal_var`:

- **Cotas duplicadas.** Cada cota está dos veces:
  - como cota de columna (`changeBoundsReal`);
  - como fila de cota `l_j ≤ x_j ≤ u_j` (filas 0..n−1, `changeRangeReal`).

  Es un diseño del envoltorio de LP: `lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp:279-286`, "the bounds have to
  be changed in 3 places". Para y, las dos copias valen [−1e10, 1e10] (`ibex_LSmear.cpp:37`).
- **Filas de restricción.** Coeficientes `a_ij = mid(J2_ij)`, con `J2` el jacobiano en la caja punto medio
  ±1e-8 (`ibex_LSmear.cpp:136-143`). La fila del objetivo `goal(x) − y` tiene `a_iy = −1`.
- **Costo.** `c = e_y` (minimizar y).
- **Solución dual leída.**
  - `π_row_j`: dual de la fila de cota j (`dual_solution[j]`).
  - `π_i`: dual agregado de la restricción i (`dual_solution[n+i]`; suma de las dos filas en una igualdad).
  - `r_j`: costo reducido de la columna j. LSmear original no lo lee; se lee con
    `LPSolver::not_proved_reduced_costs`, agregado en F2.
- **Estacionariedad** (convención de SoPlex, verificada en F2a al 100 %, residuo ≤ 2e-14):

      c_j = π_row_j + Σ_i π_i a_ij + r_j.

  El multiplicador total de la cota j es `μ_j = π_row_j + r_j`.
- **Puntaje original** (`ibex_LSmear.cpp:161-184`), con `J` el jacobiano intervalar en la caja y `w_j = diam(x_j)`:

      V1_j = w_j · mag( π_row_j + Σ_i π_i J_ij ).

## 2. Explicación matemática pedida (antes de implementar)

### 2.1 Diferencia exacta entre V2 y V3

    V2_j = w_j · mag( π_row_j + r_j + Σ_i π_i J_ij ) = w_j · mag( μ_j + Σ_i π_i J_ij )
    V3_j = w_j · mag( Σ_i π_i (J_ij − a_ij) )

- **V2** usa el multiplicador completo de la cota, sin importar en qué copia lo dejó SoPlex.
- **V3** usa solo la parte no lineal del gradiente lagrangiano: la diferencia entre el jacobiano intervalar y
  la linealización.

Sustituyendo la estacionariedad (`μ_j = c_j − Σ_i π_i a_ij`) en V2:

    V2_j = w_j · mag( c_j + Σ_i π_i (J_ij − a_ij) )      ⇒      V2_j − V3_j  depende solo de c_j.

### 2.2 ¿Coinciden para las variables originales?

Sí. Para x se tiene `c_j = 0`, así que `V2_j = V3_j` exactamente en aritmética exacta. Numéricamente coinciden
salvo por el residuo de estacionariedad: F2a dio `v23_rel ≤ 1e-6` en el 100 % de las decisiones de A y B.

Para y (`c_y = 1`):

- `J_iy` es el punto −1 en la fila objetivo y 0 en las demás, y coincide con `a_iy`. Entonces
  `Σ π_i (J_iy − a_iy) = 0`.
- Por lo tanto **`V2_y = w_y` y `V3_y = 0`**.
- Además `μ_y = 0` mientras el LP sea acotado (y no toca ±1e10), así que `V1_y = V2_y = w_y`. F2a lo confirmó:
  `V1_y = w_y` en el 100 %.

### 2.3 ¿Por qué cambian el ganador con frecuencias distintas?

La única diferencia es el trato de y:

- V2 le da a y el mismo puntaje que el original (w_y);
- V3 le da 0, así que nunca bisecta y.

En F2a, grupo A:

| Transición | V1 → V2 | V1 → V3 |
|---|---|---|
| x → otra x | 11 289 | 14 006 |
| x → y | 2 928 | — |
| x → ninguna | 235 | 235 |
| y → x | — | 9 949 |
| y → ninguna | 264 | 264 |

Los 10 213 casos en que V1 elegía y (3,9 % de las decisiones) cambian **siempre** con V3 y **nunca** pasan a
una x con V2. Con V2, en cambio, y gana más seguido (4,96 % contra 3,93 %): al desaparecer la parte arbitraria
`r_j`, el puntaje de varias x baja por debajo de w_y. Por eso V3 cambia más (9,4 % contra 5,7 %).

Las 264 transiciones y → ninguna con V2 son decisiones en que las x solo tenían puntaje por `r_j`. Con V2 quedan
en 0, y queda como única candidata y la regla `k==1 && y → −1` manda al respaldo.

### 2.4 Trato de la variable objetivo extendida y

V2 no necesita un caso especial: aplicar la misma fórmula da `V2_y = w_y`, igual que hoy. Se conservan sin
cambios:

- la condición de candidata de y (mínimo del LP > `y.lb`, `ibex_LSmear.cpp:174`);
- la regla "si y es la única candidata, respaldo" (`ibex_LSmear.cpp:184`).

V3, en cambio, **elimina la bisección de y** cuando hay LP. Eso cambia una decisión de diseño de LSmear (bisecar
el rango del objetivo), no solo el reparto de multiplicadores. Por eso V3 es una estrategia distinta, no una
"versión canónica" equivalente. El piloto evalúa V2, como se pidió.

### 2.5 Variables solo lineales, puntajes cero y respaldo

- **x solo lineal** (en la caja, `J_ij` es el punto `a_ij` en toda restricción con `π_i ≠ 0`):
  - `V2_j = V3_j = 0`;
  - `V1_j = w_j|r_j|`, que es solo la parte arbitraria;
  - V2 nunca las elige en ese nodo.

  F2a: 3,6 % de las x elegibles en A y 11,4 % en B. En ex7_2_3, V1 eligió una de ellas solo por `r_j` en el
  2,9 % de las decisiones muestreadas.
- **Puntajes cero**: se mantiene el filtro de candidatas `> 1e-10`, sin cambios. Si no queda candidata, o solo
  queda y, `lvar = −1` y se usa el respaldo existente, SmearSumRelative (`ibex_LSmear.cpp:190-195`). El
  respaldo **garantiza** que siempre se bisecta alguna variable.
  - F2a (sin ganador): A 0,29 % con V2 contra 0,10 % con V1; B 1,47 % contra 0,99 %.
  - En bearing, 35,5 % de las decisiones LP no tienen ganador con V2. Ahí V2 equivale en gran parte a
    "usar SSR más seguido".
- **Respaldos**: todos se conservan:
  - caja no acotada → SSR;
  - LP no óptimo o k < 2 → SSR;
  - sin variable utilizable → SSR;
  - en `SmearFunction`, derivada infinita o sin variable → LargestFirst.

  El único caso nuevo es que no se puedan leer los costos reducidos. Entonces la decisión se trata como "LP no
  óptimo" y va al respaldo SSR, con un contador propio. En F2a la lectura funcionó en el 100 % de las decisiones.

### 2.6 ¿Se pierde información útil al eliminar la dependencia del reparto?

Puede ser, y por eso el piloto es necesario. El argumento:

- **Qué hace V2 en las x.** Para x, `V2 = w·mag(Σ π_i (J_ij − a_ij))`: mide cuánto se equivoca la linealización
  del lagrangiano en la caja (error de linealización ponderado por los duales). Al usar el μ completo, la parte
  lineal del gradiente lagrangiano **se cancela entera**. V2 no premia que una variable esté "presionando" su
  cota.
- **Qué hace V0 en las x.** En el otro extremo, `V0 = w·mag(Σ π_i J_ij) = w·mag(Σ π_i(J_ij − a_ij) − μ_j)`
  incluye la no linealidad y además `|μ_j|`.
  - `μ_j·w_j/2` es, a primer orden, cuánto mejoraría la cota del LP en el hijo que excluye la cota activa: una
    señal de tipo "pseudo-costo".
  - Esa señal puede ser útil para subir la cota inferior.
- **Qué hace V1 (original).** Incluye una fracción **arbitraria** de esa señal: 0 si SoPlex deja μ en la fila,
  μ completo si lo deja en la columna (F2a: siempre en la copia no básica).

Entonces V2 elimina la arbitrariedad a costa de eliminar la señal de presión de cota. Si esa señal ayudaba en
las instancias donde SoPlex la dejaba en la columna (ex2_1_*, himmel16, bearing), V2 podría empeorar. Si la
señal era ruido, V2 podría mejorar.

**El piloto no puede separar ambas explicaciones con certeza.** Solo mide el efecto neto de V2. V0, la otra
elección canónica, **no** se prueba: no se combinan ni se agregan variantes.

## 3. Implementación (especificación, antes de escribir código)

- `LSmear` gana una opción `canonical_v2` (falsa por defecto = LSmear original) y un setter `set_canonical_v2(bool)`.
- Única diferencia en `var_to_bisect`, con LP `Optimal` y k ≥ 2:
  - se leen los costos reducidos una vez, `mylinearsolver->not_proved_reduced_costs(rc)`, sin LP adicional;
  - el puntaje de cada variable elegible empieza en `Interval(π_row_j) + r_j` en lugar de `π_row_j`.

  El resto es idéntico: suma `Σ π_i J_ij`, producto por `diam`, `mag`, filtro `> 1e-10`, condición de y,
  máximo estricto y regla `k==1 && y`. El orden de operaciones es el mismo que en el cálculo pasivo de V2 de
  F2a (`ibex_LSmearDualLog.cpp:221-222`).
- Si los costos reducidos no se pueden leer: `stat = Unknown` y respaldo SSR, con el contador
  `nb_v2_rc_fail`.
- Sin cambios en:
  - getdual (las filas del LP, incluida la omisión de la fila objetivo: C1 apagado);
  - los filtros de candidatas, contractores, regla de división (punto y proporción), buffer y criterios de
    parada;
  - el respaldo.
- Runner `f3_run`: opción `--v2`. No expone `--c1` (C1 queda apagado por construcción). El registro E1 y el
  registro dual de F2a se pueden activar junto con `--v2` solo en corridas de verificación, nunca en las
  cronometradas.

## 4. Verificación (antes de medir)

- **I1 (V2 desactivado)**: `f3_run` sin `--v2` frente a IBEX sin modificar (`lbhist/results/base_A.tsv`).
  Se exigen 57/57 corridas idénticas (estado, celdas, uplo, loup, punto loup, precisiones, 17 dígitos).
- **I2 (V2 desactivado, con registros)**: `f3_run --log --dual-log` en A.
  - Las 57 corridas deben ser idénticas a la base.
  - Los registros E1 y los `.dec/.var/.raw` deben ser **idénticos byte a byte** (contenido descomprimido) a los
    de F2a (`lsmear_f2/data/f2a/A`).
- **V-a (V2 activo, puntaje activo = puntaje pasivo, mismas cajas)**: `f3_run --v2 --log --dual-log` en las 9
  instancias del piloto × 3 semillas, sin cronometrar. En cada decisión LP del registro dual:
  1. la variable elegida (`lvar`) es igual al ganador pasivo `v2_win` calculado sobre la misma caja y el mismo LP;
  2. el puntaje máximo activo (columna `s1` del registro E1) es igual **bit a bit** al `v2_s1` pasivo.
- **V-b (contra las cajas de F2a)**: el registro dual de la corrida V2 coincide fila a fila con el de F2a (misma
  instancia y semilla) hasta la primera decisión en que F2a registró `v1_win ≠ v2_win`, inclusive, salvo la
  columna `lvar` en esa última fila. En esa decisión, la variable elegida por V2 activo es la `v2_win` pasiva de
  F2a. Si F2a no tiene ninguna diferencia (se espera en ex6_2_12), el registro entero coincide.
- **V-c**: en las instancias de A, las celdas de la corrida de verificación (con registros) son iguales a las de
  la corrida cronometrada V2 (misma semilla). El árbol es determinista.

Si falla I1, I2, V-a o V-b, se corrige antes de medir, se documenta y se repite la verificación. El código se
congela (SHA-256 del diff frente a `857f855`) antes de la medición.

## 5. Muestra del piloto (diagnóstico, **no** evaluación independiente)

Instancias de A ∪ B, para las que F2a ya midió la tasa de cambio de ganador V1 → V2 (agrupada sobre las 3
semillas). Todas se usaron en E1, E2, F1 y F2, así que **no son independientes**. Se eligen por estrato y
evitando reformulaciones del mismo problema: `ex2_1_9fact` queda fuera, porque es una reformulación de
`ex2_1_9`.

| Estrato | Instancia | Familia | Cambio V2 en F2a | Protocolo |
|---|---|---|---|---|
| H (muchos cambios) | medium/ex2_1_7 | Floudas cap. 2, QP cóncavo | 69,4 % | A: 300 s |
| H | medium/ex2_1_8 | Floudas cap. 2 | 76,5 % | A |
| H | medium/ex2_1_9 | Floudas cap. 2 | 55,8 % | A |
| H | medium/bearing | diseño mecánico | 24,7 % (V2 sin ganador 35,5 %) | A |
| H | medium/himmel16 | geometría (Himmelblau) | 19,5 % | A |
| L (pocos o ningún cambio) | hard/ex8_5_1bis | Floudas cap. 8 | 0,017 % | A |
| L (control) | medium/ex6_2_12 | Floudas cap. 6 | 0 % (se predice árbol idéntico) | A |
| D (difíciles, búsqueda parcial) | easy/ex7_2_3 | Floudas cap. 7 | 12,9 % | B: 60 s |
| D | hard/sambal | sambal | 0,43 % | B |

Siete familias distintas. El estrato H tiene 3 instancias ex2_1_* (pedidas explícitamente) y 2 de otras
familias. Los criterios exigen que el resultado **no dependa solo de ex2_1** (§7, C3).

## 6. Protocolo de medición y presupuesto

- **Común**: IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL; `DefaultOptimizerConfig` con precisión absoluta 1e-7 y
  relativa 1e-3; semillas 1, 2 y 3; C1 apagado. **Mismo binario**: V1 = sin `--v2`; V2 = `--v2`. Sin registros.
- **Ejecución secuencial**: una corrida a la vez, en esta máquina y sin otros trabajos. Se hacen pares V1/V2
  por (instancia, semilla), con el orden alternado (`run_timing.sh` de F2b, V1 primero en los pares pares).
  Orden de bloques: H, L, D.
- **Presupuesto máximo** (fijo; no se amplía):
  - 54 corridas cronometradas: 9 instancias × 3 semillas × 2 variantes;
  - cota de tiempo: 7 × 6 × 300 s + 2 × 6 × 60 s = 13 320 s, unas 3,7 h en el peor caso;
  - estimación con los tiempos base: ~16 min;
  - verificación sin cronometrar (I1, I2, V-a), en paralelo, con los mismos límites de tiempo.
  - No hay corridas adicionales. Una corrida CRASH se repite una sola vez y se documenta; si vuelve a fallar,
    cuenta como no resuelta.
- **TIME_OUT**:
  - cuenta como no resuelta;
  - la razón de celdas por semilla solo se calcula si ambas variantes terminaron;
  - un TIME_OUT de V2 donde V1 terminó cuenta como pérdida y como "peor";
  - en el estrato D, si ambas variantes llegan a TIME_OUT, se comparan la LB (`uplo`), la UB (`loup`) y la brecha
    al límite de tiempo, y las celdas procesadas (dependen de la velocidad).
- **Métricas por corrida**:
  - estado, celdas y tiempo de CPU;
  - LB, UB, brecha `loup − uplo` y brecha relativa;
  - punto loup;
  - contadores pasivos: decisiones con LP, fallos de lectura de r.

## 7. Análisis y criterios (fijados antes de correr)

Definiciones (como en F2b):

- **Razón por semilla**: `r_s = cells_V2 / cells_V1`, si ambas terminaron.
- **Razón por instancia** `R`: media geométrica de `r_s` sobre las semillas en que ambas terminaron.
- **Ganar/perder**:
  - gana V2 si `R < 0,95`, pierde si `R > 1,05`, empata en otro caso;
  - si difiere el número de semillas terminadas, gana la variante con más.
- **GM_cells(S)** y **GM_time(S)**: medias geométricas de `R` y de la razón de tiempo, sobre las instancias del
  conjunto S en que ambas variantes terminan las 3 semillas.

**Una alta frecuencia de cambios de variable no es evidencia de mejora.** Las tasas de F2a solo se usaron para
estratificar.

**CONTINUAR** (preparar una propuesta de evaluación independiente, sin ejecutarla) si se cumplen **todos**:

- **C1.** `GM_cells(H) ≤ 0,90`.
- **C2. Reproducible entre semillas.** Para cada semilla s, la media geométrica de `r_s` sobre H es ≤ 1,00, y es
  ≤ 0,95 en al menos 2 de las 3 semillas.
- **C3. No solo ex2_1.** `GM_cells({bearing, himmel16}) ≤ 1,00`.
- **C4.**
  - V2 gana en al menos 3 de las 5 instancias H;
  - ninguna instancia de H ni de L es más de 1,5× peor en las 3 semillas;
  - no hay ningún TIME_OUT de V2 donde V1 terminó, en H ni en L.
- **C5.** `GM_time(H) ≤ 0,95`.
- **C6. Sin daño fuera de H.**
  - `GM_cells(L) ≤ 1,05`;
  - en D, ninguna instancia tiene LB de V2 al límite de tiempo menor que la de V1 en las 3 semillas.

**CERRAR** la línea D2/V2 si `GM_cells(H) ≥ 0,95`.

**INCONCLUSO** en cualquier otro caso.

Análisis planificados para responder las preguntas:

1. **¿Reduce las celdas?** `GM_cells(H)`, `R` por instancia y la tabla completa por semilla.
2. **¿Dónde mejora o empeora?** Por estrato (H, L, D) y por familia.
3. **¿Se reproduce entre semillas?** C2, y el signo de `r_s` en las 3 semillas por instancia.
4. **¿Reduce el tiempo o solo cambia el árbol?**
   - `GM_time(H)`;
   - tiempo por celda, V2 contra V1, como costo por nodo, descriptivo;
   - en L, el control ex6_2_12 mide el sobrecosto puro de leer r si su árbol resulta idéntico.
5. **¿Justifica una evaluación independiente?** Solo si el veredicto es CONTINUAR.
6. **Mecanismo** (descriptivo, con los registros de las corridas de verificación V-a frente a F2a):
   - fracción de decisiones que eligen y;
   - fracción sin ganador, que van al respaldo SSR;
   - fracción de decisiones con el LP;
   - profundidad media de los nodos bisectados.

   La explicación matemática del resultado es interpretativa y se marcará como tal.

## 8. Fuera de alcance

- V3, V0 o cualquier otra variante;
- combinar V2 con C1;
- F2c y F2d;
- ajustar umbrales o parámetros con los resultados;
- ejecutar la evaluación independiente (solo se propone, si corresponde);
- commits o push de `exp/lsmear-f3` sin autorización.
