# F5-2: diseño revisado (no inferioridad y robustez de V2 frente a V1). Sin ejecutar

- **Fecha**: 2026-12-19. Rama `exp/lsmear-f5`.
- Sustituye al §6 de `F5-2_PROPUESTA.md`, que se conserva como registro.
- **Estado**:
  - F5-2a se detuvo en G2 (`f52a/INFORME_F5-2a.md`): COCONUT no está cribado y la población final no está fijada;
  - **no se ejecutó V2 en ninguna instancia nueva**;
  - todo lo que sigue usa solo datos ya publicados (F4-2) e información de V1.

## 0. Resumen para decidir

1. **Lo acordado se mantiene:**
   - V1 frente a V2, sin cambios en las heurísticas;
   - margen del 10 % en celdas;
   - reserva de un tercio de las familias;
   - 300 s;
   - semilla 1 para el cribado y semillas 2, 3 y 4 para la evaluación;
   - bearing excluida.
2. **La unidad de información es la familia, no la instancia.**
   - En F4-2 E, la correlación intrafamiliar de log(celdas V2/V1) es ≈ 0,93.
   - Por eso el análisis principal pasa a ser un IC t sobre **medias de familia**, y la potencia se calcula en
     número de familias K.
3. **La potencia es el problema central**, en el escenario central:
   - no inferioridad con margen del 10 % y potencia 0,80: **K ≈ 30 familias en R** si el efecto verdadero es el de
     F4-2 (−3,4 %), y **K ≈ 50** si V2 = V1;
   - superioridad: no tiene potencia con ningún K realista (0,20 con K = 60 y θ = −3,4 %).
4. **K disponible hoy:**
   - U1 (GLOBALLib) aporta **3 familias en R** a la evaluación, tras la reserva;
   - COCONUT podría aportar más, pero no está cribado (G2), y su rendimiento es incierto: 65 familias candidatas
     con la regla principal y 37 con las hs unidas.
5. **Consecuencia honesta.** Incluso con COCONUT, lo más probable es que F5-2 **no pueda demostrar no inferioridad**
   (INCONCLUSO), salvo que aparezcan ≳ 25-30 familias en R.
   - Antes de continuar, el equipo tiene que decidir sobre G2 y sobre qué afirmación busca (§10).

## 1. Pregunta y tres afirmaciones que no hay que confundir

**Pregunta**: en instancias nuevas, en las que LSmear usa su LP, ¿V2 hace como mucho un 10 % más de trabajo que V1
(no inferioridad), sin regresiones graves? Y, en segundo término, ¿hace menos (superioridad)?

Sea ρ = GM(celdas V2 / celdas V1) en el estrato R, con IC del 95 % [L, U].

| Afirmación | Qué hace falta | Qué **no** significa |
|---|---|---|
| **Se demuestra no inferioridad** | U < 1,10 (unilateral α = 0,025) | No significa que V2 sea mejor ni igual: admite una pérdida media de hasta un 10 % |
| **Se demuestra superioridad** | U < 1,00 | No significa una mejora en todo IbexOpt, sino solo en esta población (LP activo) |
| **No se encuentran diferencias significativas** | L < 1,00 < U | **No es evidencia de no inferioridad ni de equivalencia.** Si además U ≥ 1,10, el estudio es **inconcluso**: los datos son compatibles con una pérdida mayor que el margen |

Las pruebas siguen una **secuencia fija**: primero no inferioridad y, solo si se demuestra, superioridad. Se usa el
mismo IC, sin ajuste de α.

## 2. Población, estratos y tamaño efectivo

**Elegibilidad**: la regla de F4-2, solo con V1 (semilla 1, 60 s):
- LP de LSmear en ≥ 50 % de las decisiones;
- **R**: SUCCESS con ≥ 50 celdas;
- **D**: TIME_OUT.

Un representante por grupo de reformulación. Como máximo 3 instancias por familia, de ellas como máximo 2 en D.

**Reserva H**: un tercio de las familias **sin contacto**, estratificado por fuente × «la familia tiene R». Las
familias con contacto (desarrollo o una corrida previa de V2) nunca van a H.

| Fuente | Antes de la reserva | Reserva H | **Evaluación E** |
|---|---|---|---|
| U1 (GLOBALLib, ya fijado) | R: 4 familias (4 inst.); D: 6 familias (8 inst.) | hhfair (R), polygon25 (D) | **R: 3 familias** (ex8_5_6 [contacto], process, srcpm); **D: 5 familias** (7 inst.) |
| U2 (COCONUT) | **Desconocido**: el cribado no se ejecutó. 77 candidatas validadas en 65 familias (37 con hs unidas) | un tercio de las familias sin contacto | ? |

**Referencias de rendimiento**, solo orientativas:
- en el pool de F4-2a, el 26 % de las instancias cribadas dio R (15/58);
- en la reserva de F5-1, el 4 % (4 grupos de 108).

Para COCONUT eso daría de **≈ 3 a ≈ 20 instancias en R antes de la reserva**: un intervalo amplio y nada fiable.

**K efectivo en R** = 3 (U1) + 2/3 de las familias R de COCONUT sin contacto, aproximadamente. Por ejemplo:
- 12 familias R en COCONUT dan K ≈ 11;
- 24 dan K ≈ 19.

## 3. Análisis principal (estrato R)

**Valor por semilla s** (semillas 2, 3 y 4): r_s = log(celdas_V2 / celdas_V1), con estas reglas de censura fijadas
de antemano.

| Caso | r_s | Por qué |
|---|---|---|
| Los dos resuelven | log(c₂ / c₁) | Exacto |
| **V2 no resuelve y V1 sí** (fallo nuevo) | log(max(c₂,límite / c₁, 2)) | c₂ verdadero ≥ c₂,límite. El piso de 2 penaliza el fallo como **al menos el doble** de trabajo. Si V2 termina en CRASH sin celdas, cuenta 2 |
| V1 no resuelve y V2 sí | log(c₂ / c₁,límite) | c₁ verdadero ≥ c₁,límite, así que este valor **sobrestima** la razón: es conservador **contra** V2 |
| Ninguno resuelve | Se excluye de r | Pasa a la regla ordinal de D (§5) |

**Agregación:**
- instancia = media de sus r_s disponibles. Si 2 o más semillas no las resuelve ninguno, la instancia pasa a D y se
  informa;
- familia = media de sus instancias;
- **ρ = exp(media de las K familias)**;
- IC del 95 % con **t de Student, K − 1 grados de libertad**, sobre las medias de familia.

**Por qué t y no bootstrap.** Con K pequeño, el bootstrap por percentiles da intervalos demasiado estrechos. El
intervalo t sobre la media de las unidades independientes (las familias) es el procedimiento estándar para datos
agrupados. El bootstrap por familias de F4-2 queda como sensibilidad.

**Por qué esto no oculta regresiones.** Analizar solo las instancias resueltas por ambos favorecería a V2: sus fallos
desaparecerían del promedio. Con estas reglas:
- un fallo nuevo suma al menos log 2 = 0,69 a esa semilla;
- con K = 10, un solo fallo sube la media global en ≈ 0,023, más de 2 puntos porcentuales;
- además, C4 lo cuenta aparte.

**Sensibilidades prerregistradas** (se informan; no cambian el veredicto):
- **S1**: solo semillas resueltas por ambos, el análisis «ingenuo». Se informa para mostrar cuánto cambia;
- **S2**: sin el piso de 2;
- **S3**: unidad = instancia, con bootstrap por familias (10 000 réplicas), como en F4-2;
- **S4**: familias con hs unidas;
- **S5**: sin las familias con contacto;
- **S6**: por fuente (U1 / U2).

## 4. Criterios

| # | Criterio | Regla |
|---|---|---|
| **C1** (principal) | No inferioridad en celdas | U(ρ) < 1,10 |
| **C2** (solo si C1) | Superioridad en celdas | U(ρ) < 1,00 |
| **C3** | No inferioridad en tiempo | Igual que ρ, pero con tiempos de CPU de las corridas cronometradas secuenciales. Fallo = PAR2: el que no resuelve cuenta 2 × 300 s. Regla: U < 1,10. Se informa también la media geométrica desplazada (1 s) de **todos** los tiempos de R y D, con PAR2 |
| **C4** (robustez) | Regresiones graves | 0 fallos nuevos (V1 resuelve y V2 no en alguna semilla); ninguna instancia con R_i > 2; como máximo 1 con R_i > 1,5 |
| **C5** (estrato D) | Sin pérdida en los difíciles | V2 resuelve ≥ semillas que V1, **y** derrotas ≤ victorias por instancia, con la regla ordinal (§5) |

**Matriz de veredictos** (C1/C2 dependen de [L, U]; C3, C4 y C5 la condicionan):

| IC de ρ | C3, C4 y C5 se cumplen | Si falla C3, C4 o C5 |
|---|---|---|
| U < 1,00 | **SUPERIOR** | NO SE ACEPTA: superior en celdas, pero con regresiones, pérdida en tiempo o pérdida en D (se detalla) |
| L < 1,00 ≤ U < 1,10 | **NO INFERIOR**, sin diferencia significativa | ídem |
| 1,00 ≤ L y U < 1,10 | **NO INFERIOR, con una pérdida pequeña significativa** (V2 es peor, pero dentro del margen) | ídem |
| L < 1,10 ≤ U | **INCONCLUSO**. Si además L < 1,00: «sin diferencias significativas», que **no** es no inferioridad | INCONCLUSO, con las regresiones detalladas |
| L ≥ 1,00 y U ≥ 1,10 | **INFERIOR**: peor de forma significativa; no se descarta una pérdida mayor que el margen | INFERIOR |
| L ≥ 1,10 | **INFERIOR, más allá del margen** | INFERIOR |

**Alarma X** (resultados incompatibles, por ejemplo [uplo, loup] disjuntos entre brazos): esa instancia se trata como
error y se informa, no como resultado.

## 5. Estrato D (difíciles)

Por semilla:
1. resuelve > no resuelve;
2. si ambos resuelven: R_s < 0,95 es victoria y > 1,05 es derrota;
3. si ninguno resuelve:
   - con factible > sin factible;
   - con los dos con factible, gana la brecha g = (loup − uplo)/max(1, |loup|) menor en más de un 1 % relativo;
   - si ninguno tiene factible, se compara la LB.

Por instancia: victoria si gana ≥ 2 de 3 semillas, y derrota si pierde ≥ 2 (regla de F4-2 §9).

- Inferencia: prueba exacta de signos sobre familias. Con 5-10 familias es casi solo descriptiva.
- D **no entra en ρ**. Sirve para C5 y para detectar pérdidas en los problemas difíciles.

## 6. Potencia revisada, con dependencia dentro de las familias

`f52_power.py` → `results/f52_design/power.txt` y `power_mc.csv`. Usa solo F4-2 E: 24 instancias, 16 familias,
3 semillas.

**Componentes de varianza** de log(celdas V2/V1):

| Componente | sd |
|---|---|
| Semilla | 0,132 |
| Instancia dentro de familia | ≈ 0 (estimación por momentos negativa, truncada) |
| Familia | 0,192 |
| **Media de familia** (lo que entra en el IC) | **0,238** |

- **ICC ≈ 0,93**: dos instancias de una misma familia aportan casi lo mismo que una.
- Solo 5 de las 16 familias tienen más de una instancia, así que la estimación es imprecisa. Por eso hay tres
  escenarios: sd de familia 0,18 / 0,22 / 0,28.
- **Más semillas apenas ayudan**: el ruido de semilla promediado (0,132/√3 = 0,076) pesa poco frente al de familia.

**Monte Carlo**: 4000 réplicas; tamaños de familia tomados de {1, 1, 1, 2, 3}; IC t sobre medias de familia.

| K (familias R en E) | P(NI), θ = 0 | P(NI), θ = −3,4 % | P(SUP), θ = −3,4 % |
|---|---|---|---|
| 4 | 0,09 | 0,12 | 0,04 |
| 8 | 0,17 | 0,28 | 0,05 |
| 12 | 0,25 | 0,43 | 0,07 |
| 16 | 0,34 | 0,52 | 0,08 |
| 20 | 0,41 | 0,66 | 0,09 |
| 30 | 0,58 | 0,84 | 0,12 |
| 40 | 0,71 | 0,92 | 0,15 |
| 60 | 0,88 | 0,98 | 0,20 |

Escenario central. El optimista y el pesimista están en `power.txt`: por ejemplo, con K = 16 y θ = −3,4 %, la
potencia de NI va de 0,35 a 0,70.

**Efecto mínimo detectable** (superioridad, potencia 0,80, sd 0,24):

| K | Efecto |
|---|---|
| 8 | 24 % |
| 16 | 16 % |
| 30 | 12 % |
| 40 | 10 % |

El efecto observado en F4-2 E (−3,4 %) está muy por debajo de lo detectable. **F5-2 no puede aspirar a demostrar
superioridad; a lo sumo, no inferioridad, y solo con K ≳ 25-30.**

**Comparación con el cálculo anterior.** La propuesta usaba la instancia como unidad: sd 0,20, n = 30 daba 0,74 /
0,94. Con la familia como unidad y K = 30 da **0,58 / 0,84**. La diferencia es justo la dependencia dentro de las
familias que el equipo pidió considerar.

## 7. Justificación del margen del 10 %

1. **Referencia empírica: el ruido de V1 consigo mismo.** En F4-2 E, al cambiar solo la semilla de V1, el número de
   celdas de una instancia cambia:
   - en un factor mediano de 1,12;
   - en un 1,51 en el percentil 90;
   - solo el 6 % de los pares repite el árbol.

   Una pérdida media del 10 % es menor que lo que un usuario ya experimenta en una instancia típica por la semilla.
   No es una cota de irrelevancia demostrada, sino un orden de magnitud.
2. **Viabilidad.** La potencia depende de (margen / sd)². Con un 5 % se necesitarían unas 4 veces más familias
   (K ≈ 120-200), lo que es imposible con las fuentes disponibles.
3. **El margen no protege contra daños concentrados, y por eso existe C4.** Un promedio dentro del 10 % podría
   esconder unas pocas instancias muy perjudicadas. C4 lo impide: ningún fallo nuevo, ninguna instancia > 2× y como
   máximo una > 1,5×.
4. **Qué admite el margen.** «No inferior» con margen del 10 % es compatible con que V2 haga **hasta un 10 % más de
   trabajo en promedio**. Es la tolerancia elegida por viabilidad, no un umbral ideal. Debe citarse siempre junto
   con el IC.
5. **Celdas frente a tiempo.** V2 usa la misma LP que V1; solo cambia el puntaje. En F4-2 E, el tiempo por celda
   de V2/V1 tiene GM 1,02 (percentiles 10-90: 0,97-1,10). Aun así, C3 controla el tiempo por separado con el mismo
   margen.

## 8. Limitaciones de seleccionar instancias en que LSmear usa la LP

- **El estimando es condicional.** Mide el efecto donde la LP de LSmear decide en ≥ 50 % de los casos (con V1,
  semilla 1, 60 s). Donde LSmear cae en SSR, V1 ≡ V2 y la razón es 1.
  - El efecto sobre un conjunto de pruebas cualquiera de IbexOpt estaría **diluido hacia 1**.
  - Eso facilita la no inferioridad y dificulta la superioridad.
  - **No puede extrapolarse a «todo IbexOpt».**
- **El umbral del 50 % es arbitrario** (heredado de F4-2, no optimizado). La variante del 20 % se decidió después de
  ver V1 y no se usa.
- **La fracción de LP se mide con V1, semilla 1 y 60 s.** Con 300 s y otras semillas puede cambiar. El estrato se
  fija con el cribado y no se reclasifica.
- **Sesgo de selección y regresión a la media.**
  - R contiene instancias que V1 resolvió con la semilla 1, lo que puede favorecer levemente a V1. D contiene
    instancias en que V1 falló con la semilla 1, lo que favorece a V2.
  - Evaluar con semillas distintas (2-4) mitiga ambos sesgos, aunque no los elimina si el rasgo depende de la
    instancia.
- **Validez externa.** Las familias con LP activo comparten estructura (pooling, bilineales, Floudas). Si COCONUT
  entra, aporta problemas CUTE/HS de otra procedencia. Se informa por fuente (S6).
- **Calidad de la fuente COCONUT** (F5-2a): un modelo alterado pero factible no se detecta. Por eso los nombres de
  COCONUT identifican el archivo, no necesariamente el problema publicado.

## 9. Protocolo y presupuesto

- **Protocolo**: el de la propuesta, §6.4.
  - `f4_run` congelado;
  - identidad previa reproduciendo F4-2 E;
  - cronometradas secuenciales por pares con orden alternado; con registro, aparte.
- **Corridas solo en E.** H queda intacta, con su hash.

| Bloque | Solo U1 | U1 + U2 (si K ≈ 15-20) |
|---|---|---|
| Cribado COCONUT (77 × 60 s, de a 4) | — | ≤ 20 min |
| Identidad previa | ≈ 15 min | ≈ 15 min |
| R cronometradas (× 3 semillas × 2 brazos) | ≈ 10 min | 0,5-2 h (cota 15 h si todo llegara a 300 s) |
| D cronometradas | ≈ 3,5 h (7 × 6 × 300 s) | 4-6 h |
| Con registro | ≈ 1,5 h | ≈ 2 h |
| **Total** | **≈ 5-6 h** | **≈ 8-10 h** |

## 10. Reconsideración del diseño y recomendación

**Hechos:**
1. El lector es fiel. El fallo de G2 viene de un modelo fuente infactible.
2. Por la regla prerregistrada, COCONUT no se puede cribar sin una decisión del equipo.
3. Sin COCONUT, K = 3 en R: la no inferioridad es imposible de demostrar (potencia < 0,12).
4. Con COCONUT, K probablemente quedaría entre 5 y 15, con potencia de NI de 0,2-0,5 en el escenario central.

**Opciones** (no excluyentes):

| # | Opción | Efecto sobre K o la afirmación | Mi valoración |
|---|---|---|---|
| a | **Enmienda A3 a G2** (ver `f52a/INFORME_F5-2a.md` §9 A) y cribar COCONUT | K pasa de 3 a ≈ 5-15 | Recomendada, si el equipo acepta el riesgo de modelos fuente alterados. Los dos brazos corren el mismo `.bch`, así que la comparación sigue siendo válida |
| b | Mantener la reserva de 1/3 (lo acordado) | Cuesta ≈ 1/3 de K | Mantenerla, porque protege la generalización futura. Pero el equipo debe saber que con K = 10 frente a 15 la potencia pasa de ≈ 0,35 a ≈ 0,50 (θ = −3,4 %) |
| c | Declarar de antemano F5-2 como **estudio de estimación y robustez** si, tras el cribado y la reserva, K < 20 | No cambia la prueba; cambia la interpretación esperada. INCONCLUSO sería el resultado más probable y no contaría como evidencia en contra | Recomendada. Se fija **antes** del cribado |
| d | Evidencia acumulada F4-2 E + F5-2 (efectos fijos sobre medias de familia), como **secundaria** | Con 16 + K familias, la potencia combinada sube (K total ≈ 25-30) | Recomendada como secundaria. No puede ser principal: F4-2 E influyó en la elección de V2 como dirección |
| e | Otra fuente (MINLPLib `.nl`), en una fase futura | Podría aportar muchas familias, aunque muchas son duplicados de GLOBALLib | Solo si el equipo habilita el host y autoriza otra F5-2a |

**Recomendación:**
1. Que el equipo decida sobre la enmienda A3. Yo la recomiendo, con el riesgo explícito.
2. Si se aprueba: cribar COCONUT solo con V1, con los scripts ya congelados; congelar E y H; informar K.
3. Antes de cualquier corrida de V2, volver a decidir con K a la vista, según esta regla fijada desde ahora:
   - **K ≥ 20**: F5-2 como prueba de no inferioridad, tal como §4;
   - **K < 20**: F5-2 como estudio de estimación y robustez. Se aplica la misma matriz, pero se declara de antemano
     que INCONCLUSO es lo esperado. La afirmación posible pasa a ser «sin regresiones graves (C4, C5) e IC de ρ =
     […]».
4. Si no se aprueba A3: solo cabe el plan B, un estudio de robustez con U1. No se recomienda gastar las ≈ 5-6 h que
   cuesta si la pregunta central es la no inferioridad.

## 11. Decisiones que necesita el equipo

| # | Decisión | Opciones | Recomendación |
|---|---|---|---|
| 1 | G2 / COCONUT | A3 y cribar / prescindir / otra fuente | A3 y cribar |
| 2 | Regla K ≥ 20 / K < 20 para la interpretación (§10.3) | Aceptar / modificar el umbral | Aceptar, fijada antes del cribado |
| 3 | Reserva | 1/3 (acordado) / menor | 1/3 |
| 4 | IC t sobre medias de familia como análisis principal | Aceptar / mantener el bootstrap por instancia de F4-2 | Aceptar (§3) |
| 5 | Evidencia acumulada F4-2 + F5-2 | Secundaria / no | Secundaria |

## 12. Archivos

| Archivo | Contenido |
|---|---|
| `F5-2_DISENO.md` | Este documento |
| `F5-2_PROPUESTA.md` | Propuesta anterior; registro del razonamiento |
| `f52_power.py` → `results/f52_design/power.txt`, `power_mc.csv` | Componentes de varianza, ruido de V1 y potencia por Monte Carlo |
| `f52_pool_count.py` → `results/f52_design/pool_count.txt`, `pool_reserve_v1info.csv` | Pool de U1 |
| `f52a/` y `results/f52a/` | F5-2a (`f52a/INFORME_F5-2a.md`) |
