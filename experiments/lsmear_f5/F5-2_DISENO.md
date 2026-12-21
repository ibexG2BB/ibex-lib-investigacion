# F5-2: diseño revisado (estimación y robustez de V2 frente a V1). Sin ejecutar

- **Versión 2, 2026-12-21.** Rama `exp/lsmear-f5`.
- La versión 1 (2026-12-19) está en el commit `321c354d0`. Los cambios se listan en el §15.
- **Estado**:
  - enmienda A3 publicada (`bc8a0e4c7`); G2-A3 PASA (launch: defecto demostrado del modelo fuente);
  - cribado de COCONUT **solo con V1**: hecho;
  - población **DEFINITIVA** y congelada (`f52a/lists/F52_E.txt`, `F52_H.txt`);
  - **ninguna corrida de V2 en instancias nuevas**. La comparación principal V1/V2 **no se ha ejecutado**.

## 0. Resumen para decidir

1. **Decisiones confirmadas por el equipo**:
   - solo V1 frente a V2, sin cambios en las heurísticas;
   - margen de no inferioridad del 10 % y límite de 300 s;
   - reserva de un tercio de las familias sin contacto;
   - IC t sobre medias de familia como análisis principal;
   - análisis acumulado F4-2 + F5-2 solo como secundario;
   - bearing excluida, según la recomendación del profesor.
2. **Población final.** Evaluación E: 34 instancias.
   - **R**: 17 instancias en **K = 15 familias** (9 con las hs unidas);
   - **D**: 17 instancias en 15 familias.

   La reserva H tiene 11 instancias en 11 familias (§2).
3. **Regla fijada antes del cribado: como K = 15 < 20, F5-2 se plantea como estudio de estimación y robustez.** No se
   espera necesariamente demostrar no inferioridad. Si se demuestra, se informa como tal.
4. **Potencia con la composición real** (§6), P(no inferioridad):

   | θ | Central | Rango (optimista-pesimista) |
   |---|---|---|
   | −3,4 % (el efecto de F4-2 E) | **0,50** | 0,65-0,32 |
   | 0 (V2 = V1) | **0,30** | 0,40-0,20 |

   - P(superioridad) ≤ 0,09 en todos los escenarios.
   - El IC tendrá un semiancho esperado de ≈ ×1,14. Solo se demostraría no inferioridad si la estimación puntual
     sale ≲ 0,97.
5. **Recomendación** (§12): sobre la ejecución de F5-2 decide el equipo; mi propuesta está en el §12.

## 1. Pregunta y afirmaciones que no hay que confundir

**Pregunta**: en instancias nuevas, en las que LSmear usa su LP, ¿cuánto trabajo hace V2 en relación con V1, con qué
precisión puede estimarse, y hay regresiones graves?
- Si los datos alcanzan: ¿V2 hace como mucho un 10 % más de trabajo (no inferioridad)?
- En segundo término: ¿hace menos (superioridad)?

Sea ρ = GM(celdas V2 / celdas V1) en el estrato R, con IC del 95 % [L, U].

| Afirmación | Qué hace falta | Qué **no** significa |
|---|---|---|
| **Se demuestra no inferioridad** | U < 1,10 (unilateral α = 0,025) | No significa que V2 sea mejor ni igual: admite una pérdida media de hasta un 10 % |
| **Se demuestra superioridad** | U < 1,00 | No significa una mejora en todo IbexOpt, sino solo en esta población (LP activo) |
| **No se encuentran diferencias significativas** | L < 1,00 < U | **No es evidencia de no inferioridad ni de equivalencia.** Si además U ≥ 1,10, el estudio es **inconcluso** |

Las pruebas siguen una **secuencia fija**: primero no inferioridad y, solo si se demuestra, superioridad. Se usa el
mismo IC, sin ajuste de α.

### 1.1 Pérdida significativa frente a pérdida mayor que el margen

Son dos preguntas distintas, que se responden con extremos distintos del IC:

| Situación | Condición | Lectura correcta |
|---|---|---|
| **Pérdida estadísticamente significativa respecto de V1** | **L ≥ 1,00** | V2 hace más trabajo que V1 con nivel 0,025 unilateral. **No** dice cuánto: la pérdida puede ser del 2 % |
| **Pérdida significativa, pero dentro del margen** | L ≥ 1,00 **y** U < 1,10 | V2 es algo peor, pero se descarta una pérdida mayor del 10 %. Se informa como «no inferior, con una pérdida pequeña significativa» |
| **No se puede descartar una pérdida mayor que el margen** | **U ≥ 1,10** | Es lo que impide declarar la no inferioridad, haya o no significación. **No** demuestra que la pérdida supere el 10 %. Con L ≥ 1,00 el veredicto es INFERIOR (pérdida significativa), no «inferior más allá del margen» |
| **Pérdida mayor que el margen, demostrada** | **L ≥ 1,10** | La pérdida media supera el 10 % con nivel 0,025 unilateral |
| Estimación puntual ρ̂ > 1,10 con L < 1,10 | — | **No** es una demostración. Se informa como estimación |

## 2. Población final (cribado F5-2a; detalles en `f52a/INFORME_F5-2a.md` §12-§13)

**Elegibilidad** (sin cambios, regla de F4-2; solo V1, semilla 1, 60 s):
- LP de LSmear en ≥ 50 % de las decisiones;
- **R**: SUCCESS con ≥ 50 celdas;
- **D**: TIME_OUT.

Además: un representante por grupo de reformulación; como máximo 3 instancias por familia, de ellas como máximo 2 en D.

| | Antes de la reserva | Reserva H (no se toca) | **Evaluación E** |
|---|---|---|---|
| **R** | 23 instancias, 21 familias (13 con hs unidas) | 6: hhfair, core1, dipigri, dixchlng, hs088, hs099 | **17 instancias, K = 15 familias** (9 con hs unidas). GLOBALLib 3, COCONUT 14 |
| **D** | 22 instancias, 20 familias (13) | 5: polygon25, hs103, hs107, mistake, s365mod | **17 instancias, 15 familias** (11). GLOBALLib 7, COCONUT 10 |

**E-R por tipo de familia**:
- 12 nuevas;
- 2 relacionadas con desarrollo: ex8_5 y himmel;
- 1 con contacto previo con V2: dualc (dualc1 estuvo en F4-2 E).

**Familias de E-R**:
- tamaño 1: ex8_5, process, srcpm (U1); himmel, hs056, hs109, hs113, hs114, hs116, hs119, hs28, odfits, pentagon (U2);
- tamaño 2: avgas y dualc (U2).

**Dos rasgos de la composición que condicionan la lectura:**
- **Predominio HS.** 7 de las 15 familias de R son problemas de Hock-Schittkowski de COCONUT. Si se comportan como
  una sola familia, K efectivo es 9. Por eso S4 (hs unidas) no es un detalle (§3.6).
- **R es fácil para V1.** Con 60 s, el tiempo mediano es ≈ 1 s y 13 de 17 resuelven en menos de 10 s. La comparación
  en R es sobre árboles pequeños o medianos (78 a 54 480 celdas con la semilla 1).

## 3. Análisis principal (estrato R): qué se observa y qué se asigna

### 3.1 Qué se observa en cada corrida

| Estado | Celdas | Tiempo de CPU | Qué es |
|---|---|---|---|
| SUCCESS | c | t ≤ 300 s | **Observación** del trabajo completo de esa corrida |
| TIME_OUT | c_lím | 300 s | **Cota inferior observada.** Si la corrida hubiese seguido con la misma semilla, habría hecho ≥ c_lím celdas y ≥ 300 s. Las celdas lo son por el determinismo de la corrida dada la semilla (el árbol hasta el límite es un prefijo del árbol completo), con la salvedad de que el corte depende de la velocidad de la máquina |
| CRASH | — | — | Sin observación |

Además, `uplo` y `loup` son las cotas del óptimo que la corrida certifica. Se usan para la alarma X (§4.2) y para la
regla ordinal (§5).

### 3.2 Valor por semilla r_s (semillas 2, 3 y 4)

| Caso | r_s | **Tipo de valor** |
|---|---|---|
| Los dos resuelven | log(c₂ / c₁) | **Observado** |
| **V2 no resuelve y V1 sí** (fallo nuevo) | max(log(c₂,lím / c₁), log 2) | Si manda el primer término: **cota inferior observada** de la razón verdadera. Si manda log 2: **penalización asignada** (ver abajo) |
| V2 termina en CRASH, V1 resuelve | log 2 | **Penalización asignada** |
| V1 no resuelve y V2 sí | log(c₂ / c₁,lím) | **Cota superior observada** de la razón verdadera. Es conservadora **contra** V2 |
| V1 termina en CRASH | Sin valor | Se informa. No es un fallo de V2 |
| **Ninguno resuelve** | Sin valor en ρ | §3.4: la instancia **sigue en R** y esa semilla se compara con la regla ordinal |

**El piso de 2 es una penalización, no una cota demostrada.**
- La razón verdadera de un fallo nuevo de V2 podría ser menor que 2. Por ejemplo, V1 resuelve en 290 s y V2 habría
  terminado en 310 s con un 10 % más de celdas.
- El piso es una **convención**:
  - impide que los fallos de V2 desaparezcan del promedio;
  - los pondera como una pérdida sustancial (al menos el doble).

  No es una estimación del trabajo que V2 habría necesitado.
- Lo único demostrado, bajo el determinismo, es la cota c₂,lím / c₁.

**Etiquetado obligatorio en el informe:**
- cada r_s se publica con su tipo (observado / cota observada / penalización);
- se informa cuántas semillas, instancias y familias de R dependen de alguna penalización;
- se informa cuánto cambia ρ sin ellas (S2).

El análisis principal, con el piso, es siempre igual o menos favorable a V2 que S2. Una diferencia de veredicto entre
ambos se informa como «veredicto dependiente de la penalización».

### 3.3 Agregación e IC (sin cambios)

- instancia = media de sus r_s con valor;
- familia = media de sus instancias con valor;
- **ρ = exp(media de las familias con valor)**;
- IC del 95 % con **t de Student, K_ef − 1 grados de libertad**, sobre las medias de familia.

K_ef es el número de familias con al menos un valor. Se informa junto a K = 15.

**Por qué t y no bootstrap**: con K pequeño, el bootstrap por percentiles da intervalos demasiado estrechos. El
bootstrap por familias de F4-2 queda como sensibilidad (S3).

### 3.4 Instancias de R en las que ambos métodos agotan el tiempo (regla revisada)

La versión 1 decía: «si 2 o más semillas no las resuelve ninguno, la instancia pasa a D». **Se elimina esa
reclasificación**, porque mueve información fuera de R justo en los casos difíciles.

1. **El estrato se fija con el cribado y no cambia.** La instancia sigue en R en todas las tablas.
2. En una semilla en la que **ambos** agotan el tiempo, las dos celdas son cotas inferiores.
   - c₂,lím / c₁,lím compara cuántas celdas procesa cada método en 300 s, es decir, su velocidad. No mide el tamaño
     del árbol que cada uno necesita.
   - **Por eso esa semilla no entra en ρ.** Se compara con la **regla ordinal** del §5 (factible, brecha, LB) y se
     publica en la tabla «R con censura doble».
3. Si una instancia no tiene ninguna semilla con valor, no aporta a ρ. Si eso deja a una familia sin valor, **K_ef
   baja**, y se informa qué familia y por qué.
4. Sus resultados ordinales **entran en C5**, el criterio «sin pérdida en los difíciles», que pasa a cubrir D y R con
   censura doble.
5. **S7**: esas semillas cuentan como empate (r = 0). Es un valor convencional que acerca ρ a 1, y se informa.
6. **Bandera**: si más del 20 % de las semillas de R tiene censura doble, el informe advierte que el cribado de 60 s
   no anticipó la dificultad a 300 s. Con un tiempo mediano de V1 de ≈ 1 s, no se espera.

### 3.5 Por qué esto no oculta regresiones

- Un fallo nuevo suma al menos log 2 = 0,69 a esa semilla. Con K = 15, un solo fallo sube la media global en ≈ 0,015,
  es decir, ≈ 1,5 puntos porcentuales.
- C4 los cuenta aparte, con tolerancia cero.
- Ninguna instancia sale de R.
- Las semillas sin valor en ρ aparecen en la regla ordinal y en C5.

### 3.6 Sensibilidades prerregistradas

Se informan todas. No cambian el veredicto principal, salvo S9 en el caso de alarmas (§4.2).

| # | Sensibilidad |
|---|---|
| S1 | Solo semillas resueltas por ambos (el análisis «ingenuo») |
| S2 | Sin el piso de 2: solo cotas observadas |
| S3 | Unidad = instancia, bootstrap por familias (10 000 réplicas), como en F4-2 |
| S4 | Familias con hs unidas (K = 9) |
| S5 | Sin las familias con contacto (ex8_5, himmel, dualc) |
| S6 | Por fuente (U1 / U2) |
| **S7** (nueva) | Censura doble en R como empate (§3.4) |
| **S8** (nueva) | Tiempo con cotas observadas en vez de PAR2 (§4.1) |
| **S9** (nueva) | Sin las instancias con alarma X (§4.2) |

## 4. Criterios

| # | Criterio | Regla |
|---|---|---|
| **C1** (principal) | No inferioridad en celdas | U(ρ) < 1,10 |
| **C2** (solo si C1) | Superioridad en celdas | U(ρ) < 1,00 |
| **C3** | No inferioridad en tiempo (PAR2) | Igual que ρ, con la métrica PAR2 de §4.1. Regla: U < 1,10 |
| **C4** (robustez) | Regresiones graves | 0 fallos nuevos (V1 resuelve y V2 no, en alguna semilla); ninguna instancia con R_i > 2; como máximo 1 con R_i > 1,5 |
| **C5** | Sin pérdida en los difíciles (D y R con censura doble) | V2 resuelve ≥ semillas que V1, **y** derrotas ≤ victorias por instancia, con la regla ordinal (§5) |

**Matriz de veredictos** (C1 y C2 dependen de [L, U]; C3, C4 y C5 la condicionan; la alarma X, §4.2, puede limitarla):

| IC de ρ | C3, C4 y C5 se cumplen | Si falla C3, C4 o C5 |
|---|---|---|
| U < 1,00 | **SUPERIOR** | NO SE ACEPTA: superior en celdas, pero con regresiones, pérdida en tiempo o pérdida en los difíciles (se detalla) |
| L < 1,00 ≤ U < 1,10 | **NO INFERIOR**, sin diferencia significativa | ídem |
| 1,00 ≤ L y U < 1,10 | **NO INFERIOR, con una pérdida pequeña significativa** (§1.1) | ídem |
| L < 1,00 y U ≥ 1,10 | **INCONCLUSO**: «sin diferencias significativas», que **no** es no inferioridad; no se descarta una pérdida mayor que el margen | INCONCLUSO, con las regresiones detalladas |
| 1,00 ≤ L < 1,10 ≤ U | **INFERIOR**: pérdida significativa; no se descarta que supere el margen, pero **no está demostrado** que lo supere | INFERIOR |
| L ≥ 1,10 | **INFERIOR, más allá del margen** (demostrado) | INFERIOR |

Las filas y sus fronteras son las de la v1. Solo se añadió la lectura entre comillas.

**Lectura en el régimen K < 20.** La matriz es la misma, pero el informe se centra en:
- la **estimación** ρ̂ y su IC;
- C4 y C5 (robustez);
- la coherencia entre sensibilidades.

INCONCLUSO es el resultado más probable (§6). **No cuenta como evidencia en contra de V2 ni a favor.**

### 4.1 Tiempo de CPU observado frente a PAR2

- **Tiempo observado**:
  - es el tiempo de CPU de cada corrida cronometrada secuencial;
  - en SUCCESS es el tiempo de resolver;
  - en TIME_OUT, 300 s es solo una **cota inferior** (censura).
- **PAR2**: el que no resuelve cuenta **2 × 300 = 600 s**.
  - Es una **métrica penalizada**, una convención de las competencias de solvers. **No es una estimación** del tiempo
    que habría necesitado.
  - C3 se calcula con PAR2, como se acordó: log(T₂ / T₁) por semilla, con T = t si resuelve y 600 s si no; después,
    las mismas medias de familia e IC t.
- **Asimetría de PAR2**:
  - si V2 falla y V1 resuelve, 600/t₁ es mayor que la cota observada 300/t₁, así que penaliza a V2;
  - si V1 falla y V2 resuelve, t₂/600 es **menor** que la cota observada t₂/300, así que favorece a V2.

  S8 sustituye PAR2 por las cotas observadas en los dos casos y se informa junto a C3, con el número de corridas
  censuradas de cada brazo.
- **Además se informa** (descriptivo):
  - la razón de tiempos observados solo en los pares resueltos por ambos;
  - la GM desplazada (1 s) de **todos** los tiempos de R y D con PAR2;
  - el tiempo por celda de cada brazo.
- **Corridas cortas.** En R muchas corridas duran ≲ 1 s, donde el ruido de medición relativo es grande. Se aplica el
  protocolo de repeticiones de la propuesta (§6.4).

### 4.2 Alarma X: resultados incompatibles

**Definición** (de F4-2 §9, ampliada a cualquier par de corridas de una misma instancia):
- un brazo informa INFEASIBLE o UNBOUNDED_OBJ donde otro encontró un punto factible;
- o dos corridas cualesquiera dan intervalos [uplo, loup] finitos y disjuntos.

V2 solo cambia la variable que se biseca. Ambos brazos encierran el óptimo del mismo problema relajado, así que sus
intervalos deben cortarse. Una alarma indica un **error de corrección**, no un resultado de rendimiento.

**Procedimiento** (antes de cualquier veredicto):
1. Reproducir la corrida con el mismo binario y la misma semilla.
2. Comprobar el punto `loup` de cada brazo sobre el `.bch`.
3. Atribuir la alarma: a V2, a V1, a algo común a ambos o a una causa no establecida.

**Efecto sobre el análisis y el veredicto global:**

| Atribución | Tratamiento en ρ y C4 | Veredicto global |
|---|---|---|
| Cualquiera | La semilla con alarma cuenta como **fallo de V2**: penalización log 2 en ρ, y fallo nuevo en C4. Es conservador | Según los pasos siguientes |
| **A V2**: V2 devuelve una cota o un estado incorrecto | ídem | **NO SE ACEPTA (error de corrección de V2)**, sea cual sea ρ |
| **Causa no establecida** | ídem | **Como mucho, INCONCLUSO**. No puede declararse no inferioridad de un método con resultados incompatibles sin explicar |
| **A V1 o a algo común a ambos** (por ejemplo, un problema numérico de IBEX en esa instancia, independiente de la bisección) | ídem, y se informa S9 (sin esa instancia) | Si el veredicto principal y S9 difieren: **INCONCLUSO**. Si coinciden, se mantiene, con la alarma documentada |

Toda alarma se publica con su investigación, aunque no cambie nada.

## 5. Estrato D y R con censura doble: regla ordinal

Por semilla:
1. resuelve > no resuelve;
2. si ambos resuelven: R_s < 0,95 es victoria y > 1,05 es derrota;
3. si ninguno resuelve:
   - con factible > sin factible;
   - con los dos con factible, gana la brecha g = (loup − uplo)/max(1, |loup|) menor en más de un 1 % relativo;
   - si ninguno tiene factible, se compara la LB.

Por instancia: victoria si gana ≥ 2 de 3 semillas, derrota si pierde ≥ 2 (regla de F4-2 §9).

- Inferencia: prueba exacta de signos sobre familias. Con 15 familias en D es poco potente; sobre todo descriptiva.
- D **no entra en ρ**. Sirve para C5.

## 6. Potencia con la composición final

`f52_power_final.py` → `results/f52_design/power_final.txt` y `power_final_mc.csv`.

**Qué cambia respecto de v1:**
- K y los tamaños de familia son los reales, no sorteados;
- los escenarios son **los mismos, fijados antes del cribado**:
  - sd de familia 0,18 / 0,22 / 0,28;
  - sd de instancia 0,05 / 0,05 / 0,10;
  - sd de semilla 0,13 / 0,13 / 0,17;
- 10 000 réplicas.

**Regla principal (K = 15)**:

| θ verdadero | Optimista P(NI) / P(SUP) | **Central P(NI) / P(SUP)** | Pesimista P(NI) / P(SUP) |
|---|---|---|---|
| −3,4 % (efecto de F4-2 E) | 0,65 / 0,09 | **0,50 / 0,08** | 0,32 / 0,06 |
| 0 (V2 = V1) | 0,40 / 0,02 | **0,30 / 0,03** | 0,20 / 0,03 |
| +3 % | 0,21 / 0,01 | **0,17 / 0,01** | 0,12 / 0,01 |

**Hs unidas (K = 9, con una familia de 7 instancias)**:

| θ verdadero | Optimista P(NI) | **Central P(NI)** | Pesimista P(NI) |
|---|---|---|---|
| −3,4 % | 0,41 | **0,32** | 0,20 |
| 0 | 0,25 | **0,19** | 0,13 |

**Cómo leerlo:**
- **Semiancho del IC.** Con K = 15, el semiancho esperado es ×1,11 / ×1,14 / ×1,18. Para que U < 1,10, la
  estimación puntual tiene que salir por debajo de ≈ 0,99 / 0,97 / 0,93. Si V2 es tan bueno como sugiere F4-2 E, se
  queda justo en el límite.
- **Probabilidad de un falso «peor».** Si θ = 0, P(L > 1) ≈ 0,03: es la probabilidad de declarar una pérdida
  significativa por azar.
- **Efecto mínimo detectable** (superioridad, potencia 0,80, sd 0,24): **17 %** con K = 15 y **22 %** con K = 9.
- **Margen alcanzable con potencia 0,80 si θ = 0**: ≈ 20 % con K = 15. Con los datos disponibles, el 10 % solo se
  alcanza con potencia 0,80 si V2 es realmente mejor que V1.
- **K ≥ 20 no habría garantizado potencia.** En el escenario central, con K = 20 y θ = 0, P(NI) ≈ 0,41 (v1, §6).
- **La potencia real será, como mucho, ésta**: la simulación no incluye las penalizaciones por fallo, que añaden
  varianza y sesgo contra V2.

## 7. Justificación del margen del 10 % (sin cambios)

1. **Referencia empírica: el ruido de V1 consigo mismo.** En F4-2 E, al cambiar solo la semilla, el número de celdas
   de una instancia cambia:
   - en un factor mediano de 1,12;
   - en un 1,51 en el percentil 90;
   - solo el 6 % de los pares repite el árbol.

   Es un orden de magnitud, no una cota de irrelevancia demostrada.
2. **Viabilidad.** Con un 5 % harían falta unas 4 veces más familias.
3. **El margen no protege contra daños concentrados**; para eso está C4.
4. **«No inferior» admite hasta un 10 % más de trabajo en promedio.** Debe citarse siempre con el IC.
5. **Celdas frente a tiempo.** En F4-2 E, el tiempo por celda V2/V1 tiene GM 1,02 (percentiles 10-90: 0,97-1,10). C3
   lo controla aparte.

## 8. Limitaciones

- **El estimando es condicional**: instancias con LP activo (≥ 50 % con V1, semilla 1, 60 s). No se extrapola a
  «todo IbexOpt». El umbral del 50 % es arbitrario, heredado de F4-2.
- **Sesgo de selección y regresión a la media.** R contiene instancias que V1 resolvió con la semilla 1, y D
  instancias en que V1 falló. Evaluar con semillas distintas (2-4) mitiga ambos sesgos.
- **Composición** (§2):
  - predominio de HS (7 de 15 familias de R);
  - R es fácil para V1;
  - con hs unidas, la reserva H **no** es disjunta por familias de E: hs tiene instancias en ambas y contacto con
    hs071 de F4-2 E.
- **Fidelidad de la fuente** (PREREG F5-2a, A3.6): la validación garantiza que el `.bch` reproduce el archivo `.nl`,
  **no** que el archivo sea el problema publicado.
  - launch lo demostró, y un modelo alterado pero factible no se detecta.
  - En F5-2, un nombre de COCONUT identifica un archivo con su sha256. La comparación V1/V2 sigue siendo válida,
    porque ambos brazos resuelven el mismo `.bch`.
- **Instancias sin restricciones**: LSmear no usa su LP en las 5 cribadas (LP = 0,00), así que este estudio no dice
  nada de ellas.

## 9. Protocolo y presupuesto (estimado con los tiempos de V1 del cribado)

- **Protocolo**: el de la propuesta, §6.4.
  - `f4_run` congelado (sha `875183…c29f`);
  - identidad previa reproduciendo F4-2 E;
  - cronometradas secuenciales por pares con orden alternado; con registro, aparte.
- **Corridas solo en E.** H queda intacta, con su hash.

| Bloque | Estimación |
|---|---|
| Identidad previa | ≈ 15 min |
| R cronometradas (17 × 3 semillas × 2 brazos) | ≈ 15-30 min (V1 tarda 130 s en total con la semilla 1); cota de 8,5 h si todo llegara a 300 s |
| D cronometradas (17 × 3 × 2 × ≤ 300 s, secuencial) | ≤ 8,5 h |
| Con registro (4 procesos) | ≈ 2-2,5 h |
| **Total** | **≈ 11-12 h**, casi todo D |

## 10. Evidencia acumulada F4-2 E + F5-2 (secundaria)

**Método:**
- efectos fijos sobre medias de familia: las 16 familias de F4-2 E y las de F5-2 E-R;
- **las familias compartidas se funden** en un único valor (la media de las dos medias), para no contarlas dos
  veces:
  - con la regla principal: ex8_5 y dualc (dualc1);
  - con hs unidas, además hs (hs071);
- K acumulado = 29 (principal) o 22 (hs unidas);
- ninguna instancia está en ambos estudios.

**Dependencias que limitan su valor:**
1. **F4-2 E no es independiente de la elección de V2**: influyó en que V2 fuese la dirección elegida. Por eso esta
   evidencia nunca puede ser la principal.
2. Las familias compartidas no son independientes entre estudios. La fusión lo trata, pero solo de forma aproximada.
3. Los dos estudios usan distintas semillas (1-3 frente a 2-4), límites (F4-2 y F5-2) y máquinas. La razón de celdas
   es poco sensible a ello, pero no se ha demostrado que sea insensible.

**Potencia condicional a F4-2 E ya observado** (ρ de medias de familia 0,956):

| θ en F5-2 | Central P(NI), principal | Central P(NI), hs unidas |
|---|---|---|
| −3,4 % | 0,92 | 0,83 |
| 0 | 0,79 | 0,73 |
| +3 % | 0,65 | 0,60 |

Es alta **porque hereda el resultado de F4-2**. Por eso se presenta solo como secundaria y siempre junto con el
análisis principal de F5-2 por separado.

## 11. ¿Ampliar la población? Viabilidad de MINLPLib y otras fuentes (sin descargar nada)

**Qué se sabe**, solo por búsquedas web: el host no responde desde este entorno.
- MINLPLib (minlplib.org): la página de instancias informa **1634 instancias**.
  - Publica cada una en varios formatos, **incluido AMPL `.nl`**, el mismo que lee nuestro lector validado.
  - Ha **incorporado las instancias continuas de GLOBALLib**.
  - Última actualización: 2025-08-07, según la página de descargas.
- **El host `minlplib.org` no es accesible desde este entorno.** Falla la resolución DNS: no está en la lista de hosts
  permitidos. Habría que habilitarlo o hacer una descarga manual autorizada.
- No pude obtener cuántas instancias son **continuas** (sin variables enteras), las únicas que IbexOpt acepta, ni
  cuántas no proceden de GLOBALLib. **Este es el dato decisivo y hoy es desconocido.**

**Estimación de lo que haría falta:**
1. Objetivo:
   - pasar de K = 15 a K ≈ 30 familias en R, que en el escenario central da P(NI) ≈ 0,84 si θ = −3,4 % y ≈ 0,58 si
     θ = 0;
   - eso exige ≈ 23 familias **nuevas** con R antes de la reserva (2/3 pasan a E).
2. Rendimiento observado del cribado:
   - en R entra ≈ 25 % de las candidatas: 15/58 en el pool de F4-2a y 19/77 en COCONUT;
   - ≈ 1,1 instancias por familia.
3. Por tanto, harían falta **≈ 90-100 candidatas continuas, pequeñas o medianas, de familias nuevas**. Es decir: no
   duplicadas de GLOBALLib ni de COCONUT, y que IBEX lea.
4. Es plausible, pero no está verificado.
   - Muchas instancias continuas de MINLPLib son grandes (cientos o miles de variables), y con 60 s caerían en D o
     fuera.
   - Muchas pertenecen a familias numerosas (los topes limitan su aporte).
   - Las procedentes de GLOBALLib son duplicados de U1.

**Coste y riesgos si el equipo lo autoriza:**
- una F5-2a′ con su propio prerregistro, reutilizando todo el proceso (lector, validación V-a/b/c, deduplicación por
  firmas, A3, cribado y selección), con 1-2 días de trabajo y ≈ 1-2 h de cribado;
- **ventaja para la validación**: las instancias de MINLPLib que proceden de GLOBALLib darían un G2 con muchas
  instancias compartidas, mucho más fuerte que las 4 de COCONUT;
- riesgos:
  - la misma limitación de fidelidad de la fuente (A3.6);
  - licencia y condiciones de uso por verificar;
  - el rendimiento podría ser bajo, como en la reserva de F5-1 (4 %).

**Alternativas sin descargar nada:**
- **Las 180 instancias sin restricciones de `benchs/optim/benchs-unconstrainedoptim`: no sirven.** En el cribado, las
  5 instancias sin restricciones tienen LP = 0,00. El código añade la fila del objetivo a la LP
  (`src/bisector/ibex_LSmear.cpp:72`), pero LSmear acaba en SSR.
- Los demás directorios de `benchs/optim` (easy, medium, hard, others, unsolved, blowup) son la fuente de U1 y ya se
  cribaron en F4-2a y F5-1.
- **Reducir la reserva** subiría K hasta ≈ 21, pero sacrifica la protección de la generalización que el equipo
  acordó. No lo recomiendo.
- **Más semillas** apenas ayuda: el ruido dominante es el de familia (§6 de v1).

## 12. Recomendación

**Hechos:**
1. Con la población final, K = 15 (9 con hs unidas). Por la regla acordada, F5-2 es un **estudio de estimación y
   robustez**.
2. P(NI) central: 0,30-0,50 según el efecto verdadero. Superioridad: prácticamente imposible de demostrar.
3. Lo que F5-2 sí puede aportar con K = 15:
   - una **estimación de ρ** en familias mayoritariamente nuevas, con un IC de ≈ ±13 %;
   - **robustez**: fallos nuevos, R_i > 2 y comportamiento en D (C4, C5);
   - la primera evidencia de V2 en una fuente distinta (COCONUT).

   Nada de esto depende de alcanzar la no inferioridad.
4. Ampliar con MINLPLib podría duplicar K, pero su rendimiento es desconocido. Requiere habilitar un host, un
   prerregistro nuevo y otra F5-2a.

**Mi recomendación:**
- **Ejecutar F5-2 con la población actual, como estudio de estimación y robustez**, sin esperar a otra fuente.
  - Coste ≈ 11-12 h.
  - El riesgo es bajo, porque el resultado más probable (INCONCLUSO) está declarado de antemano y no se interpretará
    como fracaso.
  - Una regresión grave de V2 (C4 o C5) sería informativa con cualquier K.
- **En paralelo, si el equipo lo autoriza: un estudio de viabilidad de MINLPLib** limitado a obtener el recuento de
  instancias continuas no duplicadas, sin descargar modelos. El host debe habilitarse.
  - Con ese dato se decide si una F5-3 confirmatoria de no inferioridad, con K ≈ 30, es alcanzable.
  - **Esa F5-3 no reutilizaría H** salvo como reserva propia, y su E no incluiría las familias de F5-2.

  Consecuencia que el equipo debe ver: si F5-2 se ejecuta primero, sus familias **ya no podrían** formar parte de
  una evaluación confirmatoria posterior. Si se prefiere un único estudio confirmatorio grande, la alternativa es
  esperar a ampliar la población antes de ejecutar F5-2. Con la información actual (rendimiento de MINLPLib
  desconocido), no recomiendo esperar.

## 13. Decisiones que necesita el equipo

| # | Decisión | Opciones | Recomendación |
|---|---|---|---|
| 1 | Ejecutar F5-2 ahora | Ahora, como estimación y robustez / esperar a ampliar la población | Ahora |
| 2 | Reglas revisadas de §3.2-§3.4 (etiquetado, censura doble sin reclasificación) y §4.2 (alarma X) | Aceptar / modificar | Aceptar antes de cualquier corrida de V2 |
| 3 | Sensibilidades nuevas S7-S9 | Aceptar / quitar | Aceptar |
| 4 | Estudio de viabilidad de MINLPLib (habilitar el host, solo recuentos) | Sí / no | Sí, sin descargar modelos hasta una autorización posterior |

## 14. Archivos

| Archivo | Contenido |
|---|---|
| `F5-2_DISENO.md` | Este documento |
| `F5-2_PROPUESTA.md` | Propuesta anterior; registro del razonamiento |
| `f52_power.py` → `results/f52_design/power.txt`, `power_mc.csv` | Componentes de varianza, ruido de V1 y potencia por K (v1) |
| `f52_power_final.py` → `results/f52_design/power_final.txt`, `power_final_mc.csv` | Potencia con la composición final, MDE y acumulado condicional |
| `f52_pool_count.py` → `results/f52_design/pool_count.txt`, `pool_reserve_v1info.csv` | Pool de U1 |
| `f52a/` y `results/f52a/` | F5-2a, A3, cribado y población (`f52a/INFORME_F5-2a.md`) |

## 15. Cambios respecto de la versión 1 (2026-12-19, `321c354d0`)

- §0, §2, §6, §9, §10 y §12: actualizados con la población final y la potencia recalculada. Los escenarios no
  cambian.
- §1.1, nuevo: distinción entre pérdida significativa y pérdida mayor que el margen.
- §3.1-§3.2: distinción explícita entre valores observados, cotas observadas y penalizaciones asignadas. El piso de
  2 se declara convención, no cota demostrada.
- §3.4: **se elimina la reclasificación** de R a D cuando ambos agotan el tiempo. Esas semillas van a la regla ordinal
  y a C5, con S7 como sensibilidad.
- §4.1, nuevo: tiempo observado frente a PAR2, con su asimetría y S8.
- §4.2: la alarma X se amplía a cualquier par de corridas, y se define su efecto sobre el veredicto. Antes decía solo
  «se trata como error».
- §11, nuevo: viabilidad de MINLPLib y de las fuentes internas.
- §4: la matriz de veredictos conserva sus filas y fronteras. Solo se añadió la lectura. C5 se amplía a las semillas de
  R con censura doble, que antes iban a D.
- Sin cambios: margen, IC t sobre familias, criterios C1-C4 y sus umbrales, regla ordinal, sensibilidades S1-S6,
  reserva y escenarios de potencia.
