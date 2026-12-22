# F5-2: registro definitivo (composición, protocolo y procedimiento de análisis)

**Fecha**: 2026-12-22.

**Estado al registrar**: ninguna corrida de V2 sobre las instancias de F52_E ni de F53_E. Lo único observado sobre
ellas es el cribado con V1 (semilla 1, 60 s; F5-2a y F5-3a). Este documento, los scripts y sus hashes
(`registro_hashes_f52.txt`) se publican en `exp/lsmear-f5` **antes** de la primera corrida.

**Qué fija**: las decisiones del equipo del 2026-12-22 sobre `F5-2_DISENO.md` v2 (aceptado) y sobre el informe de
F5-3a. Donde este registro no dice nada, rige `F5-2_DISENO.md` v2. Donde lo precisa, rige este registro: las
precisiones se marcan **[precisión]** y ninguna depende de resultados de V2.

## 1. Naturaleza del estudio

- **Comparación**: solo V1 (LSmear por defecto, w·mag(N − r)) frente a V2 (w·mag(N), opción `--v2`), con el binario
  congelado de F4 y sin modificar ninguno de los dos.
- **Estudio de estimación y robustez, no confirmatorio.** El conjunto principal tiene K = 14 familias en R, menos de
  las 20 acordadas para un análisis confirmatorio de no inferioridad (decisión del equipo tras F5-3a). Se informan:
  - la estimación ρ̂ (razón de celdas V2/V1) y su IC;
  - la robustez: fallos nuevos, regresiones grandes y comportamiento en las instancias difíciles;
  - la coherencia entre sensibilidades.
- La matriz de veredictos de DISENO §4 se aplica y se informa como **«lectura registrada de la matriz»**. Describe
  dónde cae el IC, pero **no es una demostración** de no inferioridad ni de superioridad (§6.8).

## 2. Composición definitiva (opción B)

Script: `f52_compose.py`. Salidas: `results/f52/composition.csv` (una fila por instancia) y `composition.txt` (todas
las comprobaciones). No ejecuta IBEX ni lee ningún dato de V2.

### 2.1 Conjuntos

| Conjunto | Listas | Instancias | R | D | K(R), regla principal | Familias en D |
|---|---|---|---|---|---|---|
| **Principal** | F52_E | 34 | 17 | 17 | **14** | 14 |
| **Ampliado** (secundario) | F52_E + F53_E | 40 | 22 | 18 | 18 | 15 |

- **El análisis principal es siempre el del conjunto principal.** F53_E entra **solo** en el análisis secundario.
- **Se informan siempre los dos**, favorezca cuál favorezca a V2, con el mismo formato y en el mismo informe.
- **Las reservas F52_H (11) y F53_H (5) no se tocan.** Ninguna de sus instancias se ejecuta en F5-2 (lo comprueba I4,
  §5).
- **Listas congeladas** (sha256 comprobados por `f52_compose.py`):

| Lista | Instancias | sha256 |
|---|---|---|
| `f52a/lists/F52_E.txt` | 34 | `afed1fad…15ae15` |
| `f52a/lists/F52_H.txt` | 11 | `3ac93264…4fa8e` |
| `f53a/lists/F53_E.txt` | 6 | `94fffa5b…3f190` |
| `f53a/lists/F53_H.txt` | 5 | `6618d453…56904` |

- **Ninguna instancia se elimina ni se reemplaza** por resultados posteriores de V2. El estrato (R o D) es el del
  cribado y no cambia (DISENO §3.4).
- **bearing** no está en ninguna lista de E (excluida desde F5-0).

### 2.2 Familias de R (conjunto principal, regla principal; K = 14)

| Familia | Instancias | Fuente |
|---|---|---|
| avgas | avgasa, avgasb | U2 |
| dualc | dualc2, dualc5 | U2 |
| ex8_5 | ex8_5_6 | U1 |
| himmel | himmelbk | U2 |
| hs056, hs109, hs113, hs116, hs119 | una cada una | U2 |
| **hs114** | **process (U1), hs114 (U2)** | U1/U2 |
| hs28 | genhs28 | U2 |
| odfits, pentagon | una cada una | U2 |
| srcpm | srcpm | U1 |

Familias nuevas de R en el conjunto ampliado (U3, MINLPLib): ann (ann_fermentation_exp), mathopt (mathopt3),
st_e16 (st_e16), wastewater (wastewater02m1, wastewater04m1).

Familias de D (ampliado; regla principal): batch, chakra, dualc (dualc8), ex5_2 (ex5_2_5), ex6_2 (ex6_2_5, ex6_2_7),
ex8_4 (ex8_4_6, ex8_4_8), fccu, **hs101 (hs101, hs102)**, hs108, hs112, hs117, portfl1, prodpl (prodpl1), qp (qp1) y,
solo en el ampliado, pricing (pricing050).

Fuentes: U1 = `benchs/optim` de IBEX (GLOBALLib), U2 = COCONUT convertida en F5-2a, U3 = MINLPLib convertida en
F5-3a.

### 2.3 Relaciones entre familias incorporadas (sin cambiar ninguna instancia)

1. **process ~ hs114: una sola familia.**
   - process (GLOBALLib, U1) y hs114 (COCONUT, U2) son el mismo proceso de alquilación de Bracken y McCormick: mismas
     10 variables y mismo objetivo. process escribe las igualdades del modelo; HS114 las relaja con tolerancias de
     ±1 %. Hallazgo del estudio de familias de F5-3a (`results/f53a/links.csv`).
   - **K del conjunto principal baja de 15 a 14.**
   - La familia se llama hs114. Su valor es la media de las dos instancias, como cualquier familia.
   - **Sensibilidad S10**: sin fusionar (K = 15, la regla de DISENO v2).
2. **hs101 ~ hs102 ~ hs103.**
   - HS101-HS103 son la misma función con distintos parámetros (variantes de datos).
   - hs101 y hs102 están en E-D: forman una familia de D, así que las familias de D pasan de 15 a 14. Esto no afecta
     a ρ, porque D no entra en ρ.
   - **hs103 está en la reserva F52_H.** Con esta regla, la reserva no es disjunta de E por familia en ese caso.
3. **Límites de independencia de las reservas con las agrupaciones alternativas.**
   - Con S4 (hs unidas) y con S11 (agrupación por primer token, la «S2» de F5-3a), hs62 (F53_H) comparte la familia
     «hs» con E.
   - Con S11, st_iqp (F53_H) comparte «st» con st_e16 (E-ampliado).
   - Con la regla principal, las familias nuevas de E (ann, mathopt, pricing, st_e16, wastewater) y de H (hs62,
     minlphi, st_iqp) son disjuntas.
   - **Consecuencia**: si en el futuro se usan las reservas como validación, su independencia de E es completa solo
     con la regla principal. Con las agrupaciones conservadoras, hs103, hs62 y st_iqp comparten familia con E, y debe
     declararse.
4. **Agrupaciones conservadoras como sensibilidad** (nunca como análisis principal):

| Conjunto | Principal | S10 sin fusión | S4 hs unidas | S11 primer token |
|---|---|---|---|---|
| Principal | 14 | 15 | 8 | 8 |
| Ampliado | 18 | 19 | 12 | 12 |

5. **En la evidencia acumulada (§6.9)**, alkyl (F4-2 E, GLOBALLib) es el mismo proceso de alquilación, escalado
   (Berna, Locke y Westerberg; `results/f53a/links.csv`). Por coherencia con el punto 1, se funde con la familia
   hs114. Es una **[precisión]** de DISENO §10, que solo fundía ex8_5 y dualc.

### 2.4 Recuentos de elegibilidad, topes y reserva (comprobados por `f52_compose.py`)

**F5-2a (COCONUT + GLOBALLib)**
- 47 instancias elegibles R/D en `results/f52a/population.csv`:
  - E: 34 (R 17, D 17);
  - H: 11 (R 6, D 5);
  - fuera: 2 (ex8_4_2 y ex8_4_5, D, «familia ex8_4 ya tiene 2 en D»).
- Coincide con DISENO §2.

**F5-3a (MINLPLib): 12 elegibles frente a 11 distribuidas**
- 12 elegibles en el cribado (R 10, D 2).
- 1 queda fuera por el tope de 3 instancias por familia: st_qpk3 (R, familia st_iqp, «familia st_iqp ya tiene 3»).
- 11 distribuidas = E 6 (R 5, D 1) + H 5 (R 4, D 1).
- Topes respetados: como máximo 3 por familia (st_iqp queda con 3) y como máximo 1 en D por familia.
- Reserva reproducida con sha256(«F5-3|holdout|» + familia), por estrato de «la familia tiene R»:
  - sin R: k = 2, H = ⌊k/3 + 0,5⌋ = 1 → minlphi;
  - con R: k = 6, H = 2 → hs62 y st_iqp.

Las 12 elegibles no son las 11 distribuidas: la diferencia es exactamente st_qpk3, excluida por el tope antes del
reparto. No hay ningún otro descarte.

### 2.5 Archivos de las instancias

Los 40 `.bch` de E cumplen:
- están seguidos por git y son idénticos a HEAD;
- los de `benchs/optim` son, además, idénticos a `master` (6d13d4ba9);
- los de F5-3a tienen el sha256 publicado en `f53a/results_hashes_f53a.txt`.

El sha256 del contenido de cada uno está en `composition.csv`. `run_f52.sh` lo vuelve a comprobar antes de cada fase.

## 3. Brazos, binario y lo que no se hace

- **Binario**: `f4_run` congelado. Su sha256 `875183823986…94c29f` se comprueba contra `lsmear_f4/freeze_v2n.txt`
  antes de cada fase. Es el mismo binario de F4-2, F5-2a y F5-3a.
  - V1 se ejecuta sin opción y V2 con `--v2`. Cada línea registra `v2` y `v2n`, y I3 los comprueba.
- No se ejecutan V0, V3 ni V2-N. No se modifica ninguna heurística ni ningún parámetro.
- **No se cambia nada después de ver resultados**: ni el análisis, ni los criterios, ni la composición.
- La **única corrida adicional** prevista es la reproducción de una corrida con alarma X, con el mismo binario y la
  misma semilla (DISENO §4.2). Forma parte del procedimiento de investigación de la alarma y se publica.

## 4. Protocolo de ejecución

### 4.1 Fases (`run_f52.sh <f4_run> <fase>`)

| Fase | Qué hace | Paralelismo | Memoria |
|---|---|---|---|
| `identity` | Comprobaciones I1-I4 (§5) | 4 procesos | 3 GB |
| `timed-R` | Pares cronometrados de R: `plan_timed_R.tsv`, 66 pares | **1 corrida a la vez** | 8 GB |
| `timed-D` | Pares cronometrados de D: `plan_timed_D.tsv`, 54 pares | **1 corrida a la vez** | 8 GB |
| `logged` | Corridas con `--log` y `--dual-log`: `plan_logged.tsv`, 240 trabajos | 4 procesos | 3 GB |

- **Orden fijo; las fases nunca se solapan.**
  - Una fase solo empieza si la anterior tiene su marca `end` en `results/f52/runs_log.txt`.
  - Un cerrojo (`flock`) impide dos drivers a la vez.
  - El driver se niega a arrancar si ya hay algún proceso `f4_run` en la máquina, por ejemplo uno huérfano de una
    interrupción.
- **Antes de cada fase** se comprueban:
  - el sha del binario;
  - todos los archivos de `registro_hashes_f52.txt`;
  - que `f52/` y los planes son idénticos a HEAD, es decir, que el registro está publicado;
  - el sha256 de cada `.bch` de E.
- **Marcas en `runs_log.txt`**: cada inicio, fin y reanudación, con la hora UTC, el sha del binario, el commit y la
  carga.
- **Ejecución desacoplada** del entorno de la sesión (`setsid nohup`), con el progreso consultado mediante
  `run_f52.sh <f4_run> status`.

### 4.2 Corridas cronometradas (`run_timing_f52.sh`; `f52_plan.py` fija el plan)

- **Semillas** 2, 3 y 4. **Límite de 300 s** de CPU. Corte de seguridad (`timeout`) a 3·300 + 60 s.
- **Secuenciales**: una sola corrida en la máquina en cada momento. No se ejecuta nada más durante estas fases.
- **Pares emparejados**: un par = una instancia, una semilla y los dos brazos.
  - El par k (numerado sobre R y después sobre D) se ejecuta en el orden V1, V2 si k es par, y V2, V1 si es impar.
  - Queda equilibrado: en R, 33 pares de cada orden; en D, 27 de cada.
- **Orden de las instancias** dentro de cada estrato: sha256(«F5-2|orden|» + instancia). Mezcla los dos conjuntos y no
  depende de ningún resultado.
- **Corridas cortas** (las 12 instancias de R con V1 < 1 s en el cribado, columna `short`):
  - el par se repite hasta 5 veces;
  - se para tras una repetición en la que alguna corrida dure más de 10 s o acabe en CRASH;
  - el tiempo de cada brazo es la **mediana** de sus repeticiones;
  - las celdas, el estado y las cotas deben coincidir en todas las repeticiones; si no, se informa como problema
    de integridad.
- **Carga**: antes de cada corrida se espera mientras la carga a 1 minuto supere 1,10, en pasos de 5 s y como máximo
  120 s. La carga y la espera quedan en cada línea.
- **CRASH** (sin línea RESULT):
  - se repite una vez, en el acto;
  - se conservan las dos líneas (`retry=0` y `retry=1`) y el análisis usa la última;
  - un CRASH tras el reintento es un resultado (DISENO §3.2).
- **Escritura**: cada repetición de un par (2 líneas, más el reintento si lo hubo) se añade al archivo **solo cuando
  está completa**.
- **Campos añadidos a cada línea**: pair, pos, arm, rep, retry, load1, wait y ts (inicio en UTC).

### 4.3 Corridas con registro (`run_logged_f52.sh`)

- Empiezan **después** de las cronometradas, nunca a la vez.
- Son 240 trabajos: las 40 instancias × semillas 2-4 × V1 y V2. Van primero todos los de V1 (D y después R) y luego
  los de V2 (en el mismo orden), con 4 procesos y 3 GB por proceso.
- Usan `--log` (registro E1 de cada bisección) y `--dual-log` (registro dual pasivo: `.dec`, `.raw`, `.v2n`,
  `.v2nvar` y `.var`). Cada registro se comprime al terminar su corrida.
- **Datos crudos** en `data/f52/{v1,v2}/{e1,dual}/`. Ese directorio no se publica en git: se respalda (§9).
- **Control**: en las corridas que terminan con SUCCESS en ambas versiones, las celdas cronometradas deben ser iguales
  a las celdas con registro.
- Los registros solo se usan en el análisis de mecanismo, que es secundario (§6.10). Los tiempos de estas corridas no
  se usan.

### 4.4 Reanudación si el entorno interrumpe las mediciones

Se repite la misma orden, `run_f52.sh <f4_run> <fase>` o `all`.

1. **`f52_resume.py timed`** revisa el archivo de la fase antes de seguir:
   - conserva solo las repeticiones completas de cada par: los dos brazos, y la corrida final de cada uno si hubo
     CRASH;
   - mueve a `<archivo>.discarded`, con la hora, la última línea si quedó cortada y cualquier bloque incompleto.
     **Nunca borra nada**;
   - si una línea completa contradice el plan (archivo, semilla, brazo en su posición, repetición), **se detiene**
     con error. Eso se investiga, no se repara.
2. `run_timing_f52.sh` salta las repeticiones ya completas y sigue en el punto exacto del plan.
   - Una corrida interrumpida se repite entera, con el mismo binario y la misma semilla. Es determinista en celdas.
   - **Un par nunca se divide**: sus dos corridas se hacen siempre seguidas y con el mismo estado de la máquina.
3. **Con registro**: `f52_resume.py logged` lista los trabajos sin línea RESULT.
   - Un trabajo con un solo CRASH se repite una vez.
   - Los archivos de registro incompletos de una corrida interrumpida se sobrescriben; los `.gz` completos no se
     tocan.
4. **Cada reanudación queda en `runs_log.txt`**, y el informe final dice cuántas hubo y qué se descartó.
5. **Sin solapamiento entre fases ni entre drivers**: lo garantizan el cerrojo, la comprobación de procesos `f4_run`
   y las marcas `end` (§4.1).

**Probado antes de registrar** (§7), en un directorio temporal y solo con instancias de F4-2:
- se interrumpió una fase a mitad de un par y se añadió una línea cortada;
- tras la reanudación, el archivo final tiene las mismas 42 líneas (estado, celdas, cotas y posición) que una
  corrida sin interrumpir;
- no hay duplicados y la línea cortada quedó en `.discarded`;
- un segundo escritor simultáneo queda bloqueado por el cerrojo;
- una línea con el brazo cambiado detiene la reanudación;
- en las corridas con registro, un CRASH previo se reintentó una vez y todos los registros quedaron comprimidos.

## 5. Comprobaciones de identidad, integridad y reproducibilidad

Fase `identity` y `f52_identity.py`. Se hacen **antes de cualquier corrida cronometrada**. Si alguna falla, **no se
ejecuta nada más**: se informa y se espera la decisión del equipo.

| # | Comprobación | Criterio |
|---|---|---|
| Integridad | sha del binario, hashes del registro, sha256 de los 40 `.bch`, registro publicado | todos iguales |
| **I1** | Reproducir F4-2 E: 24 instancias × semillas 1-3 × V1 y V2, 300 s (144 corridas ya publicadas) | estado, celdas, `uplo` y `loup` **idénticos** a `lsmear_f4/results/f42b_timed_E.tsv` (repetición 1) |
| **I2** | Reproducir el cribado de las 40 instancias de E: solo V1, semilla 1, 60 s | R: SUCCESS con las mismas celdas que el cribado; D: TIME_OUT |
| **I3** | Indicadores de brazo | toda línea V1 con v2 = 0, toda línea V2 con v2 = 1, y v2n = 0 en todas |
| **I4** | Reservas intactas | ninguna instancia de F52_H ni de F53_H en ningún archivo de F5-2 |

- I1 usa V2 solo sobre instancias de F4-2, ya publicadas.
- I2 usa solo V1, que es lo que ya se observó en el cribado.
- Ninguna de las dos muestra nada de V2 sobre E.

## 6. Procedimiento de análisis (`f52_analyze.py`, probado en §7)

`python3 -I f52/f52_analyze.py results/f52/analysis` produce:
- `summary.txt` y `criteria.json`;
- `per_seed.csv`, `per_instance.csv`, `per_family.csv`;
- `hard.csv`, `runs_timed.csv` y `mechanism.csv`.

Se ejecuta una vez, sobre los datos completos. Su salida es la que se informa.

### 6.1 Métrica principal (estrato R; DISENO §3)

- **Valor por semilla r_s** (semillas 2-4):

| Caso | r_s | Tipo (se publica) |
|---|---|---|
| Los dos resuelven | log(c₂/c₁) | observado |
| V2 no resuelve (TIME_OUT) y V1 sí | max(log(c₂,lím/c₁), log 2) | cota inferior observada, o penalización (piso) |
| V2 en CRASH, INFEASIBLE o UNBOUNDED_OBJ, y V1 resuelve | log 2 | penalización |
| V1 no resuelve y V2 sí | log(c₂/c₁,lím) | cota superior observada |
| V1 en CRASH | sin valor | se informa; no es fallo de V2 |
| Ninguno resuelve | sin valor en ρ | censura doble: regla ordinal (§6.5) |
| Semilla con alarma X (§6.6) | log 2 | penalización; fallo de V2 |

- **Agregación**:
  - instancia = media de sus r_s con valor;
  - familia = media de sus instancias con valor;
  - **ρ = exp(media de las familias con valor)**;
  - IC del 95 % con t de Student y K_ef − 1 grados de libertad. K_ef = familias con al menos un valor; se informa con K.
- Se informan:
  - cuántas semillas, instancias y familias dependen de una penalización;
  - el número de semillas con censura doble. Si superan el 20 % de las semillas de R, se añade la bandera de
    DISENO §3.4.

### 6.2 R_i para C4 **[precisión]**

- R_i = exp(valor de la instancia de §6.1), **con las penalizaciones incluidas**. Así, un fallo nuevo cuenta también
  en «R_i > 2» y «R_i > 1,5».
- `per_instance.csv` publica además:
  - R_i solo con las semillas resueltas por ambos (S1);
  - R_i sin el piso (S2);
  - el número de valores, penalizaciones, censuras dobles y fallos nuevos de cada instancia.

### 6.3 Criterios y matriz (DISENO §4)

- **C1**: U(ρ) < 1,10. **C2**: U(ρ) < 1,00, solo si se cumple C1.
- **C3**: tiempo PAR2 con la misma agregación; U < 1,10.
- **C4**:
  - 0 fallos nuevos (V1 resuelve y V2 no, en alguna semilla, alarmas X incluidas);
  - ninguna R_i > 2;
  - como máximo una R_i > 1,5.
- **C5**: en D y en las semillas de R con censura doble, V2 resuelve al menos tantas semillas de D como V1, **y**
  hay como mucho tantas derrotas como victorias por instancia (§6.5).
- **Matriz**: la de DISENO §4, aplicada al IC de ρ.
  - Si C3, C4 o C5 fallan, las filas SUPERIOR o NO INFERIOR pasan a «NO SE ACEPTA», con detalle.
  - INCONCLUSO lista lo que falla; INFERIOR se mantiene.
- **C6** (descriptivo; PROPUESTA §6.7): ¿ρ ≤ 1 con peso por familia (el principal), con peso por instancia (S3) y
  solo en familias sin contacto previo con V2 (S5)?

### 6.4 Tiempo de CPU (DISENO §4.1)

- **C3, PAR2**: log(T₂/T₁) por semilla, con T = t si resuelve y 600 s si no.
  - V2 en CRASH cuenta 600 s.
  - **[precisión]** V1 en CRASH: sin valor, igual que en celdas.
- **S8**: igual que C3, pero con cotas observadas (300 s) en lugar de 600 s.
- **Descriptivos**:
  - razón de tiempos solo en pares resueltos por ambos;
  - GM desplazada (1 s) de todos los tiempos de R y de D con PAR2, por brazo;
  - tiempo por celda de cada brazo;
  - corridas no resueltas de cada brazo, que indican la asimetría de PAR2.

### 6.5 Regla ordinal (D y R con censura doble; DISENO §5)

**Por semilla:**
1. Resolver gana a no resolver.
2. Si los dos resuelven: razón < 0,95 es victoria y > 1,05 es derrota.
3. Si ninguno resuelve:
   - con punto factible gana a sin punto factible;
   - con los dos factibles, gana la brecha g = (loup − uplo)/max(1, |loup|) menor en más de un 1 % relativo; si no,
     empate;
   - si ninguno es factible, gana la LB mayor, con una tolerancia de 10⁻⁶·max(1, |LB|).

Es el código `compare68` de F4-2.

**Por instancia:**
- con 3 semillas: victoria si gana al menos 2, derrota si pierde al menos 2 (F4-2 §9);
- **[precisión]** en una instancia de R con censura doble en 1 o 2 semillas: la mayoría de las semillas comparadas.

**Familias**: signo de la suma de sus instancias. Prueba exacta de signos sobre familias, descriptiva.

### 6.6 Alarma X (DISENO §4.2)

**Se comprueba entre todas las corridas de una instancia**, cronometradas y con registro, de los dos brazos:
- **(a)** INFEASIBLE o UNBOUNDED_OBJ donde **otra corrida tiene un punto factible** (loup finito, aunque no haya
  terminado);
- **(b)** dos intervalos [uplo, loup] finitos y disjuntos.

**Tratamiento:**
- La semilla implicada cuenta como fallo de V2: log 2 en ρ y fallo nuevo en C4. En D cuenta como derrota.
- **Investigación**, siempre publicada:
  1. reproducir la corrida;
  2. comprobar el punto `loup` de cada brazo sobre el `.bch`;
  3. atribuir la alarma a V2, a V1, a algo común o a una causa no establecida.

  La atribución se escribe, con su evidencia, en `f52/alarm_attribution.json`. Sin ese archivo, el analizador la trata
  como «no establecida».

**Efecto en el veredicto:**

| Atribución | Veredicto |
|---|---|
| A V2 | NO SE ACEPTA |
| No establecida | como mucho INCONCLUSO |
| A V1 o común | si la fila de la matriz cambia sin esas instancias (S9), INCONCLUSO |

### 6.7 Sensibilidades (todas se informan, en los dos conjuntos)

| # | Sensibilidad |
|---|---|
| S1 | Solo semillas resueltas por ambos |
| S2 | Sin el piso de log 2: solo cotas observadas. Si cambia la fila de la matriz, «veredicto dependiente de la penalización» |
| S3 | Unidad instancia, bootstrap por familias (10 000 réplicas, semilla 2026) |
| S4 | hs unidas |
| S5 | Sin las familias con contacto previo con V2 (ex8_5, himmel, dualc) |
| S6 | Por fuente (U1, U2 y, en el ampliado, U3) |
| S7 | Censura doble en R como empate (r = 0) |
| S8 | Tiempo con cotas observadas en lugar de PAR2 |
| S9 | Sin las instancias con alarma X |
| **S10** | Sin fusionar process y hs114 (K = 15 / 19) |
| **S11** | Agrupación por primer token (la «S2» de F5-3a; K = 8 / 12) |

S10 y S11 son las agrupaciones del §2.3. No cambian el análisis principal.

### 6.8 Lectura con K < 20

- El informe se centra en:
  - la estimación ρ̂ y su IC;
  - C4 y C5;
  - la coherencia entre sensibilidades y entre los dos conjuntos.
- La «lectura registrada de la matriz» se publica tal como sale, **siempre** junto a este aviso: con K = 14 no es una
  demostración confirmatoria de no inferioridad ni de superioridad.
- Un IC que no excluye pérdidas de más del 10 % se informa como tal: **no** es evidencia de equivalencia.
- INCONCLUSO no cuenta ni a favor ni en contra de V2.

### 6.9 Análisis secundarios

1. **Conjunto ampliado** (F52_E + F53_E): exactamente el mismo análisis que el principal, con K = 18.
2. **Evidencia acumulada F4-2 E + F5-2** (DISENO §10):
   - Efectos fijos sobre medias de familia de las 16 familias de F4-2 E y de las de F5-2.
   - F4-2 E: 24 instancias, semillas 1-3, de `f42b_timed_E.tsv` (repetición 1), con las mismas reglas de valor.
   - Las familias compartidas se funden en la media de sus dos medias:
     - con la regla principal: dualc1 ~ dualc, ex8_5, y alkyl ~ hs114 (§2.3, punto 5);
     - con S4, además, hs071 y alkyl en hs.
   - IC t. Se calcula con F5-2 principal y con F5-2 ampliado.
   - **Nunca decide**: F4-2 E influyó en la elección de V2.

### 6.10 Mecanismo (secundario; corridas con registro)

- **H-m1**: Spearman entre el desacuerdo en la misma caja de V1 y log R_i; se espera ρ_s < 0 (F5-0: −0,45).
  - Desacuerdo = v1_win ≠ v2_win en las filas con rc_ok = 1 del `.dec` de las corridas de V1, sumado sobre las
    semillas.
  - p bilateral por 10 000 permutaciones.
- **H-m2**: cuota de bisecciones de V2 por la vía «sin ganador → SSR» (vía 4 del registro E1), en las instancias con
  R_i > 1,05 frente al resto. AUC y p unilateral por 10 000 permutaciones.
- **Alarma F**: la cuota de SSR (vías 2-4) sube 10 puntos o más con V2, en una instancia con R_i > 1,05 o con derrota
  en D.
- **Alarma L**: x estructuralmente lineal con puntaje de V2 > 10⁻¹⁰.
  - x estructuralmente lineal: todas sus filas del jacobiano de la raíz son degeneradas, con la definición de F4-2.
  - Puntaje de V2: el de `.v2nvar`.
- Son descriptivas. **No cambian el veredicto.**

### 6.11 Contenido del informe final (`f52/INFORME_F5-2.md`)

1. ρ (V2/V1, celdas) con su IC, en el conjunto principal y en el ampliado.
2. Tiempo de CPU: C3 (PAR2), S8 y los descriptivos.
3. Instancias resueltas por brazo, fallos nuevos, soluciones nuevas y regresiones (R_i > 1,5 y > 2), con el tipo de
   cada valor.
4. Instancias difíciles: D y R con censura doble, semilla a semilla, con la regla ordinal y C5.
5. Resultados por familia y por fuente (U1, U2, U3).
6. Sensibilidades S1-S11.
7. Evidencia acumulada F4-2 + F5-2, como secundaria.
8. Mecanismo e integridad: control de celdas, determinismo de repeticiones, cargas, reanudaciones, alarmas.
9. Interpretación crítica que separa:
   - **la estimación y la robustez observadas**;
   - **de una demostración** de no inferioridad o superioridad, que este estudio no puede dar con K = 14.

## 7. Pruebas hechas antes de registrar

**`f52_analyze_tests.py`** → `results/f52/tests/`: **todas pasan**.

- **A. Datos reales de F4-2 E** (V2 frente a V1, semillas 1-3):
  - las 24 razones por instancia son idénticas a las de `f42_analyze.py` (diferencia 0);
  - ρ por familias = **0,956, IC [0,842; 1,086], K = 16**, igual al recálculo independiente;
  - la GM por instancia, 0,966, coincide con el informe de F4-2.
- **B. Datos sintéticos**, con todos los casos de §6.1, §6.4, §6.5 y §6.6:
  - piso, cotas, CRASH de cada brazo y reintento;
  - censura doble y su bandera;
  - repeticiones con mediana;
  - alarmas X de los dos tipos, con atribuciones «común» y «no establecida»;
  - C3, C4, C5, S1-S9 y la evidencia acumulada, con y sin fusión de familias.

  Cada número coincide con el cálculo a mano.
- **C. Matriz**: V2 un 15 % mejor en todo → SUPERIOR; los mismos datos con una derrota en D → NO SE ACEPTA (C5).
- **Drivers**: prueba de interrupción y reanudación (§4.4) y prueba del registro, solo con instancias de F4-2.
- **Mecanismo**: probado sobre corridas con registro de F4-2 en un directorio temporal. No se publica, porque no es
  un dato del estudio.

## 8. Limitaciones conocidas de antemano

- **K = 14 < 20** (ampliado: 18): potencia baja.
  - Con la regla de 15 familias, en el escenario central, P(NI) ≈ 0,30 si θ = 0 y ≈ 0,50 si θ = −3,4 % (DISENO §6).
  - Con K = 14 es algo menor. Lo más probable es INCONCLUSO.
- **Predominio de HS** en R: 7 de las 14 familias del conjunto principal.
- **R es fácil para V1**: tiempo mediano ≈ 1 s en el cribado.
- **Contacto previo** con V2 en las familias dualc, ex8_5 y himmel (S5).
- **Estimando condicional**: instancias con LP activo (≥ 50 % con V1, semilla 1, 60 s). No se extrapola a todo
  IbexOpt.
- **Fidelidad de la fuente**: la validación garantiza que el `.bch` reproduce el `.nl`, no que sea el problema
  publicado. Para la comparación V1/V2 da igual, porque los dos brazos resuelven el mismo archivo.
- **El piso log 2 y PAR2 son convenciones**, no estimaciones; se etiquetan y S2 y S8 las quitan.
- **La evidencia acumulada hereda F4-2**, que influyó en la elección de V2.

## 9. Presupuesto, datos y respaldos

**Tiempo estimado**:

| Fase | Estimación |
|---|---|
| identity | ≈ 15 min |
| timed-R | ≈ 0,5 h |
| timed-D | ≤ 18 × 3 × 2 × 300 s ≈ 9 h |
| logged | ≈ 2,5 h |
| **Total** | **≈ 12 h** |

**Qué se publica en `exp/lsmear-f5`**:
- este registro;
- los scripts;
- `results/f52/`: resultados crudos de las corridas cronometradas, con registro y de identidad, salidas del análisis y
  el informe.

**Qué no va a git**: `data/f52/`, los registros con su compresión. Se conserva completo y se empaqueta en partes xz con
SHA-256, LEEME y prueba de restauración, como en los respaldos anteriores.

## 10. Archivos y hashes

`registro_hashes_f52.txt` contiene el sha256 de este documento, de los scripts de `f52/`, de la composición, de los
planes, de las salidas de las pruebas y de los archivos externos que se usan: listas, `F5-2_DISENO.md`,
`f42b_timed_E.tsv`, `freeze_v2n.txt` y la población de F5-2a.

`run_f52.sh` lo comprueba antes de cada fase.
