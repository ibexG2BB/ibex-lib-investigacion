# F6-0: diagnóstico descriptivo de hs108 y pricing050 (posterior a F5-2)

- **Fecha**: 2026-12-23. Rama `exp/lsmear-f5`.
- **Estatus**: este es un **análisis descriptivo posterior a F5-2**. **No modifica** ninguna conclusión estadística de
  F5-2 (`f52/INFORME_F5-2.md`), ni sus poblaciones, ni sus resultados registrados.
- **Restricciones cumplidas**:
  - No se ejecutó ninguna corrida nueva de IBEX.
  - No se implementó ninguna variante.
  - V1, V2 y V2-N no se modificaron.
  - No se usaron las reservas H.
  - `variables` y `master` no se tocaron.
- **Entradas**: solo registros que ya existían.
  - Corridas con registro de F5-2 (`data/f52/{v1,v2}/{e1,dual}/`, semillas 2, 3 y 4).
  - Líneas `RESULT` de F5-2 (`results/f52/timed_D.tsv`, `results/f52/logged_v{1,2}.tsv`).
  - Para comparar, los registros de bearing (F4-1, `../lsmear_f4/data/{v1,v2}/`) y de launch (F4-2,
    `../lsmear_f4/data/f42/{v1,v2}/`).
  - Los SHA-256 de todo lo leído están en `results/f60/*/inputs_sha256.txt`.
- **Reproducción**, desde `experiments/lsmear_f5`, con Python, numpy y pandas, sin red ni IBEX:
  - `python3 -I f60/f60_hs108.py` genera `results/f60/hs108/`.
  - `python3 -I f60/f60_pricing050.py` genera `results/f60/pricing050/`.
  - Cada carpeta contiene CSV, `summary.md` con todas las tablas y figuras SVG.

**Cómo leer este informe**:
- Cada conclusión lleva una de cuatro etiquetas:
  - **[H] hecho comprobado** en los registros;
  - **[C] evidencia compatible** con una hipótesis, que no la demuestra;
  - **[N] hipótesis no verificada**;
  - **[L] limitación** de los registros.
- Separo siempre dos tipos de comparación:
  - **Misma caja**: las dos reglas evaluadas sobre la *misma* caja. El registro dual calcula de forma pasiva, en cada
    decisión, lo que elegirían V1, V2 y V2-N.
  - **Árboles divergidos**: comparaciones entre los árboles de V1 y V2, que dejan de visitar las mismas cajas desde la
    primera elección distinta. Estas comparaciones no tienen emparejamiento ni contrafactual.

---

## 0. Resumen

**hs108.** El aumento de SSR (0,04 → 0,18) explica, **en sentido contable**, casi todo el empeoramiento de V2.

- En las dos semillas desfavorables, el exceso de bisecciones de V2 sobre V1 es casi todo SSR:
  - s2: +5786 de +5966;
  - s4: +4649 de +6073.
- Las bisecciones decididas por el LP son casi las mismas en número: 19 783 frente a 19 603 en s2. [H]
- La cadena causal que los registros muestran tiene cuatro pasos:
  1. Los puntajes de las x de V2 decrecen como **≈ 0,6-0,8·w²**: pendiente log-log 2,00-2,03 [H]. Por eso, bajo
     w ≈ 1e-5, quedan por debajo del umbral absoluto 1e-10. Cuando eso pasa, ocurre una de dos cosas:
     - queda solo y y la regla `k==1 && lvar==goal` la descarta;
     - no queda nada.

     En ambos casos decide SSR. **V2 no toma ninguna decisión LP con max_diam_x < 1e-5** en ninguna semilla; V1 toma
     el 27-43 % de las suyas [H].
  2. Esos puntajes pequeños **no son ruido**: superan el piso de ruido estimado de V2-N por factores de 1e3 a 1e9
     (mediana por banda) en todas las cajas de más de 1e-12 [H]. Ese piso es una estimación, no una cota.
  3. En la misma caja, V1 elegiría por LP en el 44-55 % de esas decisiones (sin contar las forzadas). En el 45-72 % de
     ellas elegiría **y**, porque una sola x con término de presión de cota de primer orden mantiene su k = 2 [H].
     SSR elige y en el 1-5 % y coincide con V1 en el 2-7 % [H].
  4. Una vez bajo 1e-5, las inmersiones de V2 llegan casi siempre (83-93 %) a cajas sub-precisión (< 1e-12), en V1 lo
     hacen el 0-20 % [H]:
     - en V2 terminan como EPSBOX tras unas 170-200 bisecciones;
     - en V1, en la mayoría, la contracción las vacía (CTC_EMPTY) tras unas 50 [H].

     Hay cadenas de hasta 1122 bisecciones, con anchuras subnormales [H]. El exceso de V2 está casi todo **antes** de
     que aparezca un loup < −0,865 [H], y lo encontró más tarde en las dos semillas desfavorables. Que esas inmersiones
     *causen* el retraso es compatible con los datos, pero no está demostrado [C].
- **No está demostrado** que otra elección en esas cajas (V1, V2-N u otra) hubiera evitado el costo: hace falta un
  contrafactual en la misma caja (§5).

**pricing050.** El mecanismo es **otro**.

- No hay SSR ni umbral: el 100 % de las decisiones son LP, con 51 candidatas por decisión y puntajes de cientos [H].
- Las semillas no importan. Los árboles de las 3 semillas son idénticos en cada brazo: **es una sola observación
  repetida** [H]. La semilla solo actúa a través del buscador de UB, que aquí nunca tuvo éxito en la parte registrada.
- V1 y V2 eligen **distinto en el 67-77 % de las cajas** (misma caja), con puntajes casi empatados, y divergen en la
  bisección 5, contando desde 0 [H].
- La LB del árbol de V1 sube unas 10 veces más rápido en bisecciones: 70 en la fila 348 frente a la fila 3975 [H, árboles
  divergidos].
- Las corridas con registro **no contienen el hallazgo del punto factible de V1** [L]. Solo se sabe que ocurrió entre las
  bisecciones 4611 y 7601.
- El punto de V1 es factible con holgura en las 5 restricciones (evaluación en coma flotante, no rigurosa) [H]. Además,
  está **dentro** de cajas que V2 sí visitó, incluida su última caja muestreada [H]. La falta de loup en V2 es un fallo de
  búsqueda, no infactibilidad.

**Interpretación conjunta.**
- Hay una **raíz común**: V2 elimina el término r_j (presión de cota).
- Pero son **dos mecanismos distintos**:
  - en hs108, la interacción de ese cambio con el umbral absoluto, la regla de y y el respaldo SSR (cajas pequeñas);
  - en pricing050, un cambio de ordenación entre candidatas casi empatadas desde la raíz, sin ningún respaldo.

  Ninguno de los dos se puede atribuir causalmente sin experimentos nuevos (§5).

---

## 1. Recordatorio técnico mínimo (código real)

- **Puntajes** (`src/bisector/ibex_LSmear.cpp`; el binario congelado es el commit `54b3911b6`, y esas líneas son
  idénticas en HEAD):
  - V1: `w_j·|π_row_j + Σ_i λ_i J_ij|`.
  - V2: el mismo con `+ r_j` (`:183`).
  - Por estacionariedad del LP (c_j = π_row_j + r_j + Σ λ_i a_ij, con c_j = 0 para toda x y c_y = 1):
    - V1_x = w·|N_j − r_j|;
    - V2_x = w·|N_j|;
    - N_j = Σ λ_i (J_ij − a_ij) mide cuánto varía la linealización en la caja.
  - Para una x de un problema cuadrático, N_j = O(w), así que V2_x = O(w²). V1_x conserva el término de primer orden
    w·|r_j| cuando la x está en su cota del LP.
- **Umbral y reglas**:
  - Una variable es candidata si `lsmear.mag() > 1e-10` y, para y, si el LP mejora la cota (`:195`).
  - `if (k==1 && lvar==goal_var()) lvar=-1` (`:205`): si y es la única candidata, se descarta.
  - Sin ganador, decide `SmearSumRelative` (`:273`, camino 4). Si el LP no es óptimo o tiene menos de 2 multiplicadores
    distintos de 0 (`:120`), es el camino 3.
- **SSR** (`src/bisector/ibex_SmearFunction.cpp:139-175`): suma de impactos relativos `|J_ij|·w_j / Σ_k |J_ik|·w_k` sobre
  las restricciones potencialmente activas (`:45`). Es invariante a la escala de cada restricción, así que puede elegir
  una variable de anchura minúscula si es la única con impacto en una restricción.
- **Optimizador**:
  - `eps_x = 0` por defecto (`src/optim/ibex_OptimizerConfig.h:145`): una caja se bisecta hasta que ya no es bisecable
    (EPSBOX, `src/optim/ibex_Optimizer.cpp:303-305`).
  - La poda por loup usa `ymax = loup/(1−1e-3)` (`:96-108`).
  - El buffer es `CellBeamSearch` (`src/cell/ibex_CellBeamSearch.cpp:61-83`): inmersión desde la mejor hija y, al
    agotarse, la caja de menor `y.lb` del montículo global.
  - La semilla solo entra por el buscador de UB: puntos aleatorios en `src/loup/ibex_LoupFinderProbing.cpp:30` y
    esquinas aleatorias en `src/numeric/ibex_LinearizerXTaylor.cpp:243`.
- **Caminos del registro e1**: 1 = LP, 3 = SSR con LP no óptimo o k<2, 4 = SSR con LP óptimo sin ganador.
- **act_case** (registro .v2n, cálculo pasivo de V2 en cada decisión): 0 = V2 tiene ganador, 1 = ninguna variable
  supera 1e-10, 2 = solo y la supera.

---

## 2. hs108

### 2.1 Validez de los registros

- **[H]** Las 6 corridas con registro tienen exactamente las celdas de las cronometradas: 41 408 / 40 234 / 34 502 (V1) y
  53 340 / 39 266 / 46 648 (V2). Con `t1_runs.identical_tree = True`, **los registros describen los árboles completos**
  que F5-2 midió.
- **[H]** Las semillas sí dan árboles distintos. La semilla cambia los puntos que prueba el buscador de UB y, con ello,
  el momento del loup y la poda.

### 2.2 Las tres semillas (`results/f60/hs108/t1_runs.csv`)

| | V1 s2 | V2 s2 | V1 s3 | V2 s3 | V1 s4 | V2 s4 |
|---|---|---|---|---|---|---|
| bisecciones | 20 704 | 26 670 | 20 117 | 19 633 | 17 251 | 23 324 |
| R (celdas V2/V1, F5-2) | | **1,288** | | 0,976 | | **1,352** |
| cuota SSR | 0,053 | **0,258** | 0,036 | 0,055 | 0,018 | **0,213** |
| bisecciones LP | 19 603 | 19 783 | 19 388 | 18 547 | 16 940 | 18 364 |
| bisecciones SSR | 1 101 | 6 887 | 729 | 1 086 | 311 | 4 960 |
| SSR forzadas (1 variable bisecable) | 11 | **3 062** | 34 | 60 | 0 | **2 159** |
| bisecciones con max_diam_x < 1e-12 | 123 | **3 952** | 104 | 301 | 0 | **2 808** |
| bisecciones de una variable de anchura subnormal | 0 | **153** | 0 | 0 | 0 | **103** |
| profundidad mediana LP / SSR | 31 / 87 | 31 / **220** | 31 / 87 | 31 / 124 | 31 / 71 | 31 / **212** |
| profundidad máxima | 228 | **1 272** | 257 | 291 | 132 | **1 245** |
| hijas EPSBOX | 9 | 40 | 6 | 13 | 0 | 34 |
| primera fila con loup < −0,865 | 3 636 | **8 924** | 3 144 | 2 478 | 1 536 | **6 463** |

- **[H]** La cuota de SSR de F5-2 (alarma F, 0,04 → 0,18) es la media de 0,258, 0,055 y 0,213. **No es homogénea**: en
  s3, la semilla en que V2 gana, la subida es mínima.
- **[H]** Las dos semillas con R > 1 (s2 y s4) son las de mayor cuota de SSR, y la de R < 1 (s3), la de menor. El orden
  entre s2 y s4 no coincide (R: s4 > s2; SSR: s2 > s4). Es un dato descriptivo con n = 3, no una correlación
  estimable.

### 2.3 ¿De dónde sale el exceso? (`t2_excess.csv`; árboles divergidos)

| semilla | exceso V2−V1 | en bisecciones LP | en bisecciones SSR | en cajas con max_diam_x < 1e-3 |
|---|---|---|---|---|
| s2 | +5 966 | +180 | **+5 786** | +5 382 (90 %) |
| s3 | −484 | −841 | +357 | −325 |
| s4 | +6 073 | +1 424 | **+4 649** | +4 361 (72 %) |

- **[H]** En las dos semillas desfavorables, el exceso está en decisiones SSR y en cajas pequeñas. La mayor parte cae en
  cajas sub-precisión: +3 829 y +2 808 con max_diam_x < 1e-12.
- **[L]** Es una descomposición contable entre árboles distintos. No dice cuántas bisecciones habría hecho V2 con otra
  regla en esas cajas.

### 2.4 ¿Por qué V2 no selecciona una variable?

#### a) Escala de los puntajes (`t4_scaling.csv`, figura 2)

![Puntajes de las x frente a su anchura](../results/f60/hs108/f2_x_scores_vs_width.svg)

- **[H]** Medido sobre las filas `.var` muestreadas:
  - En V2, el puntaje de las x escala como w²: pendiente 2,00-2,03 entre 1e-8 y 1e-3, con log10(V2/w²) mediana ≈ −0,2,
    es decir V2 ≈ 0,6·w².
  - Corta 1e-10 hacia **w ≈ 1,3e-5**, como predice la fórmula del §1.
  - El percentil 90 de V2/w es ≤ 2e-4 entre 1e-8 y 1e-3, y ≤ 1,3e-7 bajo 1e-8: **ninguna x de V2 tiene término de
    primer orden**.
- **[H]** En V1, la mediana también es ≈ w². Pero el **10 % superior** conserva un término de primer orden: el percentil
  90 de V1/w va de 0,1 a 0,4 en cajas pequeñas. Son las x con r_j ≠ 0 (x en su cota en el LP), solo el **3,8-6,5 %** de
  las x.
- **[H]** Bajo w = 1e-8, el 99-100 % de los puntajes x de V2 están por debajo de 1e-10, frente al 85-91 % en V1.

#### b) Qué hace el filtro en cada banda de anchura (`t3_bands.csv`, figura 1)

![Decisiones LP según la anchura de la caja](../results/f60/hs108/f1_lp_share_by_width.svg)

- **[H]** V2 decide por LP el 93-100 % en cajas ≥ 1e-3 (el resto es camino 3), el **19-30 %** entre 1e-6 y 1e-3, y el
  **0 %** por debajo de 1e-6 (0 decisiones LP bajo 1e-5 en las 3 semillas, `t5_dives.csv`).
- **[H]** V1 decide por LP el 43-70 % entre 1e-6 y 1e-3, el 44-67 % entre 1e-9 y 1e-6 y el 0,6-3 % entre 1e-12 y 1e-9.
- **[H]** Las decisiones sin ganador de V2 (camino 4, con al menos 2 variables bisecables) se reparten así
  (`t10_goal_rule.csv`):

  | semilla | decisiones | act 1 (nada > 1e-10) | act 2 (solo y) |
  |---|---|---|---|
  | s2 | 3 455 | 1 942 | 1 513 |
  | s3 | 900 | 383 | 517 |
  | s4 | 2 499 | 1 504 | 995 |

  Entre 1e-9 y 1e-3 el caso 2 es el más frecuente: 53-99 % de las decisiones de la banda, según banda y semilla.

#### c) El papel de la regla de y (`t10_goal_rule.csv`; misma caja)

- **[H]** En las cajas en que V2 cae a SSR, V1 **sí** elegiría:
  - s2: 1 531 de 3 455 decisiones; **950** de ellas, y;
  - s3: 443 de 900; **317**, y;
  - s4: 1 373 de 2 499; **621**, y.
- **[H]** En el 100 % de esas elecciones de y, V2 está en el caso 2 y **V1 tiene exactamente k = 2** (mediana y mínimo 2).
  - En V1, una sola x con término de presión de cota supera 1e-10. No gana, pero mantiene k = 2, así que y es
    admisible y gana.
  - En V2 esa x baja de 1e-10, k pasa a 1, y la regla `k==1 && y` descarta y.
- **[H]** En sus propias decisiones LP bajo 1e-5, V1 elige y en el 44-52 % (175/370, 211/483, 82/159).
- **[H]** SSR elige y en solo 182, 13 y 83 de esas decisiones (5,3 %, 1,4 % y 3,3 %).
- **[C]** El umbral absoluto, la regla de y y la eliminación de r_j **interactúan**. Que V1 pueda bisecar y en cajas
  pequeñas depende de que alguna x supere 1e-10 *por su término de cota*, y V2 elimina justo ese término. No es un
  efecto de la calidad de la ordenación de V2: en esas cajas V2 no llega a ordenar.

### 2.5 ¿Contribuciones relevantes o residuos numéricos? (`t3_bands.csv`)

- **[H]** En las decisiones de V2, el cociente máximo V2_j/ε_j entre las x tiene estas medianas por banda:
  - 1e-6..1e-3: 9e8-2e9;
  - 1e-9..1e-6: 2e6-2e7;
  - 1e-12..1e-9: 4e3-4e4.

  En esas bandas, al menos una x está sobre ε en el 92-100 % de las decisiones. ε_j es el piso de V2-N,
  `(2m+R+10)·u·w_j·S_j`.
- **[H]** Bajo 1e-12, la mediana del cociente en V2 es 0,008-1,9 y solo el 10-53 % de las decisiones tiene alguna x
  sobre ε (10 % en s2 y s4, que son 3 952 y 2 808 bisecciones; 53 % en s3, con 301).
- **Lectura**:
  - Entre 1e-12 y 1e-3 los puntajes de V2 son **pequeños por escala** (segundo orden en w), no residuos de
    redondeo: superan el ruido estimado en muchos órdenes de magnitud.
  - Bajo 1e-12 sí están al nivel del ruido.
- **[L]** ε_j **no es una cota rigurosa** del error de SoPlex: es una estimación. La alarma N de F4-2 mostró que falla en
  problemas mal escalados (prolog, water-abs). hs108 está bien escalado (variables O(1)), y los factores observados
  (≥ 1e3) dejan mucho margen. Aun así, la frase "no son ruido" vale relativa a esa estimación, no como demostración.
- **[H]** Matemáticamente, N_j es la variación de la linealización en la caja ponderada por las duales. Es un término de
  segundo orden **legítimo**, que tiende a 0 con la caja. El umbral absoluto 1e-10 lo trata como si fuera ruido.

### 2.6 Qué ocurre después del respaldo: inmersiones hasta cajas sub-precisión (`t5_dives.csv`, `t6_chains.csv`)

- **Inmersión**: una secuencia de bisecciones en que cada caja es hija de la anterior (beam search). Corte 1e-5, con
  sensibilidad a 1e-4 y 1e-6 casi idéntica:

| | V1 s2 | V2 s2 | V1 s3 | V2 s3 | V1 s4 | V2 s4 |
|---|---|---|---|---|---|---|
| inmersiones que bajan de 1e-5 | 20 | 21 | 18 | 6 | 9 | 14 |
| de ellas, llegan a < 1e-12 | 4 (0,20) | **18 (0,86)** | 2 (0,11) | **5 (0,83)** | 0 (0,00) | **13 (0,93)** |
| bisecciones bajo 1e-5 (LP) | 1 356 (370) | **6 648 (0)** | 1 136 (483) | 993 (0) | 414 (159) | **4 793 (0)** |
| mediana por inmersión | 46 | **184** | 49 | **167** | 50 | **203** |
| terminan con ambas hijas CTC_EMPTY | 17 | 5 | 16 | 1 | 9 | 1 |
| terminan con ambas hijas EPSBOX | 3 | **16** | 2 | **5** | 0 | **13** |
| loup encontrado dentro | 0 | 0 | 0 | 0 | 0 | 0 |

- **[H]** V2 **no** llega más veces a cajas pequeñas: 21/6/14 inmersiones frente a 20/18/9. Pero, una vez allí, no
  vuelve a decidir por LP, baja casi siempre hasta la resolución de coma flotante y termina como EPSBOX, con 3-4 veces
  más bisecciones por inmersión.
- **[H]** En V1, la mayoría de esas inmersiones terminan con las dos hijas vaciadas por la contracción tras ~50
  bisecciones. Es decir, la región resulta infactible y se demuestra.
- **[H] Cadenas sub-precisión** (bisecciones seguidas de una variable de anchura < 1e-12 en una misma inmersión):
  - V2 s2: 101 cadenas, 4 456 bisecciones, máxima de **1 122**; 3 llegan a anchuras subnormales.
  - V2 s4: 111 cadenas, 3 165 bisecciones, máxima de 1 100.
  - V1: 13-215 bisecciones en total, máxima de 91.

  Ejemplo (V2 s2, fila 8 605 en adelante): se bisecta x4 con anchura 1e-321 → 1e-323 mientras max_diam_x = 1,1e-16.
  Cerca de 0 los doubles son densos (subnormales), así que una variable que contiene 0 admite ~1 000 bisecciones.
- **[H]** En el 80 % de las decisiones de V2 con max_diam_x < 1e-12 (s2 y s4) hay **una sola variable bisecable**. Ahí la
  elección está forzada y ninguna regla de selección cambiaría nada. Son 3 015 decisiones en s2 y 2 158 en s4.
- **[C]** El costo de V2 en hs108 no está tanto en *elegir mal* una vez en la caja sub-precisión (está forzada), sino en
  **llegar** a ella. Bajo 1e-5, las elecciones SSR de V2 no producen la demostración de vaciedad que las elecciones LP
  de V1 (a menudo y) producen. Es compatible, pero son árboles divergidos.
- **[L]** No hay contrafactual: no sabemos qué habría pasado en esas mismas inmersiones con la elección de V1.

### 2.7 Relación con el loup (`t8_loup.csv`, figura 3)

![SSR acumulado y llegada del loup](../results/f60/hs108/f3_cumulative_ssr.svg)

- **[H]** En cada corrida, el 98-100 % de las bisecciones SSR se hacen antes de la primera fila con loup < −0,865. El
  86-99 % están en cajas que el loup final poda (`y_lb > ymax` final, `t1_runs`): 93-99 % en V2 y 86-93 % en V1.
- **[H]** Antes de ese loup, V2 hizo 6 877 SSR y 2 047 LP en s2, y 4 951 SSR y 1 512 LP en s4. V1 hizo 1 083/2 553 y
  308/1 228.
  - Medido en bisecciones LP, V2 no tardó sistemáticamente más en encontrar el loup: 2 047, 1 405 y 1 512 frente a
    2 553, 2 425 y 1 228. Tardó menos en s2 y s3 y algo más en s4.
  - Medido en bisecciones totales, sí: 8 924 frente a 3 636 y 6 463 frente a 1 536.
- **[C]** El retraso del loup en s2 y s4 coincide con las inmersiones SSR de V2, y el loup tardío deja sin podar más cajas.
  Es compatible con un **bucle**: más inmersiones profundas, loup más tardío, más cajas no podadas. En s3 el loup llegó
  pronto (2 478) y el costo fue pequeño.
- **[N]** La causa del orden temporal no está verificada. Las inmersiones pueden *retrasar* el loup porque ocupan la
  búsqueda. Pero el momento del loup también depende de la semilla, a través del buscador de UB (§1). Con 3 semillas no
  se pueden separar.

### 2.8 Relación con bearing y launch (`t9_compare.csv`; registros existentes de F4-1 y F4-2, árboles completos)

| | hs108 V2 | bearing V2 | launch V2 |
|---|---|---|---|
| cuota SSR (V1 → V2) | 0,02-0,05 → 0,05-0,26 | 0,35 → 0,80-0,81 | 0,01-0,05 → 0,21-0,44 |
| camino 4: caso dominante | 1 en s2 y s4 (77-79 %), 2 en s3 (54 %) | **2, solo y** (91-94 %) | **1** (100 %) |
| camino 4 en cajas ≥ 1e-3 | 0-1 % | 19-32 % | **100 %** |
| camino 4 en cajas < 1e-6 | **89-91 %** | 0,4-0,5 % | 0 % |
| mediana del máximo V2/ε (camino 4) | 0,2-1,1e6 (dominada por cajas sub-precisión) | 2e7-4e7 | 8e7-2e8 |
| V1 elegiría en la misma caja | 24-46 % | 96 % | 94-98 % |
| bisecciones sub-precisión | 301-3 952 | 0 | 0 |
| pendiente log-log de V2_x frente a w | 1,9-2,1 | 1,3-1,4 | 0,2-0,4 |

- **[H]** La **causa próxima es la misma** en las tres: puntajes x de V2 por debajo del umbral absoluto, pero muy por
  encima del ruido estimado, y luego el respaldo a SSR.
- **[H]** El **disparador es distinto**:
  - En launch y bearing, el respaldo ocurre en cajas **grandes**, por la escala de las variables (|x| de 100 a 9 000 en
    launch y hasta ~600 en bearing) y su heterogeneidad. La pendiente no es 2.
  - En hs108, con variables O(1), ocurre solo en cajas **pequeñas**, por el decaimiento w².
- **[H]** El **costo es distinto**:
  - en bearing, el costo era encontrar un factible (F4-1, README de F4 §0.3);
  - en hs108, son las inmersiones hasta cajas sub-precisión, que no existen en bearing ni en launch.
- **[C]** "Modo de fallo de escala" (F5-2 §5) describe bien la causa próxima de hs108. Pero el mecanismo de costo es
  propio de hs108: depende de `eps_x = 0`, de la estructura de su conjunto de soluciones y de SSR en cajas puntuales.

### 2.9 ¿Es relevante la motivación original de V2-N? (sin suponer que su implementación lo resuelve)

- **[H]** La motivación de V2-N se cumple en hs108: los puntajes descartados por el umbral están sobre el ruido estimado
  (§2.5). En la misma caja (`t7_samebox.csv`, decisiones no forzadas del camino 4 de V2):
  - V2-N tendría ganador en el 87-91 %;
  - donde V1 y V2-N eligen, **coinciden en el 64-72 %** (1 043/1 519, 317/440, 876/1 369);
  - SSR coincide con V1 en solo el 2-7 %.
- **[H]** Como en bearing (F4 §0.3), en el caso 2 V2-N elegiría **y en el 100 %**: el puntaje de y es O(w) y el de las x,
  O(w²). Es lo que V1 hace en esas cajas, pero por otra vía (su k = 2).
- **[H]** V2-N no cambiaría nada en las decisiones **forzadas** (una sola variable bisecable): 3 015 y 2 158 en s2 y s4.
  Esas cajas solo se evitan no llegando a ellas.
- **[L] Precedentes que impiden suponer que V2-N lo resolvería**:
  - en bearing, V2-N bajó la regresión de 3,0× a 1,38×, pero no la eliminó;
  - en launch empeoró a V2 y a V1 (R = 1,220), con variables que deja de bisecar (alarma V);
  - su umbral ε falla en problemas mal escalados (alarma N; README de F4).
- **[C]** Lo que sí sugieren los datos: el problema de hs108 es la **dependencia de escala** del filtro y de la regla de y.
  No es la falta de "señal": la señal existe y es la de V1 en la mayoría de las cajas en que ambas reglas eligen.

### 2.10 ¿Qué evidencia hay de que el aumento de SSR explica el empeoramiento?

| Tipo | Contenido |
|---|---|
| **Hechos** | El exceso de V2 es SSR (97 % en s2, 77 % en s4) y está en cajas pequeñas. En s3, la semilla sin regresión, el aumento de SSR es mínimo. Bajo 1e-5, V2 nunca decide por LP. Sus inmersiones llegan a sub-precisión con P = 0,83-0,93 (V1: 0-0,20) y terminan en EPSBOX. El exceso se concentra antes del loup < −0,865. Los registros son los árboles completos medidos. |
| **Compatible** | Que las elecciones SSR de V2, al no producir vaciedad por contracción, alarguen las inmersiones y retrasen el loup, con un bucle loup-tardío → más cajas no podadas. |
| **No verificado** | (i) Que la elección de V1 o de V2-N en esas mismas cajas habría evitado el costo. (ii) Cuánto del retraso del loup se debe a las inmersiones y cuánto a la semilla. (iii) Si el mecanismo se repite en otras instancias con conjuntos de soluciones similares. |
| **Limitaciones** | 3 semillas. Árboles divergidos para todo lo que no es "misma caja". Las variables `.var` y `.v2nvar` están muestreadas (dec < 100 o dec % 10 = 0). La anchura 1e-5 es un corte descriptivo, justificado por el ajuste w² y con sensibilidad incluida. |

**Respuesta**: hay evidencia **fuerte y descriptiva** de que el exceso *consiste* en bisecciones SSR en cajas pequeñas,
y de que el respaldo lo **dispara** el filtro absoluto. Ninguna evidencia causal muestra que *otra* elección en las
mismas cajas lo habría evitado.

---

## 3. pricing050

### 3.1 Validez de los registros y una limitación central (`t1_runs.csv`)

| | V1 s2 / s3 / s4 | V2 s2 / s3 / s4 |
|---|---|---|
| bisecciones con registro (300 s, 4 corridas en paralelo) | 4 610 / 4 511 / 4 571 | 4 692 / 5 305 / 4 408 |
| bisecciones cronometradas (300 s, secuencial) | 7 601 / 7 638 / 7 610 | 7 628 / 7 815 / 7 427 |
| uplo con registro / cronometrado | 130 / 129,5 / 130 → 140,5 / 140,9 / 140,5 | 70 / 75 / 70 → 84,1 / 85,0 / 81,5 |
| loup con registro / cronometrado | inf → **3034,217** (las 3) | inf → inf |

- **[H] Las 3 semillas dan el mismo árbol** en cada brazo: las filas comunes son idénticas (nodo, variable, profundidad,
  y_lb y uplo). Las diferencias de longitud son solo de tiempo.
  - Explicación del código: la semilla solo actúa en el buscador de UB (§1), y en la parte registrada nunca tuvo éxito.
  - **Para F5-2, pricing050 es una sola observación por brazo, repetida 3 veces.**
- **[L] Las corridas con registro no contienen el hallazgo del punto factible de V1.** Fueron más lentas (en paralelo) y
  pararon en la bisección 4 610 como mucho. El árbol registrado es un prefijo del cronometrado: mismo binario, mismo árbol
  determinista, y el registro pasivo no cambia el árbol (control de celdas cronometradas frente a celdas con registro de
  F5-2: 153/153). V1 encontró su loup en algún momento **entre las bisecciones 4 611 y 7 601**, y no sabemos dónde ni en
  qué caja.

### 3.2 Evolución de la LB y la UB (`t2_lb.csv`, figura; árboles divergidos)

![uplo a lo largo de la búsqueda](../results/f60/pricing050/f1_uplo.svg)

| bisección | 100 | 250 | 500 | 1 000 | 2 000 | 4 000 | 4 400 |
|---|---|---|---|---|---|---|---|
| uplo V1 | 35 | 60 | 80 | 95 | 110 | 125 | 127,8 |
| uplo V2 | 5 | 25 | 30 | 40 | 55 | 70 | 70 |

- **[H]** La brecha se abre desde las primeras 100 bisecciones y crece. V1 llega a 50 en la fila 132 y a 70 en la 348;
  V2 llega a 50 en la 1 215 y a 70 en la 3 975.
- **[H]** UB: ninguna de las 6 corridas con registro tiene loup. Las cronometradas de V1 sí (3034,217). V2 no encuentra
  ninguno en 7 427-7 815 bisecciones.
- **[H]** La brecha final sigue siendo enorme en ambos casos: uplo 140 frente a loup 3034. Ninguno de los dos está cerca
  de resolver.

### 3.3 Primera diferencia en las decisiones (`t3_divergence.csv`; misma caja)

- **[H]** Las bisecciones 0-4 son idénticas. En la **bisección 5** (nodo 9, profundidad 5, la misma caja: y_lb = 0 y todas
  las x aún en [0, 10]):

| | elige | 5 mejores puntajes |
|---|---|---|
| V1 | x5 | x5 744,8, x7 707,4, y 692,5, x3 684,1, x32 681,4 |
| V2 | x3 | x3 753,8, x5 748,3, x38 717,1, y 692,5, x7 686,6 |

- **[H]** Las diferencias son pequeñas (≈ 1 %) y las produce el término r_j. Desde aquí, todas las comparaciones entre
  árboles son entre árboles divergidos.

### 3.4 LP, SSR y búsqueda de puntos factibles (`t6_paths.csv`)

- **[H]** El 100 % de las decisiones son LP (camino 1) y el LP es óptimo en el 100 %. Hay 51 candidatas en cada decisión
  (todas las variables, mínimo y máximo 51), con una mediana de 3 multiplicadores. **0 bisecciones SSR**.
- **[H]** El buscador de UB se ejecuta en cada hija que sobrevive a la contracción: 7 124-8 564 veces por corrida, con
  **0 éxitos** en la parte registrada de ambos brazos.
- **[H]** Profundidad mediana 31 (V1) frente a 28 (V2), máxima 40 frente a 37. Las hijas vaciadas por contracción son del
  mismo orden (1 692-2 046 por corrida).

### 3.5 Decisiones en la misma caja (`t4_samebox.csv`, `t5_composition.csv`, figura)

![Desacuerdo por profundidad](../results/f60/pricing050/f2_disagreement_by_depth.svg)

- **[H]** V1 y V2 eligen distinto en el **77 %** de las cajas del árbol de V1 y en el **67 %** de las del árbol de V2.
  Son las mismas cifras de `results/f52/analysis/mechanism.csv` (3 563/4 610 y 3 129/4 692).
- **[H]** Los desacuerdos son **casi empates** (decisiones muestreadas):
  - En el árbol de V1, la variable de V2 ocupa la posición mediana 5 según el puntaje de V1 y recibe el 94 % de su máximo.
  - En el árbol de V2, la de V1 ocupa la posición 3 según V2, con el 96 %.
- **[H] Patrón sistemático**:
  - En los desacuerdos del árbol de V1, la ganadora de V1 está en su **cota inferior** del LP en el 73 % de los casos. La
    de V2 está en la **superior** en el 99,5 %.
  - En el árbol de V2, la ganadora de V1 está en la inferior en el 99,7 %.
  - Casi todas las ganadoras tienen r_j ≠ 0 (99-100 %), y su anchura mediana es 10: son variables aún sin bisecar.
- **[C]** La ordenación cambia por el término w·|r_j| (mediana 35-99), que es pequeño frente a w·|N_j| (320-440) pero
  decisivo entre candidatas casi empatadas. V1 favorece las variables en cota inferior con r_j > 0. En pricing050, eso
  son ítems cuyo aumento encarece el objetivo del LP.
- **Contraste**: F5-2 (H-m1) encontró que V2 gana donde el desacuerdo es mayor. pricing050 es un contraejemplo: el
  desacuerdo es alto y V2 pierde. No figura en H-m1, porque su R no está definido (TIME_OUT en ambos brazos).

### 3.6 Lo que dicen los árboles divergidos (`t8_local.csv`)

- **[H]** En las primeras 4 610 bisecciones, la tasa de bisecciones con mejora local de la LB es igual (0,40 frente a
  0,39). La mejora media es incluso mayor en V2 (11,9 frente a 9,0), y el vaciado de hijas también es igual (26-27 %).
- **[H]** En las primeras 500 bisecciones, V2 vacía *más* hijas por contracción que V1 (184 frente a 105). Pero las cajas
  que bisecta tienen y_lb mediana 30, frente a 65 en V1, y su LB global apenas sube.
- **[C]** La diferencia no se ve en estadísticas locales por bisección. Está en **qué cajas** procesa cada árbol y en
  cómo sube el mínimo global.
- **[N] Hipótesis**: bisecar variables con presión de cota (r_j > 0 en cota inferior) sube la cota del LP en una de las
  hijas, porque el LP pierde su solución en ese lado. Eso haría subir la LB global más rápido en pricing050.
- **[L]** Esa hipótesis **va contra el resultado medio de F5-1**: en 18 instancias, la elección de V1 empeoró la mejora
  inmediata de la LB (θ = −0,114) y quedó equivalente a las 16 bisecciones. Si se cumple en pricing050, sería propia de
  esta instancia. No se puede verificar con estos registros.

### 3.7 Factibilidad: la falta de punto no implica infactibilidad (`t7_point.csv`)

- **[H]** El punto p que devolvió V1 (el mismo en las 3 semillas) cumple, evaluado en coma flotante, f(p) = 3034,217
  (= loup) y g(p) = −295,4, −188,0, −261,6, −49,0, −56,9.
  - Es factible **con holgura** en las 5 restricciones.
  - La evaluación es en coma flotante, no rigurosa. IbexOpt lo aceptó como loup con su propia verificación.
- **[H]** 44 de sus 50 coordenadas valen 0, 5 o 10, es decir cotas o puntos medios de [0, 10] y de sus mitades. Las otras
  6 tienen valores intermedios.
- **[C]** Eso es compatible con un punto de esquina del buscador LP (XTaylor) en una caja con muchas variables
  bisecadas a lo sumo una vez. No está verificado: no hay registro interno del buscador de UB.
- **[H]** p está dentro de 96 de las 551 cajas muestreadas de V1 y de **32 de las 560 de V2**, incluida la **última caja
  muestreada de V2** (bisección 4 690, profundidad ≤ 31).
  - V2 sí explora regiones que contienen un punto factible interior.
  - Pero su buscador de UB no produjo un punto factible allí. El buscador prueba puntos concretos (aleatorios, punto
    medio, esquinas LP), no p.
- **Conclusión**: pricing050 es factible. Que V2 no encuentre un punto en 300 s es un **fallo de la búsqueda de UB en
  sus cajas**, no evidencia de infactibilidad.

### 3.8 ¿Es un problema de escala como hs108?

- **[H] No.**
  - No hay respaldo SSR, ni umbral activo (51 candidatas siempre), ni cajas pequeñas: profundidad máxima 37-40, y las
    variables bisecadas suelen tener anchura 10.
  - El mecanismo es un **cambio de ordenación** entre candidatas casi empatadas, desde la raíz.

### 3.9 Resumen por tipo de evidencia

| Tipo | Contenido |
|---|---|
| **Hechos** | Un solo árbol por brazo (las semillas no importan). Todo es LP. Divergencia en la bisección 5. Desacuerdo de 67-77 % en la misma caja, con casi empates, y el sesgo de cota inferior y superior. LB de V1 unas 10 veces más rápida. El buscador de UB se ejecuta y falla en ambos brazos en la parte registrada. p es factible con holgura y está dentro de cajas de V2. |
| **Compatible** | Que la presión de cota guíe hacia bisecciones que suben la LB en esta instancia. Que el punto de V1 provenga de una esquina LP en una caja poco bisecada. |
| **No verificado** | Por qué V1 encuentra el punto y V2 no. Qué parte de la diferencia de LB se debe a la ordenación y qué parte a la dinámica del montículo. Si el patrón se generaliza. |
| **Limitaciones** | El hallazgo del factible no está en los registros. Una sola observación efectiva. Árboles divergidos para todo lo que no es "misma caja". `.var` muestreado. F5-1 no mide el canal de la UB (UB congelada). |

---

## 4. Interpretación conjunta

| | hs108 | pricing050 |
|---|---|---|
| Dónde actúa | cajas pequeñas (< 1e-5) | desde la raíz |
| Rol del umbral 1e-10 y de la regla de y | central | ninguno |
| Respaldo SSR | sí (0,04 → 0,18) | no (0 %) |
| Qué elimina r_j | los únicos términos de primer orden que mantenían k ≥ 2 | el desempate entre candidatas casi iguales |
| Costo | inmersiones hasta cajas sub-precisión y loup más tardío | LB más lenta y sin UB en 300 s |
| Efecto de la semilla | sí (momento del loup) | no (un solo árbol) |

- **[C] ¿Causa común?** Comparten la **raíz**: V2 descarta r_j. Pero los **mecanismos son distintos**, y la corrección de
  uno no tendría por qué corregir el otro:
  - Un criterio de candidatura independiente de la escala no toca pricing050.
  - Restaurar r_j en la ordenación tocaría las dos, pero F5-2 mostró que, en promedio, quitarlo ayuda. H-m1 = −0,827: V2
    gana donde más discrepa.
- **[C]** La lectura más coherente es que r_j no es "ruido" ni "señal" en general. Es información que **a veces** guía
  hacia mejores bisecciones (pricing050) y que, en las cajas pequeñas de hs108, sirve sobre todo como **soporte
  estructural** del filtro (k ≥ 2), no por su valor.
- **[L]** Son dos instancias. Ninguna conclusión sobre la población: F5-2 sigue siendo la referencia.

---

## 5. Experimentos adicionales que harían falta (propuestos, **no ejecutados**)

Ninguno cambia V1, V2 ni V2-N. Todos necesitarían autorización y, si se hacen, un prerregistro.

1. **pricing050: una corrida secuencial con registro de cada brazo, con una sola semilla** (el árbol no depende de la
   semilla), con un límite de celdas por encima de las cronometradas (p. ej. 16 000 celdas, unas 8 000 bisecciones).
   - Capturaría la caja, la profundidad y la bisección en que V1 encuentra su factible, y el estado de V2 en el mismo
     punto.
   - Es el único modo de responder "cuándo y dónde V1 encuentra el punto".
2. **pricing050: registro pasivo del buscador de UB**: qué sub-buscador (InHC4, XTaylor) se intenta y falla, y en qué
   punto. Requiere código de registro nuevo, solo pasivo, con la misma verificación de identidad que en F2/F5-1.
3. **Sondas en la misma caja con el protocolo de F5-1** (`f51_run.cpp`) en las cajas de desacuerdo de pricing050:
   mejora de LB d y d_16 para la elección de V1 frente a la de V2.
   - Contrastaría la hipótesis [N] del §3.6 con la medida de F5-1.
   - Ojo: F5-1 congela la UB, así que no mide el canal de factibilidad.
4. **hs108: sondas contrafactuales en las cajas del camino 4 de V2** (no forzadas, max_diam_x entre 1e-12 y 1e-3):
   - Desde la misma caja, explorar el subárbol con la elección de SSR, la de V1 y la de V2-N, con el loup fijado (p. ej.
     el final).
   - Medir el tamaño del subárbol hasta su poda o vaciado.
   - Es la prueba directa de "SSR causa el costo".
5. **hs108: sensibilidad a `eps_x`**: repetir V1 y V2 con una anchura mínima de bisección (p. ej. 1e-12) para medir qué
   parte del exceso son las cadenas sub-precisión.
   - Cambia la configuración del optimizador en ambos brazos: es un diagnóstico, no una variante.
6. **hs108: más semillas** (p. ej. 10, solo V1 y V2 con registro) para estimar la variabilidad del momento del loup y su
   relación con las inmersiones SSR.
   - No amplía la población de problemas, pero es un experimento nuevo.

---

## 6. Líneas de investigación futuras (justificadas por la evidencia, **no implementadas**)

1. **Criterio de candidatura independiente de la escala.**
   - Evidencia: en hs108, bearing y launch, los puntajes x de V2 están muy por encima del ruido estimado (factores
     1e3-1e9) y aun así por debajo de 1e-10 (§2.5, §2.8). El umbral absoluto mezcla escala con ruido.
   - Advertencia: V2-N fue un intento en esta dirección, con las alarmas V y N y una mejora solo parcial en bearing.
2. **Revisar la regla `k==1 && lvar==goal`.**
   - Evidencia: en hs108, que y sea admisible depende de que *otra* variable supere 1e-10 (§2.4c). La regla acopla la
     decisión sobre y con el umbral de las x.
   - Una decisión sobre y basada en sus propios méritos eliminaría ese acoplamiento, para V1 y para V2.
3. **Respaldo consciente de la anchura y del objetivo.**
   - Evidencia: SSR casi nunca biseca y (5 %), y en cajas puntuales biseca variables de anchura subnormal (153 y 103
     bisecciones en V2 s2 y s4).
   - Cualquier respaldo debería evitar bisecar anchuras por debajo de la resolución útil. Con `eps_x = 0`, nada lo
     impide.
4. **Estudiar cuándo r_j es informativo.**
   - Evidencia: pricing050 (desempates decisivos y LB más rápida con V1) frente a la media de F5-1 y H-m1 (quitar r_j
     ayuda).
   - Con los registros de F5-2 que ya existen se podría caracterizar, de forma descriptiva y sin corridas, qué rasgos de
     las instancias (cotas activas del LP, linealidad del objetivo, número de candidatas casi empatadas) acompañan los
     dos comportamientos.
   - Cualquier regla derivada tendría que validarse en instancias nuevas, para no ajustarla a las de evaluación.
5. **Separar la búsqueda de UB del efecto de la bisección.**
   - Evidencia: en pricing050 la diferencia decisiva es de UB (factible frente a ninguno), y ninguna de las métricas de
     selección actuales (ni la sonda de F5-1) observa ese canal.

---

## 7. Archivos

| Archivo | Contenido |
|---|---|
| `f60/f60_lib.py` | Lectura de registros, inmersiones, cadenas, tablas Markdown y gráficos SVG estáticos (sin bibliotecas gráficas) |
| `f60/f60_hs108.py` | Diagnóstico de hs108: genera `results/f60/hs108/t1`-`t10`, figuras f1-f3 y `summary.md` |
| `f60/f60_pricing050.py` | Diagnóstico de pricing050: genera `results/f60/pricing050/t1`-`t8`, figuras f1-f2 y `summary.md` |
| `results/f60/*/inputs_sha256.txt` | SHA-256 de cada registro leído. Los registros están fuera de git (`data/`), en los respaldos verificados de F4 y F5-2 |

Los cortes descriptivos (1e-12 "sub-precisión", 1e-5 "caja pequeña", −0,865 "loup bueno") se eligieron después de ver los
datos. Por eso:
- se informan con sensibilidad (1e-4, 1e-5 y 1e-6 en `t5_dives`);
- no se usan para ninguna decisión ni criterio.

## 8. Preguntas para la revisión conjunta

1. ¿Se autoriza el experimento 1 del §5 (pricing050, una corrida secuencial con registro por brazo)? Es el de menor
   costo y el único que responde "cuándo encuentra V1 el factible".
2. ¿Interesa contrastar la hipótesis de pricing050 con las sondas de F5-1 (§5.3), sabiendo que no miden la UB?
3. Para hs108, ¿se prioriza la sonda contrafactual (§5.4) o la sensibilidad a `eps_x` (§5.5)?
4. ¿Se acepta tratar pricing050 como **una** observación efectiva en cualquier relectura de F5-2, sin cambiar sus
   conclusiones?
