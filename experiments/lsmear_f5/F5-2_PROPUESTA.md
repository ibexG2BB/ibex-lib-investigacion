# F5-2 — Dirección de investigación y propuesta de diseño (no ejecutado)

> **Nota (2026-12-19)**: el diseño revisado está en `F5-2_DISENO.md`, y los resultados de F5-2a en
> `f52a/INFORME_F5-2a.md`. Esta propuesta se conserva sin cambios como registro del razonamiento.

- **Fecha**: 2026-12-19. Rama `exp/lsmear-f5`, sobre `1f4fb95` (informe final de F5-1).
- **Estado**: análisis y propuesta. **No se ejecutó ningún experimento, no se implementó nada y no se cribó ninguna
  instancia nueva.**
- **Única operación nueva**: un recuento del pool con datos ya existentes y **solo de V1**
  (`f52_pool_count.py` → `results/f52_design/`).
- **Restricciones vigentes**:
  - `bearing` sigue excluida, por recomendación del profesor. Sus resultados históricos no se tocan.
  - No se reintroduce la presión de cota.
  - No se modifica el umbral de V2-N.
  - No se diseñan variantes para las instancias de desarrollo.

---

## 0. Resumen

1. **V2 puede ser nuestra propuesta principal, como candidata y con una afirmación acotada.**
   - Lo que ya está respaldado:
     - V2 está mejor fundada matemáticamente que V1: no depende de cómo reparte SoPlex el multiplicador de cota, y
       mide el error de la linealización.
     - Sus decisiones locales no son peores que las de V1 (F5-1).
     - En el único conjunto independiente medido hasta ahora (F4-2, 24 instancias fáciles y 8 difíciles), su
       rendimiento global fue neutro o algo mejor (GM de celdas 0,966, IC95 ≈ [0,88; 1,04]), sin regresiones mayores
       de 1,5×.
   - Lo que **no** está demostrado: que V2 mejore LSmear en general.
   - V2 tiene un modo de fallo conocido (cajas pequeñas → respaldo SSR, §2).
2. **F5-2 se justifica como evaluación independiente de no inferioridad y robustez, no como prueba de superioridad.**
   - La razón es la potencia. Con la dispersión observada en F4-2, detectar el efecto medio observado (−3,4 % de
     celdas) exigiría unas 260 instancias.
3. **Hallazgo nuevo que condiciona el diseño: la reserva de GLOBALLib está casi agotada para comparar V1 con V2.**
   - De las 153 instancias reservadas, al quitar las reformulaciones de instancias ya corridas con V2 y aplicar la
     regla de elegibilidad de F4-2 (que usa solo V1), quedan **14 grupos en 10 familias**: 4 resueltas y 10 difíciles.
   - Casi todas las demás **nunca usan el LP de LSmear**, y ahí V1 ≡ V2 por construcción.
   - Con eso solo no se puede ni hacer una evaluación con potencia ni guardar una parte para el futuro.
4. **La dirección alternativa mejor fundada no es una heurística: es ampliar el universo de evaluación.**
   - `benchs/optim/coconutbenchmark-library2` tiene 98 instancias `.nl`, de las cuales 94 no están en GLOBALLib.
   - El runner no lee `.nl`. Hay que verificar primero si es viable leerlas, sin ninguna corrida de V2 (F5-2a, §6.2).
5. **Propuesta**: F5-2 en dos pasos, cada uno con su autorización:
   - **F5-2a**: viabilidad del lector `.nl`, cribado **solo con V1**, listas congeladas y separación de una reserva
     por familias;
   - **F5-2b**: V1 frente a V2, sin modificar sus implementaciones, con criterios fijados antes.
   
   Si F5-2a no es viable, hay un plan B: solo GLOBALLib, declarado de antemano como estudio de robustez.

---

## 1. Evidencia a favor de V2

### 1.1 Matemática (verificada con álgebra y registros; F5-0 §1)

Con la estacionariedad del LP y N_j = Σ_i d_i (J_ij − a_ij):

| | Puntaje de x_j | Qué mide |
|---|---|---|
| V1 | w_j · mag(N_j − r_j) | El error de linealización **más** la presión de cota, pero **solo** cuando SoPlex pone el multiplicador en la copia de columna (r_j). Si lo pone en la fila de cota, V1 no lo ve |
| V2 | w_j · mag(N_j) | El error de linealización ponderado por los duales. **El multiplicador de cota μ se cancela por completo** |

- **Invariancia.** El LP de LSmear tiene cada cota dos veces (`ibex_LPLibWrapper.cpp:282,285`). Qué copia recibe el
  multiplicador depende de la base de SoPlex, con duales degenerados. V1 depende de ese reparto arbitrario y V2 no.
  Es el argumento más fuerte: **V2 está bien definido como función del problema y de la caja; V1, no.**
- **Significado.** Para un término separable cóncavo p·x − q·x², V2_j = q·w² es 4 veces el error máximo de la
  linealización a lo largo de x_j (F3 §5.6). Es la regla clásica de bisecar donde la relajación más se equivoca.
- **Verificación.**
  - V2 = w·mag(N) en el 99,981 % de 5,9 M filas. Las excepciones están solo en prolog: el residuo de SoPlex.
  - Todo desacuerdo V1 ≠ V2 se debe a presión de cota en la copia de columna (F5-0 §2.2).

### 1.2 Experimental

| Fase | ¿Independiente del desarrollo de V2? | Resultado para V2 frente a V1 |
|---|---|---|
| F3 (9 instancias) | **No** | GM de celdas 0,78 en H. ex2_1_8 −71 %. ex7_2_3: V2 resuelve en 7-11 s y V1 no lo hace en 60 s. **bearing 3× peor**. Veredicto INCONCLUSO |
| F4-1 (9) | **No** | V2-N = V2 en 8 de 9. En bearing, V2-N baja la regresión a 1,38×, pero sigue peor que V1 |
| **F4-2 E** (24 fáciles, 16 familias) | **Sí**, pero V2/V1 era la comparación **secundaria** | GM de celdas **0,966**, tiempo **0,986**. Árboles idénticos en 9 de 24. Mejoras: ex5_3_2 0,46, dualc1 0,74, ex2_1_10 0,88, ramsey 0,88, haverly 0,92. Peores: ship-1 1,44, launch 1,16 y cuatro entre 1,02 y 1,05. Sin ex5_3_2, la GM es ≈ 1,00 |
| **F4-2 D2** (8 difíciles, 300 s) | **Sí**, secundaria | Ninguna se resuelve. Por la regla de brecha: gana en harker y qp2; pierde en abel, prolog y water-abs; empata en tres |
| F5-0 (registros existentes) | Mezcla | Instancias neutrales = desacuerdo 0. Las mejoras grandes están donde V1 dependía de la presión de cota. Ninguna regresión supera la dispersión de V1 entre semillas |
| **F5-1** (sondas en la misma caja; 18 instancias de desarrollo) | Diagnóstico | Elegir por la presión de cota (V1) es peor de inmediato (d: −0,114, robusto) y **equivalente** tras 16 bisecciones (±0,03) |

Notas sobre F4-2:
- El IC95 de V2/V1 por familias, [0,88; 1,035], lo recalculé ahora de forma descriptiva con los datos publicados de
  F4-2 (bootstrap por familias, 10 000 réplicas, semilla 2026). F4-2 solo informó ese IC para V2-N/V1: [0,884;
  1,037].
- No es un resultado prerregistrado para V2.

**Lectura.** La evidencia independiente de V2 se reduce a F4-2, y ahí es neutra o algo favorable, con un IC que
incluye 1. La evidencia más sólida a favor de V2 es matemática y local, no global.

---

## 2. Limitaciones de V2 que siguen presentes

1. **Escala incoherente y filtro absoluto. Es el modo de fallo conocido.**
   - Las x valen O(w²), y vale O(w), y el filtro de candidatas es absoluto: > 1e-10 (`ibex_LSmear.cpp:195`).
   - En cajas pequeñas, las x caen bajo 1e-10. Si queda solo y, la regla `k==1 && y` (`:205`) manda a SSR.
     - bearing: 62 % de las bisecciones con SSR y 3× más celdas.
     - launch: 16,6 % de decisiones sin ganador; la cuota de SSR pasa de 0,03 a 0,36; R = 1,16.
   - **Excluir bearing no elimina este modo de fallo: es una propiedad de V2.** Hay que medirlo en instancias nuevas y
     mantener a la vista los resultados históricos de bearing.
2. **Pierde por completo la información de primer orden (la presión de cota).**
   - F5-1 muestra que, en promedio, esa información no ayuda a elegir en las cajas de desacuerdo.
   - Pero hay excepciones: ex7_2_3, la única instancia de F5-1 favorable a V1, y quizás ship-1 y launch, aunque sus R
     están dentro del ruido entre semillas.
3. **Las x estructuralmente lineales reciben un puntaje igual al residuo de estacionariedad de SoPlex.** En exacto
   valdría 0.
   - En LP mal escalados (prolog, water-abs; alarma N de F4-2), ese residuo supera el filtro y es ruido.
   - **No está demostrado** que cause las regresiones de V2 en esas instancias. Es una limitación que se puede medir.
4. **La afirmación tiene poco respaldo independiente**: 24 instancias fáciles y 8 difíciles, con un efecto medio
   pequeño (−3,4 %) y frágil, que depende de ex5_3_2.
5. **V2 solo cambia algo donde LSmear usa su LP y hay presión de cota en columna.** En 20 de 50 instancias con LP, los
   árboles son idénticos.
6. **Hay más trabajo por nodo**: tiempo por celda +5 % en F3, aunque leer los costos reducidos no cuesta nada
   medible. El tiempo total de F4-2 es neutro (0,986).

---

## 3. Implicaciones de F5-1

| Nivel | Resultado | Implicación |
|---|---|---|
| Inmediato (P-A) | La elección de V1 en las cajas de desacuerdo es peor: −0,114 de la brecha, robusto | **Respalda quitar el término w\|r\|**, que es justo lo que hace V2. El mecanismo de presión de cota existe (M1) pero beneficia a la hija lejana, y la LB del subárbol depende de la cercana |
| Corto plazo (P-B) | Equivalente tras 16 bisecciones | Cada decisión en que V1 y V2 discrepan **pesa poco** a corto plazo: la desventaja ya no se ve tras 16 bisecciones |

**Consecuencia para la evaluación global.** Las diferencias entre los árboles de V1 y V2 probablemente no vienen de
una ventaja local que se acumula decisión a decisión. Vendrían más bien de:
- la divergencia caótica de los árboles, que en F5-0 empieza en la fila 9 (mediana);
- efectos de horizonte largo;
- el canal de la UB;
- y modos de fallo como el respaldo SSR.

**Predicción** (hipótesis, no resultado): efectos globales **pequeños en promedio y heterogéneos entre instancias**.
Es lo que se vio en F4-2. Por eso F5-2 necesita muchas instancias, o un objetivo menos exigente que la superioridad.

**Lo que F5-1 no permite decir:**
- nada del 85-93 % de las decisiones en que V1 y V2 coinciden;
- nada del canal de la UB;
- nada del rendimiento global.

---

## 4. ¿Conviene una evaluación independiente F5-2?

**Sí, pero con un objetivo realista.** Hay tres hechos que lo determinan.

**(a) V2 ya se evaluó en F4-2, como secundaria.**
- Aquellas 32 instancias eran independientes del desarrollo de V2, que salió de F2a sobre A ∪ B. Su V2/V1 es la mejor
  estimación que tenemos.
- Pero no era la comparación prerregistrada, y ya la vimos.
- Promover V2 a propuesta principal **por** ese resultado y volver a usar esos datos para confirmarlo sería circular.
  F5-2 tiene que aportar **instancias nuevas**. F4-2 puede entrar, como mucho, en un análisis secundario de evidencia
  acumulada, declarado de antemano.

**(b) Potencia.** La desviación estándar de log R_i en F4-2 E es 0,20 entre instancias y 0,24 entre familias. Con una
aproximación normal, α = 0,05 bilateral y potencia del 80 %:

| Instancias resueltas por ambos (n) | Efecto mínimo detectable (superioridad) | Potencia de no inferioridad con margen del 10 %, si V2 = V1 | Ídem, si el efecto real es el de F4-2 (−3,4 %) |
|---|---|---|---|
| 7 | −19 % | 0,24 | 0,40 |
| 14 | −14 % | 0,43 | 0,68 |
| 30 | −10 % | 0,74 | 0,94 |
| 40 | −8,5 % | 0,85 | 0,98 |
| 60 | −7 % | 0,96 | 1,00 |

- Con desviación 0,24, todo empeora (en n = 30, la potencia de no inferioridad pasa de 0,74 a 0,59).
- **Para detectar un −3,4 % harían falta unas 260 instancias.** La superioridad solo es alcanzable si el efecto real
  es ≥ 10 %.
- La **no inferioridad con margen del 10 %** sí es alcanzable con unas 30-40 instancias resueltas. Con margen del 5 %,
  no (potencia 0,27-0,47 en n = 30-60 si V2 = V1).

**(c) Tamaño real del pool** (`results/f52_design/pool_count.txt`; solo información de V1):

| Paso | Instancias |
|---|---|
| Reserva de F5-1 | 153 |
| − reformulaciones de instancias ya corridas con V2 (abelbis, ex3_1_1 = ex7_2_3, m4wd, water*, ship, ramseybis…) | −26 → 127 (108 grupos, 50 familias) |
| − LP de LSmear en < 50 % de las decisiones (69; casi todas con LP = 0, donde **V1 ≡ V2 por construcción**) | |
| − triviales (< 50 celdas) y no acotadas | |
| **Elegibles con la regla de F4-2** | **4 resueltas** (ex8_5_6, hhfair, process, srcpm) **y 10 difíciles** (chakra, ex5_2_5, ex6_2_5, ex6_2_7, ex8_4_2/5/6/8, polygon25, qp1) |
| Familias de esas 14 | 10. Solo 5 sin ningún contacto con V2; ex8_4 sola aporta 4 |
| Con la variante "LP ≥ 20 %" (decidida tras ver la distribución de V1) | 7 resueltas y 11 difíciles |

**Conclusión.** Con GLOBALLib solamente:
- la no inferioridad en celdas se apoyaría en 4-7 instancias resueltas, con potencia ≤ 0,40 (0,16-0,24 si V2 = V1);
- las 10-11 difíciles solo admiten comparaciones ordinales (resuelve > factible > brecha);
- y reservar una parte para el futuro dejaría el estudio en nada.

Las instancias "no elegibles" de la reserva no sirven para comparar V1 con V2, porque ahí los árboles son idénticos.
Pero **sí pueden servir para estudiar otras estrategias en el futuro**: conservarlas no cuesta nada.

---

## 5. ¿Hay una dirección alternativa mejor fundada que deba ir antes?

| Dirección | Fundamento | Evidencia práctica | Recomendación |
|---|---|---|---|
| **Ampliar el universo de evaluación** (COCONUT, 94 instancias nuevas) | El cuello de botella demostrado es el número de instancias independientes (§4) | — | **Sí, antes o como primer paso de F5-2** (F5-2a). Es infraestructura, no heurística |
| Coherencia de escala en V2 (filtro relativo) | Sí: O(w²) frente a O(w) y filtro absoluto | Solo bearing (excluida) y launch (R dentro del ruido) | **No diseñar ahora.** F5-2 mide la frecuencia del modo de fallo en instancias nuevas: esa sería la "nueva evidencia" que justificaría o descartaría el cambio |
| Puntaje de las x lineales = residuo | Sí: en exacto, N_j = 0 | Alarma N solo en prolog y water-abs; sin daño demostrado | Medir en F5-2 (pasivo). No diseñar |
| Presión de cota invariante (V0) | F5-1: no ayuda a elegir; ex7_2_3 es una sola instancia | En contra | Cerrada, por tu decisión y por F5-1 |
| Refinar el umbral de V2-N | Alcanza ≤ 0,1 % de las decisiones y no cambia el orden | Alarma N | Cerrada, por tu decisión |
| Otras estrategias (reglas aprendidas, etc.) | Ninguna evidencia producida aquí | — | Fuera de alcance por ahora |

**Ninguna variante heurística está lo bastante fundada como para ir antes de evaluar V2 tal como está.** Lo único que
conviene hacer antes es asegurar instancias suficientes.

---

## 6. Propuesta de diseño de F5-2

### 6.1 Pregunta, brazos y afirmación buscada

**Pregunta.** En instancias nuevas, que nunca se corrieron con V2 ni V2-N, ¿es V2 **no inferior** a V1 en trabajo de
búsqueda, sin regresiones graves? Y, en segundo término, ¿es **superior**?

| Brazo | Qué es |
|---|---|
| **V1** | LSmear original, el comportamiento por defecto |
| **V2** | `--v2` (`set_canonical_v2(true)`), contribución dual completa |

- Las dos se ejecutan **sin modificar sus implementaciones**, con un solo binario congelado.
- **No se incluye V2-N.** En F4-2 era V2 en 23 de 24 instancias, y quitarlo ahorra un tercio del presupuesto. Es una
  decisión para el equipo (§7).

**Afirmación que se podría hacer según el resultado:**

| Veredicto | Afirmación |
|---|---|
| NO INFERIOR | "V2 es una versión de LSmear mejor fundada (invariante al reparto de SoPlex) y no inferior a la original (margen del 10 % en celdas) en instancias independientes, sin regresiones graves" |
| SUPERIOR | Además, "reduce el trabajo en este conjunto". Nunca "en todo IbexOpt" |

### 6.2 Universo de instancias y selección (solo con información de V1)

**U1, la reserva de GLOBALLib.**
- Regla de F4-2, sin cambios: cribado de V1 con semilla 1 a 60 s; LP ≥ 50 %; SUCCESS con ≥ 50 celdas → estrato
  **R** (resueltas); TIME_OUT → estrato **D** (difíciles).
- Un representante por grupo de reformulación: nombre sin sufijo y luego sha256.
- Como máximo **2 por familia en D**, elegidas en orden sha256.
- Resultado esperado, según `pool_count.txt`: 4 en R y unas 8 en D.

**U2, COCONUT (`coconutbenchmark-library2`; 98 `.nl`, 94 nuevas).**
- Requiere un paso previo, **F5-2a**, que necesita autorización:
  1. Verificar si esta versión de IBEX puede leer `.nl`: un complemento AMPL o un conversor a `.bch`. **No lo he
     comprobado.**
  2. Validar la lectura. Por ejemplo:
     - las 4 instancias compartidas con GLOBALLib (dualc1, ex2_1_7, ex2_1_8, launch) deben dar con V1 el mismo óptimo
       que sus `.bch`;
     - los óptimos de V1 deben coincidir con los publicados.
  3. Buscar duplicados estructurales con GLOBALLib, como en F4-2 §4.
  4. Cribar con **V1 solamente**, con la misma regla que en U1.
- Familia en U2: una regla fijada **antes** del cribado:
  - el prefijo alfabético del nombre: hs###, polak#, dualc#, makela#, prodpl#, eig*, orthreg*, (m)concon,
    model(e)_opti, avgas*, 3pk*;
  - más una lista de fusiones explícita y publicada.
- Las familias con contacto (dualc, por dualc1) y las de desarrollo se marcan y se analizan aparte.
- Para que hs (≈ 40 problemas) no domine, como máximo **3 por familia** en la evaluación, en orden sha256.

**Separar el cribado de la evaluación:**
- el cribado usa la semilla 1 a 60 s;
- la evaluación usa las semillas **2, 3 y 4** y 300 s.

Así se evita que la regresión a la media favorezca a V2: no se evalúa con la misma semilla con que se eligió que V1
"no resuelve".

**Nada de la selección usa información de V2**: ni su rendimiento ni sus puntajes pasivos. Los rasgos que F5-0 asoció
con las ganancias de V2 (desacuerdo, bshare) **no** se usan para elegir. Solo se miden después, para la hipótesis
mecanística del §6.8.

### 6.3 Reserva para evaluaciones futuras

**Con U2 disponible (recomendado):**
- Se separa **un tercio de las familias elegibles** de U1 ∪ U2 como reserva **H**:
  - estratificado por estrato (R/D) y por fuente;
  - en orden `sha256("F5-2|holdout|" + familia)`;
  - congelado y publicado con hash **antes** de cualquier corrida de V2.
- H no se corre con V2 hasta una evaluación futura con su propio prerregistro.
- La separación es **por familia completa**, para que la reserva sea independiente también de las familias evaluadas.

**Solo con U1:**
- Recomiendo **no** reservar instancias elegibles: 14 ya está por debajo de cualquier tamaño útil.
- La reserva futura tendría que venir de una fuente nueva.
- Las 113 no elegibles quedan intactas para otros estudios.

### 6.4 Protocolo (el de F4-2, adaptado)

| Elemento | Valor |
|---|---|
| Binario | `f4_run` congelado (sha `87518382…`, `freeze_v2n.txt`), si sigue en el contenedor. Si no, se recompila desde `54b3911` |
| Identidad previa | I1 (57/57). **Reproducir exactamente las celdas de V1 y V2 de F4-2 E** (24 instancias × 3 semillas): las corridas resueltas son deterministas |
| Configuración | `DefaultOptimizerConfig`; precisión absoluta 1e-7 y relativa 1e-3 |
| Semillas | 2, 3 y 4 |
| Límite de tiempo | 300 s, el de F4-2, para poder comparar. Alternativa para el equipo: 600 s en D |
| Corridas cronometradas | Secuenciales, una a la vez, pares (V1, V2) con orden alternado, carga previa ≤ 1,10 y `load1` registrado. Si V1 tarda < 1 s, mediana de 5 repeticiones y celdas idénticas en las 5 |
| Corridas con registro | Aparte, de a 4, nunca a la vez que las cronometradas. V1 con `--dual-log` (puntajes de V2 pasivos → desacuerdo) y V2 con `--log` (caminos: respaldo SSR, y sola, sin ganador) |
| Memoria | `ulimit -v` de 8 GB (cronometradas) y 3 GB (en paralelo). Superarlo es CRASH; se repite una vez |
| Control | Celdas cronometradas = celdas con registro en las corridas que terminan en ambas |

### 6.5 Métricas

| Métrica | Dónde | Papel |
|---|---|---|
| **Celdas**: R_i = GM de celdas(V2)/celdas(V1) sobre las semillas en que ambos resuelven (≥ 2) | Estrato R | **Principal** (es determinista) |
| **Tiempo de CPU**: R_i de tiempo y media geométrica desplazada (1 s) de todos los tiempos, con TIME_OUT en el límite (y en 2× el límite, como sensibilidad) | R y D | Coprincipal en no inferioridad (§6.7) |
| **Problemas resueltos**: semillas resueltas por brazo; fallos nuevos (V1 resuelve y V2 no); soluciones nuevas | R y D | Robustez |
| **Calidad de las cotas al límite**: LB (`uplo`), UB (`loup`), si hay factible, brecha relativa g = (loup − uplo)/max(1, \|loup\|) | D | Regla ordinal por semilla (§6.6) y, como secundaria, log(g_V2/g_V1) |
| Mecanismo: desacuerdo en la misma caja (V1 con registro dual); frecuencia de "sin ganador → SSR" y de "solo y" con V2; x lineales con puntaje > 1e-10 | Corridas con registro | Hipótesis secundaria (§6.8) y alarmas |

### 6.6 TIME_OUT y problemas no resueltos (fijado antes)

**Estrato R** (V1 resolvió en el cribado):
- **V2 no resuelve una semilla que V1 sí resuelve: fallo nuevo.**
  - No entra en R_i.
  - En la sensibilidad conservadora cuenta como R_s = max(celdas_límite/celdas_V1, 2).
- V1 no resuelve y V2 sí: victoria. Se informa la cota superior celdas_V2/celdas_V1,límite.
- Ninguno resuelve: la semilla pasa a la regla de D.

**Estrato D**, por semilla:
1. resuelve > no resuelve;
2. si ambos resuelven, R_s < 0,95 es victoria y > 1,05 es derrota;
3. si ninguno resuelve:
   - con factible > sin factible;
   - si los dos tienen factible, gana la brecha g menor en más de un 1 % relativo;
   - si ninguno tiene factible, se compara la LB.

Por instancia: victoria si gana en ≥ 2 de 3 semillas y derrota si pierde en ≥ 2. Es la regla de F4-2 §9.

**Alarma X**: estados incompatibles. Por ejemplo, intervalos [uplo, loup] disjuntos. Detiene el análisis de esa
instancia y se informa como error, no como resultado.

### 6.7 Unidad de análisis, inferencia y criterios

**Unidad: la instancia.**
- Las semillas son mediciones repetidas.
- La inferencia usa bootstrap por **familia** (10 000 réplicas, semilla fija), como en F4-2.
- Las victorias y derrotas de D se prueban con una prueba exacta de signos sobre familias.

**Pruebas en secuencia fija** (no hace falta ajustar α):

| # | Criterio | Umbral |
|---|---|---|
| **C1** (no inferioridad, principal) | Extremo superior del IC95 de GM_cells(R) | **< 1,10** |
| **C2** (superioridad; solo si C1 se cumple) | Extremo superior del IC95 de GM_cells(R) | < 1,00 |
| C3 (tiempo) | Extremo superior del IC95 de GM_time(R) | < 1,10 |
| C4 (robustez) | Fallos nuevos; instancias con R_i > 2; instancias con R_i > 1,5 | 0; 0; ≤ 1 |
| C5 (difíciles) | Semillas resueltas, V2 frente a V1; victorias frente a derrotas por instancia | V2 ≥ V1; derrotas ≤ victorias |
| C6 (familias) | Mismo sentido con peso igual por familia, y solo en familias nuevas | GM ≤ 1,00 en ambos casos, informado |

**Veredictos:**

| Veredicto | Condición |
|---|---|
| **SUPERIOR** | C1, C2, C3, C4 y C5, sin alarma X |
| **NO INFERIOR** | C1, C3, C4 y C5, sin alarma X; C2 no se cumple |
| **INFERIOR** | Extremo inferior del IC95 de GM_cells(R) > 1,00; o ≥ 2 fallos nuevos o alguna R_i > 2; o en D, menos semillas resueltas **y** más derrotas que victorias |
| **INCONCLUSO** | Cualquier otro caso. Por ejemplo, C1 no se cumple porque el IC es ancho |

**Plan B (solo U1).**
- n(R) ≈ 4-7, así que C1 no tiene potencia: ≤ 0,40, y 0,16-0,24 si V2 = V1.
- **Se declara de antemano** como **estudio de robustez**:
  - solo C4 y C5;
  - nada de C1 ni C2;
  - el resultado posible es "sin regresiones graves detectadas" o "regresiones detectadas", nunca "no inferior".

**Evidencia acumulada (secundaria, declarada de antemano).**
- Meta-análisis de efectos fijos de log GM_cells sobre F4-2 E (24, ya observado) y F5-2 R (nuevo).
- Se informa aparte y **no decide el veredicto**.

### 6.8 Hipótesis secundarias prerregistradas (mecanismo)

Confirmación, en instancias nuevas, de lo que F5-0 encontró de forma exploratoria:
- **H-m1**: Spearman entre el desacuerdo en la misma caja (de V1 con registro dual) y log R_i < 0. En F5-0, ρ = −0,45
  sobre 20 instancias, exploratorio. Se espera que V2 gane más donde V1 dependía de la presión de cota.
- **H-m2**: entre las instancias con R_i > 1,05, la proporción de decisiones de V2 "sin ganador → SSR" es mayor que
  entre las demás. Comprueba si el modo de fallo de escala explica las regresiones.
- **Alarma F** (descriptiva): una instancia en que la cuota de SSR sube ≥ 10 puntos con V2 y R_i > 1,05, o con derrota
  en D.
- **Alarma L** (descriptiva): x estructuralmente lineales con puntaje de V2 > 1e-10, por instancia.

Son las mediciones que podrían justificar, **más adelante y con evidencia nueva**, una corrección de escala o del
residuo. Aquí solo se miden.

### 6.9 Presupuesto (estimación y cota máxima)

| Bloque | Estimación | Cota máxima |
|---|---|---|
| Identidad previa (reproducir F4-2 E) | ≈ 15 min | 1 h |
| **F5-2a** (solo con U2): viabilidad y validación del lector `.nl` | Trabajo de infraestructura, no CPU: incierto | Se informa antes de seguir |
| F5-2a: cribado de V1 de 94 instancias × 60 s, de a 4 | ≈ 25 min | 25 min |
| R cronometradas (U1: 4; U1 + U2: ≈ 20-30 tras la reserva) × 3 semillas × 2 brazos | 10-60 min | 30 × 6 × 300 s = 15 h si todas llegaran al límite |
| D cronometradas (≈ 8-12) × 3 × 2 × 300 s | 4-6 h | 6 h |
| Con registro (todo, de a 4) | 1,5-2 h | 4 h |
| **Total** | **≈ 7 h (solo U1) o ≈ 9-10 h (U1 + U2)** de reloj | ≈ 26 h |

- Disco: < 5 GB.
- Cada bloque se exporta al terminar, porque el contenedor es temporal.
- Sin corridas adicionales ni ampliaciones después de ver los datos.

### 6.10 Riesgos y limitaciones conocidas de antemano

- **Una sola máquina en la nube.** El tiempo de CPU es ruidoso; por eso las celdas son la métrica principal.
- **Población**: instancias en que LSmear usa su LP. En las demás, V1 ≡ V2 y no aportan nada.
- **U2 tiene otra procedencia** (CUTE, Hock-Schittkowski): puede comportarse distinto. Se informa por fuente.
- **Familias**: las de desarrollo (ex8_4, ex6_2, ex8_5…) y las de contacto (qp, ex5_2, dualc) se marcan, y C6 exige el
  mismo sentido sin ellas.
- **Con un margen del 10 %, "no inferior" admite una pérdida media de hasta un 10 %.** Es la elección compatible con la
  potencia disponible, no una tolerancia ideal.
- **bearing** sigue excluida. Su resultado histórico (3×) se cita siempre junto al modo de fallo.
- APOYADO, SUPERIOR o NO INFERIOR se refieren a este conjunto, no a todo IbexOpt.

### 6.11 Pasos y autorizaciones

1. **Ahora**: este documento y `f52_pool_count.py`. Nada ejecutado.
2. Con autorización, **F5-2a**:
   - viabilidad del lector `.nl`;
   - cribado **solo con V1**;
   - listas, familias y reserva H congeladas con hash.
   
   Se informa la lista, que el equipo verifica pero no elige.
3. Con autorización: prerregistro de F5-2b, con hashes de los scripts de análisis probados solo con datos de F4-2.
4. Con autorización: corridas de F5-2b, análisis e informe.

---

## 7. Decisiones que necesitan al equipo

| # | Decisión | Recomendación |
|---|---|---|
| 1 | ¿Explorar U2 (F5-2a) o hacer solo el plan B con U1? | **Explorar U2.** Sin él, F5-2 solo puede ser un estudio de robustez |
| 2 | Margen de no inferioridad | **10 %**. Con 5 %, la potencia es insuficiente |
| 3 | Fracción reservada (con U2) | **1/3 de las familias**, estratificada |
| 4 | Límite de tiempo | **300 s** (comparable con F4-2). Opcional: 600 s en D, con un costo de unas 5 h más |
| 5 | Semillas | **2, 3 y 4**, distintas de la del cribado |
| 6 | Elegibilidad | **LP ≥ 50 %**, la regla de F4-2. "LP ≥ 20 %" se decidió tras ver V1 y añade 4 grupos |
| 7 | ¿Incluir V2-N como tercer brazo? | **No** |
| 8 | ¿Análisis de evidencia acumulada con F4-2? | Sí, como secundario y separado del veredicto |

---

## 8. Archivos de esta propuesta (sin publicar todavía)

- `F5-2_PROPUESTA.md`: este documento.
- `f52_pool_count.py`: recuento del pool. Solo lee la lista de archivos, la reserva y los cribados de V1 de F2b y
  F4-2a.
- `results/f52_design/pool_count.txt` y `pool_reserve_v1info.csv`: su salida.
