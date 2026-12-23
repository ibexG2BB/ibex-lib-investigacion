# F5-2: V2 frente a V1. Informe final (estudio de estimación y robustez)

**Fecha**: 2026-12-23. **Rama**: `exp/lsmear-f5`. **Registro**: `f52/F5-2_REGISTRO.md`, con hashes en
`f52/registro_hashes_f52.txt`, intactos durante todo el estudio.

**Salida del análisis**: `results/f52/analysis/`. Es una sola ejecución de `f52_analyze.py` sobre los datos completos.
Todas las cifras de §1 a §9 salen de ahí, salvo las marcadas como **[descriptivo, no registrado]**.

**Convención**: ρ < 1 favorece a V2.
- V1 = LSmear por defecto, w·mag(N − r).
- V2 = w·mag(N), opción `--v2`.
- Ninguno de los dos se modificó.

---

## 0. Resumen

1. **Conjunto principal (F52_E, K = 14 familias de R).**
   - Celdas: **ρ = 0,862 (−13,8 %), IC 95 % [0,709; 1,048]**.
   - Tiempo PAR2: **ρ = 0,905 (−9,5 %), IC [0,785; 1,045]**.
   - C1, C3, C4 y C5 se cumplen; C2 no, porque el IC incluye el 1.
   - Lectura registrada de la matriz: **NO INFERIOR, sin diferencia significativa**.
   - **Con K = 14 esto no es una demostración confirmatoria de no inferioridad ni de superioridad** (registro §6.8).
2. **Conjunto ampliado (F52_E + F53_E, K = 18; secundario).**
   - Celdas: ρ = 0,843 [0,704; 1,009]. Tiempo: ρ = 0,879 [0,760; 1,018].
   - Misma lectura que el principal. El extremo superior queda a menos de un 1 % del 1.
3. **Robustez en R.**
   - 0 fallos nuevos y 0 penalizaciones: todos los valores de R son observados.
   - Ninguna instancia con R_i > 1,5. La peor es hs114, con 1,077.
   - **No hay ninguna familia de R con R_fam > 1,05**, en ninguno de los dos conjuntos.
4. **Efecto concentrado, no generalizado.**
   - La mediana de las familias es 0,995. 9 de las 14 están en ±5 % y 5 árboles son idénticos.
   - La ganancia media viene de 5 familias: himmel 0,288, hs119 0,684, dualc 0,761, hs109 0,892 y avgas 0,909.
   - Sin las familias con contacto previo con V2 (S5), ρ = 0,950 [0,878; 1,029].
5. **Instancias difíciles (D).**
   - Principal: 8 victorias, 1 derrota (hs108) y 8 empates; V2 resuelve 15 semillas y V1, 14. C5 se cumple.
   - En el ampliado se añade una **derrota clara: pricing050**. V2 no encuentra ningún punto factible en 300 s en
     ninguna semilla; V1 lo encuentra en las tres.
   - **hs108 activa la alarma F**: su cuota de SSR pasa de 0,04 a 0,18. Coincide con el modo de fallo de escala ya
     conocido de V2.
6. **El mecanismo esperado se confirma.**
   - H-m1: ρ_s = −0,827 (n = 17, p < 0,001). V2 gana donde V1 discrepaba más en la misma caja.
   - H-m2 no es informativa: solo una instancia tiene R_i > 1,05.
7. **Integridad.**
   - 0 alarmas X y 0 CRASH.
   - Repeticiones deterministas, y el control de celdas cronometradas frente a celdas con registro es de 153/153.
   - Hubo una interrupción del entorno (un reinicio de la máquina) en la fase con registro. Se reanudó según el
     registro (§4.4) y no afectó a las fases cronometradas.

**Lectura en una frase**: en instancias nuevas, V2 mantiene o reduce el número de celdas sin regresiones en R. La
estimación central favorece a V2 (−14 %). Pero el IC no excluye el 1, el efecto depende de pocas familias, en parte
con contacto previo, y hay dos señales de riesgo en D: hs108 y pricing050. Es **evidencia de estimación y robustez
favorable, no una demostración**.

---

## 1. Qué se hizo

| Fase | Inicio y fin (UTC) | Corridas | Notas |
|---|---|---|---|
| identity (I1-I4) | 22-12 18:25 – 18:32 | I1: 144; I2: 40 | I1 144/144 idénticas; I2 R 22/22, D 17/18 (hs117): **excepción autorizada**, `IDENTIDAD_F5-2.md` §5 |
| timed-R | 22-12 18:56 – 19:09 | 66 pares, 420 líneas | Secuencial; 12 instancias cortas repetidas hasta 5 veces (mediana del tiempo) |
| timed-D | 22-12 19:09 – 23-12 03:07 | 54 pares, 108 líneas | Secuencial; 300 s |
| logged | 23-12 03:07 – 05:16 | 240 (120 V1 + 120 V2) | 4 procesos; `--log` y `--dual-log`; **reinicio de la máquina a las ≈ 03:15, reanudado a las 03:19** |

- **Binario**: `f4_run` congelado, sha256 `875183823986…94c29f`. Se comprobó antes de cada fase y después del reinicio.
- **Semillas** 2, 3 y 4; límite de 300 s.
- **Orden**: alternado y equilibrado (R 33/33, D 27/27) e instancias en el orden fijado por sha256 en el plan.
- **Instancias**: 40 de E. Ninguna de las reservas F52_H ni F53_H se ejecutó (I4).

---

## 2. Resultado principal: celdas (V2/V1)

| Conjunto | K | ρ | IC 95 % | C1 (U < 1,10) | C2 (U < 1,00) | Lectura registrada |
|---|---|---|---|---|---|---|
| **Principal (F52_E)** | 14 | **0,862** (−13,8 %) | [0,709; 1,048] | sí | no | NO INFERIOR, sin diferencia significativa |
| Ampliado (F52_E + F53_E) | 18 | 0,843 (−15,7 %) | [0,704; 1,009] | sí | no | NO INFERIOR, sin diferencia significativa |

- **Tipo de valor**: los 51 valores de R del principal y los 66 del ampliado son **observados**.
  - No hubo ninguna penalización (piso log 2) ni censura doble.
  - Por eso S1, S2 y S7 dan exactamente lo mismo que el análisis principal.
- **Aviso obligatorio** (registro §6.8): con K = 14 (ampliado: 18), por debajo de 20, la lectura de la matriz describe
  dónde cae el IC. **No es una demostración** de no inferioridad ni de superioridad.
  - El IC del principal **sí excluye pérdidas mayores del 10 %**: U = 1,048.
  - Pero **no excluye un efecto nulo**, ni una pérdida pequeña de hasta un 4,8 %.

---

## 3. Tiempo de CPU

| Conjunto | C3: PAR2, ρ (IC 95 %) | S8: cotas observadas | Pares resueltos por ambos: GM de la razón | Tiempo por celda V1 / V2 |
|---|---|---|---|---|
| Principal | **0,905** [0,785; 1,045], se cumple | 0,905 [0,785; 1,045] | 0,887 (65 pares) | 1,909 / 2,045 ms (+7 %) |
| Ampliado | 0,879 [0,760; 1,018], se cumple | 0,879 [0,760; 1,018] | 0,847 (80 pares) | 1,739 / 1,851 ms (+6 %) |

- **GM desplazada (1 s, PAR2), V1 / V2, en el principal**:
  - R: 2,57 / 2,34 s;
  - D: 378,9 / 346,7 s.
- **Corridas no resueltas**: V1 37 / V2 36 en el principal, 40 / 39 en el ampliado. PAR2 es prácticamente simétrico.
- **Lectura**:
  - El ahorro de tiempo (≈ −10 %) es menor que el de celdas (≈ −14 %), porque cada celda de V2 cuesta un 6-7 % más
    en promedio.
  - Ya se vio en F3: +5 %. Puede deberse a que V2 explora cajas distintas, más caras de contraer, y no al cálculo del
    puntaje. Aquí no se distingue.
  - El IC del tiempo incluye el 1.

---

## 4. Resueltas, fallos nuevos, soluciones nuevas y regresiones

| | Principal | Ampliado |
|---|---|---|
| Semillas de R resueltas V1 / V2 | 51 / 51 | 66 / 66 |
| Semillas de D resueltas V1 / V2 | 14 / 15 | 14 / 15 |
| Fallos nuevos (V1 resuelve y V2 no) | **0** | **0** |
| Soluciones nuevas (V2 resuelve y V1 no) | 1 (prodpl1, s4) | 1 |
| R_i > 2 | ninguna | ninguna |
| R_i > 1,5 | ninguna | ninguna |
| Mayor R_i | hs114: 1,077 | hs114: 1,077 |
| Penalizaciones y censuras dobles | 0 y 0 | 0 y 0 |

**C4 se cumple en los dos conjuntos.** Las R_i de cada instancia están en §6 y en `per_instance.csv`, con las
variantes S1 y S2.

---

## 5. Instancias difíciles (D y R con censura doble): regla ordinal y C5

No hubo censura doble en R, así que C5 se evalúa solo sobre D.

| Instancia | Familia | Resultado | s2 | s3 | s4 |
|---|---|---|---|---|---|
| batch | batch | empate | r = 0,962 | r = 1,020 | r = 0,992 |
| chakra | chakra | **victoria** | LB mayor | LB menor | LB mayor |
| dualc8 | dualc | **victoria** | r = 0,690 | r = 0,704 | r = 0,717 |
| ex5_2_5 | ex5_2 | **victoria** | brecha 2,894 < 2,971 | empate | brecha 2,47 < 2,807 |
| ex6_2_5 | ex6_2 | empate | empate | empate | empate |
| ex6_2_7 | ex6_2 | **victoria** | brecha 80,2 < 81,16 | empate | brecha 79,22 < 80,4 |
| ex8_4_6 | ex8_4 | empate | empate | empate | empate |
| ex8_4_8 | ex8_4 | empate | empate | empate | empate |
| fccu | fccu | **victoria** | brecha menor | brecha menor | brecha mayor |
| hs101 | hs101 | empate | empate | empate | brecha menor |
| hs102 | hs101 | empate | empate | empate | brecha mayor |
| **hs108** | hs108 | **derrota** | r = 1,288 | r = 0,976 | r = 1,352 |
| hs112 | hs112 | **victoria** | brecha menor | brecha menor | empate |
| **hs117** | hs117 | **victoria** | r = 0,858 | r = 0,834 | r = 0,865 |
| portfl1 | portfl1 | empate | empate | brecha menor | empate |
| prodpl1 | prodpl | **victoria** | r = 0,343 | r = 0,339 | solo resuelve V2 |
| qp1 | qp | empate | empate | empate | brecha mayor |
| *pricing050 (solo en el ampliado)* | pricing | **derrota** | solo V1 factible | solo V1 factible | solo V1 factible |

En la tabla, r es la razón de celdas cuando los dos brazos resuelven; «brecha» y «LB» se refieren a V2 frente a V1.

- **C5, principal**:
  - semillas de D resueltas: V2 15 ≥ V1 14;
  - instancias: 8 victorias, 1 derrota y 8 empates. **Se cumple**;
  - signos por familia: 8 a favor y 1 en contra, p exacta = 0,039 (descriptiva).
- **C5, ampliado**: 8 victorias, 2 derrotas y 8 empates. **Se cumple**. Signos por familia: 8 a 2, p = 0,109.
- **Dos derrotas que hay que mirar**:
  - **hs108**: los dos brazos resuelven y V2 necesita un 29 % y un 35 % más de celdas en dos semillas.
    - Activa la **alarma F**: la cuota de bisecciones SSR sube de 0,04 a 0,18.
    - Es el **modo de fallo de escala** que la propuesta describe como propiedad de V2 (PROPUESTA §2, punto 1; bearing,
      launch). Las x quedan por debajo del filtro absoluto de 1e-10 y la regla manda a SSR.
    - Que aparezca en una instancia nueva confirma que el riesgo no desapareció al excluir bearing.
  - **pricing050** (MINLPLib, solo en el ampliado):
    - V1 encuentra el punto factible 3034,2 en las tres semillas; V2 no encuentra ninguno en 300 s.
    - La LB de V2 también es peor: 81-85, frente a 140,5-140,9 de V1.
    - No es un fallo nuevo según C4, porque ninguno de los dos termina. Pero es la **regresión ordinal más clara** del
      estudio.
    - No se ha investigado la causa. Hacerlo requeriría un análisis de los registros que no está en el registro.

---

## 6. Por familia y por fuente

### 6.1 Familias de R (regla principal)

| Familia | Fuente | Instancias (R_i) | R_fam |
|---|---|---|---|
| himmel | U2 | himmelbk (0,288) | **0,288** |
| hs119 | U2 | hs119 (0,684) | 0,684 |
| dualc | U2 | dualc2 (0,681), dualc5 (0,851) | 0,761 |
| hs109 | U2 | hs109 (0,892) | 0,892 |
| avgas | U2 | avgasa (0,977), avgasb (0,846) | 0,909 |
| pentagon | U2 | pentagon (0,974) | 0,974 |
| hs28 | U2 | genhs28 (0,991) | 0,991 |
| ex8_5 | U1 | ex8_5_6 (1,000) | 1,000 |
| hs056 | U2 | hs056 (1,000) | 1,000 |
| hs116 | U2 | hs116 (1,000) | 1,000 |
| odfits | U2 | odfits (1,000) | 1,000 |
| hs113 | U2 | hs113 (1,010) | 1,010 |
| srcpm | U1 | srcpm (1,015) | 1,015 |
| hs114 | U1/U2 | hs114 (1,077), process (1,000) | 1,038 |
| *wastewater (ampliado)* | U3 | wastewater02m1 (0,294), wastewater04m1 (0,487) | *0,378* |
| *st_e16 (ampliado)* | U3 | st_e16 (0,976) | *0,976* |
| *ann (ampliado)* | U3 | ann_fermentation_exp (1,000) | *1,000* |
| *mathopt (ampliado)* | U3 | mathopt3 (1,004) | *1,004* |

**Distribución [descriptivo, no registrado]**:

| Conjunto | R_fam < 0,95 | Entre 0,95 y 1,05 | > 1,05 | Mediana de las familias |
|---|---|---|---|---|
| Principal | 5 | 9 | 0 | 0,995 |
| Ampliado | 6 | 12 | 0 | 0,995 |

- **Árboles idénticos en las tres semillas**:
  - principal, 5 de 17 instancias: ex8_5_6, hs056, hs116, odfits y process;
  - ampliado, además ann_fermentation_exp.
- Son instancias en que V1 y V2 no discrepan nunca en la misma caja (desacuerdo 0). Es lo esperado: V2 solo cambia
  algo donde hay presión de cota en columna (PROPUESTA §2, punto 5).

### 6.2 Por fuente (S6)

| Fuente | Principal: ρ, IC, K | Ampliado |
|---|---|---|
| U1 (GLOBALLib, `benchs/optim`) | 1,005 [0,984; 1,026], K = 3 | igual |
| U2 (COCONUT, F5-2a) | 0,842 [0,669; 1,061], K = 12 | igual |
| U3 (MINLPLib, F5-3a) | — | 0,780 [0,362; 1,682], K = 4 |

- La familia hs114 tiene una instancia en U1 (process) y otra en U2 (hs114), así que cuenta en las dos fuentes.
- **U1 es neutro**; la ganancia viene de U2 y, en el ampliado, de U3, sobre todo de wastewater.
- U3 tiene K = 4 y un IC muy ancho. Por sí solo no permite ninguna conclusión.

---

## 7. Sensibilidades S1-S11

| # | Principal: ρ [IC], K → fila | Ampliado: ρ [IC], K → fila |
|---|---|---|
| S1 solo resueltas por ambos | 0,862 [0,709; 1,048], 14 → NI | 0,843 [0,704; 1,009], 18 → NI |
| S2 sin piso log 2 | igual que el principal → NI | igual → NI |
| S3 unidad instancia (bootstrap por familias) | 0,868 [0,730; 0,980], 14 → *SUPERIOR* | 0,820 [0,674; 0,965], 18 → *SUPERIOR* |
| S4 hs unidas | 0,811 [0,566; 1,161], 8 → INCONCLUSO | 0,800 [0,611; 1,049], 12 → NI |
| S5 sin contacto previo (ex8_5, himmel, dualc) | **0,950 [0,878; 1,029]**, 11 → NI | 0,901 [0,780; 1,042], 15 → NI |
| S6 por fuente | ver §6.2 | ver §6.2 |
| S7 censura doble = empate | igual que el principal → NI | igual → NI |
| S8 tiempo con cotas observadas | 0,905 [0,785; 1,045] | 0,879 [0,760; 1,018] |
| S9 sin alarma X | igual (no hubo ninguna) → NI | igual → NI |
| S10 sin fusionar process y hs114 | 0,873 [0,727; 1,047], 15 → NI | 0,852 [0,718; 1,011], 19 → NI |
| S11 primer token | 0,811 [0,566; 1,161], 8 → INCONCLUSO | 0,800 [0,611; 1,049], 12 → NI |
| C6 (descriptivo): ρ ≤ 1 por familia, por instancia y en S5 | 0,862 / 0,868 / 0,950: **sí, en las tres** | 0,843 / 0,820 / 0,901: sí |

En la tabla, NI = NO INFERIOR, sin diferencia significativa.

**Coherencia**:
- Todas las estimaciones puntuales son < 1. Ninguna sensibilidad da INFERIOR ni «NO SE ACEPTA».
- Las lecturas cambian solo en dos direcciones:
  - **S3** (unidad instancia) da SUPERIOR, porque pondera por instancia y el bootstrap por familias tiene colas más
    estrechas que la t con 13 gl. **No es el análisis principal y no decide**;
  - **S4 y S11** (K = 8) dan INCONCLUSO, por pérdida de grados de libertad.
- **S5 es la sensibilidad más importante para la generalización**: sin himmel, dualc ni ex8_5, el efecto se reduce a
  −5 % y el IC se estrecha alrededor del 1.

---

## 8. Evidencia acumulada F4-2 E + F5-2 (secundaria; nunca decide)

| Combinación | ρ [IC 95 %] | K | F4-2 sola |
|---|---|---|---|
| Regla principal, F5-2 principal | 0,911 [0,808; 1,026] | 27 | 0,956 (16 familias) |
| Regla principal, F5-2 ampliado | 0,893 [0,793; 1,005] | 31 | 0,956 |
| Regla S4, F5-2 principal | 0,901 [0,768; 1,058] | 20 | 0,953 (15) |
| Regla S4, F5-2 ampliado | 0,880 [0,756; 1,025] | 24 | 0,953 |

- Familias compartidas y fundidas en la media de sus dos medias: dualc, ex8_5 y hs114 (con alkyl), o hs en S4.
- **Hereda el sesgo de F4-2**, que influyó en la elección de V2. Por eso no decide.
- Indica que, al añadir F5-2, la estimación combinada se mueve hacia una ganancia del 9-12 %, sin que ningún IC excluya
  el 1.

---

## 9. Mecanismo (secundario; corridas con registro)

**H-m1**: Spearman entre el desacuerdo de V1 en la misma caja (fracción de decisiones con v1_win ≠ v2_win) y log R_i.
- Principal: **ρ_s = −0,827** (n = 17, p bilateral por permutación < 0,001).
- Ampliado: −0,779 (n = 22).
- Confirma, en instancias nuevas, lo que F5-0 encontró de forma exploratoria (−0,45).
- **[descriptivo, no registrado]** Para comprobar que la correlación no la generan solo los 5 árboles idénticos
  (desacuerdo 0 y R = 1), se repitió sin ellos: ρ_s = −0,937 (n = 12, p ≈ 0,0001). La relación se mantiene.

**H-m2**: cuota «sin ganador → SSR» de V2 en las instancias con R_i > 1,05 frente al resto.
- 0,012 (n = 1, hs114) frente a 0,001 (n = 16); AUC 0,938, p = 0,122.
- **No es informativa**: hay una sola instancia con R_i > 1,05.

**Alarma F**: hs108. La cuota de SSR pasa de 0,04 a 0,18, y es una derrota en D (§5).

**Alarma L**: x estructuralmente lineales con puntaje de V2 > 1e-10.
- Aparece en hs117 (50, 91 y 108 filas de unas 8200) y en prodpl1 (34, 24 y 37 de 22 800-27 200).
- Es la limitación conocida 3 de la propuesta: el puntaje de una x lineal es el residuo de estacionariedad de SoPlex.
- En las dos instancias V2 **gana**, así que aquí no hay indicio de daño.
- Es descriptiva y no cambia el veredicto (registro §6.10).

---

## 10. hs117, por separado (`IDENTIDAD_F5-2.md` §5, condición 3)

**Contexto**:
- hs117 se clasificó en D en el cribado: V1, semilla 1, 60 s, TIME_OUT con 16 196 celdas.
- En la identidad I2 terminó con SUCCESS (17 274 celdas, 56,8 s). Se diagnosticó como un efecto de velocidad en el
  borde de 60 s: árbol determinista y cotas idénticas.
- El equipo autorizó la **opción A**: excepción documentada, hs117 sigue en D, sin cambiar la composición.
- El resultado original de I2 («IDENTIDAD: FALLA») se conserva en `results/f52/identity_report.txt`.

**Comportamiento en F5-2** (corridas cronometradas secuenciales, 300 s):

| Semilla | V1: estado, celdas, tiempo | V2: estado, celdas, tiempo | r = c₂/c₁ | Ordinal |
|---|---|---|---|---|
| 2 | SUCCESS, 17 090, 41,4 s | SUCCESS, 14 658, 36,8 s | 0,858 | victoria |
| 3 | SUCCESS, 17 658, 42,9 s | SUCCESS, 14 718, 38,7 s | 0,834 | victoria |
| 4 | SUCCESS, 16 800, 40,4 s | SUCCESS, 14 524, 35,7 s | 0,865 | victoria |

- Con 300 s, los dos brazos resuelven hs117 en las tres semillas, en unos 40 s.
- Como instancia de D, la regla ordinal da **victoria de V2** (r < 0,95 en las tres).
- Las cotas finales son coherentes entre brazos y semillas: uplo ≈ 32,318 y loup ≈ 32,350.
- hs117 también tiene la alarma L (§9), sin efecto aparente.

**Qué pesa hs117 en las conclusiones**:
- **En lo registrado**: es una de las 8 victorias de D en C5.
  - Sin ella, C5 seguiría cumpliéndose: 7 victorias y 1 derrota.
  - Los signos por familia pasarían de 8-1 (p = 0,039) a 7-1 (p = 0,070).
  - No entra en ρ.
- **[descriptivo, no registrado] Si se hubiera tratado como R**, con R_i = 0,852:

| Conjunto | Registrado | Con hs117 como familia de R |
|---|---|---|
| Principal | 0,862 [0,709; 1,048], K = 14 | 0,861 [0,719; 1,031], K = 15 |
| Ampliado | 0,843 [0,704; 1,009], K = 18 | 0,843 [0,712; **0,999**], K = 19 |

  - En el principal no cambia nada.
  - **En el ampliado, el extremo superior bajaría justo por debajo de 1,00**. La lectura pasaría a SUPERIOR por una
    milésima.
  - Ilustra lo frágil que es el umbral y justifica que la clasificación se fijara antes de ver V2.
  - **No es un análisis válido**: hs117 es D por registro, y la lectura registrada sigue siendo NO INFERIOR.

---

## 11. Integridad y protocolo

| Comprobación | Resultado |
|---|---|
| Identidad I1 (F4-2 E, V1/V2, semillas 1-3) | 144/144 idénticas |
| Identidad I2 (cribado, V1, s1, 60 s) | R 22/22; D 17/18, con la excepción hs117 autorizada (§10) |
| I3 indicadores e I4 reservas | pasan |
| Corridas cronometradas que faltan | 0 |
| Repeticiones (instancias cortas) con estado, celdas o cotas distintos | 0 |
| Celdas cronometradas = celdas con registro (ambas SUCCESS) | 153/153 |
| Formato e indicadores (v2, v2n, límite) | 0 problemas |
| load1 antes de cada corrida cronometrada | mediana 1,00, máximo 1,09; 0 por encima de 1,10 |
| CRASH y reintentos | 0 y 0 |
| Alarmas X (INFEASIBLE frente a factible; intervalos disjuntos) | **0** |
| Alertas de `f52_watch.py` durante las fases | 0 |
| Interrupciones del entorno | **1**: reinicio de la máquina en la fase con registro (≈ 03:15 UTC) |
| Líneas descartadas en reanudaciones | 0 (no hubo ningún `.discarded`) |

**Sobre la interrupción**:
- Ocurrió con 8 de las 240 corridas con registro completas y 4 en curso.
- Se siguió el registro §4.4: la misma orden, con `f52_resume.py logged`.
  - Las 4 corridas interrumpidas se repitieron enteras, con la misma semilla.
  - Sus registros incompletos se sobrescribieron.
- Las fases cronometradas ya habían terminado, así que **ninguna medición de tiempo se vio afectada**.
- Las corridas con registro no se cronometran y son deterministas en celdas. El control de 153/153 lo confirma después
  de la reanudación.
- Queda anotado en `results/f52/runs_log.txt`.

---

## 12. Interpretación crítica

### 12.1 Lo que el estudio sí muestra (estimación y robustez)

1. **La estimación central favorece a V2**:
   - principal −13,8 % en celdas y −9,5 % en tiempo;
   - todas las sensibilidades con ρ̂ < 1;
   - el acumulado con F4-2, −9 %.

   El signo es coherente en los dos conjuntos, en las tres fuentes agregadas y en la evidencia acumulada.
2. **Robustez en R**: ningún fallo nuevo, ninguna R_i > 1,5 y ninguna familia > 1,05.
   - Frente a F4-2 E, donde ship-1 llegó a 1,441 con V2, aquí la cola mala de R está vacía.
   - Es el resultado más claro del estudio: **en instancias nuevas, V2 no empeoró ninguna instancia de R de forma
     apreciable**.
3. **El mecanismo predicho se observa**: V2 gana donde V1 discrepaba en la misma caja (H-m1, fuerte), y no cambia
   nada donde no hay desacuerdo (5 árboles idénticos).
   - Es coherente con F5-1: la elección de V1 en las cajas de desacuerdo era peor.
   - Da una explicación del efecto que no depende de instancias concretas.

### 12.2 Lo que el estudio no muestra

1. **No demuestra no inferioridad ni superioridad.** K = 14 está por debajo de 20, y el IC [0,709; 1,048] incluye el 1
   y pérdidas de hasta un 4,8 %.
   - La «lectura NO INFERIOR» cumple el umbral registrado de 1,10, pero el registro mismo prohíbe presentarla como
     demostración.
   - S3 da SUPERIOR, pero no es el análisis principal; citarla como resultado sería escoger la sensibilidad favorable.
2. **El efecto no es generalizado: es concentrado.**
   - La mediana de las familias es 0,995. 9 de 14 están en ±5 % y 5 árboles son idénticos.
   - La media la mueven 5 familias, con himmel (0,288) muy por delante.
   - Lo que mejor describe los datos es: **en la mayoría de las instancias, V2 ≈ V1; en una minoría con mucho
     desacuerdo, V2 ahorra mucho; en R, nunca pierde mucho**. No es «V2 es un 14 % mejor en general».
3. **Parte del efecto viene de familias con contacto previo con V2.**
   - Sin himmel, dualc ni ex8_5 (S5), queda −5 % [−12 %; +3 %].
   - Es la estimación menos expuesta a sesgo de selección, y es modesta.
4. **D tiene señales de riesgo reales**:
   - **hs108** reproduce el modo de fallo de escala de V2, con una subida de SSR y +29-35 % de celdas;
   - **pricing050** es una regresión ordinal fuerte: V2 no encuentra ningún punto factible en 300 s.

   C5 se cumple por recuento (8 frente a 1 o 2), pero **C5 no mide la magnitud de una derrota**. Una derrota como
   pricing050 en un uso real puede pesar más que varias victorias por brechas un 1-3 % menores.
5. **El umbral está en el borde.**
   - En el ampliado, U = 1,009.
   - El ejercicio descriptivo con hs117 en R lo bajaría a 0,999.
   - Una lectura «SUPERIOR» dependería de la clasificación de una sola instancia. Por eso es importante que la
     clasificación se fijara antes de ver V2, y que se mantenga.
6. **El tiempo mejora menos que las celdas**: +6-7 % por celda. El IC del tiempo incluye el 1 en los dos conjuntos.
7. **La validez externa es limitada**:
   - instancias con LP activo (estimando condicional);
   - R fácil para V1: mediana de tiempo de V1 en R ≈ 1,4 s;
   - predominio de HS: 7 de 14 familias;
   - U1 neutro;
   - U3 con K = 4.

### 12.3 Valoración

Con lo registrado, F5-2 aporta **evidencia de estimación y robustez favorable a V2**:
- reduce celdas en una minoría de instancias, con un mecanismo identificado;
- no produce regresiones en R.

**No permite afirmar que V2 sea superior ni demostrar su no inferioridad.** Las señales de D (hs108, pricing050)
muestran que el modo de fallo de escala de V2 sigue presente y debe tenerse en cuenta antes de proponer V2 como
sustituto general de LSmear.

Para la revisión conjunta, sin ejecutar nada, quedan tres cuestiones:
1. ¿Basta este nivel de evidencia para la práctica, o hace falta un estudio confirmatorio con K ≥ 20?
   - Las reservas F52_H y F53_H no se han tocado.
   - Su independencia de E es completa solo con la regla principal (registro §2.3).
2. ¿Se investiga pricing050 con los registros que ya existen, como un análisis descriptivo declarado?
3. ¿Justifica hs108 trabajar en el modo de fallo de escala? Sería una variante nueva, que solo se haría con un nuevo
   registro y con su autorización.

---

## 13. Respaldo y archivos

**Paquete**: `export/descarga_F5-2/F5-2_respaldo_fbb369ce0.tar`, en 18 partes de 95 MiB (≈ 1,6 GiB en total), fuera
de git. Contiene:
- `f52_data_fbb369ce0.tar`: `data/f52/`, con los registros de las 240 corridas con registro (gzip por archivo, 1440
  archivos) y la copia del binario congelado;
- `f52_results_fbb369ce0.tar.xz`: `results/f52/`, con las líneas RESULT, los registros de los drivers y el análisis;
- `MANIFEST_F5-2.txt`: sha256 y tamaño de cada archivo.

**Prueba de restauración**: se unieron las partes, se comprobaron los sha256, se extrajo todo y se comparó cada
archivo con MANIFEST y con el original. **1527 archivos; 0 diferencias; RESTAURACIÓN: CORRECTA.**

**Copias en git**: `results/f52/respaldo/` (SHA256SUMS, PRUEBA_RESTAURACION.txt y MANIFEST_F5-2.txt), para
verificar el paquete desde la rama. Instrucciones en `f52/LEEME_RESTAURAR_F5-2.txt`; script en `f52/backup_f52.sh`.

**Datos crudos en git** (`results/f52/`):
- `timed_R.tsv`, `timed_D.tsv`, `logged_v1.tsv`, `logged_v2.tsv`;
- los archivos de identidad, `runs_log.txt` y `driver_*.log`;
- `analysis/`.

---

## 14. Desviaciones y precisiones respecto del registro

1. **Excepción I2 (hs117)**: autorizada por el equipo antes de las mediciones principales (`IDENTIDAD_F5-2.md` §5).
   Sin cambios en la composición, los criterios ni el análisis.
2. **Una reanudación** por reinicio de la máquina, según §4.4 (§11).
3. **Respaldo**:
   - El registro §9 decía «partes xz».
   - `results/f52/` va en xz, pero `data/f52/` se empaqueta en un tar sin recomprimir, porque sus registros ya están
     comprimidos con gzip por corrida (§4.3). El paquete está igualmente dividido en partes con SHA-256.
4. **Cálculos descriptivos no registrados**, marcados en el texto. No cambian ningún criterio ni ninguna lectura:
   - la distribución de las familias y los árboles idénticos (§6.1);
   - H-m1 sin los árboles idénticos (§9);
   - hs117 como R (§10).
5. **El análisis registrado se ejecutó una sola vez**, sin cambios en `f52_analyze.py`.
