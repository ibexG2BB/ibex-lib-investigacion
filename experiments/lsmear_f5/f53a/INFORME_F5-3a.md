# Informe F5-3a: ampliación de la población con MINLPLib (descarga, conversión, validación y cribado con V1)

Fecha: 2026-12-22. Rama `exp/lsmear-f5`. Prerregistro: `PREREG_F5-3a.md` (commit `f939b4a92`, publicado **antes** de
descargar ningún modelo). Adjudicación D3: `ENMIENDA_F5-3a-D3.md`.

**En esta etapa solo se corrió V1** (semilla 1, 60 s). **No se ejecutó ninguna corrida de V2**, V2-N, V0 ni V3. No se
implementó ninguna variante, no se ajustó ningún parámetro y no se modificó ningún modelo. Las listas `F52_E.txt` y
`F52_H.txt` no cambian.

## 0. Resumen

| Punto | Resultado |
|---|---|
| Modelos descargados | 148 `.nl` (136 candidatas + 12 para el G2 análogo), 0 fallos |
| Convertidos / validados | 147 / 143 |
| Candidatas cribadas | 121 instancias en 45 familias principales |
| G2 análogo | **PASA**: 12 de 12 intervalos se cortan |
| Elegibles | R 10, D 2 (6 familias con R, 2 solo con D) |
| Reserva H nueva (prerregistrada) | 5 instancias: hs62, st_iqp (3), minlphi; 2 familias con R |
| **E nueva** | **6 instancias** (R 5, D 1); **4 familias con R**: ann, mathopt, st_e16, wastewater; D: pricing050 |
| **K principal** (familias con R en E, F5-2 + MINLPLib) | **14 + 4 = 18 < 20** |
| **Decisión prerregistrada** | **No** se propone la evaluación conjunta de no inferioridad. **Se vuelve a F5-2 como estudio de estimación y robustez** |
| Potencia con K = 18 (central, θ = 0) | P(NI) = 0,37 (base F5-2 sola: 0,29). Con θ = −3,4 %: 0,60 |
| Predicción de F5-3v (central) | k_R = 17,9 familias nuevas con R; observado: **6**. El resultado cae en el escenario «estrés» de F5-3v |

## 1. Cumplimiento del prerregistro

| Comprobación | Resultado |
|---|---|
| Archivos del prerregistro (33 en el repositorio) | sha256 idénticos a `prereg_hashes_f53a.txt`: nada se modificó después de publicarlo |
| Herramientas | `nl2bch`, `nlcheck`, `bchsig` y `f4_run` (sha `875183…c29f`) comprobados por los scripts antes de cada paso |
| `.nl` | `run_f53a_screen.sh` comprueba que el directorio coincide con `results/f53a/nl_MANIFEST.sha256` |
| Listas congeladas | `F52_E.txt` `afed1fad…` y `F52_H.txt` `3ac93264…`, sin cambios (los comprueba `f53a_select.py`) |
| Orden | Prerregistro publicado → descarga → conversión → validación → G2 → cribado → selección → potencia |
| Escritura única | Ninguna salida se sobrescribió (los scripts se niegan) |
| Desviaciones | **Ninguna** en reglas, umbrales ni listas. Una sola acción adicional, solo informativa: la lectura de los modelos para D3 (prevista en §7) |

Tiempos reales:
- conversión y validación: 49 s;
- G2: 24 corridas en menos de 1 min;
- cribado: 121 corridas en 13 min (17:21 a 17:34 UTC, 4 procesos).

Hasta aquí, F5-3a ha consumido aproximadamente un día de trabajo de los cuatro previstos.

## 2. Descarga y procedencia

- **Origen.** 148 archivos de `https://www.minlplib.org/nl/<nombre>.nl`, con descarga secuencial (`fetch_minlplib.sh`):
  - sin fallos; 932 KB en total;
  - sitio: «Last updated: 2026-12-22», git hash `a3162f89`;
  - licencia **CC-BY 4.0** (pie de página del sitio).
- **Lo que se publica.** El manifiesto sha256 está en `results/f53a/nl_MANIFEST.sha256`; su propio sha256 es
  `540597cb…`. Los `.nl` **no** se redistribuyen. Las conversiones `.bch` sí, con atribución
  (`ATRIBUCION_MINLPLIB.md`).
- **Un `.nl` en formato binario.** 147 están en formato de texto («g»); `ann_compressor_tanh.nl` está en binario («b»).
  - El lector ASL de `nl2bch` y `nlcheck` lo lee sin problema, y la conversión se valida igual que las demás.
  - El certificado del modelo fuente (`f52a_source_cert.py`) solo lee texto. Con ese archivo responde
    `NO_APLICABLE`, sin interrumpir la cadena.
  - Ese certificado solo se usa para las INFEASIBLE, y en el cribado no hubo ninguna.

## 3. Conversión y validación (criterios de F5-2a sin cambios)

| Paso | Instancias |
|---|---|
| `.nl` descargados | 148 (136 candidatas + 12 del G2 análogo) |
| Convertidos por `nl2bch` | 147 |
| Validados (V-a, V-b, V-c) | 143 (los 12 del G2 incluidos) |
| Duplicados dentro de MINLPLib (se conserva un representante) | −10 |
| **Para cribar** | **121 en 45 familias** |

Resultados de la validación:
- **Duplicados con instancias ya usadas (D2 frente a benchs/optim y COCONUT):** ninguno entre las candidatas.
- **Fidelidad numérica:** discrepancia máxima 1,01e-14 y mínimo de puntos válidos 238 de 300.

**Excluidas en esta etapa (15):**

| Instancia | Motivo | Diagnóstico (solo informativo; el modelo no se modificó) |
|---|---|---|
| `korcns` | `nl2bch`: objetivos = 0 | Es un problema de factibilidad sin función objetivo; IbexOpt necesita un objetivo |
| `st_e04` | V-c: `domain_mismatch` = 82 | `nlcheck` (`f52a/nlcheck.cpp:139-140`) cuenta un desajuste cuando ASL evalúa el objetivo y IBEX devuelve un intervalo vacío. `st_e04` tiene `(-14.7 + x2)**1.2` y `x1**0.9` (potencias reales), y x1 tiene cota inferior 0. En los puntos con x2 = 14,7 o x1 = 0, IBEX devuelve vacío y ASL un número |
| `st_e11`, `st_e12`, `st_e21` | V-c: `domain_mismatch` = 1 | Signomiales (`x1**0.6`…). El único punto en desacuerdo es el punto inicial x = 0, en el borde del dominio |
| `ann_compressor_exp`, `ann_fermentation_tanh`, `ann_peaks_tanh` | Duplicado **confirmado** de otra instancia de MINLPLib | Misma firma completa: son reformulaciones `_exp`/`_tanh` |
| `bayes2_20`, `bayes2_30`, `inscribedsquare01`, `inscribedsquare03`, `kall_circlespolygons_c1p11`, `powerflow0009r`, `wastewater05m1` | Duplicado **posible** de otra instancia de MINLPLib | La misma firma de variables, dominio y objetivo. Regla conservadora de F5-2a |

Familias perdidas en la validación:
- `korcns`, `st_e04`, `st_e11` y `st_e12` (esta última incluye `st_e21`);
- de 49 familias principales quedan 45.

**Nota sobre los duplicados posibles.** La regla de F5-2a elige el representante **antes** del cribado.
- En `bayes2` quedó `bayes2_50`, que luego tuvo LP 0,46 < 0,5. No se cribaron `bayes2_20` ni `bayes2_30`: la regla
  está congelada.
- En las otras familias afectadas, el representante cribado tiene LP 0 o muy bajo: `kall` LP 0; `powerflow` LP 0;
  `inscribedsquare` LP 0,11.
- Por tanto, la única familia en la que la regla podría haber costado una familia R es `bayes`. Es una conjetura, no
  un dato: aunque así fuera, K sería 19, todavía < 20.

## 4. G2 análogo (12 modelos compartidos con GLOBALLib, convertido frente a original)

- **Intervalos.** Los 12 intervalos [uplo, loup] del modelo convertido y del original se cortan → **G2: PASA**. No hizo
  falta G2-A3.
- **Celdas.** Las de los dos modelos son del mismo orden. Diferencias como 5366 frente a 5010 en `ex2_1_9`, o 278
  frente a 172 en `ex14_2_6`, son las esperables entre dos escrituras del mismo modelo: orden de las restricciones,
  forma de las expresiones.
- **Comprobación añadida, solo informativa: el uso del LP.** La proporción de decisiones de LSmear tomadas con el LP
  es **la misma** en el convertido y en el original, en los 12 modelos:
  - es 0 en los cuatro `ex14_*` y en `ex7_3_3`;
  - va de 0,80 a 1,00 en los demás.

  Por eso el LP = 0 que aparece en el cribado es una propiedad del modelo, no un artefacto de la conversión (§5).

## 5. Cribado con V1 (semilla 1, 60 s; 121 corridas)

Estados: SUCCESS 75, TIME_OUT 43, UNBOUNDED_OBJ 3. No hubo INFEASIBLE ni CRASH.

**Por qué quedan fuera** (instancias):

| Motivo | Instancias | Lectura |
|---|---|---|
| SUCCESS con < 50 celdas | 40 | Demasiado fáciles: el árbol es tan pequeño que no hay decisiones que comparar |
| LP = 0 exacto (SUCCESS 22, TIME_OUT 32) | 54 | LSmear **nunca** decide con el LP (abajo) |
| 0 < LP < 0,5 | 12 | El LP decide en menos de la mitad de las bisecciones |
| UNBOUNDED_OBJ | 3 | `shiporig`, `st_qpc-m0` y `st_qpk1` tienen variables sin cota superior, el `[0, +∞)` por defecto de GAMS. IbexOpt se detiene en milisegundos con uplo = −∞. MINLPLib da óptimos finitos (−5 y −3 en las dos st_*), así que es una limitación de IbexOpt con dominios no acotados, no un error del modelo |
| Tope de 3 por familia | 1 | `st_qpk3` |
| **Elegibles** | **R 10, D 2** | |

**Qué significa LP = 0.** Los contadores pasivos de LSmear lo explican (`src/bisector/ibex_LSmear.cpp`):
- Hay 66 corridas con LP = 0: las 54 de la tabla y 12 que ya quedaban fuera por < 50 celdas. De ellas, 56 bisecan
  al menos una vez.
- En 47 de esas 56, la fila del objetivo se omite en **todas** las decisiones (`lsm_goal_skips` = `lsm_vtb`). Es el
  caso «el objetivo es igual a una variable», líneas 78-80.
- En esas instancias el LP sí se resuelve (`lsm_getdual` > 0), pero no se elige ninguna variable. La decisión cae en
  `SmearSumRelative` (líneas 269-274).
- Es la misma estructura que se estudió en F2. En esas instancias, V1 y V2 no tienen ocasión de diferir. **Excluirlas
  es exactamente lo que busca el criterio LP ≥ 0,5.**
- Las familias afectadas son sobre todo los problemas geométricos de empaquetamiento: `kall` (27 de 28), `pointpack`,
  `orth`, `maxmin`, `wallfix`, además de `kriging_peaks`, `knp`, `elec`, `lakes` y otras.

**Por familias** (45):

| Resultado de la familia | Familias |
|---|---|
| Con al menos una R | 6: ann, hs62, mathopt, st_e16, st_iqp, wastewater |
| Solo con D | 2: minlphi, pricing |
| Todas sus instancias con < 50 celdas | 16 (10 de ellas st_e, más st_glmp, trig, trigx, dispatch, filter, nemhaus) |
| Todas con LP < 0,5 | 18 (kall, pointpack, orth, kriging_peaks, waterund, …) |
| Otras (mezcla de motivos) | 3 |

## 6. Población resultante

**Reserva H** (prerregistrada: floor(k/3 + 0,5) familias por estrato, en orden sha256(«F5-3|holdout|» + familia)):
- estrato con R, k = 6 → **2 a H**: `hs62`, `st_iqp`;
- estrato solo D, k = 2 → **1 a H**: `minlphi`.

**E nueva** (`lists/F53_E.txt`, sha256 `94fffa5b…`):

| Instancia | Clase | Familia | Tipo | nvar / nctr | V1, semilla 1 | LP | Procedencia |
|---|---|---|---|---|---|---|---|
| `ann_fermentation_exp` | R | ann | NLP | 12 / 9 | 52 celdas, 0,14 s | 1,00 | Red neuronal sustituta (Schweidtmann y Mitsos 2019) |
| `mathopt3` | R | mathopt | NLP | 6 / 7 | 8636 celdas, 0,62 s | 1,00 | GAMS Model Library, problema de prueba trigonométrico |
| `st_e16` | R | st_e16 | NLP | 12 / 9 | 114 celdas, 0,23 s | 0,95 | Libro de BARON, misc/e16 |
| `wastewater02m1` | R | wastewater | QCP | 19 / 14 | 362 celdas, 1,25 s | 1,00 | Tratamiento de aguas residuales (Castro, Matos y Novais 2007; vía ANTIGONE) |
| `wastewater04m1` | R | wastewater | QCP | 23 / 21 | 144 celdas, 1,00 s | 0,65 | Ídem |
| `pricing050` | D | pricing | NLP | 50 / 5 | TIME_OUT, 2216 celdas | 1,00 | Fijación de precios (Davarnia 2021; aplicación «Marketing») |

**H nueva** (`lists/F53_H.txt`, sha256 `6618d453…`; **no se corre en esta etapa**):
- **D:** `minlphi` (64 variables, TIME_OUT);
- **R:** `hs62` (1046 celdas) y tres de `st_iqp`: `st_jcbpaf2`, `st_qpk2`, `st_iqpbk2`.

**Composición conjunta** (si el equipo la aprobara; hoy F52_E/F52_H no cambian):

| | F5-2 (congelada) | Nueva de MINLPLib | Conjunta |
|---|---|---|---|
| E-R: instancias / familias (regla principal) | 17 / 14 (15 sin unir process y hs114) | 5 / 4 | 22 / **18** |
| E-D: instancias | 17 | 1 | 18 |
| H-R: instancias | 6 | 4 | 10 |
| H-D: instancias | 5 | 1 | 6 |

Tamaños de las familias de E-R con la regla principal:
- conjunta: [2, 2, 2, 2] + 14 familias de una instancia;
- base F5-2: [2, 2, 2] + [1]×11.

**Como en F5-2, R es fácil para V1.** Las 5 R nuevas resuelven en menos de 1,3 s y con 52 a 8636 celdas. La medida
principal de F5-2 es la razón de celdas, no el tiempo, así que esto no la invalida. Pero la comparación sigue siendo
sobre árboles pequeños y medianos.

## 7. Las familias st_* y st_e*: qué pasó con la clasificación

- **st_e.** El estudio previo identificó 16 familias st_e. Pasan la validación 13. De ellas:
  - **solo `st_e16` es R**;
  - 10 resuelven en menos de 50 celdas;
  - 2 tienen LP = 0.

  La decisión «16 familias o 1» (principal frente a S1), que se estudió con cuidado, **cambia K como mucho en 0**: con
  las dos reglas, st_e aporta una familia R. La diferencia entre principal y S1 en K (18 frente a 12) viene casi
  entera de unir las HS de la base de F5-2 (14 → 8).
- **`st_iqp`** (17 instancias, una familia por prudencia): 4 R; 3 quedan por el tope y la familia fue a H.
- **`st_glmp`** (8): todas con < 50 celdas.

La conclusión práctica: casi todas las st_* son demasiado fáciles para IbexOpt en este régimen. La clasificación era
necesaria para no contar de más, pero el cribado la ha hecho poco influyente.

## 8. K, regla de decisión y sensibilidad

| Regla | K (familias con R en E) | de F5-2 | nuevas |
|---|---|---|---|
| **principal (decide)** | **18** | 14 | 4 |
| S1 (hs unidas, st_e unidas) | 12 | 8 | 4 |
| S2 (agrupada por primer token) | 12 | 8 | 4 |
| F5-2 sin fusión process~hs114 (referencia) | 19 | 15 | 4 |
| Familia fina de F5-3v (referencia) | 19 | 15 | 4 |

**Decisión prerregistrada: K_principal = 18 < 20 → se vuelve a F5-2 como estudio de estimación y robustez.** Ninguna
de las reglas alternativas alcanza 20.

Tres hechos que conviene tener presentes:
1. **La reserva cuesta 2 familias.** Sin la reserva H, K sería 20, justo el umbral. Pero la reserva estaba
   prerregistrada, y ver el resultado no es motivo para quitarla. Además, con K = 20 la potencia sería ≈ 0,40
   (F5-3v §5), así que el diagnóstico de fondo no cambia.
2. **La fusión process~hs114** (mismo modelo, descubierta en el estudio de familias) reduce la base de F5-2 de 15 a
   14. Con la base sin fusionar, K = 19, que sigue < 20.
3. **Contacto de H con E bajo las agrupaciones gruesas.** La reserva se definió con la regla principal, con la que
   las tres familias nuevas de H no tienen contacto con E. Pero:
   - con S1, `hs62` (H) comparte la familia «hs» con las 7 familias HS de E-R;
   - con S2, además, `st_iqp` (H) comparte «st» con `st_e16` (E).

   Si algún día H se usa para confirmar, debe informarse también sin esas dos familias. Es la misma cautela ya
   declarada para `hs103` (H) ~ `hs101`/`hs102` (E).

## 9. Potencia revisada (modelo de F5-3v sin cambios)

P(NI) = P(cota superior del IC 95 % < log 1,10), con los tamaños reales de R por familia; 4000 simulaciones por celda.

| Regla | K | Escenario | P(NI), θ = 0 | P(NI), θ = −3,4 % | P(superioridad), θ = −3,4 % | Semiancho del IC (θ = 0) |
|---|---|---|---|---|---|---|
| principal | 18 | optimista | 0,48 | 0,74 | 0,10 | 0,097 |
| principal | 18 | **central** | **0,37** | **0,60** | 0,09 | 0,115 |
| principal | 18 | pesimista | 0,25 | 0,39 | 0,06 | 0,151 |
| S1 | 12 | central | 0,25 | 0,43 | 0,07 | 0,144 |
| S2 | 12 | central | 0,25 | 0,42 | 0,06 | 0,145 |
| F5-2 sin fusión | 19 | central | 0,39 | 0,62 | 0,08 | 0,112 |
| Referencia: solo F5-2, base 14 / 15 | 14 / 15 | central | 0,29 / 0,30 | — | — | — |

Lectura:
- **Si V2 no cambia nada** (θ = 0), la probabilidad de declarar la no inferioridad con el margen del 10 % es del 25-48 %
  con K = 18, según la varianza.
- **Si V2 ahorra un 3,4 %** (la estimación de F4-1), sube al 39-74 %.
- Para P(NI) ≈ 0,8 con θ = 0 harían falta **unas 50 familias** (F5-3v §5).
- **La probabilidad de demostrar superioridad es ≤ 0,11 en todos los casos.**
- El semiancho central del IC es 0,115 en log: un IC de ±12 % alrededor de la estimación.

## 10. Por qué la predicción de F5-3v fue demasiado optimista

F5-3v predijo, en el escenario central, 17,9 familias nuevas con R (percentiles 10-90: 13-23) y P(K ≥ 20) = 1,00.
Se observaron **6**, en el escenario «estrés» de F5-3v (5,3).

Dos causas, medibles:
1. **Menos familias candidatas.** F5-3v contaba 84 familias finas con ≤ 100 variables. El estudio de familias de
   F5-3a, más estricto, dejó 49 para cribar, y la validación 45:
   - excluyó componentes enteras por contacto (st_concave, 32 instancias; pooling, 18; …);
   - unió en una sola familia cada una las 7 familias finas de st_iqp, las 4 de st_glmp y las 5 de kall.
2. **Menos familias R por familia cribada: 6/45 = 13 %**, frente al 28 % de los cribados de GLOBALLib y COCONUT en
   los que se basó la tasa. Las familias nuevas de MINLPLib son de dos tipos que no dan R:
   - problemas pequeños y fáciles (las st_*, < 50 celdas);
   - problemas cuyo objetivo es una variable: empaquetamientos geométricos y modelos sustitutos (ANN, kriging), con
     LP = 0.

   F5-3v suponía que las familias nuevas se comportarían como las de GLOBALLib y COCONUT, y **esa suposición no se
   cumplió**. Es una lección de método: una tasa de elegibilidad estimada en una biblioteca no se traslada a otra
   con distinta composición.

## 11. Presupuesto de cómputo

| Plan | Cómputo estimado |
|---|---|
| F5-2 tal como está (E congelada, V1 y V2 × semillas 2, 3, 4 × 300 s; cronometradas secuenciales + con registro) | ≈ 11-12 h (`F5-2_DISENO.md` §9) |
| Añadir la E nueva de MINLPLib (6 instancias) | R: ≈ 0,01 h (cota 2,5 h si todas llegaran a 300 s); D: ≤ 0,5 h; con registro: ≈ 0,1 h |
| **Total con la E nueva** | **≈ 12 h (cota 15 h)**: casi todo es el estrato D de F5-2 |

Las 6 instancias nuevas añaden ≈ 0,6 h, un 5 %.

## 12. Limitaciones

- **Una sola semilla y 60 s en el cribado.** La clasificación R/D/fuera es la de F5-2a: una instancia en el borde
  (LP 0,44-0,46, 48 celdas) podría cambiar con otra semilla. No se re-criba: la regla está congelada.
- **Duplicados posibles.** La regla de firma puede haber descartado como «posible duplicado» instancias con datos
  distintos (`bayes2_20`/`_30`; §3). Es conservadora.
- **Dominios no acotados y potencias reales.** Hay 3 exclusiones por UNBOUNDED_OBJ y 4 por desajuste de dominio en
  V-c. Son límites de IbexOpt y de la conversión con estos modelos tal como se publican. No se «arreglaron» los
  modelos, por mandato.
- **≤ 100 variables.** No se cribaron las candidatas más grandes. No sabemos cuántas R habría entre ellas.
- **El modelo de potencia** es el de F5-3v: varianzas estimadas con datos de F4/F5-1, no con V2 en esta población. Es
  una orientación, no una garantía.
- **La E nueva es pequeña y fácil.** Las 5 R nuevas tienen árboles de 52 a 8636 celdas. Generalizan poco hacia
  problemas difíciles.

## 13. Recomendación

1. **Aplicar la decisión prerregistrada:** K = 18 < 20 → **no** plantear la evaluación conjunta de no inferioridad
   como prueba confirmatoria. Volver a **F5-2 como estudio de estimación y robustez** (plan A). El informe final dará la
   razón de celdas V2/V1 con su IC y las comprobaciones de robustez, sin declarar no inferioridad ni superioridad.
   - Ni siquiera con 20 familias la potencia (≈ 0,40) justificaría una afirmación confirmatoria.
2. **Composición** (decisión del equipo; hoy F52_E/F52_H no cambian). Dos opciones, a elegir **antes** de cualquier
   corrida de V2:
   - **(a) F5-2 sin cambios.** Solo F52_E: K = 14. Es el plan congelado.
   - **(b) F5-2 + E nueva como análisis secundario predeclarado.** El análisis principal sigue siendo F52_E (K = 14).
     Además se informa siempre el conjunto F52_E + F53_E (K = 18).
     - Coste: +0,6 h.
     - Ganancia: un IC algo más estrecho (semiancho 0,13 → 0,115 en el escenario central) y cuatro familias de
       aplicaciones distintas (redes neuronales sustitutas, aguas residuales, un problema trigonométrico y st_e16).
     - Como F53_E se fijó sin ver nada de V2, añadirla no abre una vía de selección, siempre que se informen las dos
       estimaciones.

   **Mi recomendación es (b)**, por su coste bajo y porque aumenta la diversidad. Pero no cambia la naturaleza del
   estudio: sigue siendo de estimación.
3. **Reservas H** (F52_H y F53_H): no tocarlas. Si en el futuro hubiera una fase confirmatoria, informarla también sin
   `hs103`, `hs62` y `st_iqp` (§8.3).
4. **No ampliar más MINLPLib por ahora** (> 100 variables u otras bibliotecas). Lo observado aquí sugiere un
   rendimiento todavía menor: los problemas grandes de MINLPLib son, en su mayoría, de las mismas familias de
   empaquetamiento y de modelos sustitutos con LP = 0. Además, hacer el estudio de potencia del 80 % exigiría unas 50
   familias. Sería otro proyecto, no una ampliación.

## 14. Archivos

| Ruta | Contenido |
|---|---|
| `f53a/PREREG_F5-3a.md`, `prereg_hashes_f53a.txt` | Prerregistro (sin cambios) y sus hashes |
| `f53a/ENMIENDA_F5-3a-D3.md` | Adjudicación D3 (`mathopt3`: problema distinto) |
| `f53a/INFORME_F5-3a.md` | Este informe |
| `f53a/ATRIBUCION_MINLPLIB.md` | Licencia CC-BY 4.0 y cambios |
| `f53a/bch/*.bch` | 147 conversiones de MINLPLib (CC-BY 4.0) |
| `f53a/lists/F53_E.txt`, `F53_H.txt`, `screen_validated.txt` | Listas nuevas (F52_E/F52_H sin cambios) |
| `results/f53a/nl_MANIFEST.sha256` | sha256 de los 148 `.nl` descargados (no se publican los `.nl`) |
| `results/f53a/convert/`, `check/`, `sig_minlplib.tsv`, `validation.csv`, `validation_summary.txt` | Conversión y validación |
| `results/f53a/g2*.tsv`, `g2.csv`, `g2_report.txt` | G2 análogo |
| `results/f53a/screen_s1_t60.tsv`, `population.csv`, `population.txt` | Cribado con V1 y población |
| `results/f53a/power_budget.txt`, `power_budget.csv` | K, potencia y presupuesto |
| `results/f53a/runs_log.txt` | Registro de corridas (sha del binario, carga, horas) |
| `f53a/results_hashes_f53a.txt` | sha256 de todo lo anterior |

En `results/f53a/check/*.json`, el campo `nl` apunta al directorio local donde se descargaron los `.nl`. Para
reproducir, se descargan con `fetch_minlplib.sh` y se verifican con `nl_MANIFEST.sha256`.
