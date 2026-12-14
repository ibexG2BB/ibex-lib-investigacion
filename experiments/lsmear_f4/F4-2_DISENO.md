# F4-2: diseño de la evaluación independiente de V2-N. Versión 2, para revisión

**Estado (2026-12-14): aprobada por el equipo con decisiones y aclaraciones, que fija `PREREG_F4-2.md`.** Donde
este diseño y el prerregistro difieran, manda el prerregistro. Al escribir esta nota no se había corrido nada de
F4-2.

- La versión 1 está en el commit `e309084`. Los cambios y los errores que corrige están en §16.
- Todo lo que sigue se obtuvo con datos que ya existían, todos producidos por LSmear original (V1), y con la
  lectura de los archivos `.bch`. Los scripts y sus salidas están en `f42_design/`.
- Si el equipo aprueba el diseño:
  - se copia a `PREREG_F4-2.md` y se registra su sha256 **antes** de cualquier corrida, incluido F4-2a;
  - el análisis (`f42_analyze.py`) se escribe y se congela con el prerregistro. Se prueba solo sobre datos de
    F4-1, que son de desarrollo;
  - V2-N, ε y el binario no cambian (`freeze_v2n.txt`; código en `54b3911`).

## 1. Pregunta y brazos

**Pregunta principal.** En instancias que no participaron en el desarrollo de V2 ni de V2-N, ¿reduce V2-N el
trabajo de LSmear original (V1) sin regresiones importantes?

| Brazo | Qué es | Papel |
|---|---|---|
| **V1** | LSmear original (comportamiento por defecto) | referencia |
| **V2-N** | V2 con re-selección por umbral de error numérico (`--v2n`) | **propuesta; comparación principal V2-N/V1** |
| **V2** | contribución dual completa, sin re-selección (`--v2`) | secundario: aísla lo que aporta el umbral (V2-N/V2) |

V2-N solo difiere de V2 cuando V2 no tiene una selección válida: ninguna candidata, o solo y. En F4-1 eso ocurrió
únicamente en bearing. Si en F4-2 V2-N no se activa, la comparación V2-N/V1 evalúa en la práctica a V2, y así se
informará (§11).

## 2. Separación entre desarrollo y evaluación

**Instancias de desarrollo**: A ∪ B, 24 instancias. Sobre ellas F2a calculó puntajes V2 pasivos, y de ahí salió V2.
Las 9 de F3/F4-1 son un subconjunto, y las 13 de E2 también. Se excluyen:
- las 24 instancias;
- todo su **grupo de reformulación**, es decir, el mismo problema escrito de otra forma (§4);
- en cambio, las **familias** de desarrollo (§4) no se excluyen. Se marcan y se analizan aparte (§10, P5).

**Auditoría de contacto** (`f42_design/contact_audit.py` → `contact_audit.txt`). Se buscó el nombre de cada una de
las 74 instancias (16 de E y 58 del pool D2) en todos los datos y resultados del repositorio:

| Fuente | Qué contiene | Instancias (de 74) |
|---|---|---|
| E1: cribado `lbhist`, V1, semilla 1, 30 s | estado y celdas | 19 |
| E1: registro por bisección (`lbhist/data/all`) | camino, estado del LP y los 5 mejores puntajes **de V1** | 19 |
| F1: diagnóstico agregado (`fallback_all.csv`) | causas del respaldo **de V1**, agregadas | 19 |
| F2: cribado base (V1, semilla 1, 30 s) | estado, celdas y contadores de LSmear | 19 |
| F2: cribado con C1 activado | C1 nunca actuó en ellas: árbol idéntico a V1 | 19 |
| **F2a** (registro dual: puntajes V2 pasivos) | — | **0** |
| F2b (C1: tiempos y diagnóstico) | — | 0 |
| E2 (contrafactual de casi-empates) | — | 0 |
| **F3** (V2 activo, análisis post_guard) | — | **0** |
| **F4** (V1/V2/V2-N y registro V2-N pasivo) | — | **0** |

- Las 19 son las 16 de E más 3 del pool D2: ex8_4_5-1, ex8_4_5bis y polygon25.
- **Control positivo**: bearing y ex7_2_3 aparecen en F2a, F3 y F4, y chem en F2a y F2b, así que la búsqueda los
  detecta.

Conclusión:
- **ninguna instancia candidata se corrió nunca con V2 ni con V2-N**;
- **ninguna tuvo un puntaje V2 o V2-N calculado, ni siquiera de forma pasiva**. Los costos reducidos, que V2
  necesita, solo se leyeron desde F2, y únicamente en A ∪ B (que contiene a H, L y D) y en los toys.

El único contacto previo es con **V1**. Hay que declararlo: los registros de V1 de esas 19 instancias entraron en
el diagnóstico agregado de F1, y F1 motivó la línea de trabajo que llevó a V2. Es información del método
original, permitida por la regla de selección, pero no es un contacto nulo.

Una tabla externa (`f1_diagnostic/mlb_all.csv`, de la rama `upstream/ml-branching`) tiene corridas de LSmear y
otras reglas sobre 71 de estas instancias, con otra versión y otro protocolo. **No se usa para seleccionar.**

## 3. Estrato E: regla y lista (congelada ahora)

**Regla.** Solo usa información de V1, de `lsmear_f2/results/screen_base_f2_s1_t30.tsv` (147 instancias de
`easy/medium/hard/others`, semilla 1, 30 s). Se aplica en este orden:
1. SUCCESS con ≥ 50 celdas, y el LP de LSmear usado en ≥ 50 % de sus decisiones (`lsm_lp_used/lsm_vtb`), fuera de
   A ∪ B. Quedan **21**.
2. Fuera de los grupos de reformulación de desarrollo (§4).
3. Una instancia por grupo de reformulación: primero el nombre sin sufijo de reformulación; si hay empate, el menor
   `sha256(nombre de archivo)`.
4. A lo sumo 3 por familia.

**De 21 a 19 (versión 1) y a 16 (esta versión)**:

| Paso | Instancia excluida | Motivo |
|---|---|---|
| v1 | ex7_2_3bis | reformulación de **ex7_2_3**, de desarrollo |
| v1 | ex8_5_3-1 | reformulación de ex8_5_3, candidata; se conserva ex8_5_3 |
| **v2** | **ex3_1_1** | **es ex7_2_3** con las restricciones geométricas multiplicadas por sus denominadores: mismas variables, cotas y objetivo (§4) |
| v2 | m4wd | mismo problema que ex8_1_7, con otras cotas; se conserva ex8_1_7 por sha256 |
| v2 | ex5_2_2_case1 | mismo problema que haverly (pooling de Haverly, caso 1, óptimo −400); se conserva haverly por sha256 |
| — | ninguna | el límite de 3 por familia no excluyó ninguna |

La exclusión de **ex3_1_1** es la más importante. ex7_2_3 es la instancia de desarrollo con el mayor efecto de V2:
V1 no la resuelve en 60 s; V2 y V2-N, en 8-11 s. La versión 1 no la detectó porque solo comparaba nombres.

**Estrato E (16 instancias)**. "Fam. dev." indica si la familia incluye instancias de desarrollo. Celdas y tiempo
son de V1, semilla 1.

| Instancia | Familia | Fam. dev. | Celdas V1 | Tiempo V1 (s) | n | m | LP |
|---|---|---|---|---|---|---|---|
| ex5_2_4 | ex5_2 | no | 50 | 0,055 | 7 | 6 | 1,00 |
| ex2_1_10 | ex2_1 | **sí** | 52 | 0,260 | 20 | 10 | 1,00 |
| ex5_3_2 | ex5_3 | no | 54 | 0,543 | 22 | 16 | 1,00 |
| alkyl | alkyl | no | 54 | 0,131 | 14 | 7 | 1,00 |
| haverly | ex5_2 | no | 74 | 0,126 | 12 | 9 | 1,00 |
| hs071 | hs071 | no | 118 | 0,055 | 4 | 2 | 1,00 |
| ex2_1_3 | ex2_1 | **sí** | 122 | 0,109 | 13 | 9 | 0,84 |
| ex6_1_4 | ex6_1 | **sí** | 156 | 0,172 | 6 | 4 | 1,00 |
| launch | launch | no | 174 | 2,020 | 38 | 28 | 0,95 |
| ex8_5_3 | ex8_5 | **sí** | 200 | 0,183 | 5 | 4 | 0,97 |
| ex8_1_7 | ex8_1 | no | 378 | 0,293 | 5 | 3 | 0,96 |
| ex8_5_5 | ex8_5 | **sí** | 460 | 0,490 | 5 | 4 | 0,99 |
| ship-1 | ship | no | 590 | 0,444 | 10 | 15 | 1,00 |
| ex8_5_4 | ex8_5 | **sí** | 616 | 0,549 | 5 | 4 | 1,00 |
| ex2_1_6 | ex2_1 | **sí** | 640 | 0,740 | 10 | 5 | 0,88 |
| dualc1 | dualc1 | no | 994 | 9,413 | 9 | 215 | 1,00 |

En total: 16 instancias, **8 familias nuevas** (9 instancias) y **3 familias de desarrollo** (7 instancias:
ex2_1 ×3, ex6_1 ×1, ex8_5 ×3).

Advertencia: E es **fácil**. 15 de las 16 terminan en menos de 1 s con V1 y todas tienen entre 50 y 994 celdas.
Por eso el criterio principal son las celdas, y los tiempos cortos se miden con repeticiones (§6).

## 4. Reformulaciones y familias

**Grupo de reformulación**: el mismo problema escrito de otra forma. Se detecta de tres maneras.
1. **Nombre**: se quitan los sufijos `-<n>` y `-abs`. `bis`, `ter` y `fact` se quitan solo si el nombre resultante
   es otro archivo, para que `water` no se lea como `wa` + `ter`. El mismo nombre en otro directorio cuenta como el
   mismo problema.
2. **Estructura** (`struct_dups.py` → `struct_dups.txt`): se renombran las variables y se comparan objetivos y
   multiconjuntos de cotas en los 210 `.bch`.
3. **Óptimo de V1**: valores iguales dentro del 1 % en el cribado.

Los casos 2 y 3 se confirmaron leyendo los archivos:

| Grupo | Miembros | Evidencia |
|---|---|---|
| **ex7_2_3** (desarrollo) | ex7_2_3, ex7_2_3bis, **ex3_1_1** | mismas 8 variables y cotas, mismo objetivo `x1+x2+x3`. Las 3 restricciones geométricas de ex7_2_3, multiplicadas por x1·x6, x2·x7 y x3·x8, son las de ex3_1_1 |
| **ex8_5_2** (desarrollo) | ex8_5_2_1 (A), **blowup/ex8_5_2** | idénticos salvo las cotas inferiores (1e-10 frente a 1e-8) |
| ex8_1_7 | ex8_1_7, m4wd | mismas restricciones y objetivo; cotas [-5, 5] frente a [-1e8, 1e8] |
| ex5_2_2_case1 | ex5_2_2_case1, haverly | pooling de Haverly, caso 1, en dos formulaciones; óptimo −400 en ambas |
| water | water, water-abs, water1, water1-abs | mismo objetivo; las cotas coinciden de a pares |
| hhfair | hhfair, hhfair1 | mismo objetivo |

Coincidencias **descartadas** tras leer los archivos:
- hs071 frente a ex9_2_1/ex9_2_7: óptimo cercano a 17, pero tamaños 4×2 y 10×9;
- ex5_4_2 frente a ex3_1_1: mismo objetivo y cotas, pero valores finales de V1 distintos (≈ 7518 y ≈ 7055 en el
  cribado);
- ex8_4_1 frente a ex8_4_2: mismos datos con modelos distintos. Se tratan como la misma familia.

**Familia**: los nombres `exC_S_k` de GLOBALLib vienen del libro de Floudas et al. (1999), capítulo C, sección S;
su familia es `exC_S`. Los demás nombres forman su propia familia (su grupo). Los ajustes explícitos están en
`select_pool.py`: haverly → ex5_2, m4wd → ex8_1, qp1/qp2 → qp.

**Familias de desarrollo**: bearing, chem, ex14_2, ex2_1, ex6_1, ex6_2, ex7_2, ex7_3, ex8_4, ex8_5, himmel16, sambal
y schwefel5.

**¿Quedan reformulaciones o familias de desarrollo?**
- **Reformulaciones de instancias de desarrollo: ninguna**, ni en E ni en el pool D2.
- **Misma familia que el desarrollo: sí**:
  - en E, 7 de 16: ex2_1_10, ex2_1_3 y ex2_1_6 (programas cuadráticos de la misma sección que ex2_1_7/8/9, con otros
    datos); ex6_1_4 (como ex6_1_3bis); ex8_5_3, ex8_5_4 y ex8_5_5 (como ex8_5_1bis y ex8_5_2_1);
  - en el pool D2, 19 de 58 archivos: ex6_1_1, ex6_2_*, ex7_2_*, ex8_4_* y ex8_5_6.

  No se excluyen: son problemas distintos que nunca se corrieron con V2. Pero el criterio P5 exige que el
  resultado se sostenga **sin ellas**.

## 5. Estrato D2 (difíciles): pool, cribado F4-2a y selección

**Pool** (`selection.txt`): 58 archivos, 40 grupos y 30 familias. Está formado por:
- `unsolved/` (38) y `blowup/` (25), que nunca cribamos;
- los TIME_OUT del cribado de 30 s fuera de A ∪ B: ex8_4_5-1, ex8_4_5bis y polygon25;
- menos 11 archivos de grupos de desarrollo:
  - chem-1 y chembis, del grupo de chem (B);
  - ex6_1_3, del grupo de ex6_1_3bis (A);
  - blowup/ex2_1_7, ex2_1_9bis, ex7_3_5, ex8_4_4, ex8_4_4-1, ex8_5_1, ex8_5_1-1 y ex8_5_2.

**Error de la versión 1**: proponía chem-1, chembis y ex6_1_3 para D2, aunque su propia regla las excluía. Se
corrige aquí.

**F4-2a: cribado solo con V1.**
- `f4_run` congelado sin opciones, semilla 1, 60 s, 4 en paralelo, con `ulimit -v` de 3 GB por proceso.
- Sin registros y sin V2 ni V2-N.

**Clasificación de cada archivo**, solo con su resultado de V1:

| Resultado de V1 en F4-2a | Destino |
|---|---|
| TIME_OUT y LP ≥ 50 % de las decisiones | candidata D2 |
| SUCCESS con ≥ 50 celdas y LP ≥ 50 % | candidata para sumar a E |
| UNBOUNDED, INFEASIBLE, CRASH o límite de memoria, LP < 50 % o < 50 celdas | fuera |

**Selección**, mecánica y sin decisiones humanas después de ver el cribado:
1. Un representante por grupo entre los que califican: primero el nombre sin sufijo; si hay empate, el menor
   sha256.
2. **D2**: se recorren los representantes en orden de `sha256(nombre de archivo)` y se toma uno **por familia**,
   hasta 8.
3. **Adiciones a E**: todas las que califiquen, en orden sha256, respetando el máximo de 3 por familia en E (las 16
   actuales cuentan) y un máximo de 8 adiciones.
4. La lista y el sha256 de los resultados de F4-2a se congelan **antes** de correr V2 o V2-N sobre cualquiera de
   ellas.

**Hoy no se pueden nombrar las instancias de D2.** Dependen de F4-2a, que todavía no está autorizado. Lo que sí está
fijo hoy es el pool, el orden sha256 y la regla. Propuesta:
- autorizar F4-2a por separado;
- informar la lista resultante, que el equipo **verifica pero no elige**;
- después, autorizar las corridas principales (§15).

## 6. Protocolo (el común de F4-1)

| Elemento | Valor |
|---|---|
| Sistema | IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL; `DefaultOptimizerConfig`, precisión absoluta 1e-7 y relativa 1e-3 |
| Binario | uno solo: `f4_run` con sha `87518382…c29f` (`freeze_v2n.txt`). Si el contenedor se pierde, se recompila desde `54b3911` y se repite I1 (57/57) antes de seguir; el sha nuevo se registra |
| Semillas | 1, 2 y 3 |
| Límite de tiempo | E: 300 s. D2: **300 s** (decisión para el equipo; ver §15) |
| Corridas cronometradas | secuenciales, una a la vez, sin otros trabajos. Tríos (V1, V2, V2-N) con orden rotado (`run_timing.sh`); se registra `load1` |
| Tiempos cortos | si V1 tarda < 1 s en el cribado (14 de 16 en E), cada trío se repite 5 veces seguidas y el tiempo es la **mediana**. Las celdas deben coincidir en las 5 (control de determinismo). Si una corrida pasa de 10 s, ese trío deja de repetirse |
| Corridas con registro (mecanismo) | una por brazo, instancia y semilla, con `--log --dual-log`, 4 en paralelo, **nunca** a la vez que las cronometradas. Límite de tiempo: el mismo de las cronometradas |
| Memoria | `ulimit -v`: 8 GB por corrida cronometrada y 3 GB por corrida en paralelo. Superarlo cuenta como CRASH |
| CRASH | se repite una sola vez; si vuelve a fallar, ese brazo no resolvió esa semilla |
| Control V-c | celdas cronometradas = celdas con registro, en las corridas que terminan en ambas |
| Control I-E | V1 de `f4_run`, semilla 1, reproduce exactamente las celdas del cribado de F2 en las 16 de E, antes de medir |

## 7. Métricas

**Principal**: celdas, `r_s = celdas(V2-N)/celdas(V1)`, por semilla en que ambas terminan.
- Las celdas son deterministas e independientes de la carga de la máquina.

**Secundarias**:
- tiempo de CPU, `t_s`, y tiempo por celda;
- semillas resueltas por brazo y **fallos nuevos**: semilla en que V1 resuelve y V2-N no;
- en D2 al límite de tiempo: LB (`uplo`), UB (`loup`), si se encontró un factible, brecha relativa
  `g = (loup − uplo)/max(1, |loup|)` y celdas al límite;
- todo lo anterior también para V2-N/V2 y V2/V1.

**Mecanismo**, de las corridas con registro; descriptivas o alarmas:
- frecuencia de activación de V2-N, por bisección y por decisión con LP; casos (a)/(b); rescates que eligen y;
- caminos 1 (LP), 8 (rescate V2-N), 4 (SSR sin lvar), 3 (LP no óptimo) y 2 (caja no acotada);
- fracción de bisecciones de y, global y por franjas de profundidad;
- profundidad de las activaciones y celdas hasta el primer factible;
- variables originales ignoradas, con la definición de F4 §6.6;
- **modelo de error numérico**, como la prueba C1 de F4-0: x lineales por encima de ε, rescates que eligen una x
  lineal, y distribución de `ρ/(u·S)` frente a `R+2`.

  **El término `R+2` del error de SoPlex es una estimación, no una cota demostrada**: en F4-0 se superó en el
  0,21 % de las decisiones. Solo la parte `2(m+4)u·w·S`, el redondeo de nuestro propio cálculo, es una cota.

## 8. Unidad de análisis: instancias y familias, no semillas

- Por instancia: `R_i` = media geométrica (GM) de `r_s` sobre las semillas en que ambas terminan. Hacen falta al
  menos 2.
- Las 3 semillas son **mediciones repetidas** de la misma instancia, no problemas independientes. Se informa
  cuántos árboles distintos hay por instancia y brazo; en F4-1, a menudo 2 de 3 eran iguales.
- **S** = instancias de E ∪ D2 en que V1 y V2-N terminan las 3 semillas. `GM_cells(S)` = GM de `R_i` sobre S.
  Lo mismo para el tiempo.
- **IC 95 %**: bootstrap por conglomerados de **familia**. Se remuestrean familias con reemplazo y se toman todas
  sus instancias; 10 000 remuestreos, semilla 2026, percentiles 2,5 y 97,5. Así, ni las semillas ni las instancias
  de una misma familia cuentan como independientes.
- **Resultados que se informan**: por instancia y semilla (estado, celdas, tiempo, LB, UB y brecha), por familia
  (GM de `R_i`), por estrato (E, D2, y E con familias nuevas o de desarrollo) y agregados.
- **Sensibilidad prerregistrada, regresión a la media**: E y D2 se eligieron con V1 en la semilla 1. Se recalcula
  todo con las semillas 2 y 3 solamente. Si eso cambia de lado un umbral de P1, se informa.

## 9. TIME_OUT y problemas no resueltos

- **E**, donde V1 resolvió en el cribado:
  - V2-N con TIME_OUT o CRASH repetido en una semilla en que V1 resuelve es un **fallo nuevo** (P3a). Esa semilla
    no entra en `R_i`. Se informa la cota `celdas_al_límite/celdas_V1`, que es un **mínimo** de la regresión real;
  - si V1 no resuelve y V2-N sí, cuenta como victoria y se informa aparte.
- **D2**, comparación por semilla:
  1. resuelve frente a no resuelve: gana el que resuelve;
  2. ambos resuelven: `r_s < 0,95` es victoria y `> 1,05` es derrota;
  3. ninguno resuelve:
     - si solo uno tiene un factible (`loup` finito), gana ese;
     - si ambos lo tienen, se compara `g`: victoria si es menor en más de 1 % relativo (y más de 1e-9), derrota si
       es mayor en igual medida, empate en otro caso;
     - si ninguno lo tiene, se compara la LB con la misma tolerancia.

  Por instancia, victoria si gana en ≥ 2 de 3 semillas y derrota si pierde en ≥ 2.
- **Estado incompatible**, alarma **X**: un brazo informa INFEASIBLE o UNBOUNDED donde otro encontró solución, o dos
  corridas resueltas dan intervalos `[uplo, loup]` disjuntos. Indica un error, no un resultado de rendimiento: se
  detiene el análisis de esa instancia y se informa.

## 10. Criterios (fijados antes de los datos)

Comparación principal: V2-N frente a V1.

| Criterio | Definición | Umbral |
|---|---|---|
| **P1**, principal | `GM_cells(S)` e IC 95 % por familias | GM ≤ 0,95 **y** extremo superior del IC < 1,00 |
| **P2** | `GM_time(S)`, con mediana de repeticiones en los tiempos cortos | ≤ 1,00 |
| **P3**, robustez | (a) fallos nuevos en E; (b) instancias con `R_i` > 2,0; (c) instancias con `R_i` > 1,5 | (a) 0; (b) 0; (c) ≤ 1 |
| **P4**, amplitud | familias ganadas (GM de familia < 0,95) frente a perdidas (> 1,05) | ganadas > perdidas |
| **P5**, familias nuevas | `GM_cells` en las instancias de S de familias sin instancias de desarrollo (hay 9 en E) | ≤ 1,00 |
| **P6**, D2 | (a) semillas resueltas en D2; (b) victorias y derrotas por instancia (§9) | (a) V2-N ≥ V1; (b) victorias ≥ derrotas |

**Alarmas** (deben estar vacías para APOYADO):
- **Y**, exceso costoso de y: una instancia con fracción de y ≥ 50 % y `R_i` > 1,05;
- **V**, variable ignorada nueva (F4 §6.6) en una instancia con `R_i` > 1,05;
- **N**, modelo numérico: algún rescate elige una x estructuralmente lineal, o alguna x lineal supera ε;
- **X**, estado incompatible (§9).

**Veredicto**:

| Veredicto | Condición |
|---|---|
| **APOYADO** | P1-P6 sin alarmas, con \|S\| ≥ 8 y \|D2\| ≥ 3. Si \|D2\| < 3: **APOYADO SOLO EN INSTANCIAS FÁCILES** |
| **NO APOYADO** | cualquiera de: `GM_cells(S)` ≥ 1,00; P3 violado; en D2, V2-N resuelve menos semillas que V1 **y** tiene más derrotas que victorias; alarma X |
| **INCONCLUSO** | cualquier otro caso. Por ejemplo, GM ≤ 0,95 con un IC que cruza 1; P4 o P5 sin cumplir; solo alarmas Y, V o N; \|S\| < 8 |

**Reglas generales**:
- Una alta frecuencia de cambios de variable, de activaciones o de bisecciones de y **no** es evidencia de mejora.
- APOYADO significaría "mejora en este conjunto independiente", **no** superioridad general sobre todo IbexOpt (§14).
- Pase lo que pase, no se ajustan V2-N, ε ni ningún criterio después de ver los datos.

## 11. V2-N frente a V2: qué aporta el umbral (secundario, no decide el veredicto)

- **A** = instancias de E ∪ D2 con al menos una activación de V2-N en las corridas con registro.
- **Predicción**, no criterio: A será chica. En F4-1 solo bearing activó V2-N.
- **Si A está vacía**: en estas instancias V2-N ≡ V2. F4-2 evalúa a V2, y el aporte del umbral fuera de bearing queda
  **sin evidencia**.
- **Si A no está vacía**: se informa `R_i(V2-N/V2)` en A y su GM.
  - **Favorable** si la GM es ≤ 0,95 y ninguna instancia de A tiene `R_i(V2-N/V2)` > 1,20.
  - **Desfavorable** si la GM es ≥ 1,05.
  - **Neutro** en otro caso.
  - Con menos de 3 instancias en A: **no evaluable**.
- Se informa también V2/V1 en todas las instancias, para ver si V2 sola reproduce el resultado.

## 12. Riesgos vigilados (lista del equipo → dónde se mide)

| Riesgo | Medida | Decide |
|---|---|---|
| Exceso de bisecciones de y | fracción de y por instancia y profundidad | alarma Y |
| Variables originales ignoradas | §6.6 de F4 en cada instancia | alarma V |
| Frecuencia de activación de V2-N | activaciones por decisión con LP; casos (a)/(b) | descriptivo; §11 |
| Frecuencia de respaldo SSR | camino 4 (y 3) por brazo | descriptivo |
| Regresiones importantes por instancia | `R_i` > 1,5 y > 2,0; fallos nuevos | P3 |
| Incumplimientos del modelo numérico | x lineales sobre ε; `ρ/(u·S)` > `R+2` (tasa y dónde) | alarma N (solo lo primero) |
| Celdas frente a tiempo real | P1 frente a P2; instancias con `R_cells` < 0,95 y `R_time` > 1,05; tiempo por celda | P2; descriptivo |
| Resueltos y cotas al límite | semillas resueltas, LB, UB y brecha | P6 |

## 13. Presupuesto computacional máximo

| Bloque | Corridas | Cota máxima | Estimación |
|---|---|---|---|
| F4-2a, cribado V1 | 58 × 60 s, 4 en paralelo | 58 min de CPU, ≤ 15 min de reloj | ≈ 15 min |
| E, cronometradas | ≤ 24 instancias (16 + ≤ 8) × 3 semillas × 3 brazos (× 5 si son cortas) | 24·9·300 s = 18 h (todas al límite) | ≈ 10 min |
| E, con registro | ídem, una vez, en paralelo | ≤ 4,5 h | ≈ 5 min |
| D2, cronometradas | ≤ 8 × 3 × 3 = 72 × 300 s | **6 h** | ≈ 6 h (casi todas agotan el tiempo) |
| D2, con registro | 72 × 300 s, de a 4 | 1,5 h | ≈ 1,5 h |
| **Total** | | **≈ 30 h** (cota dura) | **≈ 8 h** de reloj |

- **Recursos**: memoria ≤ 12 GB a la vez; disco ≤ 5 GB, estimado 1-2 GB comprimido; 4 núcleos.
- **Reglas**:
  - no hay corridas adicionales ni ampliación del presupuesto;
  - las cotas son de peor caso, si todo llegara al límite;
  - si el contenedor se reinicia, se reanuda desde el último trío completo, que queda escrito en `results/`, y se
    exportan los datos al final de cada bloque.
- **Con D2 a 60 s** (alternativa de §15): D2 baja a 1,2 h + 0,3 h, y el total estimado a ≈ 2 h.

## 14. Limitaciones conocidas de antemano

1. **Población limitada**: instancias en las que LSmear usa su LP en ≥ 50 % de las decisiones. En las demás,
   V1 = V2 = V2-N por construcción (por ejemplo, ex8_4_5bis). La conclusión no se extiende a todo IbexOpt.
2. **E es fácil** (50-994 celdas) y D2 tendrá a lo sumo 8 instancias: los efectos chicos pueden no detectarse.
3. **Familias compartidas**: 7 de 16 instancias de E son de familias de desarrollo. P5 y el bootstrap por familias
   lo controlan, pero no lo eliminan.
4. **Selección condicionada en V1, semilla 1**: puede haber regresión a la media. Hay una sensibilidad con las
   semillas 2 y 3 (§8).
5. **Una sola máquina y un solo binario**: el tiempo de CPU en corridas de milisegundos es ruidoso, aun con medianas.
6. **Fuera del pool**:
   - `coconutbenchmark-library2`: está en formato `.nl`, que el runner no lee; además ya contiene ex2_1_7, ex2_1_8,
     dualc1 y launch;
   - `benchs-unconstrainedoptim` (180, sin restricciones): es otra clase de problemas (§15).
7. El término `R+2` de ε no es una cota. La alarma N es una verificación real en instancias nuevas.

## 15. Decisiones que necesitan al equipo

1. **Límite de tiempo de D2: 300 s (recomendado) o 60 s.**
   - F4-1 usó 60 s en D.
   - Recomiendo 300 s porque separa el umbral de **selección** (V1 no resuelve en 60 s) del de **resultado**.
     Con 60 s, la semilla 1 de V1 está condicionada a fallar, lo que favorece a V2-N en el conteo de resueltas.
   - Costo de 300 s: ≈ 7,5 h, frente a ≈ 1,5 h.
2. **Autorización en dos pasos (recomendada)**:
   - (i) F4-2a (solo V1) e informe de la lista D2 congelada, sin poder modificarla;
   - (ii) corridas principales.

   La alternativa es autorizar todo de una vez.
3. **P3c**: ¿se tolera una instancia con 1,5 < `R_i` ≤ 2,0 para APOYADO, o ninguna?
4. **`benchs-unconstrainedoptim`**: recomiendo dejarlo fuera de F4-2. Es una clase distinta: la mayoría son
   funciones de prueba escalables, con familias de hasta 16 variantes, y el LP de LSmear queda casi vacío sin
   restricciones. Si interesa, mejor como estudio aparte.

## 16. Cambios respecto de la versión 1 (`e309084`)

1. **E pasa de 19 a 16**, por la detección estructural de reformulaciones (§3, §4):
   - se excluye **ex3_1_1**, que es ex7_2_3 (desarrollo);
   - m4wd ≡ ex8_1_7 y ex5_2_2_case1 ≡ haverly: se conserva uno de cada par.
2. **D2**: la versión 1 incluía chem-1, chembis (grupo de chem, B) y ex6_1_3 (grupo de ex6_1_3bis, A), que su propia
   regla excluía. Se quitan. También se excluye blowup/ex8_5_2, que equivale a ex8_5_2_1 (A).
3. **D2**: como máximo una instancia por familia y una por grupo. Antes solo había un límite de 8.
4. **Sensibilidad por familias**: la versión 1 solo quitaba ex2_1 y ex8_5. Ahora P5 cubre todas las familias de
   desarrollo, incluida ex6_1 (ex6_1_4), y además es un criterio.
5. Bootstrap por **familias**, no por instancias, y semillas tratadas como medidas repetidas (§8).
6. **Criterios nuevos o precisados**:
   - P3 con cortes 1,5 y 2,0 y 0 fallos nuevos en E;
   - P4 por familias;
   - P6 con reglas explícitas para comparar corridas que agotan el tiempo;
   - alarmas N y X;
   - veredicto limitado si D2 < 3.
7. **Protocolo**:
   - repeticiones con mediana para los tiempos cortos;
   - corridas con registro de D2 hasta 300 s;
   - límites de memoria;
   - control I-E;
   - reanudación tras un reinicio.
8. Presupuesto recalculado: cota dura de ≈ 30 h y estimación de ≈ 8 h.
9. Se documenta la auditoría de contacto. También se reconoce un contacto indirecto: los registros de V1 de las
   candidatas entraron en el diagnóstico agregado de F1.

## Archivos (`f42_design/`, solo lectura de datos existentes; no ejecutan IBEX)

| Archivo | Qué hace |
|---|---|
| `select_pool.py` → `selection.txt` | aplica la regla de E, arma el pool D2, grupos, familias y orden sha256 |
| `contact_audit.py` → `contact_audit.txt` | busca cada instancia en los datos de todas las fases |
| `struct_dups.py` → `struct_dups.txt` | barrido estructural de duplicados en los `.bch` |

Reproducir, desde `experiments/`:

```bash
python3 -I lsmear_f4/f42_design/select_pool.py ../benchs/optim > lsmear_f4/f42_design/selection.txt
```

```bash
python3 -I lsmear_f4/f42_design/struct_dups.py ../benchs/optim > lsmear_f4/f42_design/struct_dups.txt
```

`contact_audit.py` recibe como argumentos los nombres de las instancias de `selection.txt`.
