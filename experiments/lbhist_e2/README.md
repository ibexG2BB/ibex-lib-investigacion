# Experimento E2 (piloto): comparación contrafactual en casi-empates de LSmear

Rama `exp/lsmear-e2`, creada desde `eb944ed` (rama `exp/lsmear-lbhist`, E1). Sin push.

**Este documento se escribió antes de ejecutar el piloto** (secciones 1–9). Los resultados van al final,
en una sección aparte. Si hay que cambiar algo del diseño durante la implementación, se anota como enmienda
con su motivo.

## 1. Pregunta

Cuando LSmear da puntajes parecidos a varias variables, ¿bisectar otra variable produce mejores ganancias de
cota inferior (LB) en el paso siguiente? ¿Esa diferencia supera el ruido, se repite entre instancias y semillas
y se puede predecir con el historial de la variable mejor que con los puntajes de LSmear?

E2 **no** cambia ninguna decisión del optimizador. No se implementa LSmear adaptativo.

**Importante:** E2 mide una recompensa *local*, de un paso. Que una variable cierre más gap en las dos hijas
inmediatas **no implica** que el árbol completo sea más pequeño. Eso solo se puede medir con búsquedas completas
que cambien la regla (un E3 futuro).

## 2. Protocolo contrafactual

En cada bisección de la muestra, **después** de que LSmear decidió y **antes** de procesar las hijas, el
optimizador llama a una sonda (`BisectionProbe`, puntero `NULL` por defecto). Para cada variable candidata `v`,
cada hija (izquierda o derecha) y cada repetición, la sonda:

1. hace `fork()`: el proceso hijo es una copia exacta de la búsqueda en ese instante (estado interno de ACID,
   generador aleatorio de X-Taylor, solucionadores LP, propiedades de la caja);
2. en la copia, divide la caja padre por `v` con la misma regla que IBEX
   (`Cell::bisect(BisectionPoint(v, 0.5, true))`, la razón de `DefaultOptimizerConfig`);
3. contrae la hija con el mismo contractor y los mismos pasos que `Optimizer::contract_and_bound` hasta el
   contractor inclusive: `y ≤ ymax`, evento de contracción, `ContractContext` con impacto
   `{variable bisectada, y}`, `ctc.contract`;
4. **no** busca un UB nuevo: el UB y `ymax` quedan congelados en sus valores al momento de la decisión;
5. envía el resultado al proceso principal por una tubería y termina con `_exit` (sin vaciar búferes).

El proceso principal solo espera y lee resultados: su estado no cambia. Esto se verifica con las pruebas de
identidad de la sección 8.

**Qué se reproduce exactamente y qué no.**
- *Repetición 0* (estado exacto): cada hija se contrae desde el estado de la búsqueda al momento de la decisión.
  Para la variable elegida por LSmear, la hija izquierda reproduce **exactamente** la contracción real
  (se verifica bit a bit contra `L_lb_ctc` del registro principal).
- La hija derecha real se contrae *después* de la izquierda, con otro estado: ACID ya contó una llamada más, y
  el generador aleatorio y la búsqueda de UB de la hija izquierda ya actuaron. En E2 las dos hijas se contraen
  desde el **mismo** estado de decisión, que es un protocolo estandarizado e igual para todas las alternativas.
  Por eso la hija derecha de la variable elegida **no** es una reproducción exacta. La diferencia con la
  `R_lb_ctc` real se reporta como "sensibilidad al estado".
- *Repeticiones 1 y 2*: igual que la 0, pero se reinicia el generador aleatorio con una semilla común a todas
  las alternativas de la caja (`RNG::srand(7919·fila + r)`). Así se mide cuánto cambia la recompensa al cambiar
  solo las esquinas aleatorias de X-Taylor.
- *Reejecución*: una de cada 10 cajas repite la repetición 0. Debe dar resultados idénticos (determinismo).

## 3. Selección de la muestra (`e2_plan.py`, salida en `plan/`)

Fuente: los registros de E1 (grupo A, semillas 1, 2, 3). La búsqueda principal es determinista e idéntica con
o sin sonda, así que la fila `row` de E1 designa la misma caja en E2.

**Instancias** (`instances_E2.txt`): todas las del grupo A con ≥ 50 decisiones elegibles (estrato X) en
cada semilla. Quedan 13 instancias con frecuencias de casi-empate alta, media y baja, y de 3 a 24 variables.
Excluidas, con su motivo:
- `bearing`: casi nunca hay UB finita (≈1 decisión elegible por semilla);
- `ex14_2_7`, `ex7_3_5bis`, `schwefel5`, `schwefel5-abs`: LSmear nunca decide con su LP, así que la propuesta
  no actuaría ahí;
- `ex2_1_9fact`: es una reformulación de `ex2_1_9`; incluirla contaría dos veces el mismo problema.

**Decisión elegible**: tomada por LSmear con su LP (`path`=1), con UB finita y `gap = ymax − LB_padre > 0`.
- **Estrato X** (análisis principal): LSmear eligió una variable original y hay al menos otra variable original
  con puntaje ≥ 0,9 × el puntaje de la elegida. Candidatas: la elegida más hasta 2 variables originales de esa
  banda, en orden de puntaje (máximo 3). Si `y` también está en la banda, se prueba aparte (`extra_y`), fuera
  del análisis principal.
- **Estrato Y** (aparte): LSmear eligió `y` y hay al menos una variable original en la banda. Candidatas: `y`
  más hasta 2 variables originales.

**Muestreo sistemático** dentro de cada corrida, siguiendo el orden de la búsqueda: hasta 100 cajas del
estrato X y 30 del estrato Y, repartidas uniformemente a lo largo de la búsqueda. Es reproducible: no usa
azar. `plan/plan_funnel.csv` registra cuántas decisiones pasan cada filtro.

**Presupuesto**: 4971 cajas (3831 X, 1140 Y), unas 11 500 candidatas, × 2 hijas × 3 repeticiones ≈ 69 000
contracciones, más unas 2300 de reejecución.

## 4. Datos crudos (uno por contracción)

Instancia, semilla, fila y nodo de la caja, estrato, rango de la candidata, variable, si es la elegida o `y`,
puntaje LSmear, hija, repetición, reejecución, estado (viva / podada por `ymax` / vaciada por el contractor),
LB tras contraer, tiempo de CPU de la contracción (µs), coincidencia de la división con la real (solo para la
elegida), LB del padre, `ymax` y UB congelados, anchura de la variable. Junto a esto se guarda el registro
principal (E1) de la misma corrida.

## 5. Recompensas (para cada candidata y repetición)

Con `G = ymax − LB_padre`, cada hija tiene `f = 1` si se eliminó y `f = min(1, (LB_hija − LB_padre)/G)`
si sigue viva:
- `dmin` = mínimo de las dos hijas (la propuesta original);
- `prod` = max(fL, 1e-6) · max(fR, 1e-6) (regla del producto);
- `fmean` = (fL + fR)/2, la fracción media del gap cerrada;
- `nclosed` = número de hijas eliminadas (0, 1 o 2).

## 6. Análisis de margen y ruido (preguntas 1–4 y 6)

- **Ruido.** (a) Determinismo: las reejecuciones deben ser idénticas. (b) Ruido aleatorio: para cada candidata,
  la diferencia de recompensa entre repeticiones 0/1/2; el umbral `δ_r` es el percentil 95 de |diferencia| de
  cada recompensa r, en todo el estrato X. (c) Sensibilidad al estado: hija derecha contrafactual de la elegida
  frente a la real.
- **Alternativa claramente superior** (por recompensa): en las **tres** repeticiones la recompensa de la
  alternativa supera a la de la elegida por más de `max(δ_r, 0,01)`. Para `nclosed`: en las tres repeticiones
  cierra más hijas.
- **Magnitud**: Δ = recompensa de la mejor alternativa − recompensa de la elegida (media de las 3 repeticiones),
  con su distribución y los cuantiles de Δ cuando la alternativa es claramente superior.
- **Repetición**: tablas por instancia y por semilla. Promedio global ("pooled") y promedio por instancia
  ("macro"), con intervalo bootstrap que remuestrea instancias.
- **Dependencia de la recompensa**: con qué frecuencia la mejor candidata según una recompensa es también la
  mejor según otra.

## 7. Capacidad predictiva del historial (pregunta 5)

- **Historial**: para cada candidata `j` en la fila `t`, se calcula con las bisecciones de la búsqueda principal
  **anteriores** a `t` en la misma corrida (registro E1, información disponible antes de decidir): número de
  bisecciones previas sobre `j` y media de cada recompensa observada, contrayendo esa media hacia la media global
  previa con peso de 5 observaciones. La recompensa observada usa la LB tras el contractor y los estados reales.
- **Pares** (estrato X): (alternativa, elegida) con objetivo `1` si la alternativa es mejor (media de las 3
  repeticiones; se descartan los pares con |Δ| ≤ `δ_r`).
- **Separación temporal**: en cada corrida, la primera mitad de las cajas muestreadas, en orden de búsqueda,
  sirve para entrenar y la segunda para evaluar. Nunca se usan resultados posteriores a la decisión.
- **Modelos** (regresión logística con regularización L2 pequeña, entrenada con los datos de todas las
  instancias):
  - M0: solo `log(s_alt/s_elegida)`;
  - M1: M0 más `historial_alt − historial_elegida` y `log(1+n)` de ambas.
- **Métricas en evaluación**: log-loss y AUC de M0 y M1 (bootstrap por instancia para ΔAUC). También la regla
  "cambiar a la alternativa si P > 0,5": recompensa media frente a seguir siempre a LSmear. Se reporta por
  instancia y global.

## 8. Pruebas de identidad

Corridas completas (grupo A, sin límite efectivo de tiempo), comparación exacta con 17 dígitos:
1. Línea `RESULT` (estado, celdas, `uplo`, `loup`, precisiones, punto `loup`) con la sonda activada frente a
   la base de E1 (sin modificar).
2. El registro principal de bisecciones de la corrida con sonda debe ser **byte a byte** idéntico al registro
   de E1 de la misma instancia y semilla. Esto cubre todas las decisiones y todos los resultados de las hijas.
3. Corrida con el binario de E2 y la sonda desactivada frente a la base.

## 9. Criterios de decisión (fijados antes de ver resultados)

- **Margen relevante** si se cumplen las tres condiciones siguientes, en al menos dos de las recompensas
  `fmean`, `dmin` y `prod`:
  - la fracción de cajas X con una alternativa claramente superior es ≥ 10 % (macro por instancia);
  - esa fracción es ≥ 5 % en al menos 7 de las 13 instancias;
  - la mediana de Δ en esas cajas supera `2·δ_r`.
- **El historial aporta** si, en evaluación, M1 supera a M0 con ΔAUC ≥ 0,03, un intervalo bootstrap por
  instancia que excluye 0 y una log-loss menor, **y** la regla guiada por M1 obtiene una recompensa media
  mayor que seguir a LSmear.
- Decisión:
  - sin margen relevante → reconsiderar la propuesta;
  - con margen, pero el historial no aporta → estudiar *reliability branching* u otras alternativas;
  - con margen y el historial aporta → avanzar hacia LSmear calibrado (y después medir el árbol completo).

---

# RESULTADOS DEL PILOTO (escritos después de ejecutarlo)

Secciones 1–9: diseño prerregistrado, cuyas sumas están en `plan/PREREGISTRATION.txt`, sin enmiendas al
protocolo. Los controles marcados **[no prerregistrado]** se añadieron después de ver los resultados.
Salidas: `results/e2_summary.txt`, `results/e2_history_checks.txt` y las tablas de `results/e2/`.

> **Estado: resultado negativo respecto de la hipótesis original.**
> - No se alcanzó el criterio prerregistrado de margen relevante (R4).
> - Por eso se decidió **no implementar** un LSmear adaptativo por historial de LB.
> - Se conserva como resultado experimental, con sus limitaciones (R8) y los análisis no prerregistrados.
>
> La cabecera de este archivo dice "Sin push" porque forma parte del texto prerregistrado. La rama se publicó
> en `origin` después, con autorización.
>
> Las secciones 1–9 son exactamente el texto prerregistrado:
> `head -n 155 README.md | sha256sum` debe dar el hash de `README.md` en `plan/PREREGISTRATION.txt`.
> Los demás archivos se comprueban con:
> `grep -v README plan/PREREGISTRATION.txt | tail -n +2 | sha256sum -c`.

## R1. Validación y pruebas de identidad

| Comprobación | Resultado |
|---|---|
| Cajas sondeadas / del plan | 4971 / 4971; 71 176 contracciones; 0 fallos; 0 desajustes con el plan |
| División reconstruida = división real (variable elegida) | 4971/4971 |
| Hija izquierda de la elegida, repetición 0 = contracción real (estado y LB, bit a bit) | 4971/4971 |
| Reejecuciones de la repetición 0 idénticas | 2296/2296 |
| Sonda activada: `RESULT` = IBEX sin modificar (39 corridas completas) | 39/39 |
| Sonda activada: registro principal = registro de E1, byte a byte | 39/39 |
| Binario E2 con la sonda desactivada: `RESULT` = base (grupo A, 19 × 3) | 57/57 |

Sensibilidad al estado (hija derecha de la elegida contraída desde el estado de decisión frente a la real):
mismo estado en el 94,8 %, misma LB en el 80,1 %. Diferencia |Δf|: mediana 0, p90 0,04, p95 0,20 del gap.

Costo: una contracción tarda entre 0,8 y 3,5 ms de CPU (mediana por instancia). El piloto completo tardó 8 min
con 4 procesos en paralelo.

## R2. Embudo de selección (13 instancias × 3 semillas)

278 730 bisecciones → 250 009 por LSmear con LP → 249 780 con gap finito y positivo → 240 749 con una variable
original elegida → **37 873 casi-empates elegibles en el estrato X (13,6 %)** y 5149 en el estrato Y →
muestra: 3831 X y 1140 Y. Las instancias excluidas y sus motivos están en la sección 3.

## R3. Ruido

Misma candidata, repeticiones 0, 1 y 2 (cambian solo las esquinas aleatorias de X-Taylor):

| Recompensa | % de pares de repeticiones que difieren | p90 \|Δ\| | p95 \|Δ\| = δ |
|---|---|---|---|
| fmean | 35 % | 0,16 | 0,37 |
| dmin | 30 % | 0,13 | 0,39 |
| prod | 35 % | 0,16 | 0,47 |
| nclosed | 11 % | 1 | 1 |

**[no prerregistrado]** Descomposición de la varianza dentro de cada caja: la candidata explica ≈ 55 % y el
azar de X-Taylor ≈ 45 % (`nclosed`: 46 % frente a 54 %). En el 45–66 % de las cajas, todas las candidatas y
repeticiones dan exactamente la misma recompensa.

## R4. Margen (estrato X, 3831 cajas)

| Recompensa | Alternativa claramente mejor: global / por instancia [IC95] | Instancias ≥ 5 % | LSmear claramente mejor que todas | Mediana de Δ cuando la alternativa es mejor | Δ media de la mejor alternativa |
|---|---|---|---|---|---|
| fmean | 2,8 % / 2,8 % [1,1–4,7] | 3 | 1,7 % | 0,50 | +0,008 |
| dmin | 2,6 % / 2,6 % [1,4–4,0] | 3 | 1,8 % | 0,83 | +0,010 |
| prod | 2,5 % / 2,5 % [1,4–3,8] | 3 | 1,4 % | 0,94 | +0,010 |
| nclosed | 4,7 % / 4,6 % [3,1–6,3] | 5 | 3,1 % | 1 | +0,019 |

Por instancia (fmean), el margen se concentra en `ex2_1_7` (9,7 %), `ex2_1_8` (9,0 %) y `ex8_5_1bis` (7,0 %).
- En `ex2_1_7` y `ex2_1_8` se repite en las tres semillas; en `ex8_5_1bis` varía mucho: 1 %, 5 % y 15 %.
- En el resto es del 0 al 2,3 %: `ex6_2_6/8/9/11/12`, `ex6_1_3bis`, `himmel16`, `ex2_1_9`, `ex6_2_14` y
  `ex8_5_2_1`.
- Aviso sobre `ex6_2_14`: sus tres semillas producen prácticamente el mismo árbol, con el mismo nb_cells=1084;
  los registros solo difieren en el último ulp de 4 de 543 filas. Por tanto, sus tres semillas **no** son
  réplicas independientes.

**Criterio prerregistrado de margen relevante: NO se cumple** con ninguna de las recompensas fmean, dmin y prod.
La fracción por instancia queda por debajo del 10 % y solo 3 instancias superan el 5 %, frente a las 7 exigidas.

Escala: una alternativa claramente mejor en ≈ 2,8 % del 13,6 % de las bisecciones equivale a ≈ 0,4 % de todas
las bisecciones. Si se descuenta el 1,7 % de casos en que LSmear es claramente mejor, el saldo neto es ≈ 0,15 %.
Esto es una recompensa **local**; el efecto sobre el tamaño del árbol no se midió.

## R5. ¿Depende de la recompensa?

Sobre si "hay una alternativa claramente mejor", las cuatro recompensas coinciden en el 97,5–99,7 % de las cajas.
La correlación de Spearman entre sus Δ va de 0,54 (dmin frente a nclosed) a 0,90 (fmean frente a prod).

Donde sí cambia la conclusión es en el **estrato Y** (LSmear eligió `y`):
- con `dmin`, alguna variable original es claramente mejor en el 38 % de las cajas, porque al dividir `y` la
  hija izquierda conserva la LB del padre y `dmin` castiga eso mecánicamente;
- con `fmean`, 4,2 % frente a 3,0 % a favor de `y`.

Cuando `y` aparece como candidata extra en el estrato X, rinde de media menos que la elegida (fmean −0,12).

## R6. Historial (pregunta 5)

Se usaron los pares cuya diferencia supera el ruido δ: entre 295 y 818 de 4565, es decir, solo el 6–18 %; en
el resto no se distinguen. La evaluación es en la segunda mitad de cada corrida:

| | fmean | dmin | prod | nclosed |
|---|---|---|---|---|
| AUC M0 (solo puntajes LSmear) | 0,45 | 0,41 | 0,41 | 0,50 |
| AUC M1 (puntajes + historial) | 0,85 | 0,90 | 0,91 | 0,83 |
| ΔAUC [IC95 bootstrap por instancia] | 0,40 [0,19–0,52] | 0,50 [0,35–0,56] | 0,50 [0,36–0,56] | 0,33 [0,18–0,43] |
| Regla M1: ganancia media por caja de evaluación / ganancia del oráculo | +0,017 / 0,045 | +0,036 / 0,057 | +0,036 / 0,058 | +0,052 / 0,113 |

El criterio prerregistrado "el historial aporta" se cumple.

Matices de esta tabla:
- **Conjunto de evaluación pequeño:** 154–414 pares, y por instancia entre 1 y 68.
- **AUC muy heterogénea por instancia:**
  - en `ex2_1_7`, la instancia con más margen, M1 da solo 0,52–0,72;
  - en `ex2_1_8` y `ex2_1_9`, 0,93–0,98;
  - en `ex6_2_6`, `ex6_2_9`, `ex6_2_11` y `ex6_2_12` hay demasiado pocos pares para estimarla.
- **La regla M1 cambia muchas decisiones:** la decisión de LSmear en el 49–58 % de las cajas de evaluación, a
  cambio de una ganancia local media de +0,017 del gap con fmean.
  - Es el ≈ 39 % de la ganancia del oráculo.
  - El oráculo está sesgado al alza, porque toma el máximo de medias con ruido.

**[no prerregistrado]** Controles de robustez (AUC en evaluación, `e2_history_checks.py`):

| Variante | fmean | dmin | prod | nclosed |
|---|---|---|---|---|
| Historial con variables barajadas (nulo) | 0,47 | 0,51 | 0,51 | 0,52 |
| Historial solo hasta t − 200 filas | 0,82 | 0,88 | 0,88 | 0,80 |
| Historial completo de **otra semilla** de la misma instancia | 0,87 | 0,93 | 0,93 | 0,86 |
| Sin historial: puntaje + razón de anchuras de las variables | 0,77 | 0,80 | 0,83 | 0,82 |
| Historial + razón de anchuras | 0,91 | 0,95 | 0,95 | 0,89 |

Interpretación:
- No hay fuga de información: con las variables barajadas la AUC vuelve a ≈ 0,5.
- Lo que se predice es un **rasgo estable** de cada variable en cada instancia: el historial de otra semilla
  predice igual o mejor que el de la misma búsqueda, con Spearman 0,81–0,85 entre ambos.
- Ese rasgo se parece en parte a la anchura: si la alternativa es más ancha que la elegida, es mejor en el 81 %
  de los pares con diferencia real; si es más estrecha, solo en el 25 %.
- No es una señal que haya que aprender en línea durante la búsqueda.

## R7. Conclusión según los criterios prerregistrados

**No hay margen relevante.** Por la regla de decisión, se reconsidera la propuesta. Matices:
- El margen existe pero es pequeño: neto ≈ 1 punto porcentual de las cajas en casi-empate. Es local y se
  concentra en 3 de 13 instancias.
- Cuando hay una diferencia clara, se puede predecir, pero con rasgos estáticos (otra semilla, anchura), no
  específicamente con el historial en línea.
- La recompensa de un paso depende casi tanto del azar de X-Taylor como de la variable elegida.
- Nada de esto mide el tamaño del árbol.

## R8. Limitaciones

1. **Hija derecha y estado.**
   - Las alternativas se contraen desde el estado del momento de la decisión: `CtcAcid` (nbcalls, fase de
     ajuste) y el generador aleatorio.
   - La hija izquierda de la elegida se reproduce exactamente; la derecha coincide con la real en el 80 % de
     las LB.
   - El protocolo es común a todas las candidatas, así que la comparación es justa. No es una reproducción
     exacta de lo que haría la búsqueda real.
2. **Ruido de X-Taylor.** Una sola contracción no basta para juzgar una variable; por eso se usaron
   3 repeticiones y el umbral δ. Con más repeticiones δ bajaría un poco, pero la frecuencia de margen
   relevante, < 5 %, difícilmente llegaría al 10 %.
3. **Recompensa local frente al árbol.**
   - Se midió un solo paso, sin buscar UB nueva en las hijas y con ymax congelado.
   - Una variable que cierra hijas ahora puede dejar cajas peores para los pasos siguientes, y al revés.
   - **No se midió el tamaño del árbol ni el tiempo.**
4. **Sesgo de selección del historial.** El historial solo observa variables que LSmear eligió, de modo que
   las variables que LSmear casi nunca elige quedan con el prior. M1_xseed sufre el mismo sesgo.
5. **Alcance.**
   - Son 13 instancias y solo se miraron casi-empates (τ = 10 %).
   - Se muestrearon como mucho 100 cajas X por corrida (77 en `ex6_2_14`), así que las instancias con
     muchos casi-empates quedan submuestreadas. El promedio por instancia (macro) pondera igual a cada una.
   - No se evaluaron los casos con camino distinto de LSmear con LP.
   - Cuando había más de 3 candidatas en la banda, se tomaron las 2 alternativas de mayor puntaje.
6. **Análisis añadidos después.** Los controles de robustez del historial y la descomposición de la varianza
   no estaban prerregistrados.

## R9. Recomendación

Según el árbol de decisión acordado, **no hay margen relevante, así que se reconsidera la propuesta "LSmear
adaptativo por historial de LB"**:
- en los casi-empates, una alternativa es claramente mejor solo en ≈ 2,8 % de los casos, frente a ≈ 1,7 % en
  que LSmear es claramente mejor;
- esos casos son ≈ 0,4 % de todas las bisecciones y se concentran en 3 instancias;
- la mitad de la variación de la recompensa local es ruido de X-Taylor.

La señal predictiva que sí aparece es estática: anchura e historial de otra semilla. Si se quiere seguir, no
convendría usar un historial en línea, sino probar una pequeña modificación estática del puntaje (por ejemplo,
dar más peso a la anchura en los casi-empates).
- Sería un experimento E3 que mida **nodos y tiempo** en corridas completas, con varias semillas e instancias
  no usadas aquí.
- Se aceptaría solo si reduce el árbol, no solo la recompensa local.

## R10. Datos crudos: exportación y recuperación

`data/` (registros principales y sondas, `.csv.gz`, 27 MB) está en `.gitignore` y no va al repositorio.
`./export_data.sh` genera en `export/`:
- `e2_data_<head>.tar` con su `.sha256`, y `MANIFEST.txt` con sha256, tamaño y ruta de cada registro;
- `e2_worktree_<head>.tar.gz`, mientras el código de E2 no esté confirmado: un parche respecto de HEAD más los
  archivos nuevos, para poder reconstruir el código exacto que produjo los datos.

Recuperación, desde `experiments/lbhist_e2`:

```bash
sha256sum -c e2_data_<head>.tar.sha256
tar -xf e2_data_<head>.tar
awk '{print $1"  "$3}' data/MANIFEST.txt | sha256sum -c --quiet
python3 -I e2_analyze.py results/pilot_probe_on.tsv data plan results/e2
```

Se probó la recuperación completa en un clon limpio de `eb944ed`: código y datos idénticos al árbol original,
y los 78 registros verificados con el MANIFEST.
