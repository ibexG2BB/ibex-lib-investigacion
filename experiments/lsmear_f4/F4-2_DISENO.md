# F4-2: diseño de la evaluación independiente de V2-N (PROPUESTA; no autorizada, no ejecutada)

Se escribió porque F4-1 dio **CONTINUAR** (`README.md`; `PREREG_F4.md` §8). Este documento **no** es un
prerregistro. Si el equipo lo aprueba:
- se convierte en `PREREG_F4-2.md`, con hash, **antes** de cualquier corrida;
- el código y el binario son los congelados en `freeze_v2n.txt`, y V2-N y ε no cambian.

## 1. Pregunta

En instancias que **no** participaron en el desarrollo de V2 ni de V2-N, ¿reduce V2-N las celdas y el tiempo de
LSmear original (V1) sin regresiones importantes?

- Pregunta secundaria: ¿qué aporta el rescate de V2-N frente a V2?

## 2. Separación entre desarrollo y evaluación

- **Excluidas**:
  - las 9 instancias de F3/F4-1;
  - todo A ∪ B de lbhist y F2a (24 instancias), porque F2a calculó sobre ellas puntajes V2 pasivos;
  - sus reformulaciones: mismo nombre base con sufijos `bis`, `-1`, `fact`, `-abs`, o el mismo nombre en otro
    directorio. Por ejemplo `ex7_2_3bis`, `blowup/ex2_1_7` y `blowup/ex2_1_9bis`.
- Se verificó que ninguna instancia candidata tiene registros de F2a, F3 ni F4: nunca se corrió con V2 ni con
  V2-N, ni siquiera de forma pasiva.
- Los resultados de F4-1 **no** se suman a los de F4-2.

## 3. Selección, solo con información de V1, congelada antes de correr V2 o V2-N

### 3.1 Estrato E (resolubles): del cribado V1 existente

Fuente: `../lsmear_f2/results/screen_base_f2_s1_t30.tsv` (V1, semilla 1, 30 s, 147 instancias de
`easy/medium/hard/others`).

Regla, ya aplicada a datos de V1:
- fuera de A ∪ B;
- SUCCESS con ≥ 50 celdas;
- LSmear usa el LP en ≥ 50 % de sus decisiones (`lsm_lp_used/lsm_vtb`).

Quedan **21**. Se excluyen las reformulaciones, `ex7_2_3bis` y `ex8_5_3-1`, y se admiten como máximo 3 por
familia. Resultado: **19 candidatas**.

    ex5_2_4, ex2_1_10, alkyl, ex5_3_2, haverly, ex5_2_2_case1, ex3_1_1, hs071, ex2_1_3, ex6_1_4,
    launch, ex8_5_3, m4wd, ex8_1_7, ex8_5_5, ship-1, ex8_5_4, ex2_1_6, dualc1

Advertencia: son **fáciles**. 17 de 19 terminan en < 1 s y tienen entre 50 y 994 celdas.
- La potencia para el tiempo es baja: por eso el criterio principal son las celdas, que son deterministas.
- ex2_1_* y ex8_5_* son familias presentes en el desarrollo (ex2_1_7/8/9 y ex8_5_1bis). Se fija de antemano un
  **análisis de sensibilidad** que las excluye.

### 3.2 Estrato D2 (difíciles)

**F4-2a**: cribado **solo con V1** de los directorios nunca cribados, `unsolved/` (38) y `blowup/` (25), menos
las reformulaciones (§2). Semilla 1, 60 s.

Se suman las TIME_OUT del cribado de 30 s fuera de A ∪ B que usan el LP: chem-1, chembis, ex6_1_3,
ex8_4_5-1 y polygon25. `ex8_4_5bis` queda fuera porque no usa el LP (0 %): ahí V1 = V2 = V2-N por construcción.

Regla, con datos de V1 únicamente:

| Resultado de V1 | Estrato |
|---|---|
| TIME_OUT a 60 s, LP ≥ 50 % de las decisiones | candidata D2 |
| SUCCESS con ≥ 50 celdas y LP ≥ 50 % | se suma a E |
| UNBOUNDED, INFEASIBLE, CRASH o sin uso del LP | fuera |

Límite: 8 instancias en D2. Si hay más, se eligen las 8 primeras según el orden de
`sha256(nombre de archivo)`, una regla fijada antes de ver datos.

El resultado se congela, con la lista y el sha256 de los resultados V1 de F4-2a, **antes** de correr V2 o V2-N
sobre cualquiera de ellas.

## 4. Brazos y protocolo (el de F4-1, sin cambios)

| Elemento | Valor |
|---|---|
| Brazos | V1, V2-N (principal) y V2 (secundario: aísla el rescate) |
| Binario y sistema | Un solo binario: `bin_f4/f4_run`, sha en `freeze_v2n.txt`. IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL |
| Precisión | absoluta 1e-7, relativa 1e-3 |
| Semillas | 1, 2 y 3 |
| Límite de tiempo | E: 300 s. D2: 300 s |
| Orden | Tríos secuenciales con orden rotado (`run_timing.sh`) |
| Tiempo de corridas < 1 s | Se repiten 5 veces y se usa la mediana (fijado de antemano). Las celdas no cambian |
| Corridas con registro | Una por brazo, instancia y semilla, para el mecanismo y para C1/C2. Si C1 falla en una instancia nueva, se detiene y se reporta: no se corrige ε |

**Presupuesto (peor caso)**:
- E: menos de 10 min.
- D2: 8 × 3 semillas × 3 brazos × 300 s = 21 600 s ≈ 6 h, más las corridas con registro, en paralelo.
- Cribado F4-2a: 63 × 60 s ≈ 1 h, en paralelo de a 4: unos 16 min.

## 5. Criterios propuestos (se fijan en el prerregistro, antes de los datos)

Sobre E, en las instancias que V1 y V2-N resuelven en las 3 semillas:

| Criterio | Definición | Umbral |
|---|---|---|
| **P1** | `GM_cells(V2-N/V1)`; IC 95 % por bootstrap sobre instancias (10 000 remuestreos, semilla 2026) | GM ≤ 0,95 y extremo superior del IC < 1,00 |
| **P2** | `GM_time(V2-N/V1)`, con la mediana de repeticiones para corridas < 1 s | ≤ 1,00 |
| **P3** | Regresiones: instancias con `r_s > 1,5` en las 3 semillas, más TIME_OUT nuevos de V2-N donde V1 resolvió | ≤ 1 en total |
| **P4** | Victorias (R < 0,95) frente a derrotas (R > 1,05) | victorias > derrotas |
| **D2** | Resueltas, y LB de V2-N ≥ LB de V1 cuando ambas agotan el tiempo | V2-N resuelve tantas como V1; LB mayor o igual en la mayoría de las instancias |

Alarmas, iguales que en F4: **(Y)**, fracción de y ≥ 50 % con R > 1,05; **(V)**, variable ignorada nueva con
R > 1,05.

Se informan, sin decidir con ellos:
- **sensibilidad** sin las familias ex2_1_* y ex8_5_*;
- V2-N/V2 en las instancias donde V2-N se activa;
- caminos, fracción de y por profundidad, celdas hasta el primer factible y tiempo por celda.

Veredicto propuesto:

| Veredicto | Condición |
|---|---|
| **APOYADO** | P1-P4, D2 y sin alarmas |
| **NO APOYADO** | GM_cells(V2-N/V1) ≥ 1,00, o P3 violado, o D2 peor en la mayoría |
| **INCONCLUSO** | cualquier otro caso |

## 6. Limitaciones conocidas de antemano

- El estrato E es fácil y pequeño en celdas, y D2 tendrá pocas instancias: pueden quedar efectos chicos sin
  detectar.
- V2-N solo cambia algo donde V2 cae al respaldo SSR, como bearing. Si en las instancias nuevas no se activa,
  F4-2 evaluará en la práctica a **V2**. Eso se informará como tal.
- El término `R+2` de ε no es una cota demostrada (F4-0 §3). C1 en instancias nuevas es una verificación real,
  no un trámite.
