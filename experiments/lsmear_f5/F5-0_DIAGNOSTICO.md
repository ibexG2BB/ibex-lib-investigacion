# F5-0 — Diagnóstico de V1, V2 y V2-N con los datos existentes

**Alcance.** Solo diagnóstico. No se implementó ninguna variante ni se ejecutó IBEX: todo sale de los registros de
F2a, E2, F4-1 y F4-2. El veredicto de F4-2 (**INCONCLUSO**) y sus criterios no se tocan. V0 y V3 no se exploran; V0
aparece solo una vez como referencia algebraica (§6).

**bearing** queda fuera de todos los análisis nuevos, por recomendación del profesor. Sus resultados históricos
(F4-1) siguen intactos donde estaban.

**Dos tipos de comparación**, que se marcan en cada resultado:

- **[MC] misma caja.** V1 y V2 se evalúan sobre el **mismo LP de la misma caja**: el registro dual pasivo calcula los
  dos puntajes en cada decisión, y las sondas de E2 bisecan varias candidatas desde el mismo estado. Aquí la
  diferencia se debe solo al puntaje.
- **[AD] árboles distintos.** Corridas de V1 y de V2 con la misma instancia y semilla. Tras la primera decisión
  distinta, las cajas ya no son las mismas, así que el efecto del puntaje se mezcla con la divergencia del árbol.

**Etiquetas.** **Comprobado**: verificado con álgebra o con los datos, sin interpretación causal añadida.
**Hipótesis**: interpretación compatible con los datos pero no demostrada. **Exploratorio**: correlaciones sobre
pocas instancias, sin corrección por comparaciones múltiples.

**Nota metodológica.** Las instancias de F4-1 y de F4-2 que usa este diagnóstico pasan a ser **datos de desarrollo**
para cualquier variante que se derive de él. Para evaluarla harán falta instancias nuevas.

---

## 1. Qué conserva y qué pierde V2 respecto de V1 (matemática)

### 1.1 El LP y los puntajes (código real)

- **Modo por defecto `LSMEAR_MG`** (`src/bisector/ibex_LSmear.h:47`; `src/optim/ibex_DefaultOptimizerConfig.cpp:183`).
  El LP se construye con el jacobiano evaluado en el punto medio de la caja, inflado en 1e-8
  (`ibex_LSmear.cpp:140-147`). Cada fila usa `a_ij = mid(J2_ij)` (`:54`), que es aproximadamente el gradiente en
  el centro de la caja. Los puntajes, en cambio, usan el jacobiano intervalar `J` sobre toda la caja.
- **Las cotas están dos veces en el LP**:
  - como cotas de columna (`changeBoundsReal`, `lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp:282`);
  - como filas de cota (`changeRangeReal`, `:285`).

  y tiene cotas ±1e10 (`ibex_LSmear.cpp:40`).
- **Duales.** Para cada x_j hay un dual de la fila de cota `π_row_j` y un costo reducido de la columna `r_j`. Su
  suma `μ_j = π_row_j + r_j` es el **multiplicador total de la cota**. El dual de cada restricción `d_i` suma los
  duales de sus filas (`:101-117`).
- **Puntajes** (`:182-192`):
  - V1_j = w_j · mag(π_row_j + Σ_i d_i J_ij)
  - V2_j = w_j · mag(μ_j + Σ_i d_i J_ij)

  con w_j = diam(x_j).
- **Filtro y reglas.**
  - Una variable es candidata si su puntaje es > **1e-10, en absoluto** (`:195`). Para y se exige además
    `LP min > y.lb`.
  - Si la única candidata es y, no hay ganador (`:205`) y se usa SSR (`:269-274`).

### 1.2 Álgebra exacta

La estacionariedad del LP en x_j (con c_j = 0) dice:

    0 = π_row_j + r_j + Σ_i d_i a_ij    ⇒    Σ_i d_i a_ij = −μ_j .

Se define la parte no lineal ponderada por los duales:

    N_j = Σ_i d_i (J_ij − a_ij),    con 0 ∈ N_j porque a_ij ∈ J_ij .

Sustituyendo Σ d J = Σ d a + N = −μ + N:

| | Puntaje de x_j | Orden en w | Puntaje de y |
|---|---|---|---|
| **V1** | w_j · mag(N_j − r_j) | O(w) si r_j ≠ 0; O(w²) si r_j = 0 | w_y |
| **V2** | w_j · mag(N_j) (+ residuo de estacionariedad ρ_j) | O(w²) siempre | w_y |

En y, J_iy = a_iy porque y entra linealmente, y c_y = 1; por eso V1_y = V2_y = w_y.

De aquí salen tres consecuencias:

- |V1_j − V2_j| ≤ w_j |r_j| y V1_j ≥ w_j |r_j|.
- Si N_j es simétrico, V1 = V2 + w|r|. Eso pasa en problemas bilineales o cuadráticos, donde a = mid(J).
- **V2 no usa μ en lugar de π_row: μ se cancela por completo.** V2 no depende del multiplicador de cota en ninguna
  de sus dos copias.

**Qué conserva V2.** La variación del jacobiano en la caja, ponderada por los duales de las restricciones. Es un
término de **segundo orden**: para f de clase C², J − a = O(H·w), así que V2_x = O(w²). Es lo que la linealización
no captura en x_j, medido con los pesos del LP.

**Qué pierde V2.** El término de **primer orden** w_j |r_j|: la presión de cota. Pero V1 la cuenta **solo cuando
SoPlex pone el multiplicador en la copia de columna** (r_j ≠ 0). Si cae en la fila de cota (π_row_j), V1 tampoco la
ve. Ese reparto es arbitrario (duales degenerados), así que la información que V2 pierde es "la presión de cota
cuando SoPlex la pone en la columna".

**Qué cambia de escala.** Las x de V2 son siempre O(w²), mientras que y es O(w) en ambos puntajes y el filtro de
`:195` es absoluto. En cajas pequeñas, V2 puede caer bajo 1e-10 aunque V1 no lo haga (§4.4).

**Interpretación de la presión de cota (hipótesis).** La función valor de un LP es convexa en sus cotas. Si se
sube la cota activa de x_j en w_j/2, como ocurre en la hija que no contiene x*_j (la hija **lejana**), el óptimo
del **mismo** LP sube al menos |μ_j|·w_j/2. En la hija **cercana**, a primer orden, no sube nada. Dos matices:

- El LP de LSmear es una linealización en el punto medio, no una relajación.
- La cota inferior real de cada hija la dan los contractores.

Que esa predicción se cumpla en las hijas reales se prueba en §4.1.

### 1.3 Verificación con los registros [MC] — **Comprobado**

Fuente: `results/f50/samebox_summary.txt` (decisiones muestreadas `.var`, x elegibles distintas de y).

| Identidad | Resultado |
|---|---|
| V2 = w·mag(N) | 99,981 % de 5 936 047 filas. Las excepciones están solo en **prolog**: residuo de estacionariedad de SoPlex, el mismo origen que la alarma N de F4-2 |
| V1 = w·mag(N − r) | 99,981 % |
| V1 < w\|r\| | 0 filas |
| V1_y = V2_y | 403 147 de 403 147 filas |
| V1 = V2 + w\|r\| entre las filas con r ≠ 0 | 99,59 % |
| N simétrico | 51,97 % de las filas x |
| V1 < V2 | 5386 filas, 3637 de ellas en ex7_2_3. Posible porque N es asimétrico: la fila se linealiza en el punto medio (MG), no en el centro de J |

---

## 2. Diferencias entre las decisiones de V1 y V2

### 2.1 Frecuencia y tipo [MC] — **Comprobado**

El álgebra de §1.2 solo permite tres tipos de cambio:

- **x→x'**: V2 elige otra x;
- **x→y**: V2 elige y;
- **x→none**: V2 no tiene ganador y cae a SSR.

y→x y none→algo son imposibles. Se observó un solo y→x, un empate numérico en ex7_2_4.

| Árboles | Decisiones LP | Instancias | Coinciden | x→x' | x→y | x→none | y→none |
|---|---|---|---|---|---|---|---|
| de V1 | 1 550 811 | 50 con LP | 92,75 % | 4,80 % | 2,37 % | 0,08 % | 0,00 % |
| de V2 | 1 107 369 | 40 | 84,61 % | 12,80 % | 2,58 % | 0,01 % | 0,00 % |

- **En 20 de las 50 instancias, V1 y V2 deciden igual en todas las cajas**: son árboles idénticos. Entre ellas
  están ex6_2_x, ex8_5_x, chem, alkyl, hs071, linear, hydro, pollut y ex6_2_13.
- **Desacuerdo alto**: ex2_1_7/8/9/10 (0,56-0,80), ex2_1_9fact, ex5_3_2 (0,70, casi todo x→y), qp2 (0,67) y
  meanvar (0,55).
- **Desacuerdo medio**: ship-1 (0,33, todo x→x'), harker (0,32), ex2_1_6 (0,30) y launch (0,24, todo x→none o
  y→none).
- **Casi nulo**: ex7_2_x (≤ 0,003), water-abs (0,02), ex8_1_7 (0,03) y prolog (0,05).

### 2.2 Por qué discrepan [MC] — **Comprobado**

Composición del puntaje del ganador de V1 en las decisiones muestreadas, con bshare = w|r|/V1:

| Categoría | n | bshare mediana [p10; p90] | Dónde está μ del ganador de V1 |
|---|---|---|---|
| coinciden | 139 844 | 0 [0; 0] | fila 59,4 %, sin μ 36,8 %, columna 3,9 % |
| x→x' | 8414 | 0,41 [0,10; 0,81] | **columna 100 %** |
| x→y | 4320 | 0,35 [0,13; 0,92] | **columna 100 %** |
| x→none | 168 | 1,00 [1; 1] | **columna 100 %** |

**Todo desacuerdo observado ocurre porque el ganador de V1 tenía presión de cota en la copia de columna.** En las
decisiones x→none, todo su puntaje era presión de cota.

### 2.3 Profundidad

- [MC] En el agregado, el desacuerdo crece hasta las franjas 30-59: 0,17-0,22, frente a 0,03-0,09 antes de la
  profundidad 30.
- Dentro de cada instancia (18 instancias), lo que crece claramente es **x→x'**: mediana 0,063 por debajo de
  profundidad 20 y 0,128 a partir de ella.
- **x→y casi no cambia** (0,029 → 0,031; 11 instancias suben y 6 bajan) (`trees_summary.txt` 4d).

### 2.4 Cuándo divergen los árboles [AD ↔ MC] — **Comprobado**

En 120 pares (instancia, semilla):

- Hay 36 árboles idénticos.
- En **119/120**, la primera fila en que los árboles de V1 y V2 bisecan variables distintas coincide con el primer
  desacuerdo en la misma caja registrado en el árbol de V1.
- La excepción es launch s3. En la fila 69 V2 no tenía ganador, y SSR eligió la misma variable que V1, así que la
  divergencia empieza en la fila 70.
- Entre los que divergen: fila mediana **9**, profundidad mediana **7**; fracción del árbol de V1 anterior a la
  divergencia, mediana **1,1 %**.

**Consecuencia**: cualquier comparación de árboles compara dos búsquedas casi enteramente distintas.

### 2.5 Consecuencia local de un paso [MC, E2]

Las sondas de E2 bisecaron, en cajas de la búsqueda de V1, el ganador de V1 y las variables casi empatadas con él
(V1 ≥ 0,9 × el ganador), con 3 repeticiones cada una. Cruzadas con el registro dual de F2a sobre las mismas
búsquedas, coinciden al 100 %: 4971 cajas.

En el estrato X (3831 cajas), V2 elegiría:

| Elección de V2 | Cajas |
|---|---|
| la misma variable | 3115 |
| una variable no sondeada | 372 |
| otra x sondeada | 287 |
| y sondeada | 57 |

**V2 elige otra x sondeada** (287 cajas, 4 instancias; Δ = V2 − V1, recompensas de E2):

| Recompensa | Δ media | V2 claramente mejor | V1 claramente mejor |
|---|---|---|---|
| fmean | +0,065 | 12,2 % | 3,5 % |
| dmin | +0,197 | 11,5 % | 0 % |
| prod | +0,189 | 11,1 % | 0 % |
| nclosed | +0,096 | 0 % | 0 % |

"Claramente" significa en las 3 repeticiones y por encima del umbral de ruido de E2.

Por instancia (Δfmean):

| Instancia | n | Δfmean | V2 claramente mejor | V1 claramente mejor |
|---|---|---|---|---|
| ex2_1_8 | 80 | +0,229 | 30 % | 0 % |
| ex2_1_9 | 71 | +0,073 | 7 % | 1,4 % |
| **ex2_1_7** | 65 | **−0,034** | 9,2 % | **13,8 %** |
| **himmel16** | 71 | **−0,036** | 0 % | 0 % |

**V2 elige y** (57 cajas): dmin +0,164 y fmean +0,078, pero nclosed −0,170. Cierra menos hijas.

**Límites**:

- La muestra son casi-empates de V1, no una muestra al azar respecto de V2.
- Solo cuatro instancias, todas del conjunto de desarrollo.
- Es una recompensa local de un paso.

---

## 3. Instancias donde V2 mejora, empeora o mantiene el rendimiento

Los resultados V2/V1 son **[AD]**: corridas cronometradas.

- **F4-1 (sin bearing)**: R de celdas cuando ambos resuelven.
- **F4-2 E**: R de celdas.
- **F4-2 D2**: la regla 6.8 de F4-2, aplicada **de forma descriptiva** a V2 frente a V1. El resultado oficial de D2
  era V2-N frente a V1, y no cambia.

Los rasgos son **[MC]**, medidos en los árboles de V1. Tabla completa: `results/f50/trees_summary.txt` (5a).

| Clase | Instancias | Rasgos [MC], media |
|---|---|---|
| **Mejora** (17) | ex2_1_8 0,29 · ex5_3_2 0,46 · ex2_1_9 0,67 · himmel16 0,67 · dualc1 0,74 · ex2_1_7 0,75 · ex2_1_10 0,88 · ramsey 0,88 · haverly 0,92 · (ex7_2_9, ex7_2_8, ex8_5_1bis, ex2_1_3, meanvar: 0,97-1,00) · ex7_2_3 (solo V2 resuelve) · D2: harker, qp2 (3/3) | desacuerdo 0,36 · x→y 0,17 · bshare 0,29 · cuota de y en la misma caja 0,12 → 0,29 |
| **Neutral** (10 + 3 empates en D2) | ex6_2_12, alkyl, hs071, ex6_1_4, ex8_5_3/4/5, ex6_1_1, linear, hydro (árboles idénticos, R = 1) · D2: ex6_2_13, pollut (árboles idénticos), ex8_4_1 | desacuerdo 0 (ex8_4_1: 0,10) |
| **Empeora** (9) | ex2_1_6 1,018 · ex5_2_4 1,034 · ex8_1_7 1,044 · ex7_2_4 1,048 · launch 1,164 · ship-1 1,441 · D2: abel, prolog, water-abs | desacuerdo 0,17 · x→y 0,03 · bshare 0,09 · cuota de y 0,10 → 0,12 |
| Sin clasificar (1) | sambal (F4-1: ninguno resuelve a 60 s) | desacuerdo 0,004 |

### Comprobado

- **Las instancias neutrales son exactamente las de desacuerdo cero** en la misma caja. En ellas nunca aparece
  presión de cota en la columna del ganador de V1.
- **Las mejoras grandes se concentran donde V1 dependía más de la presión de cota.**
  - El caso típico son las familias ex2_1 (QP cóncavos con restricciones lineales), ex5_3_2, qp2, dualc1 y harker.
  - En ellas, en la misma caja, V2 desplaza la elección hacia y o hacia otra x.
- **La mitad de las regresiones tiene muy poco desacuerdo**: ex7_2_4 0,002, ex8_1_7 0,026, water-abs 0,021 y
  prolog 0,046. Ahí V2 cambia menos del 5 % de las decisiones en la misma caja, pero, por §2.4, basta un cambio
  temprano para obtener un árbol distinto.
- **Escala de ruido entre árboles** (`trees_summary.txt` 5c). Se toma como escala la propia dispersión de V1 entre
  semillas: s_V1 = media de |log(c_s/c_s')|.
  - Ninguna de las 6 regresiones resueltas por ambos supera esa dispersión: |log R|/s_V1 ≤ 0,82. ship-1 queda en
    0,81: V1 da 590, 380 y 750 celdas según la semilla.
  - 7 de las 14 mejoras la superan: ex2_1_9 17×, ex2_1_8 13,5×, ex2_1_7 8,2×, ex5_3_2 4,1×, dualc1 3,4×,
    ex2_1_10 2,5× y himmel16 1,4×.
  - Matiz: cuatro de esas siete (ex2_1_7/8/9 y himmel16) son instancias de desarrollo de F4-1. Del conjunto E de
    F4-2 quedan tres: ex5_3_2, dualc1 y ex2_1_10.

### Exploratorio

Spearman con log R sobre 20 instancias resueltas por ambos y con desacuerdo > 0. El signo negativo significa que
V2 sale mejor cuanto mayor es el rasgo.

| Rasgo | ρ |
|---|---|
| desacuerdo | −0,45 |
| x→y | −0,57 |
| bshare | −0,48 |
| decisiones con μ en columna | −0,47 |
| número de variables | −0,44 |
| x→none | **+0,34** |

---

## 4. ¿Están las regresiones relacionadas con la pérdida de información del puntaje?

### 4.1 La presión de cota sí lleva información sobre las hijas (dentro de cada árbol) — **Comprobado como asociación**

Se toman las bisecciones de x muestreadas en las que la x bisecada tenía x* en una cota con μ ≠ 0, y se comparan la
hija lejana y la cercana. f es la fracción del gap cerrada; vale 1 si la hija se elimina (`gains_summary.txt`).

**Dentro de cada instancia, contra el control μ = 0** (árboles de V1):

| Dónde estaba μ | Exceso de Δ(lejana − cercana) | Instancias con exceso > 0 |
|---|---|---|
| en la columna | +0,22 | 13 de 17 |
| en la fila | +0,04 | 27 de 36 |

**Dentro de cada (instancia, franja de profundidad)**: Spearman entre la ganancia predicha |μ|w/2/gap y el
resultado de la bisección.

| Resultado | ρ mediana | Estratos con ρ > 0 |
|---|---|---|
| f de la hija lejana | +0,27 | 109 de 135 |
| f de la hija cercana | +0,03 | 71 de 135 |
| fmean | +0,15 | 92 de 135 |
| hijas eliminadas | +0,19 | 105 de 131 |

En los árboles de V2 pasa lo mismo, aunque V2 no use ese término.

**Lectura.** La presión de cota predice, sobre todo, que la hija lejana gana más o se elimina, como dice la
sensibilidad del LP. **Límite**: esto compara decisiones distintas, cada una con la variable que eligió el propio
brazo. No compara candidatas en la misma caja, así que no demuestra que el término ayude a **elegir** variable.
Hay además excepciones fuertes: ex7_2_3 (Δ −0,37) y ex6_2_10 (−0,25). En ex7_2_3, V1 queda sin resolver a los
60 s y V2 resuelve 3/3.

### 4.2 Elegir entre candidatas en la misma caja [MC, E2] — **sin evidencia a favor del término**

- **Cajas donde V2 elige otra x sondeada** (§2.5): la elección de V2 no es peor en promedio. En dmin y prod es
  mejor, y V1 nunca es claramente mejor. Las excepciones locales son ex2_1_7 y himmel16, pero las dos **mejoran**
  con V2 a nivel de árbol (0,75 y 0,67). Lo local no predice bien el resultado del árbol.
- **Prueba por pares** (`e2_pairs_summary.txt`). Se toman pares de x sondeadas cuya recompensa difiere
  claramente, y se mide qué puntaje los ordena como la recompensa (azar = 0,5).
  - fmean, 60 pares en 8 instancias:

    | Puntaje | Concordancia |
    |---|---|
    | V1 | 0,65 |
    | V2 | 0,67 |
    | B = w\|μ\| | **0,40** |
    | Bc = w\|r\| | 0,38 |

  - dmin, 47 pares: V2 0,75, V1 0,55, B 0,28.
  - **Potencia baja**: muy pocos pares, concentrados en ex2_1_7 y ex2_1_8, y no independientes dentro de una caja.
    No es evidencia de que la presión de cota ayude a elegir. Si apunta a algo, es en contra.

### 4.3 A nivel de instancia [AD] — **no hay evidencia de pérdida sistemática**

- Las regresiones son pequeñas y no superan la variabilidad de V1 entre semillas (§3).
- Se concentran donde V2 apenas cambia decisiones. Ahí lo más plausible es el efecto de la divergencia del árbol,
  no un patrón sistemático.
- Si el puntaje perdiera información útil, las instancias donde la presión de cota es más informativa (Δ
  lejana − cercana grande) deberían ser las que empeoran. Se observa lo contrario: Spearman(Δ, log R) = −0,28
  sobre 16 instancias (exploratorio). ex2_1_7, ex2_1_8, ex2_1_10 y dualc1 tienen Δ grande y mejoran.

### 4.4 Dos casos donde la pérdida sí es real o plausible

**launch: pérdida real, por escala (Comprobado).**

1. En el 16,6 % de las decisiones de los árboles de V1, V2 no tiene ganador.
2. Son cajas profundas (k = 16-18). x6, x7 y x8 tienen anchos de 10⁻⁴ a 10⁻⁶ y costos reducidos grandes (0,02-2,3).
3. Con esos valores:
   - **V1 = w|r| ≈ 10⁻⁵**;
   - **V2 = w·mag(N) ≈ 10⁻¹¹ a 10⁻¹³ < 1e-10**, el filtro absoluto de `:195`.
4. y no es candidata, o queda sola (regla `:205`), así que se usa SSR. La cuota de SSR pasa de 0,03 con V1 a 0,36
   con V2.

La única información disponible era la presión de cota, y el término de segundo orden queda bajo un umbral
absoluto. En el árbol, R = 1,164 (2 de 3 semillas peor), por debajo de la escala de ruido (0,82·s_V1): el efecto
en el árbol **no está demostrado**. Contraejemplo: ex7_2_3 también tiene x→none (2,4 %), y ahí V2 resuelve donde V1
no.

**ship-1: plausible, no demostrado (hipótesis).**

- En el 35 % de las decisiones, V1 elige x7 por presión de cota, y V2 elige x6 o x9.
- Δ lejana − cercana = +0,58 (n = 51).
- R = 1,44 (2 de 3 semillas peor), pero dentro de la dispersión de V1 entre semillas (s_V1 = 0,45).

### Conclusión de la pregunta 4

| Nivel | Respuesta |
|---|---|
| **Comprobado** | V2 descarta un término que predice la asimetría entre las hijas |
| **No comprobado** | Que descartarlo empeore la elección. En la misma caja no hay evidencia de que la presión de cota ayude a elegir, y a nivel de instancia las regresiones no superan el ruido entre árboles |
| **El mecanismo claro (launch)** | No es "información de menos en el orden", sino una **escala**: un puntaje O(w²) frente a un umbral absoluto |

---

## 5. Limitaciones de V2-N que siguen siendo relevantes

1. **Actúa en muy pocas decisiones.** V2-N solo entra cuando V2 no tiene ganador con LP óptimo
   (`ibex_LSmear.cpp:215`).
   - En los árboles de V1, eso es x→none + y→none = **0,09 %** de las decisiones LP (1335 de 1,55 M).
   - Se concentra en launch (16,6 % de sus decisiones) y ex7_2_3 (2,4 %).
   - En F4-2, V2-N = V2 en 23 de 24 instancias de E. Solo se activó en launch y en water-abs s3 (D2).

   **Comprobado.**
2. **El rescate ordena con los puntajes de V2** (`:233-249`), así que no puede recuperar la presión de cota.
   - Ejemplo en launch: x6-8 están muy por encima de ε (V2/ε, mediana de 2·10⁶ a 4·10⁶).
   - Pero quedan en los puestos ~13-20 del orden por V2, porque V2 ∝ w² y son estrechas (w ≈ 10⁻⁵, frente a
     ≈ 3-6·10⁻⁴ de la variable con mayor V2).
   - Por eso **nunca se eligen** (alarma V de F4-2). V1 las elegía por w|r|, y V2 a veces llega a ellas por SSR.
   - Entre los rescates de launch, y se elige en ≈ 17 % (25 de 144).

   **Comprobado** (`.v2n`/`.v2nvar` de F4-2).
3. **En launch, ε no es la barrera.** ε ≈ K·w·S es muchos órdenes menor que los puntajes. La barrera es el
   **1e-10 absoluto** de `:195`. Refinar ε no cambiaría qué variable gana el rescate. **Comprobado.**
4. **ε se apoya en una estimación del error de SoPlex** ((R+2)·u·S), **no en una cota demostrada**. Falla en prolog
   y water-abs (alarma N: 1,06 % de las decisiones). No hubo rescates con x lineal, pero en problemas mal escalados
   ε no separa con fiabilidad el ruido de la señal. Solo 2(m+4)·u·w·S está demostrado. **Comprobado en F4-2.**
5. **Mezcla dos criterios de escala**: un filtro absoluto en la primera pasada y uno relativo en la segunda.
6. **El §9 de F4-2 no fue evaluable** (|A| = 2). No hay evidencia de que V2-N añada algo medible sobre V2.

---

## 6. ¿Modificar el puntaje de V2 o perfeccionar el umbral de V2-N?

**Recomendación: modificar el cálculo del puntaje** tiene mucho más margen que refinar ε. Esto es una hipótesis
fundamentada. El margen está **comprobado**; el beneficio, no.

| | Refinar ε de V2-N | Modificar el puntaje |
|---|---|---|
| Decisiones a las que puede afectar [MC] | ≤ 0,09 % (V1); 0,01 % (V2) | 7,25 % en árboles de V1; 15,4 % en árboles de V2; 30 de 50 instancias |
| ¿Puede cambiar el orden entre candidatas? | No: el rescate usa el orden de V2 (§5.2-5.3) | Sí |
| Evidencia sobre el defecto | Alarma N: el supuesto numérico no se sostiene en general | El reparto arbitrario de μ en V1 (§1.2) y la escala O(w²) de V2 (§4.4) están comprobados |

### Direcciones fundadas en la evidencia

Cada una sería una variante **nueva**, con su propio prerregistro, criterios fijados antes de medir e instancias
nuevas. No se ha implementado ninguna.

**D1. Tratar la presión de cota de forma independiente del reparto de SoPlex.**
- V1 la usa solo cuando cae en la columna, lo cual es arbitrario; V2 la elimina por completo.
- §4.1 muestra que μ informa sobre la asimetría de las hijas. §4.2 no muestra que ayude a elegir.
- Cualquier versión invariante al reparto que conserve la presión de cota usa μ completo. Algebraicamente,
  V0 = w·mag(N − μ) es la forma más directa. No la exploro, porque se pidió no hacerlo ahora.
- Otra forma sería separar las ganancias por hija: primer orden |μ|w/2 en la hija lejana y el término no lineal en
  ambas. Habría que decidir **a priori** cómo se combinan (por ejemplo, según se quiera optimizar dmin o fmean).
- **Pregunta abierta antes de diseñarla**: ¿la presión de cota mejora la elección entre candidatas? Con los datos
  existentes no se puede contestar (§4.2).

**D2. Coherencia de escala en V2.**
- Las x son O(w²), y es O(w) y el filtro es absoluto (1e-10). Es el mecanismo de launch (§4.4) y de la alarma V.
- Una dirección es un filtro **relativo**, o adimensional, para el primer paso.
- **En contra de ampliarla**: en los árboles no se ve que V2 prefiera más a y al profundizar.
  - La subida de y está en las franjas superficiales: 17 de 28 instancias más y en 0-10, frente a 3 de 8 en 61+.
  - x→y en la misma caja no crece con la profundidad.

  La parte "y frente a x" del desajuste no está demostrada fuera del caso extremo.

**D3. Antes de cualquier variante, una prueba en la misma caja con potencia suficiente.**
- Serían sondas tipo E2 sobre cajas donde V1 y V2 **discrepan**, muestreadas al azar y no por casi-empate de V1.
- Incluirían también árboles de V2 e instancias como ship-1, launch y abel.
- Es la medición que contestaría directamente "¿V2 pierde información útil para elegir?". **Requiere corridas
  nuevas y tu autorización.**

**D4. Refinar ε (baja prioridad).**
- Su alcance máximo es ~0,1 % de las decisiones, y no cambia el orden.
- Si se mantuviera V2-N, convendría usar la tolerancia real de SoPlex en lugar de (R+2). Es una mejora de
  robustez, no de rendimiento.

---

## 7. Resumen: comprobado frente a hipótesis

**Comprobado**:
- V2_x = w·mag(N) y V1_x = w·mag(N − r), al 99,98 % (§1.3). V2 no depende de μ. V1 = V2 = w_y en y.
- Todo desacuerdo V1 ≠ V2 se debe a la presión de cota en la columna del ganador de V1 (§2.2).
- Los árboles divergen en el primer desacuerdo en la misma caja (119/120), muy pronto: mediana de fila 9 (§2.4).
- Instancias neutrales = desacuerdo cero. Las mejoras grandes están donde V1 dependía más de la presión de cota.
  Ninguna regresión supera la dispersión de V1 entre semillas (§3).
- Dentro de cada árbol, la presión de cota se asocia con más ganancia en la hija lejana y con más hijas eliminadas
  (§4.1).
- launch: V2 sin ganador por la escala O(w²) frente a un umbral absoluto. V2-N no recupera x6-8 porque ordena con
  V2 (§4.4, §5).

**Hipótesis o sin demostrar**:
- Que la presión de cota mejore la elección de variable: en la misma caja no hay evidencia, y la prueba tiene poca
  potencia (§4.2).
- Que las regresiones de ship-1 y launch se deban a la pérdida de información: es plausible por el mecanismo, pero
  los R están dentro del ruido (§4.4).
- Que el desajuste de escala y-frente-a-x explique la preferencia de V2 por y: no se observa un aumento con la
  profundidad (§6, D2).

**No respaldado**: "las regresiones de V2 se deben, en general, a la pérdida de información del puntaje" (§4.3).

## 8. Limitaciones de este diagnóstico

- **Observacional.**
  - El ensayo lejana/cercana compara decisiones con sesgo de selección (la variable la elige el brazo).
  - Las recompensas E1 son de un paso, y salen de las cotas de los contractores, no del LP de LSmear.
- **La muestra E2** son casi-empates de V1 en instancias de desarrollo, con una recompensa local.
- **`.var` está muestreado**: unas 200 primeras decisiones y luego una de cada k. Las decisiones profundas de las
  corridas grandes están infrarrepresentadas.
- **Las correlaciones entre instancias** son exploratorias (n ≤ 20, varios rasgos).
- **D2** se compara con corridas con límite de tiempo, que no son deterministas en celdas. La regla 6.8 se aplica
  aquí solo como descripción de V2 frente a V1.
- Las instancias de F4-1 y F4-2 pasan a ser de desarrollo. bearing está excluida.

## 9. Archivos y reproducción

Todo se ejecuta desde `experiments/`, sin ejecutar IBEX:

```bash
python3 -I lsmear_f5/f50_samebox.py lsmear_f5/results/f50 > lsmear_f5/results/f50/samebox_summary.txt
```

```bash
python3 -I lsmear_f5/f50_e2.py lsmear_f5/results/f50
```

```bash
python3 -I lsmear_f5/f50_e2pairs.py lsmear_f5/results/f50
```

```bash
python3 -I lsmear_f5/f50_gains.py lsmear_f5/results/f50
```

```bash
python3 -I lsmear_f5/f50_trees.py lsmear_f5/results/f50
```

Los scripts tienen que ejecutarse en este orden: `f50_trees.py` lee `samebox_*.csv`, `v1winner_sampled.csv` y
`farnear_sampled.csv.gz`.

| Archivo | Contenido |
|---|---|
| `f50_lib.py` | Enumeración de corridas (bearing excluido), transiciones, franjas de profundidad, recompensas de un paso desde E1 |
| `f50_samebox.py` → `samebox_summary.txt`, `samebox_runs.csv`, `samebox_depth.csv`, `identity_runs.csv`, `v1winner_sampled.csv` | §1.3, §2.1-2.3 |
| `f50_e2.py` → `e2_summary.txt`, `e2_boxes.csv`, `e2_v1_vs_v2.csv` | §2.5 |
| `f50_e2pairs.py` → `e2_pairs_summary.txt`, `e2_pairs.csv` | §4.2 |
| `f50_gains.py` → `gains_summary.txt`, `farnear_sampled.csv.gz`, `realized_by_cat.csv` | §4.1 |
| `f50_trees.py` → `trees_summary.txt`, `trees_divergence.csv`, `instances.csv`, `noise_scale.csv` | §2.4, §3, §4.3, §6 |

Datos de entrada (solo lectura):

- `lsmear_f4/data/{v1,v2,v2n}` (F4-1);
- `lsmear_f4/data/f42/{v1,v2,v2n}` (F4-2);
- `lsmear_f2/data/f2a/{A,B}`;
- `lbhist_e2/data/probes`;
- `lsmear_f4/results/{f4,f42b}`.

Los directorios `data/` no están en git, como en las fases anteriores. Se restauran desde los respaldos de cada fase:

- `lsmear_f2/export/f2_data_107fe04d5.tar`;
- `lbhist_e2/export/e2_data_eb944ed.tar`;
- `lsmear_f4/export/f4_data_52b29f1ae.tar`.

Cada respaldo tiene su `.sha256` y su `MANIFEST.txt`.

### Archivos intermedios que no se publican

Hay dos archivos grandes que **no están en git** (`lsmear_f5/.gitignore`). Los scripts los regeneran de forma
determinista:

| Archivo | Tamaño | Lo genera | Lo usa | SHA-256 de la versión usada en este informe |
|---|---|---|---|---|
| `results/f50/v1winner_sampled.csv` | 32 MB, 369 087 líneas | `f50_samebox.py` | `f50_trees.py` (5a) | `c84614eddd67a3067649b445a468c4299282d19ae6493e696620e8235a70083e` |
| `results/f50/farnear_sampled.csv.gz` | 5 MB, 256 568 líneas | `f50_gains.py` | `f50_trees.py` (5d) | contenido **descomprimido**: `fd5d57a1cbed9535eabbd2b688b49c08e57e58938e65bb0b55c80277141cb0ba` |

Para el `.gz` se da el hash del contenido descomprimido, porque gzip guarda la fecha en la cabecera y el hash del
archivo comprimido cambia en cada ejecución.

**Comprobación de reproducibilidad.** Regeneré los dos archivos en un directorio aparte:
- el SHA-256 de `v1winner_sampled.csv` coincide;
- el contenido descomprimido de `farnear_sampled.csv.gz` es idéntico;
- también son idénticos byte a byte `samebox_summary.txt`, `gains_summary.txt` y `samebox_runs.csv`.

Entorno: Python 3.13.18, pandas 3.0.5, numpy 2.5.3.

Para regenerarlos sin recalcular nada más:

```bash
python3 -I lsmear_f5/f50_samebox.py lsmear_f5/results/f50 > lsmear_f5/results/f50/samebox_summary.txt
```

```bash
python3 -I lsmear_f5/f50_gains.py lsmear_f5/results/f50
```

Para verificarlos:

```bash
sha256sum lsmear_f5/results/f50/v1winner_sampled.csv
```

```bash
zcat lsmear_f5/results/f50/farnear_sampled.csv.gz | sha256sum
```
