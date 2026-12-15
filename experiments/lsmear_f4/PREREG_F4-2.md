# PREREG_F4-2: evaluación independiente de V2-N (prerregistro)

- **Fecha**: 2026-12-14. Escrito **antes** del cribado F4-2a y antes de cualquier corrida de F4-2. El sha256 de esa
  versión 1 (`0f10d461…97bb`, commit `3583936`) está en `prereg_hashes_f42.txt`.
- **Enmienda 1**: 2026-12-15, §8bis. Escrita después de F4-2a (solo V1) y **antes** de cualquier corrida con V2 o
  V2-N sobre las instancias de F4-2, a pedido del equipo. Agrega análisis descriptivos y precisiones de
  implementación; no cambia la lista congelada, P1-P6, las alarmas, el veredicto ni V2-N. El sha256 de esta versión
  y de los archivos de la etapa 2 está en `prereg_hashes_f42_etapa2.txt`.
- **Base**: `F4-2_DISENO.md` versión 2 (commit `4d2a96d`), revisada y aprobada por el equipo con las decisiones de
  §0. Donde este documento y el diseño difieran, manda este documento.
- **Código congelado**: V2-N, ε, contractores, buffer, partición, criterios de parada y binario no cambian
  (`freeze_v2n.txt`: sha `875183823986d274…c29f`; código en `54b3911`). LSmear original sigue siendo el
  comportamiento por defecto.

## 0. Decisiones del equipo

1. **Límite de tiempo**: 300 s en la evaluación principal de D2 y 60 s en el cribado F4-2a. E: 300 s.
2. **Dos etapas**:
   - **etapa 1**: F4-2a, solo con V1. Termina con la lista congelada, que el equipo revisa. **Es la única
     autorizada**;
   - **etapa 2**: corridas V1/V2/V2-N. Necesita una autorización nueva.
3. **Tolerancia de P3**:
   - ningún fallo nuevo en E;
   - ninguna instancia con `R_i` > 2,0;
   - como máximo una instancia con 1,5 < `R_i` ≤ 2,0.
4. **Exclusiones**: quedan fuera de F4-2 los problemas sin restricciones (`benchs-unconstrainedoptim`) y
   `coconutbenchmark-library2`, que está en formato `.nl` y el runner no lee.

## 1. Pregunta y brazos

¿Reduce V2-N el trabajo de LSmear original (V1) sin regresiones importantes, en instancias que no participaron en el
desarrollo de V2 ni de V2-N?

| Brazo | Opción del runner | Papel |
|---|---|---|
| V1 | ninguna | referencia |
| V2-N | `--v2n` | **comparación principal: V2-N/V1** |
| V2 | `--v2` | secundario: V2-N/V2 aísla el aporte del umbral |

## 2. Desarrollo, contacto previo y etiquetas

- **Desarrollo**: A ∪ B (24 instancias; F2a calculó puntajes V2 pasivos sobre ellas), sus grupos de reformulación y
  sus familias. Las definiciones están en `F4-2_DISENO.md` §4 y su código en `f42_design/f42_lib.py`.
- **Ninguna instancia candidata tuvo contacto con V2 ni con V2-N**, ni siquiera pasivo
  (`f42_design/contact_audit.txt`).
- **Cada instancia lleva tres etiquetas**, que se informan siempre por separado:
  1. **estrato**:
     - E-diseño: las 16 de §3;
     - E-adición: las que se suman a E en F4-2a;
     - D2;
  2. **familia**:
     - **conocida**: tiene instancias de desarrollo (bearing, chem, ex14_2, ex2_1, ex6_1, ex6_2, ex7_2, ex7_3, ex8_4,
       ex8_5, himmel16, sambal, schwefel5);
     - **nueva**: todas las demás;
  3. **contacto previo con V1**: "sí" si antes de F4-2 la instancia tuvo corridas de V1 en algún cribado:
     - E1 (estado, celdas y registro por bisección con puntajes de V1);
     - F2 (base y C1 sin efecto);
     - además, sus registros entraron en el **diagnóstico agregado de V1 de F1**.

     Son 19 instancias: las 16 de E-diseño, más ex8_4_5-1, ex8_4_5bis y polygon25. El cribado F4-2a no cuenta como
     contacto previo: es parte de la selección.

## 3. Estrato E-diseño (16, congelado)

`f42_design/instances_E16.txt`, con la regla de `F4-2_DISENO.md` §3:

- ex5_2_4, ex2_1_10, ex5_3_2, alkyl, haverly, hs071, ex2_1_3, ex6_1_4,
- launch, ex8_5_3, ex8_1_7, ex8_5_5, ship-1, ex8_5_4, ex2_1_6, dualc1.

**Familias**:
- nuevas: ex5_2 (2), ex5_3, alkyl, hs071, launch, ex8_1, ship y dualc1;
- conocidas: ex2_1 (3), ex6_1 (1) y ex8_5 (3).

## 4. Etapa 1: cribado F4-2a (única etapa autorizada)

### 4.1 Qué se corre

`run_f42a.sh <f4_run>`:
- verifica que el sha del binario sea el de `freeze_v2n.txt`;
- se niega a sobrescribir resultados: el cribado se corre **una sola vez**.

| Elemento | Valor |
|---|---|
| Programa | `f4_run` congelado, **sin** `--v2` ni `--v2n` y sin registros, o sea, V1 |
| Instancias | pool D2: 58 archivos (`f42_design/instances_F42a_pool.txt`); control I-E: las 16 de E-diseño |
| Semilla y límite | semilla 1; 60 s de CPU (el límite de IBEX mide CPU con `getrusage`) |
| Paralelismo | 4 procesos (`run_f4.sh`) |
| Memoria | `ulimit -v` de 3 GB por proceso. Superarlo termina la corrida, que cuenta como CRASH |
| Salidas | `results/f42a_pool_s1_t60.tsv`, `results/f42a_IE_s1_t60.tsv`, `results/f42a_log.txt` |

`f42a_select.py` comprueba que ninguna línea tenga `v2=1`, `v2n=1`, activaciones de V2-N, otra semilla u otro
límite.

### 4.2 Clasificación de cada archivo del pool (exhaustiva)

`LP = lsm_lp_used / lsm_vtb`: fracción de las decisiones de LSmear tomadas con el LP. Si `lsm_vtb` = 0, LP = 0.

| Resultado de V1 | Clase |
|---|---|
| TIME_OUT y LP ≥ 0,50 | candidata D2 |
| SUCCESS con ≥ 50 celdas y LP ≥ 0,50 | candidata a E-adición |
| TIME_OUT con LP < 0,50 | fuera: V1 ≈ V2 ≈ V2-N |
| SUCCESS con < 50 celdas, o con LP < 0,50 | fuera |
| INFEASIBLE, NO_FEASIBLE_FOUND, UNBOUNDED_OBJ, UNREACHED_PREC, CRASH (incluido el límite de memoria) o cualquier otro estado | fuera, sin repetir |

### 4.3 Selección (mecánica; `f42_design/f42a_select.py`)

1. **Un representante por grupo de reformulación** entre los archivos que califican, en cualquiera de las dos
   clases: primero el nombre sin sufijo; si hay empate, el menor `sha256(nombre de archivo)`. Su clase define su
   estrato.
2. **D2**: se recorren los representantes de clase D2 por `sha256` creciente. Se toma uno si su familia aún no está
   en D2, hasta **8**.
3. **E-adición**: se recorren los representantes de clase E por `sha256` creciente. Se toma uno si su familia tiene
   menos de **3** instancias en E (las 16 cuentan), hasta **8** adiciones.

**Criterios de inclusión de las E-adiciones.** Son los mismos de E-diseño:
- SUCCESS con ≥ 50 celdas;
- LP de LSmear ≥ 50 % de las decisiones;
- fuera de A ∪ B y de los grupos de desarrollo;
- un representante por grupo;
- ≤ 3 por familia.

Única diferencia: E-diseño se tomó del cribado de F2 (30 s) y las adiciones salen de F4-2a (60 s). Esa diferencia
queda en la etiqueta de estrato.

### 4.4 Control I-E

Las 16 de E-diseño, corridas en F4-2a, deben reproducir **exactamente** el cribado de F2: estado SUCCESS y las
mismas celdas, `uplo` y `loup`. Si alguna no lo hace:
- se informa;
- la etapa 2 no se propone hasta explicarlo;
- la lista E-diseño no se cambia.

### 4.5 Congelamiento y revisión

- `f42a_select.py` escribe en `f42_design/frozen/`:
  - `frozen_F42a.tsv`: todas las instancias, con resultado de V1, clase, decisión, motivo y etiquetas;
  - `instances_E_final.txt` e `instances_D2.txt`;
  - `frozen_F42a.txt`: informe con el sha256 de entradas y salidas.
- La lista congelada se commitea **antes** de cualquier corrida con V2 o V2-N.
- El equipo **verifica** que la regla se aplicó bien, pero **no elige ni cambia** instancias. Si aparece un error
  de implementación, se corrige el script, no la regla ni el cribado; se vuelve a generar la lista y se documenta.
- Si D2 queda con menos de 3 instancias, el veredicto posible se limita: ver §7.

### 4.6 Presupuesto de la etapa 1

- 74 corridas con 60 s como máximo: 74 min de CPU como máximo y unos 20 min de reloj, en paralelo de a 4.
- Disco: unos KB, porque no hay registros.

## 5. Etapa 2 (no autorizada; queda fijada ahora)

**Protocolo** (`F4-2_DISENO.md` §6):
- IBEX 2.8.8 Release, SoPlex 4.0.2, GAOL, `DefaultOptimizerConfig` (precisión absoluta 1e-7, relativa 1e-3);
- semillas 1, 2 y 3;
- un solo binario congelado;
- límites de 300 s en E y 300 s en D2.

**Corridas cronometradas**:
- secuenciales, en tríos (V1, V2, V2-N) con orden rotado, sin otros trabajos;
- se registra `load1`;
- límite de memoria de 8 GB.

**Tiempos cortos**:
- si V1 tardó < 1 s en su cribado, cada trío se repite 5 veces seguidas y se usa la **mediana** del tiempo;
- las celdas deben coincidir en las repeticiones;
- un trío deja de repetirse si una corrida pasa de 10 s.

**Corridas con registro** (`--log --dual-log`):
- una por brazo, instancia y semilla;
- 4 en paralelo, nunca a la vez que las cronometradas;
- mismo límite de tiempo y 3 GB de memoria.

**CRASH**: se repite una vez; si vuelve a fallar, ese brazo no resolvió.

**Controles**:
- **V-c**: celdas cronometradas = celdas con registro;
- **determinismo** en las repeticiones.

**Análisis**:
- `f42_analyze.py` se escribe y se registra su sha256 **antes** de la primera corrida con V2 o V2-N;
- se prueba solo con datos de F4-1;
- implementa exactamente §6-§9;
- después solo se admiten correcciones de implementación, documentadas, nunca de criterios.

## 6. Definiciones y aclaraciones

**6.1 Resolver.** Una corrida **resuelve** si y solo si su estado es SUCCESS.
- TIME_OUT, UNREACHED_PREC, NO_FEASIBLE_FOUND, INFEASIBLE, UNBOUNDED_OBJ y CRASH repetido son **no resuelve**.
- INFEASIBLE o UNBOUNDED_OBJ en un brazo cuando otro resolvió activan además la alarma X (6.9).

**6.2 Razones por semilla.** Si V1 y V2-N resuelven la semilla s:
- `r_s = celdas(V2-N)/celdas(V1)`;
- `t_s = tiempo(V2-N)/tiempo(V1)`, con la mediana de las repeticiones cuando las hay.

Igual para V2-N/V2 y V2/V1.

**6.3 Razón de celdas por instancia para P3.**
- `R_i = exp(media de ln r_s)` sobre **todas** las semillas en que ambos resuelven, aunque sea una sola.
- Si es una sola, se marca.
- Si ninguna semilla resuelven ambos, no hay `R_i`: los fallos los cubren P3a (en E) y P6 (en D2).
- **Aclaración respecto del diseño**, que pedía al menos 2 semillas: con una sola semilla ya se cuenta para
  detectar regresiones. Es más estricto y evita que una regresión en una instancia difícil resuelta una sola vez
  pase inadvertida.

**6.4 Conjunto S y la razón de P1, P2, P4 y P5.**
- S = instancias de E ∪ D2 en que V1 y V2-N resuelven las **3** semillas.
- Para cada i de S, `R_i` es la media geométrica (GM) de las 3 razones.
- `GM_cells(S) = exp(media de ln R_i)`: cada instancia pesa lo mismo y las semillas no son observaciones
  independientes.
- `GM_time(S)` se calcula igual con `t_s`.

**6.5 IC 95 % de P1: bootstrap por conglomerados de familia.**
1. Sean F_1, …, F_K las familias con al menos una instancia en S.
2. Cada réplica sortea K familias con reemplazo y junta **todas** las instancias de las familias sorteadas,
   repitiendo las de familias sorteadas más de una vez.
3. En cada réplica se calcula `exp(media de ln R_i)` sobre ese multiconjunto.
4. Se hacen B = 10 000 réplicas con `numpy.random.default_rng(2026)`. El IC son los percentiles 2,5 y 97,5
   (`numpy.percentile`, interpolación lineal).
5. Si K < 5, P1 **no se cumple**: hay muy pocas familias para un IC confiable.

**6.6 Celdas de corridas no resueltas.**
- **Nunca** se comparan ni entran en razones ni en criterios. Al límite de tiempo, las celdas miden velocidad
  por celda, no avance.
- Se informan solo como descripción: celdas al límite y celdas por segundo.

**6.7 Un brazo resuelve y el otro no.**
- **En E**: si V1 resuelve la semilla y V2-N no, es un **fallo nuevo** (P3a). Esa semilla no entra en `R_i` y se
  informa la cota `celdas_al_límite(V2-N)/celdas(V1)`, que es un **mínimo** de la regresión. El caso contrario es
  una victoria de V2-N y se informa.
- **En D2**: gana la semilla el que resuelve (6.8).

**6.8 Comparación en D2, por semilla.**
1. Uno resuelve y el otro no: gana el que resuelve.
2. Ambos resuelven (instancia difícil resuelta por los dos):
   - `r_s` < 0,95 es victoria, > 1,05 es derrota, y empate en otro caso;
   - `r_s` entra en `R_i` (P3);
   - si ambos resuelven las 3 semillas, la instancia entra en S (P1, P2, P4 y P5).
3. Ninguno resuelve:
   - (a) si solo uno encontró un factible (`loup` finito), gana ese;
   - (b) si ambos lo encontraron, se compara `g = (loup − uplo)/max(1, |loup|)`: victoria si
     `g_V2N < g_V1 − max(0,01·g_V1, 1e-9)`, derrota en el caso simétrico, empate en otro caso;
   - (c) si ninguno lo encontró, se compara `uplo` con la tolerancia `max(1e-6·max(1, |uplo_V1|), 1e-9)`; más alto
     es mejor.

**Por instancia**: victoria si gana en ≥ 2 de 3 semillas, derrota si pierde en ≥ 2, y empate en otro caso.

**6.9 Alarma X (estado incompatible).** Se activa en cualquiera de estos casos:
- un brazo da INFEASIBLE o UNBOUNDED_OBJ donde otro resolvió;
- dos corridas resueltas de la misma instancia dan intervalos `[uplo, loup]` disjuntos.

NO_FEASIBLE_FOUND no prueba infactibilidad: es "no resuelve", no X. Con X se detiene el análisis de esa instancia y
se informa.

## 7. Criterios y veredicto (V2-N frente a V1)

| Criterio | Definición | Umbral |
|---|---|---|
| **P1** | `GM_cells(S)` (6.4) e IC 95 % (6.5) | GM ≤ 0,95 **y** extremo superior < 1,00 |
| **P2** | `GM_time(S)` | ≤ 1,00 |
| **P3** | (a) fallos nuevos en E (6.7); (b) instancias con `R_i` > 2,0 (6.3); (c) instancias con 1,5 < `R_i` ≤ 2,0 | (a) 0; (b) 0; (c) ≤ 1 |
| **P4** | familias de S con GM de familia < 0,95 (ganadas) frente a > 1,05 (perdidas) | ganadas > perdidas |
| **P5** | `GM_cells` sobre las instancias de S de **familias nuevas** | ≤ 1,00, con ≥ 4 instancias; si hay menos, no se cumple |
| **P6** | D2: (a) semillas resueltas; (b) victorias y derrotas por instancia (6.8) | (a) V2-N ≥ V1; (b) victorias ≥ derrotas |

**Alarmas** (deben estar vacías para APOYADO):
- **Y**: fracción de y ≥ 50 % y `R_i` > 1,05;
- **V**: variable original ignorada nueva (F4 §6.6) y `R_i` > 1,05;
- **N**: algún rescate elige una x estructuralmente lineal, o alguna x lineal supera ε;
- **X**: estado incompatible (6.9).

**Veredicto**:

| Veredicto | Condición |
|---|---|
| **APOYADO** | P1-P6, sin alarmas, \|S\| ≥ 8 y \|D2\| ≥ 3. Si \|D2\| < 3: **APOYADO SOLO EN INSTANCIAS FÁCILES** |
| **NO APOYADO** | cualquiera de: `GM_cells(S)` ≥ 1,00; P3 violado; en D2, V2-N resuelve menos semillas que V1 **y** tiene más derrotas que victorias; alarma X |
| **INCONCLUSO** | cualquier otro caso |

- Una alta frecuencia de cambios de variable, de activaciones o de bisecciones de y **no** es evidencia de mejora.
- APOYADO significaría "mejora en este conjunto independiente", **no** superioridad general sobre todo IbexOpt.

## 8. Informe

- **Por instancia y semilla**: estado, celdas, tiempo, LB, UB, brecha y contadores.
- **Por instancia**: `R_i` y su número de semillas.
- **Por familia**: GM.
- **Por estrato**: E-diseño, E-adición y D2.
- **Agregados**: P1-P6.
- **Separaciones siempre presentes**:
  - **familias conocidas frente a nuevas**;
  - **con frente a sin contacto previo con V1** (§2). Este contraste es descriptivo: E-diseño tiene contacto en
    sus 16 instancias.
- **Sensibilidad**: todo lo anterior con las semillas 2 y 3 solamente, porque la selección usó V1 con la semilla 1.
  Se informa si cambia algún umbral.
- **Mecanismo**: activaciones de V2-N, caminos (SSR), fracción de y por profundidad, variables ignoradas y modelo de
  error numérico.

  El término `R+2` del error de SoPlex se informa como **estimación**, no como cota: solo `2(m+4)u·w·S` está
  demostrado.

## 8bis. Enmienda 1 (2026-12-15): análisis descriptivos y precisiones, antes de la etapa 2

Escrita después del cribado F4-2a, en el que solo corrió V1, y **antes** de cualquier corrida con V2 o V2-N sobre E o
D2. El equipo aprobó la lista congelada y pidió estos análisis por el peso de las familias conocidas en E
(3 instancias de ex7_2, la familia de ex7_2_3). **No cambian** la lista, P1-P6, las alarmas, el veredicto ni V2-N.

### 8bis.1 Análisis descriptivos (no modifican el veredicto oficial)

Se informan junto al veredicto, rotulados como descriptivos. Usan S, `R_i` y el bootstrap de §6.4-§6.5.

| Análisis | Definición |
|---|---|
| **D-1** GM con igual peso por familia | Para cada familia f con instancias en S, `GM_f = exp(media de ln R_i, i ∈ S ∩ f)`. D-1 = `exp(media de ln GM_f sobre las familias)`. IC 95 % con el bootstrap de 6.5, promediando las familias sorteadas en lugar de las instancias |
| **D-2** P1 solo con familias nuevas | `GM_cells` sobre S ∩ familias nuevas e IC 95 % con el bootstrap de 6.5 sobre esas familias. Si hay menos de 5 familias nuevas en S, el IC se marca "poco fiable" |
| **D-3** sensibilidad sin ex7_2 | `GM_cells` sobre S sin las instancias de la familia ex7_2, con su IC 95 % (6.5); cociente con la GM principal; fracción de `Σ ln R_i` que aporta ex7_2. Como referencia, la misma exclusión para cada familia de S ("dejar una familia fuera"), ordenada por efecto |

Ningún resultado de D-1, D-2 o D-3 cambia P1-P6 ni el veredicto de §7.

### 8bis.2 Conjunto S y corridas que no terminan (confirmación de §6, sin cambios)

- **S** se define por los resultados: instancias de E ∪ D2 en que V1 y V2-N **resuelven** (SUCCESS) las 3 semillas
  en las corridas cronometradas (6.1, 6.4). No puede listarse antes de correr; las 32 instancias congeladas son
  candidatas.
  - En E, V1 resolvió las 24 en el cribado en a lo sumo 11 s: entran en S salvo que V1 o V2-N no resuelvan alguna
    semilla.
  - En D2, V1 no resolvió ninguna en 60 s: entra en S solo si ambos brazos resuelven las 3 semillas en 300 s.
  - Una instancia con alarma X sale de S y de todos los criterios, y se informa (6.9; X lleva a NO APOYADO).
- **Corridas que no terminan** (TIME_OUT, CRASH repetido u otro estado distinto de SUCCESS):
  - sus celdas **nunca** se comparan ni entran en razones (6.6);
  - en E, si V1 resuelve la semilla y V2-N no, es un fallo nuevo (P3a), con la cota mínima
    `celdas_al_límite(V2-N)/celdas(V1)`; el caso contrario es una victoria de V2-N y se informa (6.7);
  - en D2, cada semilla se decide por 6.8: resuelve > tiene factible > brecha g > `uplo`.

### 8bis.3 Precisiones de implementación (no son criterios; se fijan antes de ver datos)

1. **Corridas cronometradas** (`run_timing_f42.sh`, lanzado por `run_f42b.sh`):
   - una a la vez y sin otros trabajos, con `ulimit -v` de 8 GB, en tríos V1/V2/V2-N con orden rotado como en F4-1;
     el contador de tríos sigue de E (0-71) a D2 (72-95);
   - instancias cortas: las 15 de E con tiempo de V1 < 1 s en el cribado (`frozen_F42a.tsv`, columna `tiempo_s`; para
     las 16 de E-diseño el cribado F2 da el mismo lado de 1 s), listadas en `f42_design/frozen/instances_E_short.txt`
     por `f42_design/f42b_lists.py`;
   - su trío se repite hasta 5 veces seguidas con el mismo orden, y deja de repetirse después de una repetición en
     la que alguna corrida pasa de 10 s o termina en CRASH;
   - tiempo = mediana de las repeticiones; estado, celdas, `uplo` y `loup` deben coincidir (control de
     determinismo; si no coinciden, se informa y se usa la primera repetición).
2. **CRASH**: la corrida se repite una vez, en seguida. Se guardan las dos líneas y vale la última.
3. **Reanudación**: cada repetición de un trío se escribe completa. Si el contenedor se reinicia, se omiten las ya
   escritas. Si se pierde el binario, se recompila desde `54b3911`, se repite I1 (57/57) y se registra el sha nuevo.
4. **Orden de las fases**: cronometradas E → cronometradas D2 → con registro (E y D2, 4 en paralelo, 3 GB,
   `run_f4.sh`). Las fases nunca se superponen. Las corridas con registro solo sirven para el mecanismo, el control
   V-c y las alarmas Y, V y N; los criterios usan las cronometradas.
5. **Bootstrap** (6.5 y 8bis.1): familias en orden alfabético; `rng = numpy.random.default_rng(2026)`, uno nuevo
   para cada IC; `idx = rng.integers(0, K, size=(10000, K))`; percentiles con `numpy.percentile` (lineal).
6. **Alarma X** (6.9): por instancia, con **todas** sus corridas (cronometradas y con registro, cualquier semilla y
   brazo). Intervalos disjuntos: `max uplo > min loup` entre las corridas que resuelven, sin tolerancia.
7. **Alarma Y**: fracción de bisecciones de y en las corridas con registro de V2-N, sumando las 3 semillas, y `R_i`
   de 6.3. Si la instancia no tiene `R_i`, Y no puede activarse y la fracción se informa igual.
8. **Alarma V**: definición de F4 §6.6 con las corridas con registro (`.var` y E1) y `R_i` de 6.3.
9. **Alarma N**: como la prueba C1 de F4-0, en todas las decisiones de todas las corridas con registro: x con
   `lin_r` = 1 sobre ε, x estructuralmente lineal (jacobiano de la primera decisión) sobre ε en las filas
   muestreadas, y rescates de V2-N que eligen una x lineal. La tasa de `ρ > (R+2)·u·S` se informa como estimación,
   no como cota.
10. **A** (§9): instancias con al menos una activación (`act_case` 1 o 2 en el registro dual) en alguna corrida con
    registro de V2-N. `R_i(V2-N/V2)` según 6.3.
11. **Sensibilidad con semillas 2 y 3** (§8): S, `R_i`, P1-P6 y alarmas recalculados solo con esas semillas. En D2,
    una instancia gana si gana las 2 semillas y pierde si pierde las 2. Se informa qué umbrales cambian de lado; el
    veredicto de esa variante es descriptivo.
12. **Árboles distintos**: número de valores distintos de celdas entre las semillas resueltas, por instancia y brazo.
13. **Análisis**: `f42_analyze.py` con `f42_manifest.json`. Se probó **solo** con datos de F4-1
    (`f42_design/test_f41_manifest.json`, y copias de esos datos con perturbaciones para ejercitar cada rama:
    repeticiones, CRASH, falta de corridas, alarma X y reglas de D2). Sobre los datos de F4-1 reproduce exactamente
    las razones por instancia, el mecanismo, las variables ignoradas y la prueba C1 de `f4_analyze.py` y
    `f40_verify.py`.

### 8bis.4 Presupuesto (sin cambios respecto de §10)

- Cronometradas: E ≈ 15-20 min (15 instancias cortas × 3 semillas × hasta 5 tríos; 9 largas, 1 trío cada una);
  D2 ≤ 72 × 300 s = 6 h.
- Con registro: ≈ 1,5-2 h, casi todo D2 (72 corridas de 300 s, 4 en paralelo).
- Cota dura de §10, sin ampliación.

## 9. V2-N frente a V2 (secundario)

Igual que `F4-2_DISENO.md` §11:
- A = instancias con al menos una activación de V2-N;
- **si A está vacía**, F4-2 evalúa en la práctica a V2;
- **si A no está vacía**:
  - favorable si la GM de V2-N/V2 en A es ≤ 0,95 y ninguna instancia pasa de 1,20;
  - desfavorable si la GM es ≥ 1,05;
  - neutro en otro caso;
  - no evaluable si A tiene menos de 3 instancias.

## 10. Presupuesto máximo de la etapa 2

| Bloque | Cota máxima | Estimación |
|---|---|---|
| E, cronometradas: ≤ 24 × 9 corridas, 300 s | 18 h | ≈ 10 min |
| E, con registro | 4,5 h | ≈ 5 min |
| D2, cronometradas: ≤ 72 × 300 s | 6 h | ≈ 6 h |
| D2, con registro | 1,5 h | ≈ 1,5 h |

- No hay corridas adicionales ni ampliación del presupuesto.
- Si el contenedor se reinicia, se reanuda desde el último trío completo.

## 11. Fuera de alcance

- Cambiar V2-N, ε o cualquier heurística o parámetro.
- Cualquier otra variante: V2-Guard, V3, C1, F2c, F2d.
- Ajustar criterios después de ver datos.
- Usar instancias de F3/F4-1 como evidencia.
- Problemas sin restricciones y `.nl`.

## 12. Archivos congelados con este prerregistro

Sus sha256 están en `prereg_hashes_f42.txt`:
- `PREREG_F4-2.md`;
- `run_f42a.sh` y `run_f4.sh`;
- `f42_design/f42_lib.py`, `f42a_select.py` y `select_pool.py`;
- `f42_design/instances_F42a_pool.txt` e `instances_E16.txt`;
- `freeze_v2n.txt`.

Con la enmienda 1 (§8bis), `prereg_hashes_f42_etapa2.txt` registra, antes de la primera corrida con V2 o V2-N, el
sha256 de: esta versión del prerregistro; `run_f42b.sh`, `run_timing_f42.sh` y `run_f4.sh`; `f42_analyze.py`,
`f42_manifest.json` y `f42_design/test_f41_manifest.json`; `f42_design/f42_lib.py` y `f42b_lists.py`; las listas y la
tabla congeladas de `f42_design/frozen/`, más `instances_E16.txt`; y `freeze_v2n.txt`. `run_f42b.sh` verifica todos
esos hashes y el del binario antes de cada fase.
