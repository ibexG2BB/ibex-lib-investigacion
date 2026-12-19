# F5-1 — Informe final: sondas en la misma caja (V1 frente a V2)

- **Fecha**: 2026-12-19. Rama `exp/lsmear-f5`. Sondas ejecutadas sobre `1f08a93` (decisiones del paso 2).
- **Documentos que rigen**: `PREREG_F5-1.md` (prevalece), `DISENO_F5-1.md`, `ENMIENDA_F5-1-A.md`,
  `F5-1_DECISIONES_PASO2.md`.
- **Resultados resumidos**: `results/f51_main/`. Las tablas completas que genera el analizador están en
  `results/f51_main/tables.md`.
- **Datos crudos**: `data/f51_main/` y su respaldo `export/f51_main_data_1f08a9362.tar`. Ninguno de los dos está en git.
- **Alcance**: F5-1 es un **diagnóstico**. No mide tiempos ni el rendimiento global de IBEX. Solo estudia las cajas en
  que V1 y V2 eligen variables distintas.

---

## 0. Resumen

| | Resultado (estrato X, 18 instancias, 1329 cajas) |
|---|---|
| **P-A** (beneficio inmediato, d) | θ = **−0,114**, IC95 [−0,186, −0,041]. **DESFAVORABLE**, con \|θ\| ≥ SESOI; R1-R5 se cumplen |
| **P-B** (tras 16 bisecciones, d_16) | θ = **+0,002**, IC90 [−0,004, +0,008] ⊂ ±0,03. **EQUIVALENTE** |
| **Veredicto global** (tabla del prereg §8) | **EQUIVALENTE ("desventaja inmediata que no persiste")** |
| Control A/A | No se activa la salvaguarda. Hay una advertencia: en el nivel 2, p_flip = 0,010 (§3.4) |
| Atribución (solo descriptiva, porque el veredicto no es FAV ni DESF) | M1 se cumple (+0,43). M2 es nulo en d_16 (β1 = +0,001) y casi negativo en d (β1 = −0,028, IC95 [−0,058, +0,001]) |

**En una frase.** En las cajas X, elegir la variable que favorece la presión de cota (e1, la de V1) en lugar de la de V2
(e2) empeora de forma robusta la mejora inmediata de la cota inferior del subárbol, en un 11 % de la brecha. Esa
desventaja desaparece en pocas bisecciones: a las 16 bisecciones, las dos elecciones son equivalentes dentro de ±0,03.

**Lo que esto no dice:**
- no dice que V2 sea mejor que V1 en el rendimiento global de IBEX;
- no dice nada de las cajas en que V1 y V2 coinciden;
- no dice nada del canal de la UB (la UB está congelada y no corre el buscador de UB);
- "equivalente" significa que |θ| < 0,03 con un IC90 dentro de ese margen, en esta métrica, en este horizonte y para la
  instancia promedio. **No significa que las dos decisiones sean idénticas.**

---

## 1. Qué se ejecutó y cómo se cumplió el protocolo

**Antes de las sondas** (detalle en `F5-1_DECISIONES_PASO2.md` §4):
- Se verificaron todos los hashes, y todos coinciden con los congelados: prerregistro, diseño, plan (13/13), runner
  `f51_run.cpp` (311997c0…), binario (5b2a141b…, el del piloto definitivo), `libibex.a` (b4f65dd6…) y analizador
  `f51_analyze.py` (46197ab0…).
- Ramas: `exp/lsmear-f4` = 6005f31, `variables` = `master` = 6d13d4b. Ninguna se tocó.
- Las decisiones B1-B4 y el plan exploratorio E-B4 se aceptaron y publicaron (`1f08a93`) **antes** de la primera sonda.

**Ejecución:**
- 148 corridas, 4 procesos, todas con rc = 0.
- De 02:18:40Z a 04:17:05Z: 1 h 58 min de reloj. La suma de los tiempos de pared de las corridas es 7,65 h, y la más
  larga duró 584 s.
- Semillas, plan, condiciones de contracción y lectura exacta de los flotantes: los del piloto definitivo.

**Desvíos frente al presupuesto (DISENO §14), que no afectan a los resultados:**
- CPU: se estimaron ≈ 6 h y la suma de pared fue 7,65 h.
- Disco: se estimaron < 200 MB y se usaron 479 MB.

**Cambios en las herramientas, todos declarados:**
- `f51_checks.py`: dos cambios aditivos, documentados antes de las sondas (`F5-1_DECISIONES_PASO2.md` §4):
  - omite I6 cuando no hay corridas sin sondas;
  - escribe `exclusions.csv` para el analizador.
  
  La regresión sobre el piloto da un `checks.txt` idéntico al publicado.
- `f51_b4_descr.py`: script exploratorio E-B4. Se definió y se calculó su hash antes de las sondas. Importa el
  analizador sin modificarlo.
- `f51_report_tables.py`: solo presentación. Convierte `analysis.json` en las tablas markdown de `tables.md`.
  - Se escribió durante el paso 2 y se probó con el JSON permutado del piloto.
  - No calcula ninguna estadística nueva.

**El analizador congelado no se modificó.**

---

## 2. Integridad (I1-I8), exclusiones y pérdidas

Fuente: `results/f51_main/checks.txt`.

| Prueba | Resultado | Consecuencia |
|---|---|---|
| I1: reproducción idéntica byte a byte hasta la fila de parada | 148/148 OK | Ninguna corrida excluida |
| I2: `RESULT` sin sondas | Hecha en el paso 1 con el mismo binario: 41/41 | — |
| I3: rep. 0, elección del propio árbol, hija izquierda, bit a bit | 2214/2214 (fallo 0 %) | Umbral de detención: 1 %. Se continúa |
| I3: hija derecha (solo se informa) | 1825/2214 iguales (82,4 %) | Ver la explicación debajo |
| I4: reejecuciones `det1` / `det2` | 1856/1856 y 500/500 idénticas | CRN válido |
| I5: validación de cada fila del plan | 2218/2218 | 0 cajas excluidas |
| I6: aislamiento de los registros | Prueba del piloto (paso 1), superada | — |
| I7: SSR recalculado = registrado (N, árboles de V2) | 40/40 | El estrato N se informa |
| I8: fallos de `fork` o de tubería | 0 | — |

**Pérdidas.** Se perdieron 0 de 1329 cajas principales: ninguna (instancia, árbol) entera y quedan las 18 instancias.
Ninguna regla de detención se activó. `exclusions.csv` está vacío y **no se reemplazó ninguna caja**.

**Hija derecha (I3, solo informativo).** En la búsqueda real, la hija izquierda se contrae y el buscador de UB se
ejecuta antes que la hija derecha. El buscador consume números aleatorios (`LoupFinderProbing` usa `box.random()`). Por
eso, cuando llega la hija derecha, el estado aleatorio y a veces la UB ya no son los del momento de la decisión:
- en 28 de los 389 desajustes, la UB cambió entre las dos hijas;
- el resto se explica por el estado aleatorio.

La sonda contrae las dos hijas desde el mismo estado, que es lo que el diseño pretende (§3 del prereg).

**Corridas que terminan en SUCCESS.** 16 de las 148 corridas terminan con estado SUCCESS en lugar de STOPPED:
- ex2_1_10 (5), ex5_2_4 (2), ex5_3_2 (2), haverly (2), launch (2), ramsey (2) y ex2_1_6 (1);
- en las 16, la fila de parada es la última fila del registro de F4: la búsqueda original terminó en ella;
- I1 pasa en todas.

En el informe provisional dije que eran 5. **Esa cifra era incorrecta.**

**Datos técnicos:**
- 2214 cajas sondeadas: X 1429, Y 709 y N 76. Hay 4 cajas N con e1 = e2: Δ ≡ 0 sin sonda.
- Nivel 1: 70 848 contracciones de hijas (ALIVE 44 331, CTC_EMPTY 26 381, PRUNED_YMAX 136).
- La LB varía entre repeticiones en 1991 de 6146 combinaciones (caja, elección, lado). **La aleatoriedad de la
  linealización importa**, y por eso se usaron CRN y repeticiones.
- Nivel 2: 17 712 despliegues, todos completos y monótonos.
  - 0 celdas terminales y 0 `NoBisectable`. Por eso B3 no tuvo efecto en la práctica.
- Máxima diferencia entre la G de la sonda y la del plan: 9,3·10⁻¹⁰.

---

## 3. Resultados principales (estrato X, conjunto 𝓘)

**Convención:** Δ = m(e1) − m(e2). Δ > 0 significa que la elección con presión de cota (V1) fue mejor.

### 3.1 P-A, P-B y veredicto global

| Métrica | θ | IC95 | IC90 | p_boot | p_flip | Holm (boot / signo) | Categoría |
|---|---|---|---|---|---|---|---|
| **P-A** (d) | **−0,1136** | [−0,1860, −0,0412] | [−0,1727, −0,0525] | 0,0020 | 0,0052 | sí / sí | **DESFAVORABLE**, \|θ\| ≥ SESOI |
| **P-B** (d_16) | **+0,0018** | [−0,0048, +0,0101] | [−0,0038, +0,0084] | 0,6873 | 0,6749 | no / no | **EQUIVALENTE** |

**Veredicto global** (prereg §8, P-B EQUIVALENTE y P-A DESFAVORABLE): **EQUIVALENTE, "desventaja inmediata que no
persiste"**.

### 3.2 Magnitudes

- **P-A**: −0,114 de la brecha G por decisión, unas 3,8 veces el SESOI (0,03).
  - Sin las dos instancias de mayor |θ_i| (ex5_2_4 y abel), sigue en −0,078.
  - Con peso igual por familia: −0,105. Con bootstrap por familias: IC95 [−0,192, −0,019].
- **P-B**: |θ| = 0,002, con IC95 dentro de ±0,011. Con un 95 % de confianza, el efecto medio no supera ≈ 1/3 del
  SESOI.
- **Trayectoria** de la diferencia a lo largo del despliegue (secundarias d_k; k = 0 es P-A):

| k | 0 (P-A) | 1 | 2 | 4 | 8 | 16 (P-B) |
|---|---|---|---|---|---|---|
| θ | −0,114 | −0,037 | −0,021 | −0,011 | +0,005 | +0,002 |
| IC95 | [−0,186, −0,041] | [−0,077, +0,010] | [−0,053, +0,017] | [−0,029, +0,009] | [−0,009, +0,021] | [−0,005, +0,010] |

**La desventaja es superficial.** Una sola bisección adicional de la política del árbol reduce la diferencia a un
tercio, y el IC95 ya incluye 0. Esa bisección se aplica a la celda de menor LB, que con e1 suele ser la hija cercana
(ver §4).

- **Efecto techo en P-B.** En el 69,8 % de las parejas (caja, repetición), los dos subárboles se cierran en ≤ 16
  bisecciones (E-B4, §7), y ahí d_16 = 1 en ambos.
  - El 78,4 % de las cajas tiene Δ_b(d_16) = 0 exacto (en P-A, el 46,8 %).
  - Por tanto, la equivalencia de P-B la deciden en la práctica unas 3 de cada 10 parejas.
  - Es una equivalencia **legítima según el prerregistro**, que incluye los empates en las medias. Pero describe sobre
    todo cajas que ambas elecciones terminan cerrando.

### 3.3 Robustez R1-R5 (para el signo observado)

| Métrica | Signo | θ_V1 | θ_V2 | R1 | θ_fam | R2 | LOFO mín / máx | R3 | instancias con el signo | R4 | θ sin `num_flag` | R5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P-A | − | −0,1106 | −0,1234 | sí | −0,1049 | sí | −0,1349 / −0,0917 | sí | 17 de 18 (se necesitan 11) | sí | −0,1171 | sí |
| P-B | + | −0,0023 | +0,0063 | no | +0,0037 | sí | −0,0009 / +0,0044 | no | 7 de 18 | no | +0,0010 | sí |

**P-A:**
- Cumple las cinco condiciones.
- Entre las 17 negativas está water-abs, con θ_i = −1,8·10⁻¹⁰, prácticamente 0. Sin ella seguirían siendo 16 ≥ 11.
- La marca `num_flag` es una **estimación** del error de SoPlex, no una cota demostrada. Sin esas cajas, el signo y
  la magnitud se mantienen.

**P-B:** su categoría es EQUIVALENTE por la regla 1 del §7, que va antes que R1-R5. Las R se informan solo como
descripción.

### 3.4 Control A/A (hipótesis nula cierta por construcción)

| Control | θ | IC95 | p_boot | p_flip | ¿Rechazan las dos? |
|---|---|---|---|---|---|
| AA-L1 (d: rep. 1-3 frente a 4-6, e1) | +0,0002 | [−0,0085, +0,0092] | 0,9993 | 0,9614 | no |
| AA-L2 (d_16: rep. 1 frente a 2, e1) | −0,0023 | [−0,0061, +0,0010] | 0,1840 | **0,0100** | no |

La salvaguarda del §8 exige que **las dos** pruebas rechacen. Con p_boot = 0,18 no ocurre, así que la inferencia no se
declara mal calibrada. Aun así, **un p_flip = 0,010 en un A/A merece cautela:**
- **La prueba de signos es válida en teoría.** Cada (elección, repetición) corre en su propia copia (`fork`), con su
  propia semilla (`f51_run.cpp:18-30, 250-256, 331-338`). Las repeticiones 1 y 2 son intercambiables y cada θ_i^AA es
  simétrico bajo la nula.
- **Puede ser azar.** Hay 4 pruebas A/A (2 niveles × 2 pruebas). Por la cota de Bonferroni, la probabilidad de que
  alguna dé p ≤ 0,01 bajo la nula es ≤ 0,04.
- **No cambia ninguna conclusión de este informe.**
  - El efecto A/A es diminuto: su IC95 cabe en ±0,007.
  - P-B está lejos de ser significativa.
  - El A/A del nivel 1, donde está el único resultado significativo (P-A), es limpio.
- **Lección para F5-2:** una señal del nivel 2 que dependa de una sola de las dos pruebas no debe tomarse en serio.

**Eficiencia de CRN:**
- La varianza de Δ emparejada es 4,9 veces la del A/A en el nivel 1 y 1,7 veces en el nivel 2.
- Es decir, la dispersión de Δ entre cajas no es ruido de la linealización aleatoria: refleja diferencias reales entre
  cajas.

### 3.5 Métricas secundarias del estrato X (bootstrap sin corrección por multiplicidad)

| Métrica | Mejor si | θ (Δ = e1 − e2) | IC95 | p_boot | Lectura |
|---|---|---|---|---|---|
| elim (≥ 1 hija eliminada) | mayor | **+0,1205** | [+0,060, +0,189] | 0,0002 | e1 elimina **al menos una** hija 12 puntos más a menudo. Supera el SESOI de 0,05 |
| −log Vrem, nivel 1 | mayor | **−0,0668** | [−0,113, −0,029] | 0,0002 | e1 deja **más volumen**. Supera 6 veces el SESOI de 0,01. **Sesgo a favor de e1 por B4** (§7) |
| fmean | mayor | −0,0129 | [−0,054, +0,030] | 0,53 | La mejora **media** de las dos hijas es similar |
| −log Vrem_16 | mayor | −0,0314 | [−0,069, +0,0001] | 0,052 | Indicio no concluyente de más volumen restante con e1 |
| cierre en ≤ 16 | mayor | −0,0006 | [−0,008, +0,008] | 0,82 | Sin diferencia |
| celdas abiertas a k = 16 | **menor** | +0,052 | [−0,089, +0,249] | 0,61 | Sin diferencia |
| bisecciones hasta cerrar (censurado en 16) | **menor** | +0,165 | [−0,158, +0,421] | 0,26 | Sin diferencia |
| conmutación (nivel, no Δ) | — | 0,429 | [0,370, 0,490] | — | En el 43 % de los despliegues, la 1.ª bisección de una hija usa la variable de la otra elección: hay dilución |

**El patrón inmediato es coherente.** Con e1:
- una de las hijas sale muy beneficiada (se elimina más a menudo);
- la otra apenas mejora;
- la media de las dos (fmean) es igual que con e2;
- el mínimo (d) es peor;
- y queda más volumen.

---

## 4. ¿Mejor decisión o mecanismo de presión de cota? (M1, M2; solo descriptivo)

El veredicto global no es FAVORABLE ni DESFAVORABLE. Por el §9 del prereg, M1 y M2 **no califican el veredicto**: se
informan como descripción.

| Cantidad | Estimación | IC95 | Lectura |
|---|---|---|---|
| **M1**: f_lejana − f_cercana, con e1 | **+0,4295** | [+0,307, +0,554] | El mecanismo **opera**: con e1, la hija que no contiene x\*_j1 mejora mucho más que la que lo contiene |
| **M2**, respuesta Δ_b(d_16): β(bshare) | +0,0009 | [−0,005, +0,008] | Sin dosis-respuesta. β(lw, lm, ld) = +0,003, +0,001, −0,006 |
| **M2**, respuesta Δ_b(d): β(bshare) | −0,0281 | [−0,058, +0,001] | Casi negativo: cuanto más depende la elección de la presión de cota, peor tiende a salir d. **No es significativo** |

**Hay que separar dos tipos de evidencia:**

| Pregunta | Evidencia en F5-1 |
|---|---|
| **¿Elegir según la presión de cota da una mejor decisión de bisección?** (efecto de la elección) | **No.** En el nivel inmediato es peor (P-A DESFAVORABLE, robusto). Tras 16 bisecciones es equivalente (P-B). Solo gana en elim, una secundaria, a costa de d y del volumen |
| **¿Opera el mecanismo de presión de cota?** (firma esperada) | **Sí, localmente** (M1). Pero M1 es condición necesaria, no suficiente: el mecanismo actúa sobre la hija **lejana**, y d depende de la **cercana** |
| **¿La desventaja se debe a la información de r?** | **No se puede afirmar.** M2 no muestra dosis-respuesta significativa en ningún sentido |

**Sobre la causalidad:**
- En las cajas X, V1 y V2 solo difieren en el término w|r|. Además, la sonda compara las dos elecciones sobre la misma
  caja y con los mismos números aleatorios.
- Por eso, **Δ estima el efecto de la elección en las condiciones de la sonda**: misma caja, UB congelada y
  continuación local.
- Lo que es **asociativo** es atribuir ese efecto a la información de r, frente a factores que la acompañan como el
  ancho, el margen o la profundidad.
- No se debe leer como una demostración causal del mecanismo.

**Interpretación propuesta. Es una hipótesis, no un resultado del prerregistro:**
- Bisecar una variable con costo reducido grande separa la región hacia la que el LP querría moverse. La hija lejana
  queda sin x\* y su LB salta, o se elimina. La hija cercana conserva x\*, su relajación cambia poco y su LB queda
  cerca de LB_P.
- Bisecar la variable con mayor término no lineal (e2) estrecha la linealización en las dos mitades, también alrededor
  de x\*. Así las dos LB suben de forma moderada, y a veces las dos hijas se eliminan.
- Encaja con lo observado: M1 grande, elim a favor de e1, fmean igual, d en contra de e1 y eliminación completa más
  frecuente con e2 (§7).
- **No se midió directamente:** no se registró dónde queda x\* en las hijas ni el LP de cada hija.
- Por la dirección de la desviación, el ancho no parece la explicación. La desventaja aparece tanto si w_j1 > w_j2
  (−0,139, 354 cajas) como si no (−0,107, 975 cajas).

---

## 5. Heterogeneidad: instancias, familias y árboles

**Advertencia.** Los IC dentro de cada instancia solo reflejan la segunda etapa: el remuestreo de cajas. Las cajas de
una instancia, y las repeticiones de una caja, **no son problemas independientes**.

| Instancia | Familia | P-A θ_i | IC95 (cajas) | P-B θ_i | IC95 (cajas) | E-B4 nivel 1: solo e1 / solo e2 eliminan todo |
|---|---|---|---|---|---|---|
| ex5_2_4 | ex5_2 | −0,4845 | [−0,579, −0,390] | −0,0000 | [−0,000, +0,000] | 0 / 155 |
| abel | abel | −0,3175 | [−0,395, −0,239] | **−0,0164** | [−0,027, −0,007] | 1 / 129 |
| ex2_1_8 | ex2_1 | −0,2532 | [−0,325, −0,185] | −0,0032 | [−0,015, +0,007] | 1 / 164 |
| dualc1 | dualc1 | −0,2187 | [−0,262, −0,178] | −0,0016 | [−0,005, +0,002] | 1 / 75 |
| ship-1 | ship | −0,1969 | [−0,239, −0,155] | −0,0005 | [−0,003, +0,001] | 0 / 55 |
| ex2_1_7 | ex2_1 | −0,1707 | [−0,233, −0,114] | −0,0211 | [−0,052, +0,004] | 2 / 108 |
| ex2_1_9 | ex2_1 | −0,1515 | [−0,197, −0,108] | −0,0029 | [−0,007, +0,000] | 4 / 80 |
| ex2_1_10 | ex2_1 | −0,1247 | [−0,180, −0,076] | +0,0053 | [−0,001, +0,013] | 0 / 64 |
| qp2 | qp | −0,1162 | [−0,189, −0,048] | +0,0012 | [+0,0001, +0,0026] | 8 / 86 |
| meanvar | meanvar | −0,0768 | [−0,120, −0,036] | −0,0017 | [−0,004, +0,001] | 15 / 61 |
| himmel16 | himmel16 | −0,0522 | [−0,099, −0,009] | +0,0009 | [−0,004, +0,007] | 17 / 48 |
| harker | harker | −0,0488 | [−0,089, −0,015] | +0,0001 | [−0,013, +0,014] | 4 / 35 |
| prolog | prolog | −0,0394 | [−0,092, +0,013] | **+0,0136** | [+0,001, +0,029] | 89 / 102 |
| ex8_4_1 | ex8_4 | −0,0210 | [−0,031, −0,012] | +0,0160 | [−0,002, +0,032] | 1 / 2 |
| ex2_1_6 | ex2_1 | −0,0186 | [−0,055, +0,016] | −0,0031 | [−0,009, +0,000] | 22 / 34 |
| sambal | sambal | −0,0032 | [−0,007, −0,001] | −0,0024 | [−0,007, +0,002] | 0 / 0 |
| water-abs | water | −0,0000 | [−0,000, −0,000] | −0,0000 | [−0,000, −0,000] | 0 / 0 |
| **ex7_2_3** | ex7_2 | **+0,2500** | [+0,165, +0,337] | **+0,0481** | [+0,003, +0,099] | **168 / 10** |

**P-A:**
- Signo muy consistente: 17 instancias negativas y 1 positiva.
- Magnitud muy heterogénea: de ≈ 0 (water-abs, sambal) a −0,48 (ex5_2_4).
- La familia ex2_1 (5 instancias) es negativa en todas, con media −0,144. El IC de ex2_1_6 cruza 0.
- Sin ninguna de las 14 familias, θ queda entre −0,135 y −0,092.

**ex7_2_3 es la excepción clara**, en los dos niveles. Allí e1 elimina las dos hijas mucho más a menudo que e2, al
revés que en el resto. Es una sola instancia de desarrollo. Construir una regla a partir de ella sería ajustar la
estrategia a una instancia concreta, que es justo lo que queremos evitar.

**P-B:**
- Casi todas las θ_i están en ±0,02.
- Solo cuatro tienen un IC dentro de la instancia que excluye 0: ex7_2_3 (+0,048), prolog (+0,014), qp2 (+0,001) y
  abel (−0,016). Sin las dos de mayor |θ_i|, θ = +0,0003.

**Árboles:**
- P-A tiene el mismo signo y una magnitud similar en los dos: V1 −0,111 y V2 −0,123.
- P-B: V1 −0,002 y V2 +0,006, con D = −0,009.
  - Si la "ventaja de jugar en casa" dominara, D sería positiva: e1 saldría favorecida en los árboles de V1 y e2 en
    los de V2.
  - El signo observado es el contrario y la magnitud es trivial. D mezcla además poblaciones de cajas distintas
    (DISENO §5.2), así que no se interpreta.

---

## 6. Estratos secundarios y cajas sin UB

**Estrato Y** (x de V1 frente a y de V2; 33 pares (instancia, árbol), 625 cajas; secundario):

| Métrica | θ | IC95 | IC90 | p_boot / p_flip | Categoría |
|---|---|---|---|---|---|
| P-A | −0,0912 | [−0,137, −0,049] | [−0,129, −0,055] | 0,0002 / 0,0004 | DESFAVORABLE, \|θ\| ≥ SESOI |
| P-B | −0,0016 | [−0,009, +0,005] | [−0,008, +0,004] | 0,69 / 0,59 | EQUIVALENTE |

- El patrón es el mismo que en X: desventaja inmediata que no persiste.
- Bisecar y está muy ligado al canal de la UB, que F5-1 no mide (DISENO §5.2 e). Por eso este estrato es el que más
  sufre la limitación de la UB congelada.

**Estrato N** (V1 frente a SSR; 80 cajas, 4 con e1 = e2; descriptivo):

| Instancia | Cajas | Δd | Δd_16 | Δd′ |
|---|---|---|---|---|
| ex7_2_3 | 20 | +0,0000 | +0,0464 | +0,0000 |
| launch | 40 | +0,0000 | +0,0000 | +0,0007 |
| water-abs | 20 | −0,0187 | +0,0000 | +0,1914 |

Son tres instancias. No se extrae ninguna conclusión.

**Cajas sin UB** (105; descriptivo; d′ usa el ancho de y como escala):

| Instancia | Cajas | Δd′ | Δelim | Δ(−log Vrem) | Δd′_16 | Δcierre |
|---|---|---|---|---|---|---|
| launch | 40 | +0,0007 | −0,0750 | +0,0059 | +0,0000 | 0 |
| ex5_3_2 | 36 | −0,0470 | +0,0000 | −0,1527 | +0,0000 | 0 |
| water-abs | 16 | −0,0001 | +0,0000 | −0,0761 | −0,0001 | 0 |
| ramsey | 10 | −0,0084 | +0,0875 | −0,0186 | −0,0003 | 0 |
| himmel16 | 2 | −0,2097 | −0,3750 | −0,0250 | +0,0306 | 0 |
| ex5_2_4 | 1 | +0,1254 | +0,0000 | +0,1169 | −0,0068 | 0 |

- Sin UB, ningún subárbol se cierra y ninguna hija se poda por ymax.
- Las diferencias son pequeñas o mixtas.
- **Lo más importante en estas cajas, ayudar a encontrar la primera UB, no se mide** (prereg §11).

---

## 7. Análisis E-B4: comparaciones en que una elección elimina todo el volumen (exploratorio)

Pedido por el usuario al aceptar B4. El plan se definió antes de los datos (`F5-1_DECISIONES_PASO2.md` §3). **No
cambia las métricas, la Δ de −log Vrem ni el veredicto.** Salidas: `results/f51_main/b4_descr.{txt,json}`. La unidad
es la pareja (caja, repetición).

**Nivel 1, ambas hijas eliminadas** (repeticiones 0-7):

| Conjunto | Parejas | Solo e1 | Solo e2 | Ambas | Ninguna | Solo e1 / solo e2, con igual peso por instancia | Instancias con solo e1 > / < / = solo e2 |
|---|---|---|---|---|---|---|---|
| **X principal** (1329 cajas) | 10 632 | 333 (3,1 %) | **1208 (11,4 %)** | 1820 (17,1 %) | 7271 (68,4 %) | 2,9 % / 11,9 % | 1 / 15 / 2 |
| Y con UB (673 cajas) | 5384 | **266 (4,9 %)** | 31 (0,6 %) | 646 (12,0 %) | 4441 (82,5 %) | 3,4 % / 0,4 % | 13 / 1 / 11 |
| N (76 cajas sondeadas) | 608 | 1 | 4 | 0 | 603 | — | 0 / 1 / 2 |
| Sin UB (101 cajas) | 808 | 0 | 0 | 0 | 808 | — | — |

**Nivel 2, subárbol cerrado en ≤ 16 bisecciones** (repeticiones 0-3):

| Conjunto | Parejas | Solo e1 | Solo e2 | Ambas | Ninguna |
|---|---|---|---|---|---|
| **X principal** | 5316 | 43 (0,8 %) | 49 (0,9 %) | **3713 (69,8 %)** | 1511 (28,4 %) |
| Y con UB | 2692 | 35 (1,3 %) | 22 (0,8 %) | 1576 (58,5 %) | 1059 (39,3 %) |
| N | 304 | 12 | 4 | 72 | 216 |
| Sin UB | 404 | 0 | 0 | 0 | 404 |

El desglose por árbol y por instancia está en `b4_descr.txt`.

**Lectura:**
1. **En X, la eliminación completa inmediata favorece claramente a e2.**
   - Se observa en los dos árboles: V1 2,8 % frente a 10,4 % y V2 3,5 % frente a 12,3 %.
   - Y en 15 de 18 instancias. La excepción es otra vez ex7_2_3 (168 frente a 10); sambal y water-abs empatan en 0.
   - Junto con elim (+0,12 para e1), confirma la asimetría del §4: e1 elimina **una** hija más a menudo y e2 elimina
     **las dos** más a menudo.
2. **Consecuencia para B4.** En el nivel 1 del estrato X, la Δ de −log Vrem omite 3361 de las 10 632 parejas (31,6 %).
   - De las omitidas que discrepan, el 78 % (1208 de 1541) son victorias de e2.
   - La omisión de B4 **favorece a e1**: el θ = −0,067 de −log Vrem probablemente subestima la desventaja de e1 en
     volumen.
   - P-A no se ve afectada: d vale 1 cuando las dos hijas se eliminan, así que esos casos sí entran en d.
3. **En el nivel 2, la diferencia desaparece** (0,8 % frente a 0,9 %). El 70 % de las parejas cierra con las dos
   elecciones: es el efecto techo de P-B (§3.2).
4. **En Y el patrón se invierte**: e1 (una x) elimina todo más a menudo que e2 (bisecar y). Es descriptivo y depende del
   canal de la UB, que no se mide.

**Conteo del analizador.** El analizador informa 7001 tríos (caja, elección, repetición) con las dos hijas eliminadas.
Se reparten así:
- 5181 en X principal: 333 + 1208 + 2·1820;
- 1589 en Y con UB;
- 226 en cajas X fuera de 𝓘;
- 5 en N.

---

## 8. Problemas metodológicos, pérdidas y exclusiones

| Tema | Situación | Efecto en las conclusiones |
|---|---|---|
| Pérdidas y exclusiones | 0 cajas perdidas, 0 excluidas, 0 reemplazos | Ninguno |
| I3, hija derecha (82,4 %) | Explicado por el buscador de UB y el estado aleatorio de la búsqueda real | Ninguno. La sonda usa el mismo estado para las dos hijas por diseño |
| A/A del nivel 2, p_flip = 0,010 | La salvaguarda no se activa | Cautela con señales del nivel 2 que dependan de una sola prueba (§3.4) |
| B4 (−log Vrem omite la eliminación completa) | La omisión favorece a e1 en X (§7) | La desventaja de e1 en volumen probablemente es mayor que la informada. Es secundaria |
| Efecto techo de P-B | El 70 % de las parejas cierra con las dos elecciones | La equivalencia describe sobre todo cajas que se cierran pronto. La sensibilidad de P-B en cajas difíciles es menor |
| Dilución en el nivel 2 | Conmutación del 43 % | Resta potencia a P-B, pero no favorece a ninguna elección (DISENO §5.2 c) |
| Corridas con SUCCESS | 16, por fila de parada final, con I1 OK | Ninguno. Mi cifra provisional de 5 era errónea |
| Presupuesto | 7,65 h de pared (sumadas) frente a ≈ 6 h estimadas; 479 MB frente a < 200 MB | Ninguno |
| Interpretación mecanística (§4) | Escrita después de ver los resultados | Es una **hipótesis post hoc**, no un resultado prerregistrado |
| `f51_report_tables.py` | Escrito durante el paso 2; solo da formato | Ninguno: no calcula estadísticas |

---

## 9. Respuestas a las cinco preguntas

### 1. ¿Hay evidencia de que la información de presión de cota permite seleccionar mejores variables?

**No, en las cajas estudiadas.**
- Allí donde V1 y V2 discrepan solo por el término w|r|, la elección guiada por la presión de cota es **peor en el
  nivel inmediato**.
  - d: −0,114 de la brecha; DESFAVORABLE, robusto en R1-R5 y en 17 de 18 instancias.
  - En −log Vrem también es peor, y la diferencia probablemente es mayor que la informada.
  - Solo gana en elim (+0,12), una secundaria: elimina antes una hija, pero deja la otra casi sin mejorar.
- **Tras 16 bisecciones es equivalente** a la de V2.
- El mecanismo existe localmente (M1), pero no se traduce en una mejor cota del subárbol. Tampoco hay dosis-respuesta
  (M2).

Lo que **no** se puede afirmar:
- que la presión de cota sea inútil en las cajas en que V1 y V2 coinciden (el 85-93 % de las decisiones con LP), o
  para encontrar la UB;
- que V2 sea mejor que V1 en el rendimiento global.

### 2. ¿Se mantiene el beneficio después de las 16 bisecciones adicionales?

**No había un beneficio inmediato que mantener, y la desventaja inmediata no persiste.**
- La diferencia pasa de −0,114 (k = 0) a −0,037 (k = 1), −0,021 (k = 2), −0,011 (k = 4), +0,005 (k = 8) y +0,002
  (k = 16).
- P-B queda **EQUIVALENTE**: IC90 [−0,004, +0,008] ⊂ ±0,03.
- Matices:
  - en buena parte es un efecto techo: el 70 % de las parejas cierra con las dos elecciones;
  - la continuación usa la política del árbol, la UB congelada y un orden local "mejor primero", no `CellBeamSearch`;
  - 16 bisecciones siguen siendo un horizonte corto.

### 3. ¿Son consistentes los resultados entre instancias, familias y árboles?

- **El signo de P-A es muy consistente:**
  - 17 de 18 instancias;
  - las 14 familias quitadas una a una, y el bootstrap por familias;
  - los dos árboles, con magnitudes casi iguales (−0,111 y −0,123);
  - y sin las cajas con `num_flag`.
- **La magnitud de P-A es muy heterogénea**: de ≈ 0 a −0,48.
- **Hay una excepción clara y estable**: ex7_2_3, favorable a e1 en P-A (+0,25), en P-B (+0,048) y en la eliminación
  completa.
- **P-B es consistente en su pequeñez**: casi todas las θ_i están en ±0,02. Su signo no es consistente (R1, R3 y R4 no
  se cumplen), lo cual es lo esperable con un efecto cercano a 0.
- El estrato Y reproduce el patrón de X.

### 4. ¿Hay evidencia suficiente para diseñar una nueva modificación del puntaje de V2?

**No para una modificación que reintroduzca la presión de cota, y F5-1 tampoco señala otra dirección concreta.**
- **Orientación prerregistrada** para EQUIVALENTE (DISENO §10.5), que no es una decisión automática: "La presión de
  cota no ayuda a elegir en estas cajas. Respalda la dirección de V2 y la coherencia de escala (filtro relativo)".
  - El P-A desfavorable va en la misma dirección.
  - **"Respaldar la dirección de V2" no es lo mismo que "V2 es mejor globalmente"**: F4-2 quedó INCONCLUSO.
- **La ruta "FAVORABLE atribuible"** (diseñar un puntaje invariante al reparto de SoPlex que conserve la presión de
  cota) **no se cumple**.
- **Lo único favorable es una instancia** (ex7_2_3). Diseñar una regla condicional a partir de ella sería ajustarse a
  una instancia de desarrollo.
- **F5-1 solo observa las cajas en que V1 y V2 discrepan.** No informa de si el puntaje de V2 es bueno o malo donde
  coinciden con V1, que es la mayoría de las decisiones.
- **Hipótesis compatible con los datos, no demostrada:** la equivalencia en P-B sugiere que, en las cajas de
  desacuerdo, la elección entre V1 y V2 pesa poco a corto plazo. Eso ayudaría a explicar por qué la comparación global
  de F4-2 fue inconclusa.

Cualquier variante nueva necesitaría una hipótesis propia, prerregistrada, y no derivada de los resultados por
instancia de F5-1. Por tu indicación, no propongo ni diseño ninguna hasta tu evaluación.

### 5. ¿Qué limitaciones hay que considerar antes de F5-2?

1. **Población**: solo cajas con V1 ≠ V2. Son el 7,25 % de las decisiones con LP en los árboles de V1 y el 15,4 % en
   los de V2. Nada se extrapola al resto.
2. **UB congelada y sin buscador de UB.** El canal por el que una bisección ayuda a encontrar o mejorar la UB no se
   mide. Afecta sobre todo a Y, a N y a las cajas sin UB.
3. **Horizonte y política**:
   - K = 16 con continuación local "mejor primero", no `CellBeamSearch`;
   - efecto techo (70 % de cierres) y dilución (43 % de conmutación);
   - miopía: el nivel 3 (global) no se midió.
4. **Estado estandarizado**: la sonda contrae las dos hijas desde el estado de la decisión. La búsqueda real contrae la
   derecha después del buscador de UB (I3: 82,4 % de identidad en la derecha).
5. **Instancias de desarrollo**:
   - 18 instancias y 14 familias, con 5 de ex2_1;
   - todas usadas en F4 (los árboles de los que salen las cajas);
   - la generalización necesita las 153 instancias reservadas, que F5-1 no tocó.
6. **Unidades no independientes**: cajas y repeticiones de una misma instancia o corrida. Los IC por instancia solo
   reflejan el remuestreo de cajas.
7. **Métricas**:
   - d (el mínimo de las hijas) y elim apuntan en direcciones opuestas en el nivel inmediato, y F5-1 no puede decir
     cuál pesa más globalmente;
   - −log Vrem está sesgada a favor de e1 por B4;
   - `num_flag` es una estimación del error de SoPlex, no una cota.
8. **Calibración**: p_flip = 0,010 en el A/A del nivel 2.
9. **Una mejora o empeoramiento en las sondas no implica un cambio en el rendimiento global de IBEX** (tiempo, celdas,
   brecha). F5-1 no midió tiempos.
10. **Grados de libertad**: el veredicto es el del analizador congelado. Las lecturas mecanísticas (§4) y E-B4 son
    exploratorias.

---

## 10. Archivos, hashes y reproducibilidad

**Publicado en `exp/lsmear-f5`:**
- este informe;
- `F5-1_DECISIONES_PASO2.md`, que ya estaba publicado;
- `f51_checks.py`, `f51_b4_descr.py` y `f51_report_tables.py`;
- `results/f51_main/`: `checks.txt`, `exclusions.csv`, `analysis.json`, `analysis.txt`, `tables.md`, `b4_descr.txt` y
  `b4_descr.json`;
- los hashes, en `HASHES_F5-1-paso2.txt`.

**Fuera de git** (en esta máquina; no se borran):
- `data/f51_main/`: 1929 archivos, 479 MB;
- `export/f51_main_data_1f08a9362.tar`: 498 739 200 bytes, sha256 `990bfefd…93d0`. `tar -df` comprueba que coincide
  con los datos;
- `export/MANIFEST.txt`, con el sha256 de cada archivo del tar (sección "F5-1 paso 2");
- el binario y el prefijo de IBEX siguen en `export/f51_build_5b05025be.tar.gz`, del paso 1.

**Reproducción**, desde `experiments/`:

```
python3 -I lsmear_f5/f51_checks.py lsmear_f5/data/f51_main lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_main
python3 -I lsmear_f5/f51_analyze.py lsmear_f5/data/f51_main lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_main --exclusions lsmear_f5/results/f51_main/exclusions.csv
python3 -I lsmear_f5/f51_b4_descr.py lsmear_f5/data/f51_main lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_main --exclusions lsmear_f5/results/f51_main/exclusions.csv
python3 -I lsmear_f5/f51_report_tables.py lsmear_f5/results/f51_main/analysis.json lsmear_f5/results/f51_plan/plan_main.csv lsmear_f5/results/f51_main/tables.md lsmear_f5/results/f51_main/exclusions.csv
```

Las sondas se ejecutaron con `f51_drive.py` (hash en `HASHES_F5-1-A.txt`), como indica `F5-1_DECISIONES_PASO2.md` §5.

**Comprobación de reproducibilidad.** Se repitieron el análisis, las tablas y E-B4 sobre los mismos datos, en un
directorio aparte. `analysis.json`, `analysis.txt`, `tables.md` y `b4_descr.{json,txt}` salieron idénticos byte a byte.

---

## 11. Estado

F5-1 está terminado. **No se diseña ni se implementa ninguna variante nueva hasta tu evaluación.**

No se tocaron:
- V1, V2 ni V2-N;
- V0 ni V3, que no se ejecutaron;
- `bearing`, que sigue excluida;
- las 153 instancias reservadas para F5-2;
- las ramas `exp/lsmear-f4`, `variables` y `master`;
- los resultados históricos.
