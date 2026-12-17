# F5-1 — Diseño definitivo: sondas en la misma caja donde V1 y V2 eligen variables distintas

**Estado: diseño definitivo, para autorizar la ejecución.**

- Las reglas que deciden el resultado están congeladas en `PREREG_F5-1.md`. Este documento explica **por qué**; si hay
  discrepancia, **prevalece el prerregistro**.
- No se ha implementado nada ni se ha ejecutado ninguna sonda.
- El único código nuevo es de diseño y solo lee registros existentes:
  - `f51_design_counts.py`: dimensionamiento;
  - `f51_plan.py`: plan de muestreo congelado en `results/f51_plan/`.

**Cambios respecto del borrador:**
- Se retiran las opciones B, C, D y E del experimento principal. No hay V0 ni V3.
- Se resuelven las cinco aclaraciones pedidas:
  1. criterios: §10;
  2. política de continuación: §5;
  3. cajas sin UB: §7;
  4. atribución: §11;
  5. dependencias: §9.
- El plan queda congelado. Al eliminar las cajas duplicadas entre corridas (§9), la muestra baja de 2282 a **2218**
  cajas.
- El control A/A ya no necesita sondas extra: se calcula con las repeticiones de todas las cajas (§8).
- El piloto incluye launch, para probar el estrato N y las cajas sin UB.
- La reserva de F5-2 queda concreta: 153 instancias (§3.4).

---

## 1. Pregunta y alcance

**Pregunta.** En las cajas donde V1 y V2 eligen variables distintas, ¿elige mejor la información de presión de cota?

Recordatorio de F5-0, que se comprobó en el 99,98 % de las decisiones:

- con N = Σ d·(J − a), V1_x = w·mag(N − r) y V2_x = w·mag(N), donde r es el costo reducido (la copia de columna del
  multiplicador de cota);
- todos los desacuerdos ocurren porque el ganador de V1 tenía r ≠ 0.

Por tanto, en estas cajas:
- **e1** (elección de V1) es la variable que favorece el término de presión de cota w|r|;
- **e2** (elección de V2) es la que favorece solo el término no lineal.

**Convención**: Δ_BP = m(e1) − m(e2), con m orientada de modo que mayor = mejor. Δ_BP > 0 significa que la presión de
cota ayudó.

**Qué responde F5-1:**
- el efecto **inmediato** (nivel 1) y a **horizonte corto** (nivel 2, 16 bisecciones) de **una** decisión;
- en las mismas condiciones para ambas elecciones;
- solo en cajas con desacuerdo, que son las únicas donde la presión de cota cambia algo.

**Qué no responde:**
- **el rendimiento global** (celdas, tiempo, interacción con la UB): F5-0 mostró en ex2_1_7 que lo local y lo global
  pueden ir en sentidos opuestos;
- **ninguna variante nueva**: cualquier variante que salga de aquí necesita su propio prerregistro y una evaluación
  completa en las instancias reservadas (F5-2).

---

## 2. Problemas metodológicos de E2 y cómo se evitan

Fuentes: `lbhist_e2/README.md` (R1-R9) y F5-0.

| # | Problema en E2 | Cómo lo evita F5-1 |
|---|---|---|
| 1 | Casi-empates de V1 elegidos sistemáticamente; la muestra no apuntaba a los desacuerdos | Muestreo aleatorio simple de cajas con V1 ≠ V2, con semillas derivadas de sha256 y el plan congelado (§3) |
| 2 | 13 instancias; el margen se concentraba en 3; tope de 100 cajas por corrida | 28 instancias y los dos árboles. Cuotas por (instancia, árbol, estrato). Peso igual por instancia; análisis por familia y quitando una familia (§9, §10) |
| 3 | Regla de ruido no emparejada (δ = p95) que exigía superar δ en las 3 repeticiones | Diferencias emparejadas con números aleatorios comunes (CRN). Inferencia a nivel de instancia. No hay regla "claramente mejor" caja a caja (§8, §9) |
| 4 | 3 repeticiones, con ≈ 45 % de la varianza debida a X-Taylor | 8 repeticiones en el nivel 1 y 4 en el nivel 2. El A/A mide el ruido puro (§8) |
| 5 | Recompensas mal definidas: `nclosed` con umbral 1, `dmin` que castiga y, cajas sin UB excluidas | d = min(f_L, f_R) bien definida; eliminación y volumen por separado. Y en un estrato aparte. Cajas sin UB con análisis propio (§6, §7) |
| 6 | Un paso, UB congelada, sin árbol | Nivel 2 (16 bisecciones). Se declara que el nivel global queda fuera (§5) |
| 7 | La hija derecha reproducía la real solo en el 80 % de los casos | Protocolo estandarizado e igual para ambas elecciones. La hija izquierda de la repetición 0 se verifica bit a bit (I3) |
| 8 | Semillas que no eran réplicas (ex6_2_14) | Se detectan prefijos comunes y árboles idénticos entre corridas; esas cajas se cuentan una vez (§9) |
| 9 | Análisis añadidos después de ver los datos | Criterios, plan y análisis congelados. El script de análisis se registra con hash en una enmienda antes de las sondas principales |
| 10 | Solo el camino 1 | Se incluye el camino 4 (V2 sin ganador) en el estrato N |

---

## 3. Población, marco y muestra (`results/f51_plan/plan_summary.txt`)

### 3.1 Población y marco

**Población**: decisiones de los árboles con registro de F4-1 y F4-2 (bearing excluido) con:
- LP óptimo y `rc_ok`;
- camino 1 o 4;
- V1 ≠ V2 en la misma caja.

Son 278 546: **108 101 en árboles de V1 y 170 445 en árboles de V2**.

**Marco**: 277 593 cajas, tras excluir:
- 952 cajas duplicadas entre corridas (§9);
- 1 transición y→x (ex7_2_4), que no pertenece a ningún estrato.

**Comprobaciones del plan:**
- En el camino 1, la variable registrada es siempre el ganador del brazo: 0 discrepancias.
- `num_flag` marca el 1,04 % del marco.

### 3.2 Estratos, cuotas y muestra

| Estrato | Qué compara | Cuota por (instancia, árbol) | Muestra | Papel |
|---|---|---|---|---|
| **X** (x→x′) | dos variables originales | 40 | 1429 | **Principal** |
| **Y** (x→y) | x de V1 frente a y de V2 | 20 | 709 | Secundario |
| **N** (x→none, y→none) | elección de V1 frente a la de SSR | 20 | 80 | Descriptivo |

- **Total**: 2218 cajas. Son 1120 en árboles de V1 y 1098 en árboles de V2.
- **Conjunto principal 𝓘**: (instancia, árbol) con ≥ 20 cajas X con UB finita y G > 0.
  - Resultado: **18 instancias, 14 familias, 1329 cajas**.
  - water-abs solo entra con el árbol de V1: su árbol de V2 tiene 14 cajas X con UB.
  - La familia ex2_1 aporta 5 de las 18 instancias. Por eso R2 y R3 del §10 son obligatorias.
- **Representatividad.** Diferencias de medias estandarizadas entre muestra y marco, con el marco reponderado a la
  mezcla de instancias de la muestra. Variables: profundidad, posición en la corrida, márgenes de V1 y V2, UB y marca
  numérica.
  - Estrato X: |SMD| ≤ 0,05.
  - Estrato Y: |SMD| ≤ 0,05, salvo la marca numérica en el árbol de V1 (−0,12).
  - Estrato N (80 cajas): hasta 0,16.
  - Solo se informa: no cambia la muestra.

### 3.3 Piloto técnico

- **50 cajas**, disjuntas de la muestra principal:
  - ex2_1_6 (E, estratos X e Y);
  - harker (D2, corrida larga);
  - launch (estrato N, sin UB).
- Semilla 1, ambos árboles.
- Solo sirve para comprobar la integridad (§12). Sus Δ reales no se calculan ni se miran.

### 3.4 Instancias usadas y reserva para F5-2

- **F5-1 solo toca las 28 instancias de `instances_F5-1.txt`.** Todas tienen ya corridas de V1 y V2 en F4.
- **Reserva F5-2**: las **153** instancias del banco sin **ninguna** corrida de V2 ni de V2-N (`reserve_F5-2.csv`).
  - **No son "vírgenes"**: 107 pasaron por el cribado de V1 de F2b y 42 por el de F4-2a. Solo 7 no tienen ningún
    contacto.
  - F5-2 tendrá que declarar ese contacto previo, igual que hizo F4-2.

---

## 4. Protocolo de sonda: mismas condiciones para las dos elecciones

Se reutiliza el mecanismo validado en E2: `BisectionProbe`, llamado en `ibex_Optimizer.cpp:471-474`, más `fork()` como
en `lbhist_e2/e2_run.cpp`. Detalle operativo en el §3 del prerregistro.

1. **Reproducción** de la corrida registrada de F4 (mismo brazo, semilla y configuración).
   - Se detiene en la última fila del plan: una regla determinista, de modo que las corridas D2 llegan a las mismas
     filas aunque las sondas las hagan más lentas.
   - En las filas del plan se fuerza el registro `.var` y `.v2nvar`, para tener las covariables: r, N, x\*, w y V2. Es
     registro pasivo y no cambia decisiones.
2. **Copia** en la caja P. Desde el **mismo estado** (ACID, generador aleatorio, LP), para cada elección e y cada
   repetición:
   - bisección en el punto medio;
   - contracción de cada hija con los pasos de `contract_and_bound` hasta el contractor;
   - UB congelada en ymax y sin buscador de UB.
3. **Repeticiones**:
   - la 0 es el estado exacto;
   - las demás reinician el generador con **la misma semilla para e1 y e2** (CRN).
4. **Estrato N**: e2 = SSR (`SmearSumRelative`) calculado en la copia. En árboles de V2 se valida contra lo registrado
   (I7).
5. **Aislamiento**: registros desactivados en la copia y `_exit` al terminar. Los análisis usan **solo** sondas, nunca
   el resultado real del registro, así que las dos elecciones se tratan igual.

---

## 5. Niveles y política de continuación (aclaración 2)

| Nivel | Qué mide | En F5-1 |
|---|---|---|
| 1. Inmediato | Las dos hijas tras una bisección y su contracción | Sí: 8 repeticiones. Métrica principal P-A = d |
| 2. Horizonte corto | Subárbol tras K = 16 bisecciones | Sí: 4 repeticiones. Métrica principal P-B = d_16 |
| 3. Global | Celdas, tiempo y brecha de la corrida completa | **No.** Corresponde a F5-2, con una variante prerregistrada |

### 5.1 Qué política se usa durante las 16 bisecciones

En la copia, tras la primera bisección por e:

1. Las hijas vivas entran en un montículo local ordenado por LB. En empate se respeta el orden de inserción, con la
   izquierda antes que la derecha.
2. Se repite 16 veces:
   - extraer la celda de menor LB;
   - elegir la variable con **el bisector del propio árbol**: LSmear en modo V1 en los árboles de V1 y en modo V2 en los
     de V2, el mismo objeto de la corrida, con sus caídas por defecto;
   - bisecar en el punto medio y contraer.
3. La UB sigue congelada y no hay buscador de UB. Si el montículo se vacía, el subárbol está cerrado.

**Es la misma regla para e1 y e2.** La única diferencia entre las dos ramas es la primera bisección.

### 5.2 ¿Puede favorecer a alguna de las decisiones iniciales?

**a) No hay un sesgo automático.**
- Lo que se mide es el valor de desviarse **una vez** de la política del árbol, π, en la caja P: se comparan
  "e1 y después π" con "e2 y después π".
- π no está construida para maximizar d_16. Por eso nada garantiza que su propia elección gane esta comparación; si
  perdiera, sería precisamente una señal de mejora.

**b) Sí hay un sesgo posible, de dirección desconocida: la "ventaja de jugar en casa".**
- En un árbol de V1, la rama "e1 y después V1" es coherente; "e2 y después V1" es una mezcla.
- Si las decisiones de una política se complementan entre sí, la rama coherente puede salir favorecida. Si la
  continuación repite trabajo, puede salir perjudicada. No se puede saber de antemano.
- Lo que **sí** se sabe: esa ventaja favorece a e1 en los árboles de V1 y a e2 en los árboles de V2. **Tiene signo
  opuesto en los dos árboles.**

Por eso:
1. **θ_i promedia los dos árboles**, así que un sesgo de igual tamaño se cancela.
2. **Para FAVORABLE o DESFAVORABLE se exige el mismo signo en los dos árboles por separado** (R1, §10). Un resultado
   producido solo por la ventaja de local daría signos opuestos y quedaría INCONCLUSO.
3. Se informa D = θ_V1 − θ_V2. Es descriptivo: mezcla la ventaja de local con las diferencias entre las poblaciones de
   cajas de los dos árboles.
4. **P-A (nivel 1) no tiene política de continuación** y no puede tener este sesgo. Por eso el veredicto global no
   acepta un P-B favorable si P-A es desfavorable (§10.3).

**c) Dilución, que no es sesgo.**
- Si la continuación biseca enseguida, en las dos hijas, la variable de la otra elección, las dos ramas acaban en casi
  las mismas cajas y Δ tiende a 0.
- Esto quita potencia al nivel 2, pero no favorece a ninguna elección.
- Se informa la **tasa de conmutación**.

**d) Orden local "mejor primero".**
- No es el `CellBeamSearch` global, pero es igual para ambas ramas.
- Coincide con lo que mide d_16 (el mínimo de las LB): el despliegue gasta sus bisecciones donde está ese mínimo.

**e) UB congelada.**
- Es igual para ambas ramas, pero no captura el canal de la UB.
- Limita sobre todo la interpretación de los estratos Y y N: bisecar y o encontrar la primera UB dependen de ese canal.

**f) Alternativas descartadas.**
- Continuación neutra con SSR: no es lo que haría IbexOpt.
- Cambiar de política (opción D): retirada por tu decisión.

**El nivel 2 usa CRN**: en la repetición r, e1 y e2 parten de la misma semilla.

---

## 6. Métricas

Definiciones exactas en el §4 del prerregistro.

**Notación:** P es la caja padre, LB_P = y.lb, ymax es la cota congelada y G = ymax − LB_P.

**Mejora de la LB:**
- f_c = 1 si la hija c se eliminó; si no, f_c = clip((LB_c − LB_P)/G, 0, 1).
- **d = min(f_L, f_R)**: lo que el subárbol aporta a la LB global tras la bisección.
- **d_16**: lo mismo con las celdas abiertas tras 16 bisecciones, y vale 1 si el subárbol se cerró.

**Eliminación**: al menos una hija eliminada (y su número).

**Reducción de intervalos**: −log Vrem, con Vrem = (Σ_c vol_c / vol_P)^(1/n′).
- Vale 0 sin contracción, sea cual sea la variable bisecada, y por eso es comparable entre x e y.
- Se calcula en logaritmos.

**Covariables** (registro forzado en la fila del plan):
- bshare = |r_j1| / (|r_j1| + mag(N_j1)): qué parte del puntaje del ganador de V1 viene de la presión de cota. No
  depende del ancho.
- log del cociente de anchos, log del margen de V2 y profundidad.
- La ganancia predicha |μ|·w/2/G se usa **solo como descripción** del mecanismo. No es un puntaje y no se compara como
  heurística.

**SESOI** (aceptados): 0,03 de la brecha en d y en d_16; 0,05 en eliminación; 0,01 en −log Vrem por dimensión.

---

## 7. Cajas sin cota superior finita (aclaración 3)

**Cuántas hay.** En la muestra principal, 105 cajas no tienen UB:

| Instancia | Cajas sin UB |
|---|---|
| launch | 40 (todas; estrato N) |
| ex5_3_2 | 36 |
| water-abs | 16 |
| ramsey | 10 |
| himmel16 | 2 |
| ex5_2_4 | 1 |

Ninguna caja tiene UB con G ≤ 0. Si apareciera alguna al ejecutar, se excluiría y se contaría.

**Por qué no se mezclan con el análisis principal.**
- d necesita la brecha G = ymax − LB_P. Sin UB no existe.
- Sustituirla por el ancho de y no da una cantidad comparable: el ancho de y suele ser mucho mayor que una brecha, así
  que las ganancias serían pequeñas. Mezclarlas diluiría el efecto.
- Por eso el análisis principal usa solo cajas con UB finita y G > 0.
- El conjunto principal exige ≥ 20 cajas X **con UB** por (instancia, árbol). Por esta regla el árbol de V2 de
  water-abs queda fuera.

**Análisis descriptivo propio:**
- G′ = ancho de y en P, si es finito, para d′ y d′_16. Si el ancho es infinito, solo eliminación y −log Vrem sobre las
  variables de ancho finito.
- Por instancia, para las que tienen ≥ 10 cajas sin UB: launch, ex5_3_2, water-abs y ramsey.
- Con IC, pero **sin categoría de veredicto**.

**Límite declarado.**
- Sin UB, ymax = +∞ y la restricción y ≤ ymax no poda nada.
- El efecto más importante de una bisección puede ser ayudar al buscador a encontrar la primera UB, y ese buscador no
  se ejecuta en la copia.
- Por tanto, **F5-1 no puede decir si la presión de cota ayuda a encontrar UB**.
- En particular, no aborda el problema de launch, que en F5-0 resultó ser el filtro absoluto 1e-10 de V2.

---

## 8. Control de la variabilidad de las linealizaciones aleatorias

**Fuentes de azar** (todas usan el generador global `RNG`):
- las esquinas de X-Taylor (`ibex_LinearizerXTaylor.cpp:243`);
- la elección de montículo del búfer (`ibex_DoubleHeap.h:334`), que no interviene en la sonda;
- el buscador de UB, desactivado en la sonda.

**Controles:**

1. **CRN**: la repetición r usa la misma semilla para e1 y e2. Cada repetición es un par emparejado.
   - Límite: el número de números aleatorios consumidos puede diferir entre elecciones. CRN reduce la varianza de Δ,
     pero no la anula.
2. **Repeticiones**: 8 en el nivel 1 y 4 en el nivel 2. Dentro de cada caja se promedian.
3. **A/A en todas las cajas, sin sondas extra**: e1 frente a sí misma con semillas distintas.
   - En el nivel 1: media de las repeticiones 1-3 frente a media de las repeticiones 4-6.
   - Su efecto verdadero es **exactamente 0**. Al pasarlo por el mismo pipeline, comprueba que la inferencia está bien
     calibrada.
   - Si "detecta" un efecto, los veredictos FAVORABLE o DESFAVORABLE pasan a INCONCLUSO (§10.4).
   - También da la escala del ruido y la eficiencia de CRN.
4. **Determinismo**:
   - se reejecuta el nivel 1 en 232 cajas y el nivel 2 en 125;
   - los resultados tienen que ser idénticos (I4);
   - si no lo son, CRN no vale y se detiene la ejecución.

---

## 9. Qué es independiente y qué no (aclaración 5)

**Jerarquía**: instancia ⊃ árbol ⊃ semilla ⊃ caja ⊃ repetición ⊃ hija.

| Nivel | Tratamiento |
|---|---|
| Hija (L/R) | Se combinan en d = min(f_L, f_R). No son observaciones |
| Repetición | Se promedian dentro de la caja; nunca cuentan como n. Emparejadas por CRN entre e1 y e2 |
| Caja | Unidad de medida: Δ_b |
| Semilla | Media de las semillas dentro de (instancia, árbol). Las semillas con el mismo árbol cuentan una vez |
| Árbol | Los dos árboles se promedian en θ_i. El mismo signo en ambos es una condición de robustez (R1), no evidencia adicional |
| **Instancia** | **Unidad de inferencia.** n efectivo = 18, no 1329 |
| Familia | 14 familias. Peso por familia (R2), quitar una familia (R3) y bootstrap por familias (descriptivo) |

**Duplicados entre corridas** (lo que muestra `shared_prefix.csv`):
- **Corte común de los árboles de V1 y V2.**
  - Los dos árboles de una misma semilla son idénticos hasta su primera divergencia.
  - Las celdas creadas antes de ese punto, incluida la primera caja con desacuerdo, son **la misma caja** en ambos
    árboles. Los identificadores de celda se asignan en orden de creación (`ibex_Optimizer.cpp:206`).
  - Esas cajas se quedan solo en el marco del árbol de V1.
- **Semillas con árboles idénticos**, en los dos árboles: himmel16 (s2 = s3), ex5_2_4 (s1 = s2) y ex8_1_7 (s1 = s2).
- **Prefijos cortos comunes entre semillas**: por ejemplo, las 5-33 primeras filas de ex7_2_3 y sambal.
- **Regla general**: con las corridas ordenadas (V1,s1) < (V1,s2) < … < (V2,s3), una caja se conserva solo en la primera
  corrida que la tiene.
- Resultado: 952 cajas excluidas, 447 de árboles de V1 y 505 de árboles de V2.

**Cajas anidadas.**
- 864 de las 2218 cajas (480 de las 1329 principales) descienden de otra caja muestreada de la misma corrida.
  - Es lo esperable al muestrear 40 cajas de un árbol.
- Son decisiones distintas y se conservan.
- Su posible correlación queda dentro de la instancia, que se remuestrea entera. El bootstrap de dos etapas, si acaso,
  sobreestima la varianza, así que es conservador.

**Las sondas no se contaminan entre sí.**
- Cada sonda vive en una copia que termina con `_exit` y no cambia la búsqueda principal.
- Se verifica con I1 e I6.

**Multiplicidad.**
- P-A y P-B se miden en las mismas cajas, así que están correlacionadas.
- Holm es válido con cualquier dependencia.

**Nunca se usan como evidencia** los p-valores por caja ni el conteo de "cajas en que gana e1". Solo se dan como
descripción.

---

## 10. Criterios de interpretación (aclaración 1)

Reglas exactas en los §6-§8 del prerregistro. Aquí se resumen y justifican.

### 10.1 Estimación e inferencia

**Estimador:**
- θ = media con peso igual de θ_i sobre las 18 instancias de 𝓘;
- θ_i = media de los árboles de i en 𝓘;
- cada árbol = media de semillas;
- cada semilla = media de cajas;
- cada caja = media de repeticiones.

**Dos pruebas, que tienen que coincidir:**
1. **Bootstrap de dos etapas** (instancias y, dentro, cajas por árbol y semilla), con 10 000 réplicas y semilla fija.
2. **Prueba exacta de signos aleatorios** sobre los 18 θ_i.
   - No supone normalidad.
   - Protege contra el optimismo del bootstrap cuando hay pocos conglomerados.

**Multiplicidad**: Holm sobre P-A y P-B, aplicado a cada prueba. Una métrica es significativa solo si **las dos**
pruebas la rechazan.

### 10.2 Categoría de cada métrica (P-A y P-B por separado)

Se evalúan en este orden:

| Categoría | Condición |
|---|---|
| **EQUIVALENTE** | IC90 dentro de ±0,03 (TOST). Si además es significativa, "diferencia detectable pero trivial" |
| **FAVORABLE** | Significativa, θ > 0 y **R1-R5** |
| **DESFAVORABLE** | Lo mismo con signo negativo |
| **INCONCLUSO** | Cualquier otro caso: "significativo no robusto" o "no significativo" |

**Condiciones de robustez**, todas en la dirección de θ:
- **R1**: el mismo signo en cada árbol por separado.
- **R2**: el mismo signo con peso igual por familia.
- **R3**: el mismo signo al quitar cada una de las 14 familias, una por una.
- **R4**: al menos 11 de las 18 instancias (⌈60 %⌉) con ese signo.
- **R5**: el mismo signo sin las cajas con marca numérica (`num_flag`).

**Por qué este orden.** Sigue el esquema habitual de pruebas de equivalencia:
- un efecto significativo y relevante → FAVORABLE o DESFAVORABLE;
- significativo pero trivial, o no significativo y equivalente → EQUIVALENTE;
- ni significativo ni equivalente → INCONCLUSO.

Las condiciones R1-R5 traducen "mejora real y robusta": que no dependa de un árbol, de una familia, de unas pocas
instancias ni del ruido numérico de SoPlex.

### 10.3 Veredicto global del estrato X

P-B manda, porque es lo más cercano al objetivo global. P-A actúa como control: no tiene política de continuación.

| P-B \ P-A | FAVORABLE | EQUIVALENTE | INCONCLUSO | DESFAVORABLE |
|---|---|---|---|---|
| **FAVORABLE** | FAVORABLE | FAVORABLE | FAVORABLE | INCONCLUSO (patrón diferido) |
| **DESFAVORABLE** | INCONCLUSO (ventaja inmediata que se invierte) | DESFAVORABLE | DESFAVORABLE | DESFAVORABLE |
| **EQUIVALENTE** | EQUIVALENTE (ventaja inmediata que no persiste) | EQUIVALENTE | EQUIVALENTE | EQUIVALENTE (desventaja inmediata que no persiste) |
| **INCONCLUSO** | INCONCLUSO | INCONCLUSO | INCONCLUSO | INCONCLUSO |

- Cuando P-A y P-B se contradicen de frente, no se resuelve a favor de ninguno. El "patrón diferido" es mecánicamente
  plausible: la ventaja de la hija lejana podría verse solo después. Por eso queda **nombrado de antemano**, para no
  reinterpretarlo después de ver los datos.
- En FAVORABLE y DESFAVORABLE se indica además si |θ| ≥ SESOI.

### 10.4 Salvaguarda de calibración

Si el A/A (§8), cuyo efecto verdadero es 0, sale significativo con las dos pruebas en cualquiera de los dos niveles,
FAVORABLE o DESFAVORABLE pasa a INCONCLUSO.

### 10.5 Qué implicaría cada veredicto (orientación, no decisión automática)

| Veredicto | Implicación para el puntaje |
|---|---|
| FAVORABLE atribuible (§11) | Diseñar un puntaje **invariante al reparto de SoPlex que conserve la presión de cota**. Variante nueva, con prerregistro y evaluación global en F5-2 |
| FAVORABLE no atribuible | No construir sobre la presión de cota. Primero entender el factor correlacionado (por ejemplo, el ancho) |
| EQUIVALENTE | La presión de cota no ayuda a elegir en estas cajas. Respalda la dirección de V2 y la coherencia de escala (filtro relativo) |
| DESFAVORABLE | Respalda V2. Si "la presión de cota engaña", con más razón |
| INCONCLUSO | F5-1 no permite decidir sobre la presión de cota |

---

## 11. ¿Mejor resultado o presión de cota? (aclaración 4)

### 11.1 Qué ya está controlado por construcción

- En las cajas X, V1 y V2 solo difieren en el término w|r|.
- Por tanto, **la diferencia de elección la causa ese término**.
- Lo que queda por saber es si e1 resulta mejor **por la información que lleva r** o por algo que va con ella.

### 11.2 Explicaciones alternativas y cómo se controlan

| Alternativa | Control |
|---|---|
| **Ancho**: w multiplica r, así que V1 podría estar eligiendo variables más anchas, un efecto tipo "la más ancha primero" | M2 ajusta por log(w_j1/w_j2). Se informa Δ separado según w_j1 > w_j2 o no |
| **V2 perjudicado por ruido numérico** (alarma N en prolog y water-abs) | R5: el veredicto tiene que mantenerse sin las cajas con marca numérica |
| **Ventaja de jugar en casa** en el nivel 2 | R1 y P-A (§5.2) |
| **Artefactos de reproducción** | I1, I3 e I5 |
| **Margen de V2**: e2 podría ser muy superior en el término no lineal | Covariable lm en M2 |

### 11.3 Pruebas de mecanismo

**M1 — firma del mecanismo.**
- Si x_j1 está en una cota del LP con multiplicador ≠ 0, bisecar j1 debería subir la LB de la hija **lejana** (la que
  no contiene x\*_j1), y no la de la cercana. F5-0 lo observó en 109 de 135 estratos.
- Se exige que, para e1, la media de f_lejana − f_cercana sea > 0, con IC95 que excluya 0.
- **Es condición necesaria, no suficiente**: el mecanismo puede operar y aun así e2 ser mejor.

**M2 — dosis-respuesta ajustada.**
- Regresión dentro de cada (instancia, árbol), con efectos fijos, de Δ_b sobre:
  - **bshare**, la parte del puntaje de e1 que viene de la presión de cota;
  - ajustando por el cociente de anchos, el margen de V2 y la profundidad;
  - con las covariables en rangos estandarizados.
- Se exige β(bshare) > 0 con IC95 que excluya 0.
- Si la información de la presión de cota no aportara nada, se esperaría β ≤ 0: bshare alta significa que la variable
  de e1 tiene poco término no lineal, y bisecarla mejora poco la linealización. **El posible sesgo va en contra de la
  hipótesis.** Por eso un β > 0 es una prueba exigente.

### 11.4 Calificadores

| Veredicto | Condición | Calificador |
|---|---|---|
| FAVORABLE | M1 y M2(+) | **atribuible a la presión de cota** |
| FAVORABLE | en otro caso | **no atribuible**: e1 es mejor, pero no se demuestra que sea por la presión de cota |
| DESFAVORABLE | M2(−) | **la presión de cota engaña**: cuanto más depende la elección de ella, peor |
| DESFAVORABLE | en otro caso | sin atribución |

En EQUIVALENTE e INCONCLUSO, M1 y M2 se informan como descriptivos.

**Exploratorio**, etiquetado así: cajas donde la variable de e2 tiene presión de cota en la copia de fila, que V1 no ve.
Es un "experimento natural" sobre el reparto de SoPlex.

---

## 12. Integridad, piloto y orden de ejecución

**Pruebas I1-I8** (tabla en el §12 del prerregistro):
- reproducción idéntica de los registros de F4 hasta la fila de parada;
- `RESULT` idéntico con las sondas desactivadas;
- hija izquierda de la repetición 0 bit a bit;
- determinismo;
- validación de cada fila;
- aislamiento de los registros;
- SSR igual al registrado;
- 0 fallos de `fork`.

**Pérdidas**: no se reemplazan cajas. Se detiene y se informa si se pierde:
- más del 10 % de las cajas principales;
- una (instancia, árbol) principal entera;
- o si quedan menos de 15 instancias.

**Orden:**
1. **Hoy**: diseño, prerregistro y plan congelados y publicados.
2. **Con tu autorización**:
   - implementar `f51_run.cpp` y `f51_analyze.py` y compilar;
   - ejecutar I2 y el piloto (I1-I8 y el análisis con etiquetas permutadas);
   - escribir la enmienda F5-1-A con los hashes del runner, el binario y el script de análisis.
3. **Con tu autorización**: sondas principales, análisis e informe.

---

## 13. Riesgos y potencia

| Riesgo | Mitigación o declaración |
|---|---|
| **Potencia limitada con 18 instancias** | Ver el detalle abajo. Se declara de antemano: con efecto nulo y heterogeneidad alta, lo más probable es INCONCLUSO, no EQUIVALENTE |
| Generalizar a cajas sin desacuerdo | F5-1 habla **solo** de cajas con V1 ≠ V2 (7,25 % de las decisiones con LP en árboles de V1, 15,4 % en árboles de V2) |
| Estado estandarizado frente a la búsqueda real | Igual para ambas elecciones; I3 |
| Miopía | Nivel 2, nivel 3 fuera, tabla global (§10.3) |
| UB congelada | Declarado. Afecta sobre todo a Y, N y las cajas sin UB |
| Ventaja de jugar en casa | R1, P-A, D descriptivo |
| Peso de la familia ex2_1 | R2 y R3 |
| Instancias de desarrollo | F5-1 es un diagnóstico. La evaluación es F5-2, con la reserva |
| Ruido numérico de SoPlex | Marca `num_flag` (es una estimación, no una cota) y R5 |
| Empates exactos (Δ_b = 0) | Se incluyen en las medias y se informa su fracción |
| Grados de libertad del analista | Todo congelado. El script, con hash antes de las sondas principales. Lo no previsto es exploratorio |
| Las corridas D2 se cortan por tiempo | Parada por fila, no por tiempo |

**Detalle de la potencia (orientativo).**
- En E2, la desviación estándar entre instancias de la diferencia de un paso fue ≈ 0,12. Es fmean, en 4 instancias y
  con otro muestreo: solo da un orden de magnitud.
- Con 18 instancias y una desviación estándar de 0,10-0,125:
  - el efecto detectable con un 80 % de potencia (α = 0,025 de Holm) es ≈ 0,07-0,09, más del doble del SESOI;
  - EQUIVALENTE (IC90 dentro de ±0,03) solo es alcanzable si la desviación estándar entre instancias de θ_i es
    ≤ ≈ 0,075.

---

## 14. Presupuesto (con el plan congelado)

| Parte | CPU |
|---|---|
| Reproducción hasta la fila de parada (148 corridas, `run_stops.csv`) | ≈ 3,9 h. Las más caras: qp2 0,67, harker 0,64, abel 0,64, ex8_4_1 0,63, prolog 0,61 |
| Nivel 1 (2218 cajas × 2 × 2 × 8, más reejecuciones) | ≈ 0,12 h |
| Nivel 2 (2218 cajas × 2 × 4 × 16 bisecciones, más reejecuciones) | ≈ 1,24 h |
| Piloto (6 corridas, `pilot_stops.csv`) | ≈ 0,12 h |
| I2 y compilación | ≈ 0,5 h |
| **Total** | **≈ 6 h de CPU ≈ 1,5-2 h de reloj con 4 procesos** |

- Disco: < 200 MB en `data/`, nunca publicado.
- No se mide tiempo de pared como resultado, así que las corridas pueden ir en paralelo sin afectar a los resultados,
  que son deterministas.

---

## 15. Qué se implementará, solo con autorización

**`f51_run.cpp`**: el runner de F4 (modos V1 y V2, registro dual) más la sonda de E2, con estos añadidos:
- dos elecciones por caja, CRN y 8 repeticiones;
- elección de SSR;
- despliegue de 16 bisecciones con la política del árbol;
- volúmenes;
- registro forzado en las filas del plan;
- copias aisladas;
- parada por fila.

**No cambia ninguna decisión de LSmear ni añade variantes del puntaje.**

**`f51_analyze.py`**: exactamente el análisis de los §6-§11 del prerregistro.
