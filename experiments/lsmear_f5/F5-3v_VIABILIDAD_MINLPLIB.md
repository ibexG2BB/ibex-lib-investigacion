# F5-3v: ¿conviene ampliar la población de F5-2 con MINLPLib? (estudio de viabilidad solo con metadatos)

Fecha: 2026-12-21. Rama `exp/lsmear-f5`.

**Qué se hizo:**
- Se analizó solo el archivo de metadatos `instancedata.csv` de MINLPLib que entregó el equipo.
- Se cruzó con datos que ya estaban en el repositorio.

**Qué no se hizo:**
- No se descargó ningún modelo.
- No se ejecutó IBEX, V1 ni V2.
- No se cambió ninguna lista ni ningún criterio.
  - Las listas congeladas de F5-2 siguen intactas: `F52_E.txt` sha `afed1fad…` y `F52_H.txt` sha `3ac93264…`.
  - Las ramas `variables` y `master` no se tocaron.

Scripts:
- `f53v/f53v_minlplib.py`: clasificación;
- `f53v/f53v_power.py`: escenarios de elegibilidad y potencia.

Resultados en `results/f53v/`. La reproducción se explica en §9.

---

## 0. Resumen

**Respuestas breves** (la regla principal de familias es la misma de F5-2, en la que cada problema `hs<n>` es su
propia familia):

| Pregunta | Respuesta | ¿Comprobable con metadatos? |
|---|---|---|
| Instancias de optimización continua | **575** de 1633: NLP 239, QCP 217, QP 74, QCQP 45 | Sí |
| Compatibles con IBEX | Con `.nl` publicado: 571<br>Sin operadores incompatibles: 571 (25 con operadores dudosos)<br>Con restricciones: 539 | Solo la parte declarada. La compatibilidad real requiere descargar y validar |
| En familias no usadas antes | **397 instancias en 139 familias** (74 con la regla agrupada)<br>Con alguna instancia de ≤ 100 variables: **84 familias** (35 agrupadas) | Aproximado: las familias se infieren de los nombres |
| Duplicados o reformulaciones de GLOBALLib/COCONUT | 119 con el mismo nombre que en `benchs/optim` y 1 que en COCONUT<br>6 posibles duplicados por tamaño y óptimo<br>16 reformulaciones probables por referencia de origen<br>184 de origen GLOBALLib probable | Parcial: confirmar duplicados exige las firmas estructurales (descarga) |
| Tamaño | El 51 % de las candidatas tiene más de 100 variables. Ninguna instancia cribada antes tenía más de 100 variables, y ninguna instancia en R tenía más de 65 | Sí |
| `.nl` y condiciones de uso | `.nl` declarado en 571 de las 575 continuas<br>Licencia CC-BY 4.0 **según búsquedas web, no verificada** | Disponibilidad declarada: sí. Licencia: no |
| Trabajo de incorporación | ≈ 3-4 días de preparación<br>≈ 1-1,5 h de cribado, más ≤ 1 h del G2 análogo<br>La evaluación conjunta pasaría de ≈ 11-12 h a ≈ 25-30 h | Estimación |

**Potencia** (escenario de varianza central, regla principal, θ = efecto real de V2 frente a V1):

| | K de E-R | P(NI), θ = 0 | P(NI), θ = −3,4 % | Semiancho del IC95 |
|---|---|---|---|---|
| A. F5-2 ahora | 15 | 0,31 | 0,50 | ±13,7 % |
| B. Con MINLPLib, elegibilidad optimista | 35 (32-39) | 0,64 | 0,88 | ±8,4 % |
| **B. Con MINLPLib, elegibilidad central** | **27 (24-30)** | **0,52** | **0,77** | **±9,7 %** |
| B. Con MINLPLib, elegibilidad pesimista | 20 (18-22) | 0,40 | 0,64 | ±11,6 % |
| B. Con MINLPLib, estrés (rendimiento de la reserva de F5-1) | 18,5 (17-20) | 0,37 | 0,61 | ±12,1 % |

**Lectura:**
- MINLPLib podría aumentar K entre un 23 % y un 134 %, según el escenario.
- **Ningún escenario realista convierte F5-2 en un estudio de no inferioridad con potencia alta si V2 = V1**
  (P(NI) ≤ 0,66 en los escenarios calculados).
- La ganancia es mayor si V2 es algo mejor que V1 (θ = −3,4 %), y en precisión del IC.

**El resultado depende mucho de la regla de familias:**
- 43 de las 139 familias nuevas son `st_*`, y 22 de ellas son `st_e<n>`.
  - Son problemas de prueba con prefijo `st_`.
  - Según `sourceids`, 45 de las 84 instancias continuas `st_*` vienen del libro de BARON; el resto figuran como
    «other».
- Con la regla análoga a «hs unidas» (todas las `st_e<n>` forman una familia), el K conjunto central baja a 19.
- Con la regla agrupada (todas las `st_*` forman una sola familia), baja a 16.

**Recomendación:**
- **una ampliación escalonada y acotada en tiempo (B escalonada, §8)**, con una regla de decisión prerregistrada y
  vuelta a A si MINLPLib no rinde;
- el primer paso solo ejecuta V1, así que **no consume** la comparación V1/V2 de ninguna instancia;
- si el equipo prefiere no invertir ≈ 3-4 días más, **A es una opción razonable**: la ganancia de B es moderada, no
  decisiva.

---

## 1. Alcance y restricciones respetadas

**Autorizado:**
- el estudio de viabilidad con los metadatos entregados;
- la publicación del informe y los scripts en `exp/lsmear-f5`.

**No se hizo:**
- no se ejecutó F5-2 ni se hicieron corridas de V2 (ni de V1);
- no se descargó ningún modelo de MINLPLib;
- no se implementaron variantes nuevas.

**Garantías:**
- Ninguna regla de clasificación usa resultados de V1 ni de V2 sobre MINLPLib, porque no existen.
- Las reglas de selección de F5-2 no cambian:
  - R y D, solo con V1;
  - margen del 10 %;
  - reserva de un tercio de las familias sin contacto, por estrato;
  - IC t sobre medias de familia.
- El CSV no se redistribuye. `minlplib_continuous.csv` contiene solo:
  - nombre, tipo, tamaño y sentido del objetivo;
  - nuestras clasificaciones.

  No incluye los valores curados de MINLPLib (cotas, gap, referencias), porque la licencia no pudo verificarse.

## 2. Procedencia y reproducibilidad del archivo (`results/f53v/provenance.txt`)

| Campo | Valor |
|---|---|
| Archivo | `instancedata.csv`, entregado por el equipo como el archivo de metadatos de MINLPLib (minlplib.org) |
| SHA-256 | `8df52de79f503bca9add58ad68105b27878c2ddbd80019e1a68292308b310d0c` |
| Tamaño | 704 625 bytes, 1633 filas, 78 columnas, separador `;`, ASCII |
| Versión | MINLPLib no numera versiones. La fecha de alta (`adddate`) más reciente es **2026-03-18**: la instantánea es de esa fecha o posterior. El SHA-256 identifica el archivo exacto |
| Fecha de recepción | 2026-12-21, en esta sesión. La fecha y la URL de descarga no pudieron verificarse: `minlplib.org` no resuelve desde este entorno |
| Coherencia con la web | Las búsquedas web hablan de 1634 instancias y de una actualización del sitio del 2025-08-07. El CSV tiene 1633 filas y altas hasta el 2026-03-18, así que es una instantánea distinta (más reciente) de la que describían esas páginas |

El script `f53v_minlplib.py` se niega a ejecutarse si el SHA-256 del CSV no coincide. Así, cualquier reanálisis usa
exactamente este archivo.

## 3. Qué se puede comprobar con metadatos y qué no

| Característica | Solo metadatos (hecho aquí) | Requiere descargar el `.nl` | Requiere ejecutar (solo V1) |
|---|---|---|---|
| Continua: sin binarias, enteras, semicontinuas ni SOS | **Sí**: columnas `nbinvars`, `nintvars`, `nsemi`, `nsos1/2`, coherentes con `probtype` | | |
| Existe un `.nl` publicado | **Sí**: columna `formats` | Que se descargue y abra sin error | |
| Operadores no admitidos por nuestro lector (`erf`, `gamma`, `mod`) | **Sí**: columnas `op*` | | |
| Operadores dudosos (`x^c` real, `signpower`, `centropy`) | Solo se sabe que aparecen | Cómo los traduce el `.nl`: p. ej. `x^0,852` en x ≤ 0 rompió concon en F5-2a | V-c (ASL frente a IBEX en 300 puntos) |
| Cotas de las variables (libres o infinitas) | **No**: el CSV no las tiene | Sí | El efecto en IbexOpt (p. ej. UNBOUNDED_OBJ) |
| Tamaño (variables, restricciones, no ceros) | **Sí** | | |
| Duplicado exacto de un problema ya usado | Solo indicios: nombre, tamaño ±1/±2, óptimo, referencia | **Firma estructural** (`bchsig`), como en F5-2a | |
| Reformulación de un problema ya usado | Indicios: referencia de origen compartida | Inspección del modelo | |
| Fidelidad del modelo fuente (A3) | **No** | Certificado A3 | G2 análogo (§4.7) |
| LSmear usa la LP (≥ 50 %), ≥ 50 celdas, R/D/fuera | **No** | | **Sí**: solo el cribado V1 lo dice |
| Óptimo de referencia | Sí: `primalbound`, `dualbound`, `gap` | | Sirve para una comprobación V-d nueva |
| Licencia | **No**: búsquedas web, no verificada | Leer las condiciones en el sitio | |

## 4. Resultados de los metadatos (`results/f53v/viability.txt`)

### 4.1 Instancias continuas
- **575 de 1633**: NLP 239, QCP 217, QP 74, QCQP 45.
- Las otras 1058 tienen variables discretas, que IbexOpt no admite.
- Según la columna `convex`, **ninguna continua es convexa** (549 no lo son y 26 no constan). Eso es favorable:
  son problemas de optimización global no convexa, el terreno de IbexOpt.

### 4.2 Posible compatibilidad con IBEX

Embudo de las 575 continuas:

| Paso | Instancias | Familias principales | Familias agrupadas |
|---|---|---|---|
| Continuas | 575 | 192 | 108 |
| Con `.nl` publicado (faltan fct, gastransnlp, quantum y worst) | 571 | 188 | 104 |
| Sin operadores incompatibles (las 3 incompatibles ya no tenían `.nl`) | 571 | 188 | 104 |
| Con restricciones (sin ellas, la LP de LSmear no se usa: 5 de 5 en el cribado de F5-2a) | 539 | 186 | 102 |

**Operadores:**
- **Compatibles**: 547.
- **Dudosos**: 25, sobre todo potencia real `x^c` (22). Entre ellos: hhfair, launch, etamac, korcns, st_e04,
  st_e16 y arki0009-0015.
  - No son inadmisibles: el lector traduce `OP1POW`.
  - Pero IBEX define `pow(x, real) = exp(c·ln x)`, que no está definido en x ≤ 0. Solo V-c lo puede decidir.
- **Incompatibles**: 3 (fct: `mod`; quantum: `gamma`; worst: `erf`).

**Lo que los metadatos no permiten saber:**
- las cotas de las variables;
- si el `.nl` traduce `signpower` o `centropy` a operadores que el lector admite;
- si la conversión es fiel.

En COCONUT, **93 de 98** archivos pasaron V-a/b/c. Es la referencia usada en los escenarios (§5).

### 4.3 Familias no usadas anteriormente

Familias según la **regla principal**. Se aplican sobre los nombres de MINLPLib las mismas reglas que en el
repositorio:
- `ex<cap>_<sec>`;
- `hs<n>`, `st_e<n>` y `qplib_<n>` son su propia familia;
- fuera de eso, se quitan los sufijos de variante (`_exp`, `_tanh`, `pq`/`stp`/`tp`…) y los números finales.

Pasos sobre las 539:

| Paso | Instancias | Familias principales | Familias agrupadas |
|---|---|---|---|
| No duplicadas por nombre de `benchs/optim` ni de COCONUT | 428 | 152 | 77 |
| Sin posible duplicado por metadatos (tamaño ±1/±2 y óptimo dentro de [uplo, loup] ya medido) | 422 | 146 | 76 |
| Fuera de las familias de la reserva H de F5-2 (polygon50/75/100, de la familia de polygon25) | 419 | 145 | 75 |
| **En familias nuevas**: ni usadas ni reformulación probable de una usada | **397** | **139** | **74** |

- Con alguna instancia de ≤ 100 variables: **84 familias principales** (35 agrupadas):
  - 256 instancias en total, 194 de ellas de ≤ 100 variables;
  - por tamaño mínimo de la familia: 1-5 variables: 39; 6-10: 14; 11-20: 8; 21-50: 11; 51-100: 12.
- **De esas 84, 42 son `st_*`**: 22 son `st_e<n>`. El resto son `st_ph`, `st_qpc`, `st_rv`, `st_glmp_*`…
- 31 de las 84 son de **origen GLOBALLib probable**: según `sourceids`, vienen de Floudas o del libro de BARON, las
  colecciones de las que se nutrió GLOBALLib, pero no están en `benchs/optim`. No tienen contacto con nuestros
  estudios, aunque son de la misma tradición de colecciones que U1.
- 5 de las 84 tienen solo operadores dudosos.
- Una es «relacionada»: pooling_adhya comparte referencia con haverly, pero es otro problema.

### 4.4 Duplicados y reformulaciones de GLOBALLib y COCONUT
- **Mismo nombre que `benchs/optim`: 119.** En 101 de ellas, el número de variables y restricciones coincide con
  el `.bch` de IBEX.
- **Mismo nombre que COCONUT: 1** (optmass). batch, ex2_1_7, ex2_1_8 y launch también están en MINLPLib, pero son
  discretas o ya cuentan como de `benchs`.
- **Origen GLOBALLib probable: 184.** Por el nombre o por `sourceids` (Floudas, libro de BARON).
- **Posibles duplicados por metadatos, con nombre distinto: 6.** Excluidos:
  - mhw4d ~ ex8_1_7/m4wd;
  - st_e03 ~ process;
  - st_e07 ~ ex5_2_2_case1;
  - st_e24 ~ ex8_1_3/exbaron;
  - st_e28 ~ himmel11;
  - st_e33 ~ ex5_2_2_case1.
- **Reformulaciones probables, por referencia de origen: 16.** Excluidas:
  - pooling_bental4/5 (pq, stp, tp) ~ ex5_2_4/ex5_2_5;
  - pooling_haverly1/2/3 ~ ex5_2_2_case1/2/3 y haverly.
- **Coincidencias débiles: 11.** Óptimo ≈ 0 y mismo tamaño; **no se excluyen**, porque el óptimo 0 es demasiado
  común. Ejemplos: mathopt1-4, st_e06, st_z, rbrock.
- **En familias ya usadas: 152 instancias**:
  - 35 en familias de E de F5-2;
  - 5 en familias de H: hhfair y polygon25/50/75/100.

  Quedan fuera para no contaminar E ni H.

### 4.5 Distribución por tamaño y características

| Variables | 1-5 | 6-10 | 11-20 | 21-50 | 51-100 | 101-500 | > 500 |
|---|---|---|---|---|---|---|---|
| Continuas (575) | 120 | 83 | 64 | 58 | 43 | 74 | 133 |
| Candidatas (397) | 54 | 31 | 36 | 42 | 31 | 71 | 132 |

**Por tipo y estado** (candidatas):
- tipo: QCP 182, NLP 125, QP 62, QCQP 28;
- resueltas globalmente según MINLPLib (gap ≤ 1e-4): 214; no resueltas: 126; sin dato: 57;
- de maximización: 20. El lector las maneja: `ibex_AmplInterface.cpp:294-295`.

**Lo decisivo es el tamaño:**
- **203 de las 397 candidatas (51 %) tienen más de 100 variables.**
- En los cribados anteriores (pool de F4-2a y COCONUT):
  - ninguna instancia tenía más de 100 variables;
  - la mayor de R tenía 65.
- Para ese rango **no hay base empírica**, y los escenarios lo tratan como un supuesto (§5).

### 4.6 Disponibilidad de los `.nl` y condiciones de uso

**Disponibilidad:**
- El CSV declara el formato `.nl` en 571 de las 575 continuas.
- `minlplib.org` no es accesible desde este entorno (DNS). Para descargar habría que:
  - habilitar el host en la configuración de red del entorno; o bien
  - que el equipo suba los `.nl` manualmente.

**Licencia:**
- Según búsquedas web, las páginas de MINLPLib declaran CC-BY 4.0. **No está verificado.**
- Algunas instancias proceden de otras colecciones (p. ej. GLOBALLib o el libro de BARON) que pueden tener
  condiciones propias.
- Antes de descargar hay que leer las condiciones en el sitio.
- Si se confirma CC-BY 4.0:
  - se pueden usar y publicar los `.bch` convertidos, citando MINLPLib y la fuente original de cada instancia;
  - hasta entonces, no se publica ningún dato curado del CSV (§1).

### 4.7 Trabajo para validar e incorporar las instancias con la infraestructura de F5-2a

| Paso | Qué se reutiliza | Qué es nuevo | Estimación |
|---|---|---|---|
| 0. Prerregistro F5-3a | Estructura de `PREREG_F5-2a.md` y de A3 | Lista de candidatas congelada **desde estos metadatos, antes de descargar**<br>Regla de familias (§7.1)<br>Estrato «U3»<br>Regla de decisión (§8) | 0,5 día |
| 1. Obtener los `.nl` | — | Habilitar el host o subida manual<br>Hash de cada archivo<br>Verificar la licencia | Depende del equipo |
| 2. Convertir y validar (V-a/b/c) | `run_f52a_convert.sh`, `nl2bch`, `nlcheck`, `f52a_validate.py` | Opcional, prerregistrada: V-d, el óptimo de IbexOpt frente a `primalbound` de MINLPLib | 0,5 día, minutos de cómputo |
| 3. Duplicados por firma | `bchsig`, firmas de `benchs/optim` y COCONUT | — | Horas |
| 4. Fidelidad de la fuente (A3 y G2 análogo) | `f52a_source_cert.py`, `f52a_g2_a3.py` | G2 con hasta **101 instancias compartidas** de igual tamaño (en COCONUT eran 4): mucho más fuerte | 0,5 día; ≤ 1 h de cómputo (202 corridas V1 de ≤ 60 s, 4 procesos) |
| 5. Cribado V1 (semilla 1, 60 s) | `run_f52a_screen.sh`, `f52a_select.py`, `f52a_population_summary.py` | Solo la lista y el estrato | ≈ 1-1,5 h (194-397 instancias, 4 procesos) |
| 6. Selección, reserva y listas congeladas | La misma regla. **`F52_E.txt` y `F52_H.txt` no cambian**: se añaden `F53_E.txt` y `F53_H.txt` | — | 0,5 día |
| 7. Potencia final y enmienda del diseño (evaluación conjunta) | `f52_power_final.py` | Composición conjunta | 0,5 día |

- **Total hasta poder lanzar la evaluación conjunta: ≈ 3-4 días de trabajo**, sin contar el tiempo que tarde el
  acceso a los archivos.
- **Cómputo de la evaluación conjunta**, a partir de §9 de `F5-2_DISENO.md`:
  - lo actual: 11-12 h;
  - ≈ 15-20 instancias R nuevas: ≈ 1-2 h, con cota de 8 h;
  - ≈ 20-25 instancias D nuevas, a 30 min secuenciales cada una: ≈ 10-13 h;
  - corridas con registro: ≈ +2-3 h.

  En total, **≈ 25-30 h**. El grueso son las D, que son el análisis secundario.

## 5. Cuántas familias nuevas podrían entrar, y con qué potencia (`results/f53v/power_scenarios.txt`)

### 5.1 Base empírica

Todos los cribados abiertos anteriores con V1 (semilla 1, 60 s):
- pool de F4-2a (58 instancias);
- COCONUT (77 instancias).

Se excluyen las 16 de F4-2a IE, porque estaban preseleccionadas.

Proporción de familias con alguna instancia en R, según el tamaño mínimo de la familia:

| Variables (mín. de la familia) | Familias | Con R | Solo D | P(R) contraída* |
|---|---|---|---|---|
| 1-5 | 11 | 1 | 1 | 0,14 |
| 6-10 | 37 | 16 | 9 | 0,42 |
| 11-20 | 11 | 3 | 5 | 0,28 |
| 21-50 | 27 | 6 | 7 | 0,23 |
| 51-100 | 8 | 1 | 2 | 0,18 |
| > 100 | 0 | — | — | sin datos |
| **Total** | **95** | **27 (28 %)** | 24 | |

\* (R + 4 · 0,284) / (n + 4): contracción hacia la tasa global, para no fiarse de tramos con pocas familias.

**Por fuente:**
- GLOBALLib (U1): 10 de 30 familias (33 %);
- COCONUT (U2): 17 de 65 (26 %).

Contraste:
- en la reserva de F5-1 (el resto de `benchs/optim`) solo 4 de 50 familias tuvieron R (8 %);
- ese es el escenario de **estrés**.

### 5.2 Escenarios de elegibilidad

No se asume que todas las continuas sirvan.

| Escenario | P(R) por familia, ≤ 100 variables | > 100 variables | Validación | Solo operadores dudosos | «Relacionadas» |
|---|---|---|---|---|---|
| Optimista | tasa × 1,5 (máximo 0,8) | 0,05 | 1,00 | × 1 | × 1 |
| Central | tasa | 0,02 | 0,95 | × 0,5 | × 1 |
| Pesimista | tasa × 0,5 | 0 | 0,85 | × 0 | × 0 |
| Estrés | 0,08 plano (reserva de F5-1) | 0 | 0,85 | × 0 | × 0 |

**Cómo se simula:**
- 4000 simulaciones del cribado.
- La reserva se sortea con la regla principal, como en F5-2a: floor(k/3 + 0,5) de las k familias nuevas con R van a
  H, y lo mismo con las de solo D.
- Después, E se reagrupa con tres reglas:
  - **principal**;
  - **«hs y st_e unidas»**: el análogo de la regla secundaria de F5-2. K actual = 9; hs62 se une a hs y todas las
    `st_e<n>` forman una familia;
  - **agrupada**: primer token del nombre. Es una cota inferior: p. ej. las 43 `st_*` son una sola familia.
- Una familia reagrupada que coincide con una familia de E (hs, ex8) se funde con ella y no suma K.

### 5.3 Familias nuevas en E-R y K conjunto

Media, con los percentiles 10-90 entre corchetes:

| Regla | Escenario | Familias con R (k_R) | Nuevas en E-R | K conjunto | P(K ≥ 20) | P(K ≥ 30) |
|---|---|---|---|---|---|---|
| principal (K actual 15) | optimista | 30,1 | 20,1 [17-24] | 35,1 | 1,00 | 0,98 |
| | **central** | **17,9** | **11,9 [9-15]** | **26,9** | **1,00** | **0,17** |
| | pesimista | 7,3 | 4,9 [3-7] | 19,9 | 0,61 | 0 |
| | estrés | 5,3 | 3,5 [2-5] | 18,5 | 0,28 | 0 |
| hs y st_e unidas (K actual 9) | optimista | | 16,8 | 25,8 | 0,99 | 0,09 |
| | central | | 10,2 | 19,2 | 0,44 | 0 |
| | pesimista | | 4,4 | 13,4 | 0 | 0 |
| | estrés | | 3,2 | 12,2 | 0 | 0 |
| agrupada (K actual 9) | optimista | | 10,9 | 19,9 | 0,56 | 0 |
| | central | | 6,8 | 15,8 | 0,03 | 0 |
| | pesimista | | 3,3 | 12,3 | 0 | 0 |
| | estrés | | 2,5 | 11,5 | 0 | 0 |

**Familias nuevas de solo D en E**, tras la reserva: 13-20 según el escenario. Pesan en el cómputo (§4.7), no en el
análisis principal.

### 5.4 Potencia

Mismo modelo que `f52_power_final.py`:
- efecto de familia, de instancia y de semilla;
- 3 semillas;
- IC t de las medias de familia;
- NI si U < 1,10.

Las familias nuevas se suponen de una instancia, lo que es conservador. Varianza central:

| Regla | Escenario | A: P(NI) con θ = 0 / −3,4 % | B: P(NI) con θ = 0 / −3,4 % | C sola: P(NI) con θ = 0 / −3,4 % | Semiancho del IC: A → B |
|---|---|---|---|---|---|
| principal | optimista | 0,31 / 0,50 | 0,64 / 0,88 | 0,40 / 0,64 | 0,128 → 0,081 |
| | **central** | 0,31 / 0,50 | **0,52 / 0,77** | 0,24 / 0,41 | 0,128 → **0,093** |
| | pesimista | 0,31 / 0,50 | 0,40 / 0,64 | 0,10 / 0,16 | 0,128 → 0,110 |
| | estrés | 0,31 / 0,50 | 0,37 / 0,61 | 0,07 / 0,11 | 0,128 → 0,114 |
| hs y st_e unidas | central | 0,17 / 0,32 | 0,39 / 0,63 | 0,21 / 0,35 | 0,173 → 0,112 |
| agrupada | central | 0,17 / 0,32 | 0,33 / 0,54 | 0,14 / 0,23 | 0,173 → 0,125 |

- P(SUP) ≤ 0,13 en todos los casos.
- El semiancho está en escala logarítmica: 0,128 ≈ ±13,7 % y 0,093 ≈ ±9,7 %.
- Con B central, la NI se alcanza si la razón observada ρ̂ ≲ 1,00. Con A hace falta ρ̂ ≲ 0,97.

**Sensibilidad a la varianza** (regla principal, elegibilidad central), P(NI) de A → B:

| Varianza | θ = 0 | θ = −3,4 % |
|---|---|---|
| Optimista | 0,42 → 0,66 | 0,65 → 0,89 |
| Central | 0,31 → 0,52 | 0,50 → 0,77 |
| Pesimista | 0,19 → 0,33 | 0,33 → 0,54 |

**Referencia** (varianza central): P(NI) según K, con θ = 0 y con θ = −3,4 %:

| K | 15 | 20 | 25 | 30 | 40 | 50 | 60 |
|---|---|---|---|---|---|---|---|
| θ = 0 | 0,31 | 0,40 | 0,50 | 0,56 | 0,70 | 0,80 | 0,88 |
| θ = −3,4 % | 0,50 | 0,65 | 0,75 | 0,82 | 0,92 | 0,96 | 0,98 |

### 5.5 Lectura de §5

1. **Con la regla principal, MINLPLib casi duplica K en el escenario central** (15 → 27), y llegar a K ≥ 20 es
   casi seguro.
   - Con elegibilidad pesimista, K ≈ 20.
   - Con el rendimiento de la reserva de F5-1, K ≈ 18,5.
2. **La ganancia de potencia es real, pero moderada.** Con θ = 0:
   - P(NI) pasa de 0,31 a 0,52 (central);
   - en los escenarios calculados (un supuesto optimista cada vez) no pasa de 0,66.

   Para P(NI) ≥ 0,8 con θ = 0 harían falta ≈ 50 familias, y MINLPLib no las da ni en el escenario optimista.
3. **La mayor ganancia está en la precisión**: el IC pasa de ±13,7 % a ≈ ±9,7 %. Y en la diversidad: una tercera
   fuente, con problemas de pooling, empaquetamiento de círculos, redes de agua, flujo de potencia y redes neuronales.
4. **La regla de familias pesa casi tanto como la elegibilidad.**
   - Si el equipo considera que las `st_e<n>` no son problemas independientes, K central es 19 y no 27.
   - Es la misma cuestión que con hs en F5-2. Hay que decidirla **antes** de cribar (§7.1).
5. **C sola** (una evaluación independiente posterior solo con MINLPLib) tiene poca potencia: 0,24/0,41 en el
   escenario central. Su valor es de replicación, no de decisión.

## 6. Comparación de las tres alternativas

| | **A. F5-2 ahora** (estimación y robustez) | **B. Ampliar primero y evaluación conjunta** | **C. A ahora + evaluación independiente posterior con MINLPLib** |
|---|---|---|---|
| P(NI), central, θ = 0 / −3,4 % | 0,31 / 0,50 | 0,52 / 0,77 (pesimista: 0,40 / 0,64) | A: 0,31 / 0,50; C sola: 0,24 / 0,41; combinada: ≈ B, ver riesgos |
| IC del efecto | ±13,7 % | ≈ ±9,7 % | Dos IC anchos, o uno combinado |
| Cómputo | 11-12 h | ≈ 25-30 h | ≈ 11-12 h + 15-18 h |
| Trabajo y calendario | Listo para lanzar | +3-4 días de preparación antes de la evaluación | A ya; la segunda parte, igual que B pero después |
| Independencia de los datos | Usa E de F5-2 ahora. H intacta | Usa E de F5-2 y E de MINLPLib en un único análisis. Las dos reservas H siguen intactas | La segunda parte es una réplica en una fuente nueva, valiosa para la generalización |
| Riesgos metodológicos | Resultado INCONCLUSO probable (ya declarado) | Regla de familias de MINLPLib (§7.1)<br>Fidelidad de la fuente<br>Instancias > 100 variables sin base empírica<br>Retraso | **Mirada intermedia**: si la segunda parte o su análisis combinado se deciden o ajustan después de ver A, se pierde el control del error (parada opcional). Solo se evita prerregistrando **ahora** que se hará pase lo que pase en A, con su análisis combinado |
| Si MINLPLib rinde poco | — | Se vuelve a A (regla de §8): se pierden los días de preparación, no datos | La segunda parte no aporta potencia |

**Valoración:**
- **C está dominada por B**:
  - mismo cómputo y misma preparación;
  - menos potencia en la parte independiente;
  - un riesgo de mirada intermedia que B no tiene.

  Su única ventaja es tener antes el resultado de F5-2. Eso equivale a hacer A, porque la segunda parte tendría
  poca potencia.
- **La decisión real es entre A y B.** B compra ≈ +0,2 de P(NI) y un IC ≈ 27 % más estrecho a cambio de ≈ 3-4
  días y ≈ 15 h de cómputo más.

## 7. Limitaciones de este estudio

1. **Las familias son heurísticas sobre nombres.**
   - La regla principal trata cada `st_e<n>` como un problema distinto, igual que cada `hs<n>`.
   - Las `st_*` son el 31 % de las familias nuevas y el 50 % de las que tienen alguna instancia de ≤ 100 variables.
     La potencia depende de cómo se agrupen (§5.5).
   - **Propuesta (§7.1):** fijar en el prerregistro la regla principal y la secundaria «hs y st_e unidas», sin
     verlas con datos.
2. **Los duplicados solo se detectan por indicios.**
   - Con los metadatos se excluyeron 6 duplicados y 16 reformulaciones, pero pueden quedar otros:
     - versiones escaladas;
     - reformulaciones sin referencia común;
     - instancias de GLOBALLib renombradas.
   - Las firmas estructurales (`bchsig`) y el G2 análogo lo resolverían tras la descarga.
   - El efecto de dejarlos pasar sería sobrestimar K.
3. **Elegibilidad:**
   - Las tasas salen de 95 familias de dos fuentes, con pocas familias por tramo.
   - Para el 51 % de las candidatas (> 100 variables) no hay ninguna base: se supuso P(R) ≤ 0,05.
   - Los escenarios cubren un rango amplio, pero **el cribado real podría quedar fuera de él**.
   - Las tasas no dependen del número de instancias de la familia. Las familias grandes de MINLPLib (wastewater 16,
     pooling_foulds 12, kall_congruentcircles 11, powerflow 14) podrían tener más probabilidad de aportar una R. Ni
     siquiera el escenario optimista recoge esto del todo.
4. **Compatibilidad:** sin las cotas de las variables, ni el comportamiento real de los operadores dudosos, ni la
   fidelidad de la fuente. La tasa de validación es la de COCONUT (93 de 98).
5. **Modelo de potencia:**
   - Es el de F5-2, con componentes de varianza estimados en F4-2.
   - Supone que el efecto de V2 es homogéneo entre fuentes. Si MINLPLib se comporta distinto, el análisis conjunto
     mediría una mezcla. Por eso el efecto por fuente debería ser un análisis secundario declarado.
6. **Procedencia:**
   - La URL y la fecha de descarga del CSV no se pudieron verificar.
   - La licencia procede de búsquedas web.
7. **Instantánea:** MINLPLib cambia en el tiempo. Si se descarga más adelante, los `.nl` deben corresponder a esta
   lista congelada: nombre y hash por archivo.

### 7.1 Decisiones previas que harían falta si se elige B

- Lista de candidatas congelada desde estos metadatos, con su hash, antes de descargar. Ya está en
  `results/f53v/minlplib_continuous.csv`, columna `candidate`.
- Regla de familias:
  - principal: la de este informe;
  - secundaria: «hs y st_e unidas».
- Opcional, solo por presupuesto: cribar únicamente las instancias de ≤ 100 variables (194).
  - Es un recorte por metadatos, decidido antes de cualquier corrida.
  - No cambia los criterios R/D.
  - Reduce el cribado y, sobre todo, las D nuevas.
  - Coste: en el escenario central se pierde ≈ 1 familia con R esperada (55 familias de más de 100 variables, con
    P(R) supuesta de 0-0,05).
- Reglas sin cambios:
  - R y D con V1, semilla 1, 60 s;
  - un representante por grupo;
  - ≤ 3 instancias por familia, ≤ 2 en D;
  - reserva de un tercio por estrato (U3 × «tiene R»);
  - margen del 10 % y límite de 300 s.

## 8. Recomendación

**B escalonada, acotada en tiempo, con vuelta a A:**

1. **B1, sin V2.** Se necesita autorización: descarga, habilitar el host o subida manual, y verificar la licencia.
   - Antes de descargar, prerregistrar F5-3a con lo de §7.1 y con una regla de decisión fija:
     - **si el K conjunto con la regla principal es ≥ 20**, la evaluación principal de F5-2 pasa a ser la conjunta.
       Por la regla ya acordada, sería un estudio de no inferioridad. Aun así, su potencia sería ≈ 0,4-0,5 si
       θ = 0, así que el resultado INCONCLUSO seguiría siendo posible;
     - **si queda < 20**, se ejecuta F5-2 con la población actual (A). Las familias nuevas quedan sin contacto con
       V2, reservadas para el futuro.

       Alternativa que el equipo puede preferir: incluirlas igualmente como estudio de estimación. Ganaría
       precisión, pero gastaría datos nuevos sin llegar a la no inferioridad.
   - Después: conversión, validación, firmas, G2 análogo y cribado **solo con V1**.
2. **Plazo**: si los archivos no están disponibles o la validación (G2 análogo) falla en un plazo que fije el
   equipo (propongo ≈ 1 semana), se vuelve a A sin más búsquedas.
3. Mientras tanto, **las listas E y H de F5-2 siguen congeladas** y no se ejecuta nada de V2.

**Por qué:**
- El objetivo es una mejora real y generalizable.
  - B casi duplica las familias de evaluación en el escenario central y añade una tercera fuente.
  - El paso que resuelve la incertidumbre principal (el rendimiento) solo usa V1. No compromete la comparación
    V1/V2 ni las reservas.
- **La regla de §8 limita el coste de equivocarse:** en el peor caso se pierden ≈ 3-4 días, no datos.
- Con los números de §5, MINLPLib es **moderadamente prometedora**:
  - P(K ≥ 20) = 1,00 en el central y 0,61 en el pesimista;
  - pero no decisiva: P(NI | θ = 0) ≈ 0,5.

**Cuándo preferir A:**
- si el calendario pesa más que la precisión;
- si el equipo considera que las `st_*` deben agruparse (regla agrupada: K central ≈ 16 y P(NI) 0,33);
- si no es posible obtener los archivos.

En ese caso, A sigue siendo un estudio válido de estimación y robustez, como ya se acordó.

**Decisiones que necesita el equipo:**
1. A o B escalonada.
2. Si es B:
   - autorizar la descarga (habilitar `minlplib.org` o subir los `.nl`) y la verificación de la licencia;
   - aprobar la regla de familias de §7.1;
   - decidir si se recorta a ≤ 100 variables;
   - fijar el plazo.
3. Descartar C, salvo que se prerregistre ahora como compromiso incondicional.

## 9. Archivos y reproducción

**Scripts** (en `experiments/lsmear_f5/f53v/`):
- `f53v_minlplib.py`: verifica el SHA-256 del CSV y escribe `provenance.txt`, `minlplib_continuous.csv`,
  `candidate_families.csv` y `viability.txt`.
- `f53v_power.py`: lee `candidate_families.csv` y los cribados anteriores
  (`lsmear_f4/results/f42a_pool_s1_t60.tsv`, `lsmear_f5/results/f52a/screen_s1_t60.tsv`). Escribe
  `power_scenarios.{txt,csv}`.
  - Semilla 20261221.
  - Salida determinista: dos ejecuciones dan los mismos archivos.

**Reproducción**, desde `experiments/`, con el CSV de SHA-256 `8df52de7…d0c`:

```bash
python3 -I lsmear_f5/f53v/f53v_minlplib.py /ruta/a/instancedata.csv lsmear_f5/results/f53v
```

```bash
python3 -I lsmear_f5/f53v/f53v_power.py lsmear_f5/results/f53v
```

Los hashes de los scripts y de las salidas están en `results/f53v/SHA256SUMS`. Las rutas son relativas a
`experiments/lsmear_f5`, y desde ahí se comprueban con `sha256sum -c results/f53v/SHA256SUMS`. El hash del CSV
está en `provenance.txt` y en §2.
