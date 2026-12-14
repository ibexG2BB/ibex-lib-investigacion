# F3: LSmear canónico (V2), piloto activo de diagnóstico

Rama `exp/lsmear-f3`, creada desde `exp/lsmear-f2` (commit `857f855`, publicado). Commits y push autorizados por
el equipo después de revisar los resultados. `variables`, `master`, `exp/lsmear-lbhist`, `exp/lsmear-e2` y
`exp/lsmear-f2` no se tocaron.

**Veredicto (aceptado por el equipo tras la revisión, 2026-12-14; no se modifica):**
- F3, V2 (LSmear canónico): **INCONCLUSO** según los criterios prerregistrados. Fallan C3 y C4, ambos por
  bearing.
  - Cumple: GM_cells(H) 0,782; GM por semilla 0,79 / 0,78 / 0,78; GM_time(H) 0,819; sin daño en L ni en D.
  - Falla: bearing es 3× peor en las 3 semillas.
- V2 queda como **opción experimental desactivada por defecto** (`set_canonical_v2(false)`). No es una mejora
  demostrada.
- El equipo considera los resultados lo bastante interesantes para seguir estudiando el fallo de bearing. Eso
  se hará en una fase aparte, con un prerregistro nuevo. Este veredicto, los criterios y los resultados de F3
  no cambian.

- Prerregistro escrito antes de implementar y de correr: `PREREG_F3.md`. Su SHA-256 está en `prereg_hashes.txt`
  (2026-12-14T00:49:51Z).
- Congelamiento del código antes de medir: `freeze_v2.txt` (2026-12-14T01:01:07Z).
- Datos crudos (registros de verificación): `data/`, en `.gitignore`. Se exportan con `export_data.sh` (§9).
- V2 **no** se combina con C1: `f3_run` no expone `--c1`, así que C1 queda apagado por construcción.
  Tampoco se combina con ninguna otra variante.
- No se ejecutaron F2c ni F2d y no se ajustó ningún parámetro.

## 1. Qué es V2 (resumen; la explicación completa está en `PREREG_F3.md` §2)

El LP de LSmear tiene cada cota dos veces: como fila de cota y como cota de columna. Esto es un diseño del
envoltorio de LP (`lp_lib_wrapper/soplex/ibex_LPLibWrapper.cpp:279-286`). El multiplicador total de la cota j,
`μ_j = π_row_j + r_j`, queda en una u otra copia según la base de SoPlex.

LSmear original solo usa `π_row_j`:

    V1_j = w_j · mag( π_row_j + Σ_i π_i J_ij )
    V2_j = w_j · mag( π_row_j + r_j + Σ_i π_i J_ij )      (multiplicador de cota completo)
    V3_j = w_j · mag( Σ_i π_i (J_ij − a_ij) )             (solo no linealidad)

- Por estacionariedad (`c = Aᵀπ + r`):
  - para las variables originales, `V2 = V3` (c_j = 0);
  - para y, `V2_y = V1_y = w_y` y `V3_y = 0`.
- V3 cambia más el ganador que V2 (F2a: 9,4 % contra 5,7 %) **solo** por y: V3 nunca bisecta el objetivo.
- Para una x solo lineal, `V2 = 0`. Las decisiones sin candidata siguen yendo al respaldo SSR, sin cambios.
- Información que se pierde: V2 cancela entera la parte lineal del gradiente lagrangiano, incluida la "presión
  de cota" `|μ_j|`. V1 la incluía en una fracción arbitraria.

## 2. Implementación (`git diff 857f855 -- src`: 2 archivos, +32/−1)

| Archivo | Cambio |
|---|---|
| `src/bisector/ibex_LSmear.h` | `set_canonical_v2(bool)` (falso por defecto = original), campo `canonical_v2`, contador `nb_v2_rc_fail`. |
| `src/bisector/ibex_LSmear.cpp` | Con V2 activo y LP óptimo: lee una vez los costos reducidos del LP ya resuelto (`not_proved_reduced_costs`, F2; sin LP adicional). El puntaje de cada variable elegible empieza en `Interval(π_row_j) + r_j`, con las mismas operaciones y el mismo orden que el cálculo pasivo de F2a (`ibex_LSmearDualLog.cpp:221-222`). Si no se pueden leer los costos reducidos, la decisión va al respaldo SSR, con contador. |

No cambian:
- el LP (getdual) ni la omisión de la fila objetivo (C1 apagado);
- la elegibilidad, el filtro `> 1e-10`, la condición de y y la regla `k==1 && y`;
- el respaldo SSR;
- los contractores, la regla de división, el buffer y los criterios de parada.

Runner `f3_run.cpp`:
- opciones: `--v2`, `--log` y `--dual-log` (estas dos solo en corridas de verificación);
- la línea RESULT incluye `v2` y `lsm_v2_rc_fail`.

## 3. Verificación (antes de medir; `results/identity_summary.txt`, `results/verify_v2.txt`)

| Prueba | Resultado |
|---|---|
| I1: IBEX sin modificar (`lbhist/results/base_A.tsv`) vs `f3_run` sin `--v2` | 57/57 idénticas |
| I2: igual, con `--log --dual-log` | 57/57 idénticas; los 228 registros (57 E1 y 171 duales), descomprimidos, son idénticos byte a byte a los de F2a |
| V-a: V2 activo con registros, 9 instancias × 3 semillas | la variable elegida es igual al ganador V2 pasivo (misma caja, mismo LP) en 80 742/80 742 decisiones; el puntaje activo es igual **bit a bit** al V2 pasivo en 75 429/75 429 decisiones con LP |
| V-b: contra las cajas de F2a | 27/27 corridas recorren las mismas cajas que F2a hasta la primera decisión en que F2a registró V1 ≠ V2 (d*). En d*, V2 activo elige exactamente el `v2_win` pasivo de F2a. Sin d* (ex6_2_12 y ex8_5_1bis s1/s3), el registro entero coincide |
| V-c: celdas de la corrida de verificación = celdas de la corrida cronometrada (V2, terminadas) | 24/24 |

Ninguna corrida tuvo fallos de lectura de los costos reducidos (`lsm_v2_rc_fail = 0`).

## 4. Piloto (diagnóstico, no evaluación independiente)

Muestra prerregistrada de 9 instancias de A ∪ B, en 7 familias. Todas se usaron en E1, E2, F1 y F2, así que no
son independientes.

| Estrato | Instancias |
|---|---|
| H, muchos cambios de ganador en F2a | ex2_1_7, ex2_1_8, ex2_1_9, bearing, himmel16 |
| L, pocos o ningún cambio | ex8_5_1bis, ex6_2_12 (control) |
| D, difíciles, 60 s | ex7_2_3, sambal |

Medición:
- un mismo binario: V1 = sin `--v2`, V2 = `--v2`; C1 apagado en ambas;
- 3 semillas, pares alternados, una corrida a la vez y sin otros trabajos;
- 54 corridas entre 2026-12-14T01:01:17Z y 01:14:37Z, unos 13 min frente a un presupuesto máximo de 3,7 h;
- ninguna CRASH.

### 4.1 Resultado por semilla (`results/f3/summary.txt`, `per_seed.csv`)

| Instancia | Celdas V1 (s1;s2;s3) | Celdas V2 | Razón de celdas R | Razón de tiempo | Signo por semilla |
|---|---|---|---|---|---|
| ex2_1_7 | 2460;2400;2530 | 1974;1770;1804 | 0,750 | 0,845 | − − − |
| ex2_1_8 | 1850;1612;1630 | 512;456;506 | **0,290** | 0,372 | − − − |
| ex2_1_9 | 5010;5192;5068 | 3366;3438;3388 | 0,668 | 0,780 | − − − |
| bearing | 1870;1870;1968 | 5782;5782;5620 | **3,011** | 2,136 | + + + |
| himmel16 | 2782;4330;4330 | 1882;2880;2880 | 0,669 | 0,703 | − − − |
| ex8_5_1bis (L) | 3782;3906;3934 | 3782;3788;3934 | 0,990 | 1,012 | = − = |
| ex6_2_12 (L, control) | 7840;7834;7834 | idénticas | 1,000 | 0,991 | = = = (árbol idéntico) |

Estrato D (límite de 60 s):

| Instancia | V1 | V2 |
|---|---|---|
| ex7_2_3 | TIME_OUT en las 3 semillas (225 000–253 000 celdas; brechas 2417, 2417 y 613) | **SUCCESS** en las 3: 31 834, 31 834 y 22 102 celdas, en 10,5 / 9,9 / 7,1 s; brecha 7,05, dentro de la precisión pedida |
| sambal | TIME_OUT en las 3 | TIME_OUT en las 3 |

En sambal:

| Semilla | LB V1 | LB V2 | UB V1 | UB V2 |
|---|---|---|---|---|
| 1 | 3,0145 | 3,0157 | 4,0509 | 4,1094 |
| 2 | 3,0074 | 3,0157 | 4,0509 | 4,1094 |
| 3 | 3,0502 | 3,0857 | 4,1188 | 4,0740 |

La LB es mayor con V2 en las 3 semillas. La UB es peor en 2 semillas y mejor en 1, y la brecha resulta mixta.

### 4.2 Criterios prerregistrados (PREREG_F3.md §7)

| Criterio | Valor | ¿Cumple? |
|---|---|---|
| C1. GM_cells(H) ≤ 0,90 | **0,782** | sí |
| C2. Por semilla: GM sobre H ≤ 1,00 en todas y ≤ 0,95 en al menos 2 | 0,792 / 0,778 / 0,776 | sí |
| C3. GM_cells(bearing, himmel16) ≤ 1,00 (que no dependa solo de ex2_1) | **1,419** | **no** |
| C4. Gana ≥ 3 de 5 en H; ninguna > 1,5× peor en las 3 semillas; ningún TIME_OUT nuevo | gana 4/5, pero **bearing es 3× peor en las 3 semillas** | **no** |
| C5. GM_time(H) ≤ 0,95 | 0,819 | sí |
| C6. GM_cells(L) ≤ 1,05; en D ninguna LB peor en las 3 semillas | 0,995; ninguna | sí |
| Cerrar si GM_cells(H) ≥ 0,95 | 0,782 | no |

**Veredicto prerregistrado: INCONCLUSO.** No se cumplen C3 y C4, ambos por bearing. No corresponde CONTINUAR ni
CERRAR.

Una alta frecuencia de cambios de variable no se usó como evidencia. De hecho, bearing tenía en F2a una tasa de
cambio menor (25 %) que las ex2_1_* y es la instancia que empeora.

### 4.3 Descriptivo planificado

- **Tiempo frente a árbol.**
  - Tiempo por celda V2/V1: 1,047 en H y 1,007 en L.
  - Control ex6_2_12: árbol idéntico en 3/3 semillas y razón de tiempo 0,991 (0,966–1,023). El costo de leer
    los costos reducidos es indistinguible del ruido.
  - La reducción de tiempo en H (0,82) viene de tener menos celdas. El costo por nodo sube un poco, lo que es
    compatible con nodos menos profundos (más grandes) o con costos fijos repartidos en menos celdas; no se
    separó.
- **Mecanismo** (registros E1: V1 = corridas de F2a, V2 = corridas de verificación; `results/f3/mechanism.csv`):

  | Instancia | Bisecciones con LP (V1 → V2) | Respaldo SSR "sin candidata" | y elegida | Profundidad media |
  |---|---|---|---|---|
  | ex2_1_7 | 100 % → 100 % | 0 → 0 | 8,0 % → 14,5 % | 19,8 → 12,1 |
  | ex2_1_8 | 100 % → 100 % | 0 → 0 | 7,9 % → 16,5 % | 19,7 → 9,6 |
  | ex2_1_9 | 100 % → 100 % | 0 → 0 | 2,9 % → 10,3 % | 29,2 → 24,8 |
  | himmel16 | 99,9 % → 100 % | 0 → 0 | 8,8 % → 10,2 % | 14,5 → 13,2 |
  | **bearing** | **65,1 % → 19,2 %** | **8,8 % → 61,8 %** | 32,6 % → 10,7 % | 28,3 → 47,2 |
  | ex7_2_3 (60 s) | 15,7 % → 21,8 % | 0,8 → 0 | 0,1 % → 1,7 % | 65,4 → 22,6 |

### 4.4 Análisis no planificados (agregados después de ver los resultados; no cambian el veredicto)

`results/f3/unplanned_bearing.txt`:

- En bearing con V2, el 76,4 % de las decisiones con LP óptimo no tienen ganador (V1: 11,9 %).
  - En el 93 % de esos casos (4 941 de 5 313), y es la **única** candidata, y la regla `k==1 && y` manda al
    respaldo SSR.
  - En esas decisiones, el mayor puntaje V2 de una x es muy pequeño, pero no 0:
    - mediana 2,4e-13, máximo 9e-11;
    - siempre por debajo del umbral absoluto `1e-10` de LSmear (`ibex_LSmear.cpp:174`);
    - las cajas son pequeñas (ancho máximo mediano 3e-4).
  - Con V1, en esas mismas situaciones, las x tienen puntajes de orden 1e-8, gracias a la parte `r_j`.
- Escala de los puntajes (pendiente log-log del puntaje frente al ancho, x elegibles muestreadas):
  - V2: 1,84 (bearing) y 2,08 (ex2_1_8);
  - V1: 1,67 y 1,26.

  Es decir, **V2 es de segundo orden en el ancho (∝ w²)**: mide un error de linealización. V1 mezcla un término de
  primer orden (`w·|r_j|`). El puntaje de y es `w_y`, de primer orden en las dos variantes.

## 5. Respuestas

1. **¿V2 reduce realmente las celdas?** Sí en 4 de las 5 instancias H, en las 3 semillas:
   - ex2_1_8: −71 %;
   - ex2_1_7, ex2_1_9 y himmel16: −25 a −33 %.

   Además, resolvió ex7_2_3 en unos 10 s, donde V1 no termina en 60 s. Pero **triplica** las celdas en bearing,
   en las 3 semillas. En las instancias con pocos cambios (L) no hay efecto. No es una reducción general.
2. **¿Dónde mejora o empeora?**
   - Mejora en los QP cóncavos con restricciones lineales (ex2_1_*), en himmel16 (restricciones cuadráticas) y en
     ex7_2_3 (programación geométrica).
   - Empeora en bearing, donde las cajas llegan a ser muy pequeñas y V2 deja a y como única candidata, lo que
     dispara el respaldo SSR.
   - Muestra chica: 9 instancias, no independientes.
3. **¿Se reproduce entre semillas?** Sí:
   - el signo de la razón es el mismo en las 3 semillas en todas las instancias H;
   - GM por semilla 0,79 / 0,78 / 0,78.

   Pero las semillas solo cambian las esquinas aleatorias de X-Taylor: no son réplicas independientes del
   problema.
4. **¿Reduce el tiempo o solo cambia el árbol?**
   - Reduce el tiempo en H (GM 0,82), porque reduce celdas; el costo por nodo sube un 5 %.
   - El costo de leer los costos reducidos es despreciable (control ex6_2_12).
   - En bearing el tiempo es 2,1× peor.
5. **¿Justifica una evaluación independiente?** Con los criterios prerregistrados el resultado es **inconcluso**,
   no favorable. Por eso **no** se preparó una propuesta de evaluación. La decisión de seguir es del equipo (§7).
6. **Explicación matemática** (interpretativa, posterior a los datos):
   - **ex2_1_*.** En estos QP cóncavos con restricciones lineales, las filas lineales cumplen `J = a`. Solo la
     fila objetivo aporta, con `π_goal = −1`. Para un término separable `p·x_j − q_j·x_j²`:
     - `J − a = [−q_j·w_j, q_j·w_j]`;
     - `V2_j = q_j·w_j²`, que es 4 veces el error máximo de la linealización del objetivo a lo largo de x_j.
     
     Es la regla clásica "bisecar donde la relajación lineal más se equivoca". V1 le suma `w_j·|r_j|`: la presión
     de las cotas en las restricciones lineales de transporte, que no dice nada del error de la relajación y
     además depende del reparto arbitrario de SoPlex.
   - **Escala de V2 frente a y.** V2_x es O(w²) y V2_y = w_y es O(w). A medida que las cajas se achican, y gana
     más seguido (ex2_1_*: de 8 % a 15 %), es decir, se bisecta más el rango del objetivo. Eso es compatible con
     árboles menos profundos, pero no está demostrado que sea la causa.
   - **bearing.** La misma diferencia de escala, combinada con el umbral **absoluto** `1e-10` y la regla
     `k==1 && y`, deja a LSmear sin candidatas en las cajas pequeñas. El 62 % de las bisecciones pasa a hacerse con
     SSR, que en bearing es mucho peor (3× celdas). V1 no caía en esto porque `w·|r_j|` mantiene a las x por
     encima del umbral.

     El filtro y la regla de y fueron calibrados, implícitamente, para puntajes de primer orden. **No** se
     cambiaron: el prerregistro prohíbe ajustar parámetros con los resultados del piloto.

## 6. ¿Es V3 una alternativa realmente distinta?

No para el problema observado:
- V3 = V2 en todas las x originales (estacionariedad, F2a: 100 %). Solo difiere en que nunca bisecta y (`V3_y = 0`).
- En bearing, V3 tendría las mismas x por debajo del umbral y ni siquiera a y como candidata: también caería al
  respaldo SSR (F2a: "sin ganador" 35,5 % con V2 y con V3 sobre la trayectoria de V1).
- En las ex2_1_*, V3 eliminaría justamente la bisección de y, que V2 aumentó.

V3 es una estrategia distinta solo en el trato del objetivo, no una corrección del fallo de bearing. No se probó.

## 7. Recomendación y qué haría falta para continuar (no ejecutado)

- **No presentar V2 como mejora demostrada.** Hay un efecto grande y reproducible en 4 de 5 instancias H y en
  ex7_2_3. Pero también hay un modo de fallo grave y explicable (bearing), y la muestra es pequeña y no
  independiente. El veredicto prerregistrado es **inconcluso**.
- V2 queda como opción experimental desactivada por defecto. LSmear original no cambió (I1/I2).
- Si el equipo decide seguir, hay dos caminos. Ambos requieren un prerregistro nuevo y ninguno se ejecutó:
  - **(a) Evaluar V2 tal cual sobre instancias independientes**:
    - instancias del conjunto de 147, fuera de A ∪ B, no triviales y con LP usado por LSmear;
    - el mismo protocolo;
    - medir explícitamente la frecuencia del modo de fallo de bearing (fracción de decisiones que caen al
      respaldo por "solo y").
  - **(b) Tratar el desajuste de escala como un problema de diseño**, por ejemplo con un umbral relativo o con
    una regla para y coherente con puntajes de segundo orden. Sería una **variante nueva**:
    - no puede ajustarse con estas 9 instancias;
    - necesitaría un diagnóstico propio y luego una evaluación independiente.

### 7.1 Análisis posterior no prerregistrado (`post_guard/`)

Después de aceptar el veredicto, se analizaron los registros existentes de F3 y F2a para estudiar una protección
del respaldo de V2. El análisis:
- no fue prerregistrado y se hizo después de ver los resultados;
- no usó corridas nuevas;
- **no cambia el veredicto INCONCLUSO de F3, ni sus criterios, ni sus resultados**.

Ahí se recomienda la variante V2-N (`post_guard/README.md`) y se deja un borrador de piloto
(`post_guard/PROPUESTA_F4.md`). El equipo aprobó V2-N como variante principal de F4, que se desarrolla en otra
rama (`exp/lsmear-f4`) con su propio prerregistro. Las nueve instancias de F3 no cuentan como evidencia
independiente para V2-N, porque V2-N surgió de su análisis.

## 8. Limitaciones

- La muestra es de 9 instancias, de A ∪ B, no independientes y elegidas por su tasa de cambio en F2a. El estrato H
  tiene 3 instancias de la misma familia (ex2_1). Todo es diagnóstico.
- Las semillas solo cambian las esquinas aleatorias de X-Taylor. Las tres réplicas pueden dar árboles muy
  parecidos (bearing s1 y s2 dan el mismo número de celdas).
- En D, los límites de 60 s hacen que las celdas dependan de la velocidad. ex7_2_3 es una sola instancia, aunque
  el efecto sea grande.
- Las métricas de mecanismo comparan corridas de F2a (V1, con registro dual) con corridas de verificación (V2,
  con registros). En A los árboles son deterministas; en B son búsquedas parciales de 60 s.
- Las explicaciones de §5.6 son interpretativas, posteriores a los datos y no probadas causalmente.
- Una sola máquina, SoPlex 4.0.2.

## 9. Reproducción, datos y exportación

```bash
cmake -S . -B build-f3 -DCMAKE_BUILD_TYPE=Release -DLP_LIB=soplex -DCMAKE_INSTALL_PREFIX=$PWD/prefix-f3
cmake --build build-f3 -j4 && cmake --install build-f3
make -C experiments/lsmear_f3 IBEX_F3=$PWD/prefix-f3 OUT=$PWD/bin_f3 f3_run
```

- **Identidad**: `run_f3.sh bin_f3/f3_run instances_A.txt "1 2 3" 300 <salida> 4` (con `E1DIR`/`DUALDIR` para
  I2) y `compare_identity.py`.
- **Verificación**: `EXTRA="--v2" E1DIR=… DUALDIR=… run_f3.sh …`, luego `verify_v2.py`.
- **Medición**: `run_timing.sh bin_f3/f3_run instances_{H,L,D}.txt "1 2 3" {300,300,60} …` (ver
  `results/f3_timing_log.txt`).
- **Análisis**: `python3 -I f3_analyze.py results/f3 H=… L=… D=… verif=… v2_e1=data/verif/e1 v1_e1=…`.
- **Datos** (`data/`, en `.gitignore`):
  - `data/i2/{e1,dual}`: I2, 57 corridas;
  - `data/verif/{e1,dual}`: V-a/V-b, 27 corridas.
- **Exportación**: `export_data.sh` crea un tar con sha256 y manifiesto, más una instantánea del código sin
  commit (parche contra HEAD y archivos nuevos). Las instrucciones de restauración están en la cabecera.
  - Restauración probada el 2026-12-14 en un directorio temporal aparte, con estos resultados:
    - sha256 del tar, correcto;
    - los 336 logs coinciden con `MANIFEST.txt`;
    - `data/` restaurado, idéntico byte a byte al original;
    - `git archive 857f855` + `git apply worktree.patch` + archivos nuevos: los archivos
      modificados y nuevos son idénticos al árbol de trabajo, y `src/` completo también.
  - Exportación entregada al equipo antes del commit:
    - datos `f3_data_857f85583.tar`, sha256 `70406c1f76f8fc9d982013ccf19da5419e72a4679aafb88b71e489c3b4331cb6`;
    - código `f3_worktree_857f85583.tar.gz`, sha256 `94175395…`.

    Después del commit, el código está en la rama. La instantánea es de una versión de este README anterior a
    esta nota y al bloque de veredicto.
