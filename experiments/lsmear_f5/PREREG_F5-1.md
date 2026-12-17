# PREREG F5-1 — Prerregistro de las sondas en la misma caja (V1 frente a V2)

- **Fecha de congelación**: 2026-12-17. Rama `exp/lsmear-f5`, sobre `df900a4` (F5-0).
- **Estado**: congelado **antes** de implementar el runner y de ejecutar ninguna sonda. No existe ningún resultado de
  sonda de F5-1.
- **Fundamentos**: `DISENO_F5-1.md`. Si hay discrepancia entre los dos documentos, **prevalece este**.
- **Fuera del experimento** (decisión del 17-12): las opciones B, C, D y E; V0 y V3. No se implementa ninguna heurística
  nueva: F5-1 solo observa.
- **Exclusiones**: `bearing` (sus resultados históricos no se tocan). F5-1 solo lee y ejecuta las 28 instancias de
  `results/f51_plan/instances_F5-1.txt`. Las 153 de `results/f51_plan/reserve_F5-2.csv` (ninguna corrida de V2 ni V2-N)
  quedan reservadas para una evaluación independiente F5-2.

---

## 0. Qué se congela y qué se añadirá después

**Congelado ahora:**
- este documento y `DISENO_F5-1.md`;
- `f51_plan.py` y el plan que genera en `results/f51_plan/`. El plan se generó solo con registros existentes de F4-1 y
  F4-2. `inputs_manifest.csv` guarda el sha256 de cada archivo leído. Los hashes están en el §14.

**Enmienda F5-1-A**, antes de las sondas principales. Solo puede contener:
- los hashes de `f51_run.cpp`, del binario y de `f51_analyze.py`;
- el resultado de las pruebas de identidad del piloto (§12).

La enmienda **no puede cambiar ninguna regla** de este documento. Si al implementar aparece una imposibilidad técnica,
se documenta en la enmienda y se pide autorización antes de continuar.

---

## 1. Pregunta, unidad y convención

- **Caja de decisión** P: una decisión de un árbol con registro (árbol de V1 o de V2) en la que V1 y V2 eligen variables
  distintas sobre la misma caja.
- **e1** = la elección de V1. **e2** = la elección de V2, o la de SSR si V2 no tiene ganador (estrato N).
- Para una métrica m (mayor = mejor): **Δ_BP(m) = m(e1) − m(e2)**. Δ_BP > 0 significa que la presión de cota ayudó.
- **Pregunta principal** (estrato X: e1 y e2 son variables originales distintas, x→x′): ¿θ ≠ 0? Prueba bilateral.

---

## 2. Muestra (congelada en `results/f51_plan/`)

**Población.** Decisiones con:
- LP óptimo y costos reducidos leídos (`rc_ok`);
- camino 1 (LSmear decide) o camino 4 (SSR porque el brazo no tiene ganador);
- `v1_win ≠ v2_win`.

Son 278 546 decisiones: 108 101 en árboles de V1 y 170 445 en árboles de V2.

**Marco**: 277 593 cajas (X 211 693, Y 64 410, N 1 490). Se excluyen:
- **952 cajas duplicadas**: aparecen en el prefijo común de dos corridas de la misma instancia (§9);
- **1 transición y→x** (ex7_2_4, V1, s3, fila 96), que no pertenece a ningún estrato.

**Estratos y cuotas** por (instancia, árbol):

| Estrato | Transición | Cuota | Papel |
|---|---|---|---|
| X | x→x′ | 40 | Principal |
| Y | x→y | 20 | Secundario |
| N | x→none, y→none | 20 | Descriptivo |

- Si hay menos cajas que la cuota, se toman todas (censo).
- La cuota se reparte por igual entre semillas: llenado por turnos en orden de semilla.
- Dentro de cada (instancia, árbol, semilla, estrato), muestreo aleatorio simple sin reemplazo con
  `numpy.random.default_rng(int(sha256("F5-1|main|inst|árbol|semilla|estrato")[:16], 16))`.

**Muestra principal**: 2218 cajas.
- Por estrato: X 1429, Y 709, N 80.
- Por árbol: 1120 en árboles de V1 y 1098 en árboles de V2.
- Por UB: 2113 con UB finita y G > 0; 105 sin UB; 0 con UB y G ≤ 0.

**Conjunto principal 𝓘**: las (instancia, árbol) con ≥ 20 cajas X muestreadas con UB finita y G > 0.
- Árbol de V1 (18): abel, dualc1, ex2_1_10, ex2_1_6, ex2_1_7, ex2_1_8, ex2_1_9, ex5_2_4, ex7_2_3, ex8_4_1, harker,
  himmel16, meanvar, prolog, qp2, sambal, ship-1, water-abs.
- Árbol de V2 (17): las mismas, salvo water-abs.
- En total: **18 instancias, 14 familias** (familia según `f42_lib.family`) y **1329 cajas**.

**Controles asignados en el plan:**
- `det1`: reejecución del nivel 1, ⌈10 %⌉ por (instancia, árbol); 232 cajas.
- `det2`: reejecución del nivel 2, ⌈5 %⌉; 125 cajas.
- `num_flag`: residuo de estacionariedad de la decisión `ρ_max > (R+2)·u·S`, leído en `.v2n`; 84 cajas.
  - **Es una marca basada en una estimación del error de SoPlex, no en una cota demostrada.**

**Piloto técnico**: 50 cajas (`plan_pilot.csv`), disjuntas de la muestra principal.
- Instancias: ex2_1_6, harker y launch; semilla 1; ambos árboles; 5 cajas por estrato.
- En corridas con ≥ 1000 filas, las cajas se toman de la primera mitad.
- Se excluye de todo análisis.

---

## 3. Protocolo de sonda

1. **Reproducción** de la corrida registrada de F4 (mismo brazo, semilla y configuración) hasta la fila de parada de
   `run_stops.csv` (piloto: `pilot_stops.csv`). Es una regla determinista, sin límite de tiempo.
   - En cada fila del plan se valida que nodo, variable elegida, `v1_win` y `v2_win` coincidan con el plan (I5).
   - En las filas del plan se fuerza el registro `.var` y `.v2nvar`, para tener las covariables. Es registro pasivo.
2. **Copia (`fork`)** del proceso en la caja P, en el punto de `BisectionProbe` (`ibex_Optimizer.cpp:471-474`). En la
   copia se desactivan los registros de la búsqueda y se termina con `_exit`.
3. **Para cada elección e ∈ {e1, e2} y cada repetición r:**
   - **Repetición 0**: el estado exacto de la búsqueda.
   - **Repeticiones r ≥ 1**: `RNG::srand(s(inst, árbol, semilla, fila, r))`, con s = los 31 bits bajos de
     `sha256("F5-1|rng|…")`. **La misma semilla para e1 y e2** (números aleatorios comunes).
   - **Bisección** de P por e en el punto medio (`default_bisect_ratio = 0,5`).
   - **Contracción de cada hija** desde el estado de decisión con los pasos de `contract_and_bound` hasta el contractor
     inclusive: y ≤ ymax, evento de contracción, impacto {e, y}, contractor por defecto.
   - **Sin buscador de UB.** ymax queda congelado en su valor de la decisión (`compute_ymax()+1e-15`, o +∞ si no hay
     UB).
4. **Estrato N**: e2 = `SmearSumRelative` sobre P.
   - En árboles de V2 debe coincidir con la elección registrada (I7).
   - Si e1 = e2, Δ ≡ 0 sin sondear. En el marco ocurre en 14 de las 155 cajas N de árboles de V2.
5. **Nivel 2** (§5): desde las hijas contraídas de cada (e, r), con r = 0..3.

---

## 4. Métricas

**Notación:**
- LB_P = y.lb de P.
- G = ymax − LB_P, solo si la UB es finita y G > 0.
- Una hija está **eliminada** si su caja queda vacía tras la contracción. Esto incluye y.lb > ymax.

**Nivel 1** (8 repeticiones):
- f_c = 1 si c está eliminada; si no, f_c = clip((LB_c − LB_P)/G, 0, 1).
- **d = min(f_L, f_R)**. Es la **métrica principal P-A**.
- Secundarias:
  - fmean = (f_L + f_R)/2;
  - **elim** = 1 si al menos una hija está eliminada;
  - **−log Vrem**, con Vrem = (Σ_c vol_c / vol_P)^(1/n′):
    - se calcula en logaritmos;
    - n′ = número de variables con ancho > 0 en P;
    - y se recorta a [LB, min(y.ub, ymax)];
    - una hija eliminada aporta 0;
  - CPU de la contracción, solo descriptiva.

**Nivel 2** (4 repeticiones, K = 16 bisecciones, puntos de control en k = 1, 2, 4, 8, 16):
- d_k = 1 si no quedan celdas abiertas; si no, d_k = clip((min LB de las abiertas − LB_P)/G, 0, 1).
- **d_16** es la **métrica principal P-B**.
- Secundarias: −log Vrem_16, subárbol cerrado (sí/no), número de celdas abiertas y bisecciones hasta cerrarlo
  (censurado en 16).

**Covariables** (de los registros forzados en la fila del plan; j1 = variable de e1, j2 = variable de e2):
- w_j = ancho; r_j = costo reducido (`rc`); N_j = [N_lo, N_hi]; V2_j; x*_j = primal del LP de la decisión.
- **bshare** = |r_j1| / (|r_j1| + mag(N_j1)) ∈ [0, 1]. No depende de w.
- lw = log(w_j1/w_j2); lm = log(V2_j2/V2_j1), que vale +∞ si V2_j1 = 0; ld = log(1 + profundidad).

**SESOI** (efecto mínimo relevante):

| Métrica | SESOI |
|---|---|
| d (P-A) | 0,03 |
| d_16 (P-B) | 0,03 |
| elim | 0,05 |
| −log Vrem | 0,01 |

---

## 5. Política de continuación del nivel 2

En la copia, para cada (e, r):

1. Las hijas vivas de la bisección por e entran en un montículo local ordenado por LB creciente. En empate, sale
   primero la que entró antes; la hija izquierda entra antes que la derecha.
2. Se repite 16 veces:
   - extraer la celda de menor LB;
   - elegir la variable con **el bisector del árbol**: el objeto configurado como en la corrida, LSmear en modo V1 en
     árboles de V1 y en modo V2 en árboles de V2, con sus caídas por defecto;
   - bisecar en el punto medio;
   - contraer las hijas como en el §3 y devolver las vivas al montículo.
3. La UB queda congelada y no hay buscador de UB.
4. Si el montículo se vacía, el subárbol está cerrado.

**La política es idéntica para e1 y e2. No se cambia según los resultados.**

---

## 6. Agregación e inferencia (estrato X, conjunto 𝓘, cajas con UB y G > 0)

1. **Por caja**: Δ_b = media de Δ_{b,r} sobre r. Las repeticiones nunca cuentan como observaciones.
2. **Por (instancia, árbol)**: θ_{i,T} = media sobre semillas de la media de Δ_b de esa semilla.
   - Las semillas sin cajas, por ejemplo las de árbol duplicado, no entran.
3. **Por instancia**: θ_i = media de θ_{i,T} sobre los árboles de i que están en 𝓘.
4. **Global**: **θ = media de θ_i** sobre las 18 instancias, con peso igual por instancia.
5. **Bootstrap de dos etapas**, B = 10 000, con generador `default_rng(sha256("F5-1|bootstrap|<métrica>")[:16])`.
   - Primera etapa: se remuestrean |𝓘| instancias con reemplazo.
   - Segunda etapa: en cada instancia remuestreada, se remuestrean con reemplazo las cajas dentro de cada
     (árbol, semilla), con el mismo tamaño.
   - Se recalcula θ\* en cada réplica.
   - IC95 e IC90 por percentiles.
   - p_boot = min(1, 2·min((1 + #{θ\* ≤ 0})/(B+1), (1 + #{θ\* ≥ 0})/(B+1))).
6. **Prueba de signos aleatorios** (exacta, 2^|𝓘| vectores de signos sobre los θ_i):
   p_flip = #{|media(s·θ_i)| ≥ |θ|} / 2^|𝓘|.
7. **Holm** sobre {P-A, P-B}. Se aplica por separado a los dos p_boot y a los dos p_flip:
   - la de menor p se rechaza si p ≤ 0,025;
   - la otra, si además p ≤ 0,05.

   Una métrica es **significativa** solo si la rechazan **las dos** pruebas.

---

## 7. Clasificación de cada métrica principal (P-A y P-B, por separado)

Se aplica en este orden:

1. **EQUIVALENTE**: IC90 ⊂ (−0,03, +0,03), es decir, TOST con α = 0,05.
   - Si además es significativa, se informa como "diferencia detectable pero trivial".
2. **FAVORABLE**: es significativa, θ > 0 y se cumplen **todas** estas condiciones:
   - **R1**: θ_V1 > 0 y θ_V2 > 0 (cada árbol por separado, con las instancias de 𝓘 en ese árbol);
   - **R2**: θ_fam > 0 (media dentro de cada familia y luego peso igual por familia);
   - **R3**: para cada una de las 14 familias, θ sin esa familia > 0;
   - **R4**: #{i : θ_i > 0} ≥ ⌈0,6·|𝓘|⌉, es decir, ≥ 11 de 18;
   - **R5**: θ recalculado sin las cajas con `num_flag` > 0.
3. **DESFAVORABLE**: lo mismo con todos los signos invertidos.
4. **INCONCLUSO**: cualquier otro caso. Se informa si es "significativo no robusto" o "no significativo".

**Calificador de magnitud** (no cambia la categoría): en FAVORABLE y DESFAVORABLE se indica si |θ| ≥ SESOI.

---

## 8. Veredicto global del estrato X

| P-B \ P-A | FAVORABLE | EQUIVALENTE | INCONCLUSO | DESFAVORABLE |
|---|---|---|---|---|
| **FAVORABLE** | FAVORABLE | FAVORABLE | FAVORABLE | INCONCLUSO ("patrón diferido") |
| **DESFAVORABLE** | INCONCLUSO ("ventaja inmediata que se invierte") | DESFAVORABLE | DESFAVORABLE | DESFAVORABLE |
| **EQUIVALENTE** | EQUIVALENTE ("ventaja inmediata que no persiste") | EQUIVALENTE | EQUIVALENTE | EQUIVALENTE ("desventaja inmediata que no persiste") |
| **INCONCLUSO** | INCONCLUSO | INCONCLUSO | INCONCLUSO | INCONCLUSO |

**Salvaguarda de calibración (A/A).** Se repite el pipeline del §6 sobre:
- Δ^AA_b = media_{r=1,2,3} d(e1, r) − media_{r=4,5,6} d(e1, r), en el nivel 1;
- d_16(e1, 1) − d_16(e1, 2), en el nivel 2.

La hipótesis nula es cierta por construcción. Si en cualquiera de los dos niveles las dos pruebas rechazan con α = 0,05,
la inferencia se declara **mal calibrada** y un FAVORABLE o DESFAVORABLE global pasa a **INCONCLUSO**.

---

## 9. Atribución a la presión de cota

Se evalúa solo si el veredicto global es FAVORABLE o DESFAVORABLE. En los demás casos, M1 y M2 se informan como
descriptivos.

**M1 — firma del mecanismo** (nivel 1, e1):
- La hija **cercana** es la que contiene x*_j1 (cercana = izquierda si x*_j1 ≤ punto medio); la **lejana** es la otra.
- δ_b = media_r [f_lejana(e1, r) − f_cercana(e1, r)], agregado como θ.
- M1 se cumple si el IC95 de esa media es > 0.

**M2 — dosis-respuesta ajustada** (respuesta: Δ_b de d_16; también se informa con d):
- Mínimos cuadrados ponderados con efectos fijos por (instancia, árbol):

      Δ_b = α_{i,T} + β1·Z(bshare) + β2·Z(lw) + β3·Z(lm) + β4·Z(ld) + ε

- Z = rango (con promedio en los empates) estandarizado dentro de (instancia, árbol).
- Pesos: igual por instancia, luego por árbol, semilla y caja.
- IC95 de β1 con el bootstrap del §6, reajustando el modelo en cada réplica.
- M2(+): IC95(β1) > 0. M2(−): IC95(β1) < 0.
- Las cajas sin covariables se excluyen de M2 y se cuentan.

**Calificadores:**

| Veredicto | Condición | Calificador |
|---|---|---|
| FAVORABLE | M1 y M2(+) | "atribuible a la presión de cota" |
| FAVORABLE | en otro caso | "no atribuible": e1 es mejor, pero no se demuestra que sea por la presión de cota |
| DESFAVORABLE | M2(−) | "la presión de cota engaña" |
| DESFAVORABLE | en otro caso | "sin atribución" |

R5 ya exige que el signo se mantenga sin las cajas con marca numérica.

---

## 10. Análisis secundarios y descriptivos (sin categoría de veredicto)

Se informan con estimación e IC del mismo bootstrap, y se etiquetan como secundarios:
- en el estrato X: elim, −log Vrem (nivel 1 y nivel 2), fmean, d_k en k = 1, 2, 4, 8, cierre del subárbol y celdas
  abiertas;
- θ con peso por familia y con bootstrap por familias; sin las dos instancias de mayor |θ_i|; cada árbol;
  D = θ_V1 − θ_V2;
- heterogeneidad: θ_i con IC por instancia y conteos de signo;
- Δ según w_j1 > w_j2 o no; tasa de conmutación en el nivel 2; fracción de cajas con Δ_b = 0 exacto; eficiencia de CRN
  (varianza emparejada frente a la del A/A);
- **estrato Y**: el mismo pipeline sobre las (instancia, árbol) con ≥ 10 cajas Y con UB;
- **estrato N**: por caja y por instancia;
- **cajas sin UB** (§11);
- lo no listado en este documento se etiqueta como **exploratorio**. Por ejemplo: cajas en que la variable de e2 tiene
  presión de cota en la copia de fila, invisible para V1.

---

## 11. Cajas sin cota superior finita

- **Quedan fuera del análisis principal** por definición, porque d necesita G.
- Las cajas con UB y G ≤ 0 se excluyen y se cuentan; en el plan hay 0.
- **Análisis descriptivo** de las 105 cajas sin UB: launch 40, ex5_3_2 36, water-abs 16, ramsey 10, himmel16 2,
  ex5_2_4 1.
  - G′ = ancho de y en P, si es finito. f′_c = 1 si c está eliminada; si no, clip((LB_c − LB_P)/G′, 0, 1).
    d′ = min(f′_L, f′_R).
  - Si G′ = ∞, solo se informan elim y −log Vrem sobre las variables de ancho finito.
  - También el nivel 2 análogo (d′_16, cierre).
  - Por instancia, cuando hay ≥ 10 cajas sin UB sumando los dos árboles: launch, ex5_3_2, water-abs y ramsey.
- **Límite declarado**: sin UB, el efecto principal de una bisección puede ser ayudar a encontrar la primera UB. F5-1
  no ejecuta el buscador de UB, así que **no dice nada** sobre ese canal.

---

## 12. Integridad, pérdidas y piloto

| # | Prueba | Criterio y consecuencia |
|---|---|---|
| I1 | E1 y `.dec` de la reproducción frente a los registros de F4 | Prefijo idéntico byte a byte hasta la fila de parada. Si falla, se excluye la corrida |
| I2 | Binario nuevo con las sondas desactivadas y el registro activado, semilla 1, instancias de F5-1 cuya corrida con registro de F4 terminó sin límite de tiempo | `RESULT` idéntico al de esa corrida de F4, salvo el tiempo. Si falla, se detiene y se informa |
| I3 | Repetición 0, elección del propio árbol, hija izquierda | Estado y `lb_ctc` iguales bit a bit a E1 (`L_status`, `L_lb_ctc`). Si falla en > 1 % de las cajas, se detiene. Para la hija derecha solo se informa la tasa |
| I4 | Cajas `det1` y `det2` | Todas las métricas idénticas. Si falla, se detiene: CRN no sería válido |
| I5 | Validación de cada fila del plan | Si no coincide, se excluye la caja |
| I6 | Hash de los registros de la búsqueda, con sondas y sin sondas (piloto) | Iguales. Si no, se detiene |
| I7 | SSR calculado en la copia frente al registrado (estrato N, árboles de V2) | Iguales. Si no, el estrato N no se informa |
| I8 | Fallos de `fork` o de tubería | Se excluye la caja |

**Pérdidas:**
- Las cajas excluidas **no se reemplazan**.
- Se **detiene antes de analizar** y se informa si se pierde:
  - más del 10 % de las 1329 cajas principales;
  - alguna (instancia, árbol) de 𝓘 entera;
  - o si quedan menos de 15 instancias en 𝓘.

**Piloto (técnico):**
- Se ejecutan I1-I8 sobre las 50 cajas del piloto.
- `f51_analyze.py` se ejecuta de principio a fin con las etiquetas e1/e2 permutadas al azar (semilla fija): nulo por
  construcción.
- **No se calculan ni se miran los Δ del piloto con las etiquetas reales.**

---

## 13. Procedimiento y autorizaciones

1. **Este commit**: diseño, prerregistro y plan congelados. No hay runner ni sondas.
2. **Con autorización del usuario**:
   - implementar `f51_run.cpp` (runner de F4 más la sonda de E2) y `f51_analyze.py`;
   - compilar;
   - ejecutar I2 y el piloto;
   - escribir la enmienda F5-1-A con los hashes.
3. **Con autorización del usuario**: sondas principales, análisis con el `f51_analyze.py` de la enmienda e informe
   `F5-1_INFORME.md`.
4. Lo que no esté en este documento se etiqueta como **exploratorio** y no cambia el veredicto.
5. Los datos van a `data/` y `export/`: nunca se publican en git ni se borran.

---

## 14. Hashes congelados

`results/f51_plan/plan_hashes.txt`, generado por `python3 -I lsmear_f5/f51_plan.py lsmear_f5/results/f51_plan` desde
`experiments/`:

```
de6f3c88dfdb1a00c04ef7a79b4743cb5306d5ee9f68f87640eedd87e9badfc8  lsmear_f5/f51_plan.py
5a62d6a4bc79dcfbf118e98cd065cc6d8b829dc25671a2ebf34241d4672d0bd3  lsmear_f5/f50_lib.py
1167828355fb711b1e5dc95c473065b3e94fb62f59dd8a2c951aaefe92a21a29  lsmear_f4/f42_design/f42_lib.py
0f2438b4071bcfa3fb1b49940339f93ed8efb23fde38e10143e77d5f752fc487  inputs_manifest.csv
a38cb128ad1e2ce85bbc2bfac2f534221d6a039e5e56e3ed116b3abb745c9c8d  plan_main.csv
5f96068163d1725922cb318ba38ef5828928ef3aae6716ff32582b9b901c4d18  plan_pilot.csv
3be70f947e0d0379a707587065ceb23332d400d21856a3effaebd202e00efb8f  plan_instances.csv
7daca16193d898a64823f1f0f58aa7ed906f58973124b96c3a7a77a3b97f527c  run_stops.csv
acb2db285ce228fccdcac732166a84fdbd285390695609646a7e1b3922897d6f  pilot_stops.csv
7da8a292bf8ef2fea522396a89dd11ceb647a5c4a7ece74f2fd74d4f464ba14f  shared_prefix.csv
89125ef70b1fa74ed81aad24e0fc807a74a93efee51785369d297570d00deb6d  plan_summary.txt
5ff53647068de9874be688be92ac59d7aec2460d9ade8f976d554bc41931d9e4  instances_F5-1.txt
3d71758f8c449599ad5f9bf4a12098c474069ccfc0f6f76ade41c3ef42e43ad0  reserve_F5-2.csv
```

El hash de este documento y de `DISENO_F5-1.md` está en `HASHES_F5-1.txt`.
