# F4: V2-N (V2 con re-selección por umbral de error numérico). F4-0, F4-1 y F4-2

> **F4-2 (evaluación independiente, 2026-12-15): veredicto oficial INCONCLUSO.** Ver la sección siguiente. Lo que
> viene después de ella (desde "Rama `exp/lsmear-f4`…") es el informe de F4-0 y F4-1 tal como se escribió el
> 2026-12-14; donde dice "No se ejecutó F4-2", se refiere a ese momento.

## F4-2: evaluación independiente de V2-N (etapa 2). Veredicto: **INCONCLUSO**

### Qué se hizo y con qué garantías

- **Prerregistro**: `PREREG_F4-2.md` (v1 sha `0f10d461…`, commit `3583936`) + **enmienda 1** (§8bis, sha
  `b1f40668…`). La enmienda solo añade análisis descriptivos (D-1, D-2, D-3) y precisiones de implementación. No
  cambia la lista, ni P1-P6, ni V2-N.
- **Lista**: congelada en F4-2a, solo con V1 (`f42_design/frozen/`). E tiene 24 instancias: 16 E-diseño y 8
  E-adición, de 16 familias (12 nuevas). D2 tiene 8 instancias difíciles, de 8 familias (6 nuevas).
- **Antes** de cualquier corrida con V2 o V2-N:
  - se verificaron y registraron los sha256 de `prereg_hashes_f42_etapa2.txt`, que cubren el prerregistro, el
    arnés, las listas y `f42_analyze.py`;
  - `f42_analyze.py` se probó **solo con datos de F4-1**: cruces exactos con `f4_analyze.py` y `f40_verify.py`, y
    pruebas de perturbación;
  - todo eso se publicó en el commit `49f2eee`.
- **Binario**: el de `freeze_v2n.txt` (sha `87518382…`), comprobado al inicio de cada fase y anotado en
  `results/f42b_log.txt`.
- **Fases** (no se solapan):
  1. **Cronometrada E**, 00:54-01:04 UTC: 216 combinaciones; 15 instancias cortas repetidas hasta 5 veces
     (mediana).
  2. **Cronometrada D2**, 01:05-07:13 UTC: 72 corridas.
  3. **Con registro**, 07:13-08:52 UTC: 288 corridas.
  - Las cronometradas fueron **secuenciales**: una corrida a la vez, tríos con orden rotado y carga previa ≤ 1,10.
  - Las corridas con registro, en paralelo (4), solo alimentan el mecanismo, el control V-c y las alarmas.
- **Controles** (`results/f42b/summary.txt`): todos pasan.
  - 0 CRASH y 0 corridas faltantes;
  - repeticiones deterministas (estado, celdas, uplo y loup idénticos);
  - V-c: celdas cronometradas = celdas con registro en las 216 corridas que terminan en ambas;
  - las activaciones del registro dual coinciden con el contador.
- **Desviación operativa documentada**: la fase D2 se detuvo a propósito tras un trío completo (12 líneas) y se
  reanudó desacoplada, porque la herramienta corta las esperas a las 2 h. Hay una nota en `results/f42b_log.txt`. El
  trío interrumpido no se escribió y se repitió entero.
- **Nada se ajustó** después de ver resultados: ni V2-N ni los criterios. El análisis oficial es `f42_analyze.py`
  con el hash registrado. `f42_diag_N.py` es posterior a los resultados, **descriptivo** y no prerregistrado.

### Conjunto S y corridas no terminadas (confirmación de §8bis.2)

- **S** = las 24 instancias de E: V1 y V2-N resuelven las 3 semillas en todas, sin alarma X.
- **D2**: ningún brazo resolvió ninguna semilla (72/72 TIME_OUT a 300 s). Por eso D2 **no** entra en S. Se compara
  solo por la regla §6.8: resuelve > factible > brecha g, con banda de empate de 1 %.
- Ninguna celda de una corrida no terminada se comparó con otra.

### Criterios (semillas 1-3)

| | Valor | Umbral | ¿Cumple? |
|---|---|---|---|
| **P1** | GM_cells(S) = **0,968**, IC 95 % [0,884; 1,037], K = 16 familias | ≤ 0,95 y extremo sup. < 1 | **NO** |
| **P2** | GM_time(S) = 0,985 | ≤ 1,00 | sí |
| **P3** | 0 fallos nuevos; 0 instancias con R > 2; 0 con 1,5 < R ≤ 2 (máx. 1,441, ship-1) | 0 / 0 / ≤ 1 | sí |
| **P4** | familias ganadas: dualc1, ex5_3, ramsey (3); perdidas: launch, ship (2) | ganadas > perdidas | sí (3 > 2) |
| **P5** | familias nuevas: GM 0,951 (13 instancias) | ≤ 1,00 con ≥ 4 | sí |
| **P6** | D2: semillas resueltas V1 0 = V2-N 0; por instancia 2 victorias (harker, qp2), 3 derrotas (prolog, abel, water-abs), 3 empates | (a) ≥; (b) vict. ≥ derr. | **NO** (b) |
| **Alarma Y** | ninguna | vacía | sí |
| **Alarma V** | launch: x6, x7, x8 nunca bisecadas con V2-N (sí con V1 y V2), R = 1,220 | vacía | **NO** |
| **Alarma N** | 71 492 pares (decisión, x lineal) sobre ε; 7 088 filas estructuralmente lineales sobre ε; 0 rescates con x lineal | vacía | **NO** |
| **Alarma X** | ninguna | vacía | sí |

**Veredicto (§7)**: no es APOYADO, porque fallan P1 y P6 y hay alarmas V y N. Tampoco es NO APOYADO:
- GM < 1;
- P3 se cumple;
- en D2, V2-N no resuelve menos semillas que V1;
- no hay alarma X.

Por tanto, **INCONCLUSO**. Con solo las semillas 2 y 3 (sensibilidad), el veredicto es el mismo y ningún umbral
cambia de lado: P1 GM 0,961 [0,874; 1,031].

### V1, V2 y V2-N

| Comparación (24 instancias de E) | GM celdas | GM tiempo |
|---|---|---|
| V2/V1 | 0,966 | 0,986 |
| **V2-N/V1** (principal) | **0,968** | **0,985** |
| V2-N/V2 | 1,002 | 0,999 |

- **V2-N es V2 en 23 de 24 instancias de E**: mismas celdas en todas las semillas, sin activaciones. Solo actúa en
  launch (rescates en las 3 semillas; R(V2-N/V2) = 1,048) y, en D2, en water-abs semilla 3 (22 rescates). Lo que se
  mide como V2-N/V1 es casi por completo el efecto de V2.
- §9 (V2-N frente a V2): A = {launch, water-abs}, |A| = 2 < 3, así que **no es evaluable**.
- En 9 de las 24 instancias de E, V2-N y V1 hacen **el mismo árbol** (R = 1 exacto). En las otras 15:
  - 5 mejoran (R < 0,95): ex5_3_2 0,457; dualc1 0,739; ex2_1_10 0,880; ramsey 0,884; haverly 0,921;
  - 2 empeoran (R > 1,05): ship-1 1,441; launch 1,220;
  - 8 quedan entre medias.
- **D2** (sin resolver; brecha g a los 300 s):
  - harker: g baja de ≈ 1,66 a 0,84-1,11 en las 3 semillas;
  - qp2: mejora un 3-5 %;
  - prolog, abel y water-abs pierden. Algunas derrotas son por poco (1-3 %), justo por encima de la banda de empate
    del 1 %; otras son claras (abel s2 +16 %, water-abs s1 +8 %).
  - V2 y V2-N siguen el mismo árbol en D2, salvo water-abs s3. Sus diferencias de celdas son de velocidad, no de
    decisiones.

### Análisis descriptivos (§8bis.1; NO cambian el veredicto)

| | GM | IC 95 % | K |
|---|---|---|---|
| D-1: igual peso por familia | 0,959 | [0,847; 1,059] | 16 |
| D-2: solo familias nuevas | 0,951 | [0,815; 1,082] | 12 |
| D-3: sin la familia ex7_2 | 0,964 | [0,867; 1,044] | 15 |

- ex7_2 apenas pesa: aporta el 0,5 % de Σ ln R_i, y el cociente con la GM principal es 0,996.
- **Dejar una familia fuera**: sin **ex5_3**, una sola instancia (ex5_3_2, R = 0,457), la GM pasa a **1,001**. La
  mejora agregada depende casi entera de una instancia pequeña: 54-72 celdas con V1 y 24-38 con V2-N. Sin ship, la
  GM baja a 0,952; sin dualc1 sube a 0,980; sin launch baja a 0,959. El resto de recortes la mueven menos de
  ±0,005.

### Alarma N: de dónde sale (`results/f42b/diag_alarma_N.txt`, post hoc, descriptivo)

- Solo aparece en **dos instancias de D2, prolog y water-abs**, y en los **tres brazos** por igual, V1 incluido. El
  cálculo es pasivo. En las otras 30 instancias, 0 pares sobre ε.
- Ningún rescate de V2-N eligió una x lineal: prolog no tuvo rescates; water-abs s3 tuvo 22, ninguno con x lineal.
- Mecanismo. En estos LP, c_j = 0 para toda x (comprobado en los registros `.raw`). Entonces, para una x lineal,
  V2_j/w_j es el **residuo de estacionariedad** del LP con las duales de SoPlex. Ese residuo supera (R+2)·u·S:
  - en prolog, por un factor de mediana ≈ 500. En las decisiones inspeccionadas hay coeficientes de ~5·10³ y
    duales de ~2·10³;
  - en water-abs, por un factor de mediana ≈ 8;
  - en ambas, por factores de hasta 10¹³ cuando S_j ≈ 10⁻¹⁴: todas las duales de esa columna son ruido.
- La tasa global de ρ > (R+2)·u·S sube a **1,06 %** de las decisiones (0,214 % en F4-0). Casi todo viene de
  water-abs (16,6 %) y prolog (9,3 %).
- **Lectura**: el término (R+2) del error de SoPlex es una **estimación**, no una cota, y aquí falla. Las duales de
  SoPlex cumplen la estacionariedad con la tolerancia del propio SoPlex, no con precisión de redondeo. Solo
  2(m+4)·u·w·S está demostrado. En problemas así de mal escalados, el umbral ε de V2-N **no** separa con fiabilidad
  "ruido numérico" de "señal".

### Lectura crítica

1. **No hay evidencia de una mejora robusta de V2-N sobre V1.**
   - La GM de celdas (0,968) apunta a favor, pero el IC incluye 1.
   - Sin una sola instancia (ex5_3_2), la GM queda en 1,001.
   - En D2 el balance es desfavorable (2 victorias frente a 3 derrotas).
2. **V2-N no añade nada medible sobre V2** en este conjunto: actúa en 1 de 24 instancias de E. Donde actúa
   (launch), empeora frente a V2 (1,048) y frente a V1 (1,220), con variables que V2-N deja de bisecar (alarma V).
   Es el mismo patrón que bearing en F4-1: V2-N mejora a V2 cuando V2 cae en SSR, pero no lo lleva por debajo de V1.
3. **El supuesto numérico de V2-N no se sostiene en general** (alarma N): el umbral se apoya en una estimación del
   error de SoPlex que falla en dos instancias mal escaladas.
4. Lo que **sí** se puede decir: V2 (y por tanto V2-N) no produjo fallos nuevos, ni regresiones > 1,5 en E (la
   mayor, ship-1, 1,44), ni estados incompatibles. El tiempo total es neutro (0,985).
5. **Recomendación**: no promover V2-N ni presentarlo como mejora de LSmear. Si el equipo quiere seguir con la idea
   de V2, el diagnóstico apunta a dos frentes, que tendrían que decidirse **antes** de cualquier nueva medición y
   con instancias nuevas:
   - el desajuste de escala entre y (O(w)) y x (O(w²)), que ε no resuelve (§1.1-1.2). Aquí **no** hay evidencia de
     que explique ship-1 o launch: sus fracciones de y no suben;
   - un umbral que use la tolerancia real de SoPlex en lugar de (R+2).
   No los he probado; serían una variante nueva con su propio prerregistro.

### Archivos de F4-2

| Archivo | Contenido |
|---|---|
| `PREREG_F4-2.md` | Prerregistro + enmienda 1 (§8bis) |
| `prereg_hashes_f42.txt`, `prereg_hashes_f42_etapa2.txt` | Hashes de la v1 y de la etapa 2 (registrados antes de correr V2/V2-N) |
| `f42_design/` | Selección, auditorías y lista congelada (F4-2a) |
| `run_f42a.sh`, `run_f42b.sh`, `run_timing_f42.sh` | Cribado V1; fases de la etapa 2; medición secuencial con tríos rotados |
| `f42_analyze.py`, `f42_manifest.json` | Análisis oficial (§6-§9, §8bis) |
| `f42_diag_N.py` | Diagnóstico post hoc de la alarma N (descriptivo) |
| `results/f42a_*` | Cribado F4-2a |
| `results/f42b_timed_{E,D2}.tsv` | Corridas cronometradas (una línea por repetición) |
| `results/f42b_logged_{v1,v2,v2n}_{E,D2}.tsv` | Corridas con registro |
| `results/f42b_log.txt` | Horas, sha del binario, HEAD y carga de cada fase |
| `results/f42b/summary.txt` | Informe completo: controles, tablas, P1-P6, alarmas, D-1/D-2/D-3, sensibilidad, §9, mecanismo y modelo numérico |
| `results/f42b/criteria.json` | Criterios en formato máquina |
| `results/f42b/*.csv` | Por semilla, instancia y familia; D2; mecanismo; numérico; profundidad; factibles; variables |
| `results/f42b/diag_alarma_N.txt` | Salida de `f42_diag_N.py` |

**Respaldo** (`data/` y `export/` no se versionan):
- `./export_data.sh export` generó `export/f4_data_52b29f1ae.tar` (1,29 GB; 2238 registros, de ellos 1728 de
  `data/f42`; sha256 `f4c5feadbcda75b274a9cd5c3332fe594bd2370a1069884e89703b66edbab447`) y `export/MANIFEST.txt`.
- Prueba de restauración en un directorio aparte: pasan el sha del tar y los 2238 registros contra el manifiesto, y
  el conjunto de archivos es idéntico al de `data/`.
- Reproducir el análisis desde `experiments/`:
  `python3 -I lsmear_f4/f42_analyze.py lsmear_f4/f42_manifest.json lsmear_f4/results/f42b`.

---

- Rama `exp/lsmear-f4`, creada desde `exp/lsmear-f3` (`147d626`). Commiteada y publicada el 2026-12-14 con
  autorización del equipo, que aceptó el veredicto CONTINUAR. Ningún archivo de resultados ni de análisis cambió
  después de la medición.
- `variables`, `master` y las ramas `exp/lsmear-*` anteriores no se tocaron.
- Prerregistro escrito **antes** de implementar y de medir: `PREREG_F4.md`, con SHA-256 en `prereg_hashes.txt`
  (2026-12-14T02:47:43Z). No se modificó después.
- Origen de la idea: el análisis posterior, no prerregistrado, de F3 (`../lsmear_f3/post_guard/`). Por eso las 9
  instancias de F3 son de **desarrollo**, y F4-1 **no** es una evaluación independiente.
- Datos crudos: `data/`, en `.gitignore`. Se exportan con `export_data.sh`.
- No se ejecutó F4-2, no se implementó ninguna otra variante y no se ajustó ningún parámetro.

**Veredicto según los criterios prerregistrados (`PREREG_F4.md` §7): CONTINUAR.**
- Pasan la puerta F4-0, B1, B2, B3, G1, G2 y G3, sin alarmas.
- Según el prerregistro, eso solo autoriza a **preparar** el diseño de F4-2, sin ejecutarlo
  (`F4-2_DISENO.md`). No demuestra que V2-N sea una mejora general de LSmear. Las razones están en §0.7.

Resumen en una línea: en 8 de 9 instancias V2-N **es** V2, con el mismo árbol, y sus ganancias son las de F3. En
bearing, V2-N elimina el respaldo SSR y baja la regresión de V2 de 3,0× a 1,38× en celdas frente a V1, pero
bearing **sigue** siendo peor que con V1.

## 0. Resultados de F4-1 (81 corridas secuenciales cronometradas, 03:09-03:28 UTC)

**Control de calidad**:
- ningún CRASH; carga previa a cada corrida ≤ 1,26;
- posiciones equilibradas: 9/9/9 por brazo;
- **V-c**: celdas cronometradas = celdas con registro en las 69 corridas que terminan en ambas;
- V1 y V2 reproducen **exactamente** las celdas de F3 en las 45 corridas que terminan (21 de V1 y 24 de V2).

### 0.1 Por instancia

`R` = media geométrica de las razones por semilla, calculada cuando ambas corridas terminan. Celdas = media
geométrica de las 3 semillas.

| Estrato | Instancia | Resueltas V1/V2/V2-N | Celdas V1 | V2 | V2-N | R celdas V2-N/V1 | R tiempo V2-N/V1 | R celdas V2-N/V2 |
|---|---|---|---|---|---|---|---|---|
| H | ex2_1_7 | 3/3/3 | 2463 | 1847 | 1847 | 0,750 | 0,856 | 1,000 |
| H | ex2_1_8 | 3/3/3 | 1694 | 491 | 491 | 0,290 | 0,378 | 1,000 |
| H | ex2_1_9 | 3/3/3 | 5089 | 3397 | 3397 | 0,668 | 0,791 | 1,000 |
| H | **bearing** | 3/3/3 | 1902 | 5727 | 2626 | **1,381** | **1,398** | **0,458** |
| H | himmel16 | 3/3/3 | 3736 | 2499 | 2499 | 0,669 | 0,686 | 1,000 |
| L | ex8_5_1bis | 3/3/3 | 3873 | 3834 | 3834 | 0,990 | 0,978 | 1,000 |
| L | ex6_2_12 | 3/3/3 | 7836 | 7836 | 7836 | 1,000 | 0,982 | 1,000 |
| D | ex7_2_3 (60 s) | **0**/3/3 | 205 042 (límite) | 28 188 | 28 188 | — | — | 1,000 |
| D | sambal (60 s) | 0/0/0 | 21 841 (límite) | 21 868 | 22 363 | — | — | — |

**D, al límite de tiempo**:
- **ex7_2_3**: V1 agota los 60 s en las 3 semillas, con LB 4851 / 4851 / 6497 y brecha relativa 0,33 / 0,33 / 0,086.
  V2 y V2-N terminan en 8-11 s, con LB ≈ 7046. Es un efecto de **V2**: ya estaba en F3, con las mismas celdas.
- **sambal**: con V2-N, LB 2,954 / 2,971 / 3,046 frente a 2,896 / 2,892 / 2,991 con V1, más alta en las 3
  semillas. UB 4,1214 frente a 4,1155, apenas peor. Brecha relativa 0,283 / 0,279 / 0,261 frente a
  0,296 / 0,297 / 0,274. V2-N **no** se activa en sambal: la diferencia con V2 viene solo del tiempo.

Detalle por semilla (estado, celdas, tiempo, LB, UB y brecha) en `results/f4/summary.txt` y
`results/f4/per_seed.csv`.

### 0.2 Agregados

Media geométrica sobre las instancias en que ambas variantes terminan las 3 semillas.

| Conjunto | V2-N/V1 celdas | tiempo | V2/V1 celdas | tiempo | V2-N/V2 celdas | tiempo |
|---|---|---|---|---|---|---|
| H (n=5) | **0,669** | **0,755** | 0,782 | 0,818 | 0,856 | 0,923 |
| L (n=2) | 0,995 | 0,980 | 0,995 | 0,987 | 1,000 | 0,993 |
| las 7 que terminan | 0,749 | 0,814 | 0,838 | 0,863 | — | — |

V2-N/V2 vale 1,000 en celdas en las 7 instancias distintas de bearing donde ambas terminan, y no hay costo de
tiempo apreciable cuando no se activa: R tiempo V2-N/V2 entre 0,982 y 1,029. **Toda** la diferencia entre V2-N
y V2 está en bearing.

### 0.3 Mecanismo en bearing (corridas con registro; semillas 1 / 2 / 3, con 1 = 2: mismo árbol)

| | V1 | V2 | V2-N |
|---|---|---|---|
| bisecciones | 935 / 935 / 984 | 2891 / 2891 / 2810 | 1310 / 1310 / 1319 |
| camino 1 (LP) | 65 / 65 / 65 % | 19 / 19 / 20 % | 37 / 37 / 40 % |
| camino 8 (rescate V2-N) | — | — | 35 / 35 / 29 % |
| **camino 4 (SSR sin lvar)** | 9,8 / 9,8 / 6,7 % | **62 / 62 / 60 %** | **0 / 0 / 0 %** |
| camino 3 (LP no óptimo) | 25 / 25 / 28 % | 19 / 19 / 19 % | 28 / 28 / 31 % |
| fracción de y | 0,32 / 0,32 / 0,34 | 0,10 / 0,10 / 0,12 | 0,42 / 0,42 / 0,40 |

- **Activaciones de V2-N**: 464 / 464 / 383, el 100 % con rescate y ninguna cae a SSR.
  - Caso (a), ninguna candidata: 490 en total. Elige una x en 484 y y en 6.
  - Caso (b), solo y: 821. Elige **y en el 100 %**: el puntaje de y, O(w), supera siempre al de las x, O(w²),
    que ahora son admisibles. Mediana de 12 x por encima de ε por decisión.
- En la práctica, en el caso (b) V2-N bisecta y. Es lo mismo que V2 rechazaba con la regla `k==1 && y`, y lo que
  hacía V1 en la mayoría de esas cajas (ver `post_guard`: V1 elige y en 1639 de 1696).
- **Profundidad de las activaciones**: mediana 44 / 44 / 40 (IQR 38-48 / 36-44), mínimo 24, máximo 56 / 69. Los
  árboles llegan a 57 / 69. Ocurren en la parte profunda del árbol.
- **Celdas hasta el primer factible**:
  - V1: 1871 / 1871 / 1045;
  - V2: 5783 / 5783 / 5621;
  - V2-N: 2621 / 2621 / 2639.

  En bearing el primer punto factible aparece en la **última** bisección, salvo V1 s3. Casi todo el costo de
  bearing es encontrar un factible, y el loup final se alcanza justo al terminar.
- **Predicción** del prerregistro, sin activaciones fuera de bearing: **se cumple**. En las otras 8 instancias
  V2-N produce exactamente el árbol de V2.

### 0.4 ¿Hay exceso de bisecciones de y?

- **Fracción de y por profundidad** (V2-N frente a V1, semillas juntas):

  | Profundidad | 0-10 | 11-20 | 21-30 | 31-40 | 41-60 | >60 |
  |---|---|---|---|---|---|---|
  | V2-N | 0,23 | 0,52 | 0,55 | **0,34** | **0,46** | 0,30 |
  | V1 | 0,23 | 0,49 | 0,57 | 0,19 | 0,29 | 0,19 |

  V2-N bisecta y más que V1 en la parte profunda (31-60). En total: 0,41 frente a 0,33.
- La alarma (Y) prerregistrada exige ≥ 50 % y R > 1,05. Bearing tiene R = 1,38 pero 41 % de y, así que **no
  salta**. Queda a 9 puntos del umbral.
- ¿Explica ese exceso el 38 % de celdas que bearing todavía pierde frente a V1? Este diseño no puede decirlo. Es
  una hipótesis plausible, **no** comprobada.
- En las otras 8 instancias la fracción de y de V2-N es la de V2: no hay efecto propio de V2-N.

### 0.5 Variables originales ignoradas

Ninguna es "nueva con V2-N" en una instancia que empeore, así que la alarma (V) no salta. Pero **V2 y V2-N**, que
coinciden ahí, nunca bisectan variables que V1 sí bisecta:
- ex2_1_7: x0 y x1 (V1 les dedica 3 %);
- ex2_1_8: x3, x11, x22 y x23 (1-8 %).

En las dos instancias, con **menos** celdas. Es la consecuencia esperada de V2: una x solo lineal nunca gana por
el LP. Conviene vigilarlo en F4-2, por ejemplo en problemas donde haya que partir variables lineales.

### 0.6 Criterios (`results/f4/summary.txt`)

| Criterio | Valor | Umbral | ¿Cumple? |
|---|---|---|---|
| Puerta F4-0 | todas las pruebas | — | sí |
| **B1**: camino 4 de bearing con V2-N | 0 / 0 / 0 % | ≤ 15 % en las 3 | sí |
| **B2**: celdas de bearing V2-N/V1 | 1,401 / 1,401 / 1,340; GM 1,381; máx 1,401 | GM ≤ 1,5; máx ≤ 2,0 | sí |
| **B3**: tiempo de bearing V2-N/V1 | 1,419 / 1,403 / 1,374; GM 1,398 | ≤ 1,5 | sí |
| Hipótesis de bearing | B1, B2 y B3 | — | **CONFIRMADA** (en el sentido prerregistrado) |
| **G1** | GM_cells(H) 0,669; GM_time(H) 0,755; R(V2-N/V2) = 1,000 en ex2_1_7/8/9 y himmel16 | ≤ 0,90; ≤ 0,95; ≤ 1,05 | sí |
| **G2** | sin r > 1,5 en las 3 semillas; sin TIME_OUT nuevo; GM_cells(L) 0,995; sambal: LB de V2-N más alta; ex7_2_3: 3 resueltas frente a 0 | — | sí |
| **G3** | 7 instancias: GM_cells 0,749; GM_time 0,814 | ≤ 0,95; ≤ 1,00 | sí |
| Alarmas Y y V | ninguna | — | sí |

### 0.7 Lectura crítica: qué muestra F4-1 y qué no

1. **La hipótesis de bearing se confirma en sentido estricto**: al quitar el respaldo SSR (62 % → 0 %), las
   celdas bajan 54 % frente a V2 (R 0,458) y el tiempo 34 % (R 0,66). Reducir el respaldo sí se tradujo en
   rendimiento, no solo en un cambio de estrategia.
2. **Pero bearing sigue perdiendo frente a V1**: 1,38× en celdas y 1,40× en tiempo. Pasa B2 y B3 porque el umbral
   prerregistrado era 1,5. V2-N **mitiga** la regresión de V2; no la elimina. V1 también usa SSR (6,7-9,8 %) y es
   mejor, así que la diferencia restante está en la **calidad** de las decisiones con LP, no en el respaldo.
3. **El aporte propio de V2-N se limita a una instancia.** En las otras 8, V2-N ≡ V2, y G1 y G3 reflejan las
   ganancias de V2 ya vistas en F3. Esas ganancias se midieron en las instancias que **motivaron** V2: el estrato H
   se eligió por los muchos cambios de ganador de V2 en F2a. Hay sesgo de selección.
4. **Las semillas no son independientes**: en bearing, himmel16, ex6_2_12 y ex7_2_3 (V2/V2-N), dos de las tres
   semillas dan el mismo árbol (bearing: s1 = s2). En bearing hay en realidad 2 árboles distintos por brazo, no 3.
5. **Sobre ε**:
   - es seguro en lo que pudo comprobarse: C1 sin excepciones, con máximo 0,025·ε en x lineales;
   - pero el término `R+2` para SoPlex **no** es una cota: se excede en el 0,21 % de las decisiones (§3),
     aunque nunca donde V2-N actúa.
6. **Conclusión**: los datos justifican una evaluación **independiente** (F4-2). No justifican afirmar que V2-N
   sea una mejora robusta de LSmear.

## 1. Qué es V2-N

V2 (F3) puntúa cada variable con `V2_j = w_j · mag(π_row_j + r_j + Σ_i d_i J_ij)`. Ese puntaje mide:
- para las x originales, solo la **no linealidad**: `Σ d_i (J_ij − a_ij)`, que es O(w²);
- para y, `w_y`, que es O(w).

En cajas pequeñas las x quedan bajo el umbral absoluto `1e-10` de LSmear. Entonces y queda sola o no hay
candidatas, y la decisión cae al respaldo SSR. Eso es lo que pasa en bearing (F3: 62 % de bisecciones por SSR).

V2-N cambia **solo** ese caso:

1. **Primera pasada**: V2 sin modificaciones.
2. **Activación**: si la caja está acotada, el LP es óptimo (k ≥ 2, costos reducidos leídos) y la primera pasada
   devuelve −1, es decir: (a) ninguna candidata, o (b) solo y.
3. **Segunda pasada**: las mismas variables elegibles y los mismos puntajes, sin otro LP. j es candidata si
   `V2_j > ε_j` (para y, además, `LP min > y.lb`). Se toma el argmax, con la misma regla `k==1 && y → −1`. Si
   sigue en −1, se usa SSR, como siempre.

### 1.1 Umbral (fijado en `PREREG_F4.md` §2.4 antes de implementar; no se cambió)

    ε_j = (2m + R + 10) · u · w_j · S_j,        u = 2⁻⁵³
    S_j = |c_j| + |π_row_j| + |r_j| + Σ_{r ∈ filas de restricción del LP} |π_r| · mag(J_{i(r) j})

- `m`: restricciones del sistema extendido.
- `R`: filas del LP.
- `π_r`: dual de SoPlex de cada fila. Las dos filas de una igualdad cuentan por separado.
- `r`: costos reducidos.
- `c`: costo del LP.
- `J`: jacobiano intervalar de la caja.

### 1.2 Qué está demostrado y qué no

| Fuente de error | Estado | Término de la constante |
|---|---|---|
| **E1**: redondeo de nuestro cálculo intervalar del puntaje (suma recursiva de m+2 términos y producto por w) | **Cota demostrada**, bajo estos supuestos: IEEE binary64, redondeo dirigido ≤ 2u por operación, sin desbordamiento ni subdesbordamiento. El error solo agranda el puntaje | `2(m+4)` |
| **E2**: residuo de estacionariedad `ρ_j = c_j − π_row_j − r_j − Σ d_i a_ij` de los datos de SoPlex | **Sin cota demostrada**. SoPlex no recalcula `r = c − Aᵀπ`: devuelve vectores internos actualizados, desescalados y quizá reconstruidos tras la presolución. Se modela como `(R+2)·u·S_j`, lo que valdría si r se recalculara | `R + 2` |

La validación de E2 es **empírica**: prueba C1 (§3) y la distribución registrada de `ρ_j/(u·S_j)`.

ε **no** decide si la no linealidad es "importante". Solo separa un puntaje que no puede explicarse por
redondeo de uno que sí. Tampoco corrige el desajuste de escala entre y, O(w), y las x, O(w²).

## 2. Implementación (`git diff 147d626 -- src`: 5 archivos)

| Archivo | Cambio |
|---|---|
| `ibex_LSmear.h` | `set_v2_noise_floor(bool)` (falso por defecto; sin efecto si V2 está apagada), campo `v2_noise_floor`, contadores pasivos `nb_v2n_act`, `nb_v2n_win` y `nb_v2n_y` |
| `ibex_LSmear.cpp` | Primera pasada sin cambios: guarda el puntaje V2 y la elegibilidad solo si V2-N está activa. Segunda pasada solo con `lvar == −1` y LP óptimo: lee los duales por fila ya almacenados (`not_proved_dual_sol`) y el costo; no hay LP adicional. La correspondencia fila→restricción (`nb_lctrs`) se guarda también con V2-N activa. Un rescate se registra en E1 con el camino 8 y los puntajes de la segunda pasada |
| `ibex_BisectionLog.h` | Camino nuevo `PATH_LSMEAR_LP_V2N = 8` |
| `ibex_LSmearDualLog.{h,cpp}` | Cálculo **pasivo e independiente** de ε y de la segunda pasada, en cualquier brazo. Archivos nuevos `.v2n.csv` (una fila por decisión con LP) y `.v2nvar.csv` (muestreado como `.var`). Los archivos `.dec/.var/.raw` no cambian |

No cambian:
- el LP, la elegibilidad, el filtro `> 1e-10` de la primera pasada y la regla de y;
- el respaldo SSR;
- los contractores, el buffer, la regla de división y los criterios de parada;
- C1, que sigue apagado (`f4_run` no lo expone).

Detalle de instrumentación, sin efecto sobre las decisiones: si la segunda pasada se ejecuta pero no encuentra
variable, el registro E1 conserva los puntajes de la primera pasada; SSR los reemplaza de todos modos.

### Arnés

| Archivo | Para qué |
|---|---|
| `f4_run.cpp` | Copia de `f3_run.cpp` con `--v2n` (implica `--v2`). La línea RESULT añade `v2n`, `lsm_v2n_act`, `lsm_v2n_win` y `lsm_v2n_y` |
| `run_f4.sh` | Corridas en paralelo, sin cronometrar (identidad y registros) |
| `run_timing.sh` | Tríos V1/V2/V2-N secuenciales, con el orden rotado según `k mod 3` |
| `f40_verify.py` | Pruebas F4-0 |
| `f4_analyze.py` | Métricas y criterios de F4-1, tal como se prerregistraron |
| `freeze.sh` | Genera `freeze_v2n.txt` |
| `f4_toy.cpp`, `toys/` | Ejemplos calculables a mano (`toys/README.md`) |
| `export_data.sh` | Respaldo |

## 3. F4-0: verificaciones (todas pasan; `results/f40_verify.txt`)

| Prueba | Resultado |
|---|---|
| **I1**: sin opciones frente a la base A (lbhist) | 57/57 idénticas (estado, celdas, loup, uplo, precisiones, punto) |
| **I1b**: V1 con registros frente a F2a | 27/27. H y L: E1, `.dec`, `.var` y `.raw` idénticos byte a byte. D: prefijo común idéntico |
| **I2**: V2 frente a la verificación de F3 | 27/27, con el mismo criterio |
| **I3**: V2-N frente a V2 | 27/27. Bearing: registros idénticos hasta el primer rescate (decisión 81, 81 y 180; fila E1 93, 93 y 202), donde aparece el camino 8. Las otras 24 corridas no se activan: idénticas completas (H, L) o en prefijo (D) |
| **I4**: V2-N activo frente al cálculo pasivo | 27/27. En **todas** las decisiones, elección activa = predicción pasiva, y primera pasada = ganador V2 pasivo. Contadores = registro. Filas E1 de camino 8 = rescates, con la misma variable. En el primer rescate de bearing, la predicción registrada en la corrida V2, sobre la misma caja, es la elección activa (13, 13 y 0) |
| **C1**: ceros estructurales | Ver detalle abajo. **(a)** ninguna x con `lin_r` supera ε; **(b)** ninguna x estructuralmente lineal; **(c)** ningún rescate elige una x lineal |
| **C2**: costos reducidos | `lsm_v2_rc_fail = 0` en las 54 corridas V2 y V2-N |
| **T**: toys | 3/3 iguales al cálculo a mano (`toys/README.md`) |

Detalle de C1, sobre 272 408 decisiones con LP de las 81 corridas con registro:
- (a) 527 635 pares (decisión, x con `lin_r`): **0** por encima de ε; máximo `V2/ε` = 0,025.
- (b) 35 594 filas muestreadas de x estructuralmente lineales: **0** por encima de ε; máximo `V2/ε` = 0,011.
- (c) 1311 rescates: **0** eligen una x lineal.

**Límite del modelo E2 (hallazgo que se informa, no se corrige):**
- `ρ_j/(u·S_j)` tiene mediana 0,016·(R+2) y percentil 99 de 0,25·(R+2), tomando el máximo por decisión.
- Supera `R+2` en **583 de 272 408 decisiones (0,21 %)**, con máximo 374·(R+2), en bearing s3 con V1. Todas las
  violaciones ocurren en variables **no lineales** que ya superaban ε (V2/ε > 1 en las filas muestreadas).
- Ninguna violación ocurre en una decisión donde V2-N se activa, ni en una x lineal: el máximo para las x con
  `lin_r` es 0,056·(R+2).
- Conclusión: el término `R+2` **no** es una cota de las inconsistencias de SoPlex, y así lo dice el
  prerregistro: era un modelo. En estas 9 instancias bastó para lo que importa, no crear candidatas falsas. Para
  otras instancias no hay garantía.

**Predicción del prerregistro**: V2-N no se activa fuera de bearing. Se **cumple** en las corridas con registro:
0 activaciones en las 24 corridas de las otras 8 instancias.

Congelamiento antes de medir: `freeze_v2n.txt` (2026-12-14T03:08:58Z). Contiene el sha del diff de `src`
contra `147d626`, el sha del binario y los sha del arnés, incluidos `f40_verify.py` y `f4_analyze.py`.

## 4. Recomendación sobre F4-2 (no autorizada; no se ejecutó)

Pasar a una evaluación independiente **sí**, con el diseño de `F4-2_DISENO.md`:
- instancias nunca evaluadas con V2 ni con V2-N, más un estrato difícil;
- selección y congelamiento solo con datos de V1;
- las 9 instancias de F3 excluidas y no acumuladas.

**No** recomiendo promover V2-N a comportamiento por defecto ni presentarlo como mejora: el apoyo actual viene de
instancias de desarrollo, y en la única donde V2-N cambia algo, sigue perdiendo frente a V1.

## 5. Reproducir

Desde `experiments/lsmear_f4`, con `B=<prefijo de instalación>` y `bin=<carpeta de binarios>` (rutas absolutas).

Las corridas de F4-0 y F4-1 se lanzaron exactamente con `run_f40_all.sh <f4_run>` y `run_f41_all.sh <f4_run>`.
Esos scripts ejecutan los comandos que se detallan abajo.

Compilar IBEX (Release, SoPlex, GAOL) y los programas:

```bash
cmake -S ../.. -B build-f4 -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DINTERVAL_LIB=gaol -DCMAKE_INSTALL_PREFIX=$B
```

```bash
cmake --build build-f4 -j4 && cmake --install build-f4
```

```bash
make IBEX_F4=$B OUT=$bin f4_run f4_toy
```

F4-0: identidad (I1), corridas con registro de los tres brazos y verificación:

```bash
./run_f4.sh $bin/f4_run instances_A.txt "1 2 3" 300 results/identity_off_A.tsv 4
```

```bash
EXTRA="--v2n" E1DIR=data/v2n/e1 DUALDIR=data/v2n/dual ./run_f4.sh $bin/f4_run instances_H.txt "1 2 3" 300 results/logged_v2n_H.tsv 4
```

(lo mismo con `EXTRA=""`/`"--v2"` → `v1`/`v2`, y con `instances_L.txt` (300 s) e `instances_D.txt` (60 s))

```bash
python3 -I f40_verify.py results/f40_verify.txt
```

Congelar y medir (secuencial; los tríos siguen numerándose: H empieza en 0, L en 15, D en 21):

```bash
./freeze.sh $bin/f4_run > freeze_v2n.txt
```

```bash
./run_timing.sh $bin/f4_run instances_H.txt "1 2 3" 300 results/f4_timing_H.tsv 0
```

```bash
./run_timing.sh $bin/f4_run instances_L.txt "1 2 3" 300 results/f4_timing_L.tsv 15
```

```bash
./run_timing.sh $bin/f4_run instances_D.txt "1 2 3" 60 results/f4_timing_D.tsv 21
```

```bash
python3 -I f4_analyze.py results/f4
```

Toys: ver `toys/README.md`.

## 6. Archivos de resultados

| Archivo | Contenido |
|---|---|
| `results/f40_verify.txt` | Salida de F4-0 |
| `results/toys_output.txt` | Salida de los toys |
| `results/identity_off_A.tsv` | Corridas de I1 |
| `results/logged_*.tsv` | Corridas con registro |
| `results/f4_timing_{H,L,D}.tsv` | Corridas cronometradas |
| `results/f4_timing_log.txt` | Horas y sha del binario de la medición |
| `results/f40_runs_log.txt` | Horas de las corridas de F4-0 |
| `results/f4/summary.txt` | Informe completo del análisis |
| `results/f4/per_seed.csv` | Una fila por (instancia, semilla) |
| `results/f4/per_instance.csv` | Una fila por instancia |
| `results/f4/runs.csv` | Una fila por corrida |
| `results/f4/mechanism.csv` | Caminos, fracción de y y activaciones |
| `results/f4/activation_depth.csv` | Profundidad de las activaciones |
| `results/f4/feasible.csv` | Celdas hasta el primer factible |
| `results/f4/ignored_vars.csv` | Variables ignoradas |
| `results/f4/var_share.csv` | Reparto de bisecciones por variable |

## 7. Respaldo (`data/` y `export/` no se versionan)

`./export_data.sh export` genera en `export/`:

| Archivo | Contenido | sha256 |
|---|---|---|
| `f4_data_147d62685.tar` (116,7 MB) | `data/` completo: 510 registros `.csv.gz`/`.jsonl.gz` + `data/MANIFEST.txt` | `698f9b8ee315aa66df73f9d9aeacea48013d213812f0a86d5443872aae6d3c5c` |
| `f4_worktree_147d62685.tar.gz` | Instantánea del código sin commit: `worktree.patch` (diff de `src/` contra 147d626) + `experiments/lsmear_f4/` sin `data/` ni `export/` + `HEAD.txt` | en `export/f4_worktree_147d62685.tar.gz.sha256` (el archivo contiene este README, así que no puede citar su propio hash) |
| `MANIFEST.txt` | sha256, tamaño y ruta de cada registro | |

Prueba de restauración hecha en un directorio aparte (2026-12-14). Pasó todo:
- `sha256sum -c` de los dos archivos;
- extracción del tar de datos y verificación de los 510 registros contra el manifiesto;
- `git archive 147d626` + `git apply worktree.patch` + archivos no versionados: los 5 archivos de `src/bisector` y todo `experiments/lsmear_f4/` (salvo `data/`, `export/`) son idénticos byte a byte a los del árbol de trabajo.

Procedimiento: ver la cabecera de `export_data.sh`.
